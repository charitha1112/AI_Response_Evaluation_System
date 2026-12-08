import time
import requests
import pandas as pd
import streamlit as st
from io import BytesIO

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Response Evaluation System",
    page_icon="🤖",
    layout="wide"
)

API_URL = "http://127.0.0.1:8000/evaluate"
BATCH_START_URL = "http://127.0.0.1:8000/evaluate/batch/start"
BATCH_PROGRESS_URL = "http://127.0.0.1:8000/evaluate/batch/progress"

GROUP_SIZE = 5
POLL_INTERVAL = 2

# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>
.main-header {
    font-size: 32px;
    font-weight: 700;
    text-align: center;
    padding: 10px;
}
.sub-header {
    text-align: center;
    color: gray;
    margin-bottom: 25px;
}
.score-card {
    background-color: rgba(128,128,128,0.08);
    padding: 18px;
    border-radius: 12px;
    text-align: center;
    border: 1px solid rgba(128,128,128,0.2);
}
.agent-title {
    font-size: 19px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="main-header">🤖 AI Response Evaluation System</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-header">Multi-Agent AI Response Quality Assessment</div>',
    unsafe_allow_html=True
)

# ==========================================
# DISPLAY HELPERS
# ==========================================

def safe_score(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def display_agent_result(name, result, icon):
    result = result if isinstance(result, dict) else {}

    score = safe_score(result.get("score", 0))
    reasoning = result.get("reasoning", "No reasoning provided.")
    evidence = result.get("evidence", "")

    st.markdown(f"### {icon} {name} Agent")
    st.metric("Score", f"{score:.2f}/10")

    if score >= 8:
        st.success("Excellent")
    elif score >= 6:
        st.warning("Needs Improvement")
    else:
        st.error("Poor")

    with st.expander("View Reasoning"):
        st.write(reasoning)

    if evidence:
        with st.expander("Supporting Evidence"):
            st.write(evidence)

    list_fields = {
        "Addressed Aspects": "addressed_aspects",
        "Partially Addressed Aspects": "partially_addressed_aspects",
        "Missing Aspects": "missing_aspects",
        "Unsupported Claims": "unsupported_claims",
        "Contradicted Claims": "contradicted_claims",
        "Checked Claims": "checked_claims",
        "Partially Supported Claims": "partially_supported_claims"
    }

    for label, field in list_fields.items():
        values = result.get(field, [])

        if values:
            with st.expander(label):
                for item in values:
                    st.write(f"• {item}")

    if result.get("critical_hallucination"):
        st.error("Critical hallucination detected.")


def display_evaluation(evaluation):
    if not isinstance(evaluation, dict):
        st.error("Invalid evaluation result.")
        return

    evaluation_results = evaluation.get("evaluation_results", {})
    verdict = evaluation.get("final_verdict", {})

    if not isinstance(evaluation_results, dict):
        evaluation_results = {}

    if not isinstance(verdict, dict):
        verdict = {}

    final_score = safe_score(verdict.get("final_score", 0))
    grade = verdict.get("grade", "Not available")
    status = verdict.get("status", "Not available")

    st.markdown("## 🏆 Final Evaluation Result")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Final Score", f"{final_score:.2f}/10")

    with col2:
        st.metric("Grade", grade)

    with col3:
        st.metric("Status", status)

    if status == "Pass":
        st.success("Evaluation Passed")
    elif status == "Needs Improvement":
        st.warning("Needs Improvement")
    else:
        st.error("Evaluation Failed")

    st.markdown("### Overall Reasoning")
    st.write(verdict.get("reasoning", "No overall reasoning provided."))

    st.markdown("## 📊 Individual Agent Evaluation")

    agents = [
        ("Relevance", "relevance", "🎯"),
        ("Hallucination", "hallucination", "🔍"),
        ("Accuracy", "accuracy", "✅"),
        ("Completeness", "completeness", "📋")
    ]

    for label, key, icon in agents:
        display_agent_result(
            label,
            evaluation_results.get(key, {}),
            icon
        )

    st.caption(
        f"Evidence source: {evaluation.get('evidence_source', 'Not available')}"
    )


def clean_csv_value(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value or value.lower() in ("nan", "none"):
        return None

    return value


def get_record_evaluation(record):
    if record.get("status") != "Success":
        st.error(
            f"Evaluation failed: {record.get('error', 'Unknown error')}"
        )
        return

    display_evaluation(record.get("evaluation", {}))


# ==========================================
# TABS
# ==========================================

single_tab, batch_tab = st.tabs([
    "📝 Single Evaluation",
    "📂 Batch CSV Evaluation"
])

# ==========================================
# SINGLE EVALUATION
# ==========================================

with single_tab:

    st.markdown("## 📝 Evaluation Input")

    question = st.text_area(
        "Enter your Question",
        height=100,
        placeholder="Enter the question..."
    )

    ai_response = st.text_area(
        "Enter AI Response",
        height=120,
        placeholder="Enter the AI-generated response..."
    )

    reference_answer = st.text_area(
        "Reference Answer (Optional)",
        height=100,
        placeholder="Enter the correct reference answer..."
    )

    source = st.text_area(
        "Source Document (Optional)",
        height=100,
        placeholder="Paste supporting source information here..."
    )

    if st.button(
        "Evaluate Response",
        type="primary",
        use_container_width=True
    ):

        if not question.strip():
            st.error("Please enter a question.")

        elif not ai_response.strip():
            st.error("Please enter an AI response.")

        else:
            payload = {
                "question": question.strip(),
                "ai_response": ai_response.strip(),
                "reference_answer": reference_answer.strip() or None,
                "source": source.strip() or None
            }

            with st.spinner("Evaluating AI response using four judge agents..."):

                try:
                    response = requests.post(
                        API_URL,
                        json=payload,
                        timeout=300
                    )

                    response.raise_for_status()

                    data = response.json()

                    st.success("Evaluation completed successfully!")

                    display_evaluation(data.get("evaluation", {}))

                except requests.exceptions.Timeout:
                    st.error("Evaluation timed out. Please try again.")

                except requests.exceptions.ConnectionError:
                    st.error(
                        "Cannot connect to backend. "
                        "Please check whether FastAPI is running."
                    )

                except requests.exceptions.RequestException as e:
                    st.error(f"API error: {e}")

                except Exception as e:
                    st.error(f"Unexpected error: {e}")


# ==========================================
# BATCH CSV EVALUATION
# ==========================================

with batch_tab:

    st.markdown("## 📂 Batch Evaluation")

    st.write(
        "Upload a CSV file containing multiple questions and AI responses. "
        "Records are grouped into batches of five for Gemini evaluation."
    )

    uploaded_file = st.file_uploader(
        "Upload CSV File",
        type=["csv"],
        key="batch_csv"
    )

    if uploaded_file is not None:

        try:
            df = pd.read_csv(uploaded_file)

            st.success(
                f"CSV uploaded successfully! Total rows: {len(df)}"
            )

            st.markdown("### 📋 CSV Preview")

            st.write(
                f"{len(df)} records available for evaluation."
            )

            st.dataframe(
                df.head(10),
                use_container_width=True
            )

            required_columns = [
                "question",
                "ai_response"
            ]

            missing_columns = [
                column
                for column in required_columns
                if column not in df.columns
            ]

            if missing_columns:
                st.error(
                    "Missing required columns: "
                    + ", ".join(missing_columns)
                )

            else:

                if st.button(
                    "Start Batch Evaluation",
                    type="primary",
                    use_container_width=True
                ):

                    records = []
                    invalid_rows = []

                    for index, row in df.iterrows():

                        question_value = clean_csv_value(
                            row.get("question")
                        )

                        response_value = clean_csv_value(
                            row.get("ai_response")
                        )

                        if not question_value or not response_value:
                            invalid_rows.append(index + 1)
                            continue

                        records.append({
                            "question": question_value,
                            "ai_response": response_value,
                            "reference_answer": clean_csv_value(
                                row.get("reference_answer")
                            ),
                            "source": clean_csv_value(
                                row.get("source")
                            )
                        })

                    if invalid_rows:
                        st.error(
                            "Some rows have missing question or "
                            "AI response values. Invalid CSV row numbers: "
                            + ", ".join(map(str, invalid_rows))
                        )

                    elif not records:
                        st.error("No valid records found.")

                    else:

                        total_records = len(records)

                        total_groups = (
                            total_records + GROUP_SIZE - 1
                        ) // GROUP_SIZE

                        st.markdown("### ⏳ Evaluation Progress")

                        progress_bar = st.progress(0)

                        progress_text = st.empty()

                        start_time = time.time()

                        try:

                            # Start background batch job.
                            start_response = requests.post(
                                BATCH_START_URL,
                                json={"records": records},
                                timeout=30
                            )

                            start_response.raise_for_status()

                            start_data = start_response.json()

                            job_id = start_data["job_id"]

                            progress_text.info(
                                f"Evaluation started: "
                                f"0/{total_groups} groups completed."
                            )

                            final_data = None

                            # Poll backend for actual completed groups.
                            while True:

                                progress_response = requests.get(
                                    f"{BATCH_PROGRESS_URL}/{job_id}",
                                    timeout=30
                                )

                                progress_response.raise_for_status()

                                progress_data = progress_response.json()

                                completed_groups = progress_data.get(
                                    "completed_groups", 0
                                )

                                completed_records = progress_data.get(
                                    "completed_records", 0
                                )

                                progress = progress_data.get(
                                    "progress", 0
                                )

                                progress_bar.progress(
                                    min(progress, 100)
                                )

                                progress_text.info(
                                    f"Evaluating group "
                                    f"{completed_groups}/{total_groups} "
                                    f"| Records completed: "
                                    f"{completed_records}/{total_records} "
                                    f"| Progress: {progress}%"
                                )

                                if progress_data.get("status") == "completed":

                                    final_data = progress_data

                                    progress_bar.progress(100)

                                    progress_text.success(
                                        "Grouped batch evaluation finished!"
                                    )

                                    break

                                if progress_data.get("status") == "failed":
                                    raise RuntimeError(
                                        progress_data.get(
                                            "error",
                                            "Batch evaluation failed."
                                        )
                                    )

                                time.sleep(POLL_INTERVAL)

                            elapsed = time.time() - start_time

                            results = final_data.get("results", [])

                            results.sort(
                                key=lambda item: item.get("record", 0)
                            )

                            successful = final_data.get(
                                "successful_records", 0
                            )

                            failed = final_data.get(
                                "failed_records", 0
                            )

                            st.success(
                                f"Evaluation completed: 100% "
                                f"in {elapsed:.1f} seconds."
                            )

                            st.markdown("## 📊 Batch Evaluation Results")

                            col1, col2, col3 = st.columns(3)

                            col1.metric(
                                "Total Records",
                                total_records
                            )

                            col2.metric(
                                "Successful",
                                successful
                            )

                            col3.metric(
                                "Failed",
                                failed
                            )

                            # ==================================
                            # BATCH STATISTICS
                            # ==================================

                            scores = []
                            verdict_counts = {
                                "Pass": 0,
                                "Needs Improvement": 0,
                                "Fail": 0
                            }

                            flagged_records = 0

                            for record in results:

                                if record.get("status") != "Success":
                                    continue

                                evaluation = record.get(
                                    "evaluation", {}
                                )

                                verdict = evaluation.get(
                                    "final_verdict", {}
                                )

                                score = verdict.get("final_score")

                                if score is not None:
                                    scores.append(safe_score(score))

                                status = verdict.get("status", "Fail")

                                if status in verdict_counts:
                                    verdict_counts[status] += 1

                                evaluation_results = evaluation.get(
                                    "evaluation_results", {}
                                )

                                has_flag = False

                                for agent in evaluation_results.values():

                                    if not isinstance(agent, dict):
                                        continue

                                    if (
                                        agent.get("critical_hallucination")
                                        or agent.get("unsupported_claims")
                                        or agent.get("contradicted_claims")
                                    ):
                                        has_flag = True
                                        break

                                if has_flag:
                                    flagged_records += 1

                            average_score = (
                                sum(scores) / len(scores)
                                if scores else 0
                            )

                            st.markdown("### 📈 Batch Statistics")

                            col1, col2, col3 = st.columns(3)

                            col1.metric(
                                "Average Score",
                                f"{average_score:.2f}/10"
                            )

                            col2.metric(
                                "Records with Flagged Claims",
                                flagged_records
                            )

                            col3.metric(
                                "Evaluated Records",
                                successful
                            )

                            st.markdown("### Verdict Distribution")

                            verdict_df = pd.DataFrame({
                                "Verdict": list(verdict_counts.keys()),
                                "Records": list(verdict_counts.values())
                            })

                            st.bar_chart(
                                verdict_df.set_index("Verdict")
                            )

                            # ==================================
                            # INDIVIDUAL RECORD DETAILS
                            # ==================================

                            st.markdown("## 🔎 Individual Record Details")

                            for record in results:

                                record_number = record.get(
                                    "record", "?"
                                )

                                status = record.get(
                                    "status", "Unknown"
                                )

                                with st.expander(
                                    f"Record {record_number} — {status}"
                                ):

                                    get_record_evaluation(record)

                            # ==================================
                            # DOWNLOAD RESULTS
                            # ==================================

                            export_rows = []

                            for record in results:

                                row = {
                                    "record": record.get("record"),
                                    "status": record.get("status"),
                                    "error": record.get("error")
                                }

                                evaluation = record.get(
                                    "evaluation", {}
                                )

                                verdict = evaluation.get(
                                    "final_verdict", {}
                                )

                                row["final_score"] = verdict.get(
                                    "final_score"
                                )

                                row["grade"] = verdict.get("grade")
                                row["verdict"] = verdict.get("status")

                                agent_results = evaluation.get(
                                    "evaluation_results", {}
                                )

                                for agent_name in [
                                    "relevance",
                                    "accuracy",
                                    "hallucination",
                                    "completeness"
                                ]:

                                    agent = agent_results.get(
                                        agent_name, {}
                                    )

                                    row[
                                        f"{agent_name}_score"
                                    ] = agent.get("score")

                                    row[
                                        f"{agent_name}_reasoning"
                                    ] = agent.get("reasoning")

                                export_rows.append(row)

                            export_df = pd.DataFrame(export_rows)

                            csv_buffer = BytesIO()

                            export_df.to_csv(
                                csv_buffer,
                                index=False
                            )

                            st.download_button(
                                label="⬇️ Download Evaluation Results CSV",
                                data=csv_buffer.getvalue(),
                                file_name="batch_evaluation_results.csv",
                                mime="text/csv",
                                use_container_width=True
                            )

                        except requests.exceptions.Timeout:
                            st.error(
                                "Batch evaluation request timed out."
                            )

                        except requests.exceptions.ConnectionError:
                            st.error(
                                "Cannot connect to backend. "
                                "Check whether FastAPI is running."
                            )

                        except Exception as e:
                            st.error(
                                f"Batch evaluation error: {e}"
                            )

        except Exception as e:
            st.error(f"Unable to read CSV file: {e}")


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.markdown(
    "<center>AI Response Evaluation System | "
    "Multi-Agent Evaluation Framework</center>",
    unsafe_allow_html=True
)