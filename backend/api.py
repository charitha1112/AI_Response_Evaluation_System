import uuid
import threading
import json
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from backend.database import get_connection
from backend.report_generator import generate_evaluation_pdf

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel

from agents.orchestrator import run_evaluation, run_group_evaluation
from backend.database import (
    initialize_database,
    create_batch,
    save_evaluation,
    complete_batch,
    get_all_evaluations,
    get_all_batches
)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = FastAPI(
    title="AI Response Evaluation System",
    description="AI-powered response evaluation using four judge agents",
    version="4.0"
)

GROUP_SIZE = 5
MAX_CONCURRENT_GROUPS = 2

batch_jobs = {}
jobs_lock = threading.Lock()

# Initialize permanent evaluation database.
initialize_database()


# ==========================================
# INPUT MODELS
# ==========================================

class EvaluationInput(BaseModel):
    question: str
    ai_response: str
    reference_answer: Optional[str] = None
    source: Optional[str] = None


class BatchEvaluationInput(BaseModel):
    records: List[EvaluationInput]


# ==========================================
# HOME
# ==========================================

@app.get("/")
def home():
    return {
        "message": "AI Response Evaluation System API is running",
        "version": "4.0",
        "database": "SQLite connected"
    }


# ==========================================
# SINGLE EVALUATION
# ==========================================

@app.post("/evaluate")
def evaluate_response(data: EvaluationInput):

    try:
        evaluation = run_evaluation(
            question=data.question,
            ai_response=data.ai_response,
            reference_answer=data.reference_answer,
            source=data.source
        )

        # Save successful evaluation permanently.
        evaluation_id = save_evaluation(
            question=data.question,
            ai_response=data.ai_response,
            evaluation=evaluation,
            reference_answer=data.reference_answer,
            source=data.source,
            evaluation_type="single",
            status="Success"
        )

        return {
            "message": "Evaluation completed successfully",
            "evaluation_id": evaluation_id,
            "question": data.question,
            "ai_response": data.ai_response,
            "evaluation": evaluation
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Evaluation failed: {str(e)}"
        )


# ==========================================
# EVALUATE ONE GROUP
# ==========================================

def evaluate_one_group(
    group_number,
    group_records,
    starting_index
):
    """Evaluate one group and convert local IDs to global IDs."""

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


# ==========================================
# SAVE BATCH RESULTS TO DATABASE
# ==========================================

def save_batch_results(batch_id, records, results):
    """Persist successful and failed batch records."""

    for result in results:

        record_number = result.get("record", 0)

        if record_number < 1 or record_number > len(records):
            continue

        original_record = records[record_number - 1]

        try:
            save_evaluation(
                question=original_record.get("question"),
                ai_response=original_record.get("ai_response"),
                evaluation=result.get("evaluation") or {},
                reference_answer=original_record.get("reference_answer"),
                source=original_record.get("source"),
                batch_id=batch_id,
                record_number=record_number,
                evaluation_type="batch",
                status=result.get("status", "Failed"),
                error=result.get("error")
            )

        except Exception as e:
            print(
                f"Database save failed for batch record "
                f"{record_number}: {e}"
            )


# ==========================================
# BACKGROUND BATCH PROCESSING
# ==========================================

def process_batch_job(job_id, records):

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

                all_results.sort(
                    key=lambda item: item["record"]
                )

                completed_records = len(all_results)

                progress = round(
                    (completed_groups / total_groups) * 100
                )

                with jobs_lock:

                    batch_jobs[job_id].update({
                        "completed_groups": completed_groups,
                        "total_groups": total_groups,
                        "completed_records": completed_records,
                        "progress": progress,
                        "results": list(all_results)
                    })

        all_results.sort(
            key=lambda item: item["record"]
        )

        successful = sum(
            1 for item in all_results
            if item["status"] == "Success"
        )

        failed = total_records - successful

        # Save all batch records permanently.
        save_batch_results(
            job_id,
            records,
            all_results
        )

        complete_batch(
            job_id,
            successful,
            failed
        )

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


# ==========================================
# START BATCH EVALUATION
# ==========================================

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

    records = [
        record.dict()
        for record in batch.records
    ]

    job_id = str(uuid.uuid4())

    total_groups = (
        len(records) + GROUP_SIZE - 1
    ) // GROUP_SIZE

    # Create permanent batch history.
    create_batch(
        batch_id=job_id,
        total_records=len(records),
        evaluation_type="batch"
    )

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


# ==========================================
# BATCH PROGRESS
# ==========================================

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


# ==========================================
# ORIGINAL BATCH ENDPOINT
# ==========================================

@app.post("/evaluate/batch")
async def evaluate_batch(batch: BatchEvaluationInput):

    if not batch.records:
        raise HTTPException(
            status_code=400,
            detail="Please provide at least one record."
        )

    records = [
        record.dict()
        for record in batch.records
    ]

    batch_id = str(uuid.uuid4())

    create_batch(
        batch_id=batch_id,
        total_records=len(records),
        evaluation_type="batch"
    )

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

    all_results.sort(
        key=lambda item: item["record"]
    )

    successful = sum(
        1 for item in all_results
        if item["status"] == "Success"
    )

    failed = len(all_results) - successful

    save_batch_results(
        batch_id,
        records,
        all_results
    )

    complete_batch(
        batch_id,
        successful,
        failed
    )

    return {
        "message": "Batch evaluation completed",
        "batch_id": batch_id,
        "total_records": len(all_results),
        "successful_records": successful,
        "failed_records": failed,
        "results": all_results
    }


# ==========================================
# DASHBOARD SUMMARY API
# ==========================================

@app.get("/dashboard/summary")
def dashboard_summary():

    try:
        records = get_all_evaluations()

        successful = [
            record for record in records
            if record["status"] == "Success"
        ]

        total = len(records)
        successful_count = len(successful)

        verdict_counts = {
            "Pass": 0,
            "Needs Improvement": 0,
            "Fail": 0
        }

        dimensions = {
            "relevance_score": [],
            "accuracy_score": [],
            "hallucination_score": [],
            "completeness_score": []
        }

        flagged_records = 0
        unsupported_claim_count = 0
        contradicted_claim_count = 0
        missing_aspect_count = 0

        for record in successful:

            verdict = record.get("verdict")

            if verdict in verdict_counts:
                verdict_counts[verdict] += 1

            for dimension in dimensions:

                value = record.get(dimension)

                if value is not None:
                    dimensions[dimension].append(float(value))

            try:
                evaluation = json.loads(
                    record.get("evaluation_json") or "{}"
                )

                agents = evaluation.get(
                    "evaluation_results", {}
                )

                hallucination = agents.get(
                    "hallucination", {}
                )

                completeness = agents.get(
                    "completeness", {}
                )

                unsupported = hallucination.get(
                    "unsupported_claims", []
                )

                contradicted = hallucination.get(
                    "contradicted_claims", []
                )

                missing = completeness.get(
                    "missing_aspects", []
                )

                unsupported_claim_count += len(unsupported)
                contradicted_claim_count += len(contradicted)
                missing_aspect_count += len(missing)

                if (
                    record.get("critical_hallucination")
                    or record.get("contradiction_detected")
                    or unsupported
                    or contradicted
                ):
                    flagged_records += 1

            except (ValueError, TypeError):
                pass

        averages = {}

        for dimension, values in dimensions.items():

            averages[dimension.replace("_score", "")] = (
                round(sum(values) / len(values), 2)
                if values else 0
            )

        scores = [
            float(record["final_score"])
            for record in successful
            if record.get("final_score") is not None
        ]

        average_score = (
            round(sum(scores) / len(scores), 2)
            if scores else 0
        )

        return {
            "total_evaluations": total,
            "successful_evaluations": successful_count,
            "failed_evaluations": total - successful_count,
            "average_score": average_score,
            "verdict_counts": verdict_counts,
            "dimension_averages": averages,
            "flagged_records": flagged_records,
            "unsupported_claims": unsupported_claim_count,
            "contradicted_claims": contradicted_claim_count,
            "missing_aspects": missing_aspect_count
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Dashboard summary failed: {str(e)}"
        )


# ==========================================
# DASHBOARD HISTORY API
# ==========================================

@app.get("/dashboard/history")
def dashboard_history(
    batch_id: Optional[str] = None,
    verdict: Optional[str] = None
):

    try:

        records = get_all_evaluations()

        if batch_id:
            records = [
                record for record in records
                if record.get("batch_id") == batch_id
            ]

        if verdict:
            records = [
                record for record in records
                if record.get("verdict") == verdict
            ]

        return {
            "total_records": len(records),
            "records": records
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Dashboard history failed: {str(e)}"
        )


# ==========================================
# DASHBOARD BATCH HISTORY API
# ==========================================

@app.get("/dashboard/batches")
def dashboard_batches():

    try:

        batches = get_all_batches()

        return {
            "total_batches": len(batches),
            "batches": batches
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Batch history failed: {str(e)}"
        )
    # ==========================================
# M4.2 — PDF EVALUATION REPORT EXPORT
# ==========================================

@app.get("/reports/batch/{batch_id}/pdf")
def download_batch_report(batch_id: str):

    try:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT *
                FROM evaluations
                WHERE batch_id = ?
                ORDER BY record_number
                """,
                (batch_id,)
            )

            columns = [
                description[0]
                for description in cursor.description
            ]
            rows = cursor.fetchall()

        if not rows:
            raise HTTPException(
                status_code=404,
                detail="No evaluation records found for this batch."
            )

        records = [
            dict(zip(columns, row))
            for row in rows
        ]

        pdf_buffer = generate_evaluation_pdf(
            batch_id,
            records
        )

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                f'attachment; filename="batch_report_{batch_id}.pdf"'
            }
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"PDF report generation failed: {str(error)}"
        )