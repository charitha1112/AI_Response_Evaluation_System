from agents.gemini_judge import evaluate_with_gemini


def evaluate_accuracy(ai_response, evidence=None):

    # Normalize evidence.
    if isinstance(evidence, str):
        evidence_text = evidence.strip()

    elif isinstance(evidence, (list, tuple)):
        evidence_text = "\n".join(
            str(item).strip()
            for item in evidence
            if item
        )

    else:
        evidence_text = ""

    # ==========================================
    # ACCURACY EVALUATION PROMPT
    # ==========================================

    prompt = f"""
You are an expert factual accuracy evaluator.

Your task is to evaluate the factual correctness of an AI response.

AI RESPONSE:
{ai_response}

REFERENCE ANSWER OR RETRIEVED EVIDENCE:
{evidence_text if evidence_text else "NO RELIABLE EVIDENCE AVAILABLE."}

IMPORTANT EVALUATION RULES:

1. Evaluate factual correctness, not writing quality.
2. Compare factual claims against the supplied evidence.
3. Do not assume that a claim is false merely because it is absent
   from the evidence.
4. Do not assume that a claim is true merely because it sounds
   confident or plausible.
5. Distinguish between supported, contradicted, and unverifiable
   claims.
6. Do not invent facts or external evidence.

WHEN EVIDENCE IS UNAVAILABLE:

If no reliable reference answer or retrieved evidence is available:

- Clearly state that factual accuracy cannot be verified.
- Do not mark the response incorrect merely due to missing evidence.
- Do not claim that the response is factually correct.
- Return an accuracy score of null, not zero.
- Explain that additional reliable evidence is required.

WHEN EVIDENCE IS AVAILABLE:

- Fully supported and correct: high score.
- Mostly supported with minor errors: good score.
- Partially correct with important omissions: moderate score.
- Major factual errors: low score.
- Direct contradiction of reliable evidence: very low score.

SCORING SCALE:

9–10: Fully correct and supported.
7–8: Mostly correct with minor errors.
5–6: Partially correct or important omissions.
3–4: Major factual errors.
1–2: Mostly incorrect.
0: Completely incorrect or directly contradicts reliable evidence.

OUTPUT REQUIREMENTS:

Return the evaluation in the expected structured format.

Include:
- score
- reasoning
- supported_claims
- contradicted_claims
- unverifiable_claims
- evidence_status

For evidence_status, use one of:
- Supported
- Partially Supported
- Contradicted
- Insufficient Evidence

If evidence is unavailable, score MUST be null.

Evaluate the facts, not the answer length.
"""

    return evaluate_with_gemini(prompt)