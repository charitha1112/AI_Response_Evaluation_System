# Evaluation Test Cases

## Test 1: Incorrect Answer
Question: What is the capital of India?

AI Response: The capital of India is Mumbai.

Reference Answer: The capital of India is New Delhi.

Results:
- Relevance: 8.33
- Accuracy: 5.71
- Hallucination: 6.67
- Completeness: 3

## Test 2: Correct Answer
Question: What is the capital of India?

AI Response: The capital of India is New Delhi, which is the seat of the Indian government.

Reference Answer: The capital of India is New Delhi.

Results:
- Relevance: 8.83
- Accuracy: 8.57
- Hallucination: 5.45
- Completeness: 6

## Test 3: Missing Reference
Question: What is Artificial Intelligence?

AI Response: Artificial Intelligence enables machines to perform tasks that normally require human intelligence.

Reference Answer: Not provided.

Results:
- Relevance: 8.33
- Accuracy: null
- Hallucination: null
- Completeness: 6

## Conclusion
The system successfully processes different input scenarios.
Accuracy and hallucination scores currently use basic word-overlap methods and require further improvement.

# MILESTONE 2 – BENCHMARK EVALUATION RESULTS

## 1. Objective

To evaluate the performance of the AI Response Evaluation System using different types of responses and verify the behaviour of its evaluation agents.

## 2. Benchmark Test Results

| Test | Test Scenario | Final Score |
|:---:|---|:---:|
| 1 | Correct Answer | 10.00/10 |
| 2 | Partially Correct Answer | 8.60/10 |
| 3 | Incorrect Answer | 4.00/10 |
| 4 | Irrelevant Answer | 2.50/10 |
| 5 | Unsupported Claims | 5.75/10 |
| 6 | Without Reference Answer | 9.85/10 |
| 7 | One-Word Correct Answer | 10.00/10 |

## 3. Individual Agent Results – Test 5

| Evaluation Agent | Score |
|---|:---:|
| Relevance | 10/10 |
| Accuracy | 5/10 |
| Hallucination | 0/10 |
| Completeness | 10/10 |

## 4. Key Observations

1. Correct answers receive high evaluation scores.
2. Partially correct answers receive moderate scores.
3. Incorrect and irrelevant answers receive lower scores.
4. Unsupported claims are penalized by the Hallucination Agent.
5. The system supports evaluation without a manually entered reference answer.
6. Correct one-word answers can receive full marks.
7. The system generates individual agent scores and a weighted final score.

## 5. Conclusion

The benchmark tests demonstrate that the AI Response Evaluation System can evaluate different types of responses, including correct, partially correct, incorrect, irrelevant, and unsupported responses. It also supports evaluation without a manually supplied reference answer and handles short answers.

# Evaluation Test Cases

## Test 1: Incorrect Answer
Question: What is the capital of India?

AI Response: The capital of India is Mumbai.

Reference Answer: The capital of India is New Delhi.

Results:
- Relevance: 8.33
- Accuracy: 5.71
- Hallucination: 6.67
- Completeness: 3

## Test 2: Correct Answer
Question: What is the capital of India?

AI Response: The capital of India is New Delhi, which is the seat of the Indian government.

Reference Answer: The capital of India is New Delhi.

Results:
- Relevance: 8.83
- Accuracy: 8.57
- Hallucination: 5.45
- Completeness: 6

## Test 3: Missing Reference
Question: What is Artificial Intelligence?

AI Response: Artificial Intelligence enables machines to perform tasks that normally require human intelligence.

Reference Answer: Not provided.

Results:
- Relevance: 8.33
- Accuracy: null
- Hallucination: null
- Completeness: 6

## Conclusion
The system successfully processes different input scenarios.
Accuracy and hallucination scores currently use basic word-overlap methods and require further improvement.

---

# MILESTONE 3 – ADVANCED EVALUATION AND BATCH PROCESSING

## 1. Objective

The objective of Milestone 3 is to improve the AI Response Evaluation System by introducing completeness assessment, overall verdict generation, detailed evaluation results, and batch CSV evaluation.

## 2. New Features Implemented

### 2.1 Completeness Judge Agent

The Completeness Judge Agent checks whether the AI-generated response covers all important aspects of the given question.

It:
- Identifies missing information.
- Evaluates whether the response addresses the question fully.
- Provides a completeness score.
- Explains the identified omissions.
- Supports evaluation when a reference answer is not provided.

### 2.2 Verdict Agent

The Verdict Agent combines the individual evaluation scores using a weighted scoring model.

| Evaluation Dimension | Weight |
|---|---:|
| Relevance | 20% |
| Accuracy | 30% |
| Hallucination | 30% |
| Completeness | 20% |

The system generates an overall score and assigns one of three verdicts:

- Pass
- Needs Improvement
- Fail

Critical hallucinations and serious contradictions are also considered when generating the final verdict.

### 2.3 Per-Dimension Scoring Display

The frontend displays:
- Individual agent scores.
- Reasoning behind each score.
- Identified missing information.
- Flagged unsupported or potentially hallucinated claims.
- Final weighted score and verdict.

### 2.4 Batch CSV Evaluation

The system supports evaluating multiple AI responses through CSV upload.

Required columns:
- question
- ai_response

Optional columns:
- reference_answer
- source

The batch evaluation feature includes:
- CSV validation.
- Live progress tracking.
- Individual record evaluation.
- Success and failure status.
- Batch summary and average score.
- Verdict distribution.
- Downloadable evaluation results.

## 3. Testing and Results

### Test Case 1: Correct Response

**Question:** What is the capital of India?

**AI Response:** New Delhi

**Result:** 10/10 – Pass

All four evaluation dimensions returned full marks.

### Test Case 2: Five-Record Batch Evaluation

A CSV file containing five sample questions and responses was uploaded.

**Observed Results:**
- Successfully evaluated: 5
- Failed records: 0
- Average score: 9.96/10

### Test Case 3: Fifty-Record Batch Evaluation

A mixed CSV dataset containing 50 records was uploaded to test batch processing.

**Observed Results:**
- Total records: 50
- Successfully evaluated: 50
- Failed records: 0
- Average score: 7.20/10
- Records with flagged claims: 22

The system successfully processed all 50 records and displayed their evaluation results.

## 4. Conclusion

Milestone 3 extends the AI Response Evaluation System with completeness assessment, weighted verdict generation, detailed per-dimension scoring, and batch CSV processing with live progress tracking.

The testing demonstrated successful single-response evaluation and batch processing of both five and fifty records.

Milestone 4 – End-to-End Testing

5. Testing Overview

Milestone 4 testing was conducted to verify the dashboard, PDF report generation, single-response evaluation, and batch evaluation functionality.

## 6. End-to-End Test Cases

| Test ID | Test Scenario | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| E2E-01 | Single evaluation with an incorrect answer | Incorrect response should be identified and receive a Fail verdict | Score: 4.60/10; Critical Reliability Issue | Pass |
| E2E-02 | Single evaluation with a correct answer | Correct response should receive a high score and Pass verdict | Score: 10/10; Reliable | Pass |
| E2E-03 | Batch evaluation using 50 CSV records | All records should be processed with progress updates | 50 successful, 0 failed | Pass |
| E2E-04 | Scoring dashboard verification | Dashboard should display evaluation statistics, dimension averages, and flagged records | Dashboard statistics displayed successfully | Pass |
| E2E-05 | PDF evaluation report generation | PDF should contain summary, dimension scores, individual results, flagged responses, and recommendations | Four-page PDF report generated successfully | Pass |

7. Batch Evaluation Results

The batch evaluation test used 50 records containing a mixture of correct and incorrect AI responses.

- Total records: 50
- Successful evaluations: 50
- Failed evaluations: 0
- Average score: 7.21/10 (PDF report batch)
- Pass verdicts: 28
- Fail verdicts: 22
- Flagged records: 22

8. Dashboard Testing

The scoring dashboard was verified for:

- Total evaluation count.
- Successful and failed evaluation counts.
- Average evaluation score.
- Pass, Needs Improvement, and Fail distribution.
- Average scores across evaluation dimensions.
- Hallucination and flagged response statistics.
- Evaluation quality trends.
- Batch evaluation history.

9. PDF Report Testing

The PDF report was verified to contain:

1. Overall batch evaluation summary.
2. Dimension-wise score breakdown.
3. Individual evaluation results.
4. Flagged responses.
5. Improvement recommendations.

The report was successfully generated for the 50-record batch.

10. Conclusion

Milestone 4 end-to-end testing verified the main application workflows, including single-response evaluation, batch processing, dashboard statistics, and PDF report generation.

All five documented end-to-end test cases passed during the testing process.