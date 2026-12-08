import uuid
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel

from agents.orchestrator import run_evaluation, run_group_evaluation


app = FastAPI(
    title="AI Response Evaluation System",
    description="AI-powered response evaluation using four judge agents",
    version="3.1"
)

GROUP_SIZE = 5
MAX_CONCURRENT_GROUPS = 2

# Stores progress and results for active batch jobs.
batch_jobs = {}
jobs_lock = threading.Lock()


class EvaluationInput(BaseModel):
    question: str
    ai_response: str
    reference_answer: Optional[str] = None
    source: Optional[str] = None


class BatchEvaluationInput(BaseModel):
    records: List[EvaluationInput]


@app.get("/")
def home():
    return {
        "message": "AI Response Evaluation System API is running",
        "version": "3.1"
    }


@app.post("/evaluate")
def evaluate_response(data: EvaluationInput):
    try:
        evaluation = run_evaluation(
            question=data.question,
            ai_response=data.ai_response,
            reference_answer=data.reference_answer,
            source=data.source
        )

        return {
            "message": "Evaluation completed successfully",
            "question": data.question,
            "ai_response": data.ai_response,
            "evaluation": evaluation
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Evaluation failed: {str(e)}"
        )


def evaluate_one_group(group_number, group_records, starting_index):
    """Evaluate one group of records and convert local IDs to global IDs."""
    try:
        group_results = run_group_evaluation(group_records)
        output = []

        for local_id in range(1, len(group_records) + 1):
            global_id = starting_index + local_id
            result = group_results.get(local_id)

            if result and result.get("status") == "Success":
                output.append({
                    "record": global_id,
                    "status": "Success",
                    "evaluation": result.get("evaluation"),
                    "error": None
                })
            else:
                output.append({
                    "record": global_id,
                    "status": "Failed",
                    "evaluation": None,
                    "error": (
                        result.get("error", "Evaluation failed")
                        if result else "No evaluation result returned"
                    )
                })

        return group_number, output

    except Exception as e:
        failed_records = []

        for local_id in range(1, len(group_records) + 1):
            failed_records.append({
                "record": starting_index + local_id,
                "status": "Failed",
                "evaluation": None,
                "error": str(e)
            })

        return group_number, failed_records


def process_batch_job(job_id, records):
    """Run groups concurrently and update progress after each group."""

    groups = [
        records[i:i + GROUP_SIZE]
        for i in range(0, len(records), GROUP_SIZE)
    ]

    total_groups = len(groups)
    total_records = len(records)

    with jobs_lock:
        batch_jobs[job_id]["status"] = "running"

    all_results = []

    try:
        with ThreadPoolExecutor(
            max_workers=MAX_CONCURRENT_GROUPS
        ) as executor:

            future_to_group = {}

            for group_index, group in enumerate(groups):
                starting_index = group_index * GROUP_SIZE

                future = executor.submit(
                    evaluate_one_group,
                    group_index + 1,
                    group,
                    starting_index
                )

                future_to_group[future] = group_index + 1

            completed_groups = 0

            for future in as_completed(future_to_group):
                group_number = future_to_group[future]

                try:
                    _, group_results = future.result()
                except Exception as e:
                    start = (group_number - 1) * GROUP_SIZE
                    group_size = len(groups[group_number - 1])

                    group_results = [
                        {
                            "record": start + i + 1,
                            "status": "Failed",
                            "evaluation": None,
                            "error": str(e)
                        }
                        for i in range(group_size)
                    ]

                all_results.extend(group_results)
                completed_groups += 1

                completed_records = sum(
                    len(groups[i])
                    for i in range(total_groups)
                    if i < completed_groups
                )

                # Progress is based on completed groups, not elapsed time.
                progress = round(
                    (completed_groups / total_groups) * 100
                )

                with jobs_lock:
                    batch_jobs[job_id].update({
                        "completed_groups": completed_groups,
                        "total_groups": total_groups,
                        "completed_records": min(
                            completed_groups * GROUP_SIZE,
                            total_records
                        ),
                        "progress": progress,
                        "results": sorted(
                            all_results,
                            key=lambda item: item["record"]
                        )
                    })

        all_results.sort(key=lambda item: item["record"])

        successful = sum(
            1 for item in all_results
            if item["status"] == "Success"
        )
        failed = total_records - successful

        with jobs_lock:
            batch_jobs[job_id].update({
                "status": "completed",
                "progress": 100,
                "completed_groups": total_groups,
                "completed_records": total_records,
                "successful_records": successful,
                "failed_records": failed,
                "results": all_results
            })

    except Exception as e:
        with jobs_lock:
            batch_jobs[job_id].update({
                "status": "failed",
                "error": str(e)
            })


@app.post("/evaluate/batch/start")
def start_batch_evaluation(
    batch: BatchEvaluationInput,
    background_tasks: BackgroundTasks
):
    if not batch.records:
        raise HTTPException(
            status_code=400,
            detail="Please provide at least one record."
        )

    records = [record.dict() for record in batch.records]
    job_id = str(uuid.uuid4())

    total_groups = (
        len(records) + GROUP_SIZE - 1
    ) // GROUP_SIZE

    with jobs_lock:
        batch_jobs[job_id] = {
            "job_id": job_id,
            "status": "queued",
            "progress": 0,
            "total_records": len(records),
            "completed_records": 0,
            "total_groups": total_groups,
            "completed_groups": 0,
            "successful_records": 0,
            "failed_records": 0,
            "results": [],
            "error": None
        }

    background_tasks.add_task(
        process_batch_job,
        job_id,
        records
    )

    return {
        "message": "Batch evaluation started",
        "job_id": job_id,
        "total_records": len(records),
        "total_groups": total_groups
    }


@app.get("/evaluate/batch/progress/{job_id}")
def get_batch_progress(job_id: str):
    with jobs_lock:
        job = batch_jobs.get(job_id)

        if not job:
            raise HTTPException(
                status_code=404,
                detail="Batch job not found."
            )

        return dict(job)


# Keep the original batch endpoint available for compatibility.
@app.post("/evaluate/batch")
async def evaluate_batch(batch: BatchEvaluationInput):
    if not batch.records:
        raise HTTPException(
            status_code=400,
            detail="Please provide at least one record."
        )

    records = [record.dict() for record in batch.records]
    groups = [
        records[i:i + GROUP_SIZE]
        for i in range(0, len(records), GROUP_SIZE)
    ]

    all_results = []

    with ThreadPoolExecutor(
        max_workers=MAX_CONCURRENT_GROUPS
    ) as executor:

        futures = []

        for group_index, group in enumerate(groups):
            futures.append(
                executor.submit(
                    evaluate_one_group,
                    group_index + 1,
                    group,
                    group_index * GROUP_SIZE
                )
            )

        for future in as_completed(futures):
            _, group_results = future.result()
            all_results.extend(group_results)

    all_results.sort(key=lambda item: item["record"])

    successful = sum(
        1 for item in all_results
        if item["status"] == "Success"
    )

    return {
        "message": "Batch evaluation completed",
        "total_records": len(all_results),
        "successful_records": successful,
        "failed_records": len(all_results) - successful,
        "results": all_results
    }