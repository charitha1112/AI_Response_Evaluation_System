AI Response Evaluation System

1. Project Overview

The AI Response Evaluation System is designed to evaluate AI-generated responses based on relevance, accuracy, hallucination indicators, and completeness.

It uses a modular architecture with multiple evaluation agents and a Retrieval-Augmented Generation (RAG) knowledge base.

2. Project Objectives

- Evaluate AI-generated responses automatically.
- Measure response relevance and accuracy.
- Identify potential hallucinations using available reference information.
- Assess response completeness.
- Retrieve relevant information from a knowledge base.
- Generate an overall evaluation score and verdict.

3. Technology Stack

Component| Technology
Programming Language| Python 3.11
Frontend| Streamlit
Backend| FastAPI
Data Validation| Pydantic
Vector Database| ChromaDB
Embeddings| ChromaDB Default Embedding Function
Datasets| TruthfulQA and SQuAD
Development Tool| Visual Studio Code
Version Control| Git and GitHub

4. System Modules

1. Evaluation Input Module: Accepts the question, AI response, optional reference answer, and source.
2. Relevance Agent: Evaluates the relationship between the question and response.
3. Accuracy Agent: Compares the response with the reference answer.
4. Hallucination Agent: Checks the response against available evidence.
5. Completeness Agent: Estimates response completeness.
6. Verdict Agent: Generates an overall evaluation verdict.
7. Orchestrator: Coordinates the evaluation agents.
8. Knowledge Base: Stores and retrieves relevant reference information.

5. Knowledge Base Pipeline

The knowledge base uses the following process:

1. Dataset loading.
2. Data preprocessing.
3. Text chunking.
4. Embedding generation.
5. Vector database storage.
6. Semantic retrieval.

Datasets used:

- TruthfulQA
- SQuAD

6. Project Architecture

The system follows a modular architecture:

User Input → Streamlit Frontend → FastAPI Backend → Evaluation Orchestrator → Evaluation Agents → Evaluation Results

The knowledge base provides relevant reference context through semantic retrieval.

7. Project Folder Structure

AI RESPONSE/
├── frontend/
│   └── app.py
├── backend/
│   └── api.py
├── agents/
│   ├── orchestrator.py
│   ├── relevance_agent.py
│   ├── accuracy_agent.py
│   ├── hallucination_agent.py
│   ├── completeness_agent.py
│   └── verdict_agent.py
├── knowledge_base/
│   ├── dataset_loader.py
│   ├── preprocessing.py
│   ├── chunking.py
│   ├── embeddings.py
│   ├── vector_store.py
│   ├── retrieval.py
│   └── data/
├── docs/
├── requirements.txt
└── README.md

8. Installation and Execution

From Windows PowerShell in the project root:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root:

```text
GEMINI_API_KEY=your_api_key_here
```

Start the backend in the first terminal:

```powershell
python -m uvicorn backend.api:app --reload
```

Start the frontend in a second terminal:

```powershell
.venv\Scripts\Activate.ps1
python -m streamlit run frontend/app.py
```

Open `http://localhost:8501`. The FastAPI API documentation is available at
`http://localhost:8000/docs`.

9. Evaluation Techniques Studied

- Retrieval-Augmented Generation (RAG)
- RAGAS
- TruLens
- Hallucination detection methods
- LLM evaluation techniques

RAGAS and TruLens were studied as evaluation frameworks; they are not claimed as integrated components.

10. Implementation Status

### Implementation Status

The following components have been implemented:

**Evaluation Modules**
- Evaluation Input Module
- Relevance, Accuracy, Hallucination and Completeness Agents
- Verdict Generation Agent
- Evaluation Orchestrator

**Knowledge Base Development**
- TruthfulQA and SQuAD dataset preprocessing
- Text chunking and embedding generation
- ChromaDB vector storage
- Technical documentation knowledge base
- Semantic retrieval from multiple collections

**System Integration and Testing**
- ChromaDB retrieval integrated with the evaluation orchestrator
- Retrieved evidence used by Accuracy and Hallucination Agents when manual evidence is unavailable
- Basic evaluation and retrieval testing completed
-


11. Expected Outcome

The system aims to provide structured evaluation results that help assess the quality and reliability of AI-generated responses.
# Milestone 2 – AI Response Evaluation

## Overview

Milestone 2 enhances the AI Response Evaluation System using a multi-agent evaluation approach powered by the Gemini API.

## Implemented Features

- Semantic evaluation using Gemini API.
- Relevance Agent for checking question-response relevance.
- Accuracy Agent for evaluating factual correctness.
- Hallucination Agent for detecting unsupported claims.
- Completeness Agent for checking missing information.
- Orchestrator for coordinating evaluation agents.
- Weighted scoring mechanism.
- Final verdict generation.
- Knowledge retrieval using ChromaDB.
- Evaluation with or without a reference answer.
- Support for short and one-word answers.

## Evaluation Metrics

| Agent | Weight |
|---|---:|
| Relevance | 25% |
| Accuracy | 35% |
| Hallucination | 25% |
| Completeness | 15% |

## Testing

The system was tested using different response scenarios:

1. Correct answers.
2. Partially correct answers.
3. Incorrect answers.
4. Irrelevant answers.
5. Unsupported claims.
6. Evaluation without reference answers.
7. One-word answers.

## Technologies Used

- Python
- Streamlit
- FastAPI
- Gemini API
- ChromaDB
- Pydantic

## Result

The system generates individual agent scores, evaluation reasoning, supporting evidence when available, and an overall weighted evaluation score.

---

## Milestone 3 – Advanced Evaluation Features

Milestone 3 enhances the AI Response Evaluation System with the following features:

### 1. Completeness Judge Agent
- Checks whether the response covers all important aspects of the question.
- Identifies missing information and provides reasoning.

### 2. Verdict Agent
- Combines evaluation scores using weighted scoring.
- Generates an overall score and verdict: Pass, Needs Improvement, or Fail.

### 3. Per-Dimension Scoring
- Displays individual scores for Relevance, Accuracy, Hallucination, and Completeness.
- Provides explanations and identified issues for each dimension.

### 4. Batch CSV Evaluation
- Supports evaluation of multiple AI responses through CSV uploads.
- Displays live evaluation progress.
- Provides batch statistics and downloadable results.

### Technologies Used
Python, Streamlit, FastAPI, Gemini API, ChromaDB, Pandas.

### Milestone 3 Testing
The system was tested with single-response evaluation and batch CSV datasets containing 5 and 50 records.

🚀 Live Deployment

Frontend (Streamlit):
https://airesponseevaluationsystem-ndyzh6ktqxq25cvkxae9hq.streamlit.app/

Backend (FastAPI):
https://ai-response-evaluation-system-1.onrender.com

API Documentation:
https://ai-response-evaluation-system-1.onrender.com/docs

Features Available Online

- Single response evaluation
- Batch response evaluation
- Relevance, accuracy, hallucination and completeness analysis
- Evaluation scoring dashboard
- PDF report generation
