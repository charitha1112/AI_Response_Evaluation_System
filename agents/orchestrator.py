from agents.gemini_judge import evaluate_all, evaluate_group
from agents.verdict_agent import generate_verdict
from knowledge_base.retrieval import retrieve_context


def extract_context(retrieved_context):
    if not retrieved_context:
        return ""

    if isinstance(retrieved_context, str):
        return retrieved_context

    if isinstance(retrieved_context, dict):
        documents = retrieved_context.get("documents", [])

        if documents and isinstance(documents[0], list):
            documents = documents[0]

        return "\n".join(
            str(document)
            for document in documents
            if document
        )

    if isinstance(retrieved_context, (list, tuple)):
        context_parts = []

        for item in retrieved_context:
            if isinstance(item, dict):
                content = (
                    item.get("text")
                    or item.get("document")
                    or item.get("content")
                    or item.get("page_content")
                )

                if content:
                    context_parts.append(str(content))

            elif item:
                context_parts.append(str(item))

        return "\n".join(context_parts)

    return str(retrieved_context)


def prepare_record(record):
    question = (record.get("question") or "").strip()
    ai_response = (record.get("ai_response") or "").strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    if not ai_response:
        raise ValueError("AI response cannot be empty.")

    reference_answer = record.get("reference_answer")
    source = record.get("source")

    evidence = reference_answer or source
    evidence_source = "none"

    if reference_answer:
        evidence_source = "reference_answer"

    elif source:
        evidence_source = "source_document"

    else:
        retrieved_context = retrieve_context(question)
        evidence = extract_context(retrieved_context)

        if evidence:
            evidence_source = "knowledge_base"

    return {
        "question": question,
        "ai_response": ai_response,
        "evidence": evidence,
        "evidence_source": evidence_source
    }


def build_evaluation(agent_results, prepared):
    verdict = generate_verdict(agent_results)

    return {
        "evaluation_results": agent_results,
        "final_verdict": verdict,
        "evidence_used": bool(prepared["evidence"]),
        "evidence_source": prepared["evidence_source"]
    }


def run_evaluation(question, ai_response, reference_answer=None, source=None):
    prepared = prepare_record({
        "question": question,
        "ai_response": ai_response,
        "reference_answer": reference_answer,
        "source": source
    })

    agent_results = evaluate_all(
        question=prepared["question"],
        ai_response=prepared["ai_response"],
        evidence=prepared["evidence"]
    )

    return build_evaluation(agent_results, prepared)


def run_group_evaluation(records):
    """
    Evaluate a group of records in one Gemini request.
    If group evaluation fails or returns incomplete records,
    recover those records individually.
    """

    prepared_records = []
    results_by_id = {}

    # Prepare evidence separately for each record.
    for index, record in enumerate(records, start=1):
        record_id = index

        try:
            prepared = prepare_record(record)

            prepared_records.append({
                "record_id": record_id,
                **prepared
            })

        except Exception as error:
            results_by_id[record_id] = {
                "status": "Failed",
                "evaluation": None,
                "error": str(error)
            }

    if not prepared_records:
        return results_by_id

    # First attempt: one Gemini request for the entire group.
    try:
        grouped_results = evaluate_group(prepared_records)

    except Exception as group_error:
        print(f"Grouped evaluation failed: {group_error}")
        grouped_results = {}

    # Recover missing or invalid records individually.
    for item in prepared_records:
        record_id = item["record_id"]

        try:
            agent_results = grouped_results.get(record_id)

            if agent_results is None:
                raise ValueError("Missing grouped evaluation result.")

            evaluation = build_evaluation(agent_results, item)

            results_by_id[record_id] = {
                "status": "Success",
                "evaluation": evaluation,
                "error": None
            }

        except Exception as group_error:
            print(
                f"Recovering record {record_id} individually: "
                f"{group_error}"
            )

            try:
                agent_results = evaluate_all(
                    question=item["question"],
                    ai_response=item["ai_response"],
                    evidence=item["evidence"]
                )

                evaluation = build_evaluation(agent_results, item)

                results_by_id[record_id] = {
                    "status": "Success",
                    "evaluation": evaluation,
                    "error": None
                }

            except Exception as individual_error:
                results_by_id[record_id] = {
                    "status": "Failed",
                    "evaluation": None,
                    "error": str(individual_error)
                }

    return results_by_id