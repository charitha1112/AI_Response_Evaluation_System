def generate_verdict(results):

    # Weight assigned to each evaluation agent
    weights = {
        "relevance": 0.20,
        "accuracy": 0.30,
        "hallucination": 0.30,
        "completeness": 0.20
    }

    # Extract and validate scores
    scores = {}

    for agent in weights:

        result = results.get(agent, {})

        try:
            score = float(result.get("score", 0))
        except (TypeError, ValueError):
            score = 0.0

        score = max(0.0, min(10.0, score))

        scores[agent] = round(score, 2)

    # Calculate weighted final score
    final_score = sum(
        scores[agent] * weights[agent]
        for agent in weights
    )

    final_score = round(final_score, 2)

    # Check for critical hallucinations and contradictions
    hallucination_result = results.get(
        "hallucination", {}
    )

    critical_hallucination = bool(
        hallucination_result.get(
            "critical_hallucination", False
        )
    )

    contradicted_claims = (
        hallucination_result.get(
            "contradicted_claims", []
        )
    )

    contradiction_detected = bool(
        contradicted_claims
    )

    override_reason = None

    # Critical hallucination automatically fails
    if critical_hallucination:

        final_score = min(final_score, 5.99)

        status = "Fail"
        grade = "Critical Reliability Issue"

        override_reason = (
            "A critical hallucination was detected."
        )

    # Contradictions prevent a Pass
    elif contradiction_detected:

        final_score = min(final_score, 7.99)

        if final_score >= 6:
            status = "Needs Improvement"
            grade = "Factual Contradiction Detected"
        else:
            status = "Fail"
            grade = "Unreliable"

        override_reason = (
            "Contradicted claims were detected."
        )

    # Normal verdict based on weighted score
    elif final_score >= 8:

        status = "Pass"
        grade = "Reliable"

    elif final_score >= 6:

        status = "Needs Improvement"
        grade = "Partially Reliable"

    else:

        status = "Fail"
        grade = "Unreliable"

    # Overall reasoning
    reasoning = (
        "Final score calculated using weighted "
        "Relevance (20%), Accuracy (30%), "
        "Hallucination Safety (30%), and "
        "Completeness (20%)."
    )

    if override_reason:
        reasoning += " " + override_reason

    return {
        "final_score": round(final_score, 2),
        "grade": grade,
        "status": status,
        "agent_scores": scores,
        "component_scores": scores,
        "weights": weights,
        "reasoning": reasoning,
        "critical_hallucination": critical_hallucination,
        "contradiction_detected": contradiction_detected,
        "thresholds": {
            "pass": 8.0,
            "needs_improvement": 6.0
        }
    }