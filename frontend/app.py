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

import os

BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

API_URL = f"{BASE_URL}/evaluate"
BATCH_START_URL = f"{BASE_URL}/evaluate/batch/start"
BATCH_PROGRESS_URL = f"{BASE_URL}/evaluate/batch/progress"

DASHBOARD_SUMMARY_URL = f"{BASE_URL}/dashboard/summary"
DASHBOARD_HISTORY_URL = f"{BASE_URL}/dashboard/history"
DASHBOARD_BATCHES_URL = f"{BASE_URL}/dashboard/batches"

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
# GENERAL HELPERS
# ==========================================

def safe_score(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def clean_csv_value(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value or value.lower() in ("nan", "none"):
        return None

    return value


def extract_list(data, possible_keys):
    """Extract a list from different possible API response formats."""

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in possible_keys:
            value = data.get(key)

            if isinstance(value, list):
                return value

    return []


def api_get(url):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


# ==========================================
# EVALUATION DISPLAY HELPERS
# ==========================================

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

    col1.metric("Final Score", f"{final_score:.2f}/10")
    col2.metric("Grade", grade)
    col3.metric("Status", status)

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


def get_record_evaluation(record):
    if record.get("status") != "Success":
        st.error(
            f"Evaluation failed: {record.get('error', 'Unknown error')}"
        )
        return

    display_evaluation(record.get("evaluation") or {})


# ==========================================
# DASHBOARD HELPERS
# ==========================================

def get_dimension_averages(history_records):
    dimensions = [
        "relevance",
        "accuracy",
        "hallucination",
        "completeness"
    ]

    scores = {dimension: [] for dimension in dimensions}

    for record in history_records:
        evaluation = record.get("evaluation_json") or record.get("evaluation") or {}

        if isinstance(evaluation, str):
            try:
                import json
                evaluation = json.loads(evaluation)
            except (ValueError, TypeError):
                evaluation = {}

        agent_results = evaluation.get("evaluation_results", {})

        if not isinstance(agent_results, dict):
            continue

        for dimension in dimensions:
            agent = agent_results.get(dimension, {})

            if isinstance(agent, dict) and agent.get("score") is not None:
                scores[dimension].append(
                    safe_score(agent.get("score"))
                )

    return {
        dimension: (
            sum(values) / len(values) if values else 0
        )
        for dimension, values in scores.items()
    }


def build_history_dataframe(history_records):
    rows = []

    for record in history_records:
        rows.append({
            "ID": record.get("id", ""),
            "Batch ID": record.get("batch_id", ""),
            "Question": record.get("question", ""),
            "Score": safe_score(record.get("final_score")),
            "Grade": record.get("grade", ""),
            "Verdict": record.get("verdict", ""),
            "Status": record.get("status", ""),
            "Date": record.get("created_at", "")
        })

    return pd.DataFrame(rows)


def display_dashboard():
    st.markdown("## 📊 Evaluation Scoring Dashboard")

    st.write(
        "Monitor evaluation performance, verdict distribution, "
        "dimension scores, hallucination frequency and quality trends."
    )

    if st.button("🔄 Refresh Dashboard"):
        st.rerun()

    try:
        summary = api_get(DASHBOARD_SUMMARY_URL)
        history_data = api_get(DASHBOARD_HISTORY_URL)
        batches_data = api_get(DASHBOARD_BATCHES_URL)

        history_records = extract_list(
            history_data,
            ["records", "evaluations", "history", "items"]
        )

        batches = extract_list(
            batches_data,
            ["batches", "records", "items"]
        )

    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to the backend. Start FastAPI first.")
        return

    except requests.exceptions.RequestException as error:
        st.error(f"Dashboard API error: {error}")
        return

    # ======================================
    # OVERALL METRICS
    # ======================================

    st.markdown("### Overall Evaluation Statistics")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Evaluations",
        summary.get("total_evaluations", 0)
    )

    col2.metric(
        "Successful",
        summary.get("successful_evaluations", 0)
    )

    col3.metric(
        "Failed",
        summary.get("failed_evaluations", 0)
    )

    col4.metric(
        "Average Score",
        f"{safe_score(summary.get('average_score')):.2f}/10"
    )

    st.divider()

    # ======================================
    # VERDICT DISTRIBUTION
    # ======================================

    st.markdown("### Verdict Distribution")

    verdict_counts = summary.get("verdict_counts", {})

    verdict_df = pd.DataFrame({
        "Verdict": [
            "Pass",
            "Needs Improvement",
            "Fail"
        ],
        "Evaluations": [
            verdict_counts.get("Pass", 0),
            verdict_counts.get("Needs Improvement", 0),
            verdict_counts.get("Fail", 0)
        ]
    })

    col1, col2 = st.columns(2)

    with col1:
        st.bar_chart(
            verdict_df.set_index("Verdict")
        )

    with col2:
        st.markdown("#### Verdict Counts")

        for verdict, count in verdict_counts.items():
            st.metric(verdict, count)

    st.divider()

    # ======================================
    # DIMENSION SCORES
    # ======================================

    st.markdown("### Average Dimension Scores")

    dimension_averages = summary.get(
        "dimension_averages", {}
    )

    dimension_names = [
        "relevance",
        "accuracy",
        "hallucination",
        "completeness"
    ]

    dimension_df = pd.DataFrame({
        "Dimension": [
            name.capitalize() for name in dimension_names
        ],
        "Average Score": [
            safe_score(dimension_averages.get(name, 0))
            for name in dimension_names
        ]
    })

    st.bar_chart(
        dimension_df.set_index("Dimension")
    )

    cols = st.columns(4)

    for index, dimension in enumerate(dimension_names):
        cols[index].metric(
            dimension.capitalize(),
            f"{safe_score(dimension_averages.get(dimension, 0)):.2f}/10"
        )

    st.divider()

    # ======================================
    # HALLUCINATION AND FLAGGED RECORDS
    # ======================================

    st.markdown("### Hallucination and Reliability Statistics")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Flagged Records",
        summary.get("flagged_records", 0)
    )

    col2.metric(
        "Unsupported Claims",
        summary.get("unsupported_claims", 0)
    )

    col3.metric(
        "Contradicted Claims",
        summary.get("contradicted_claims", 0)
    )

    col4.metric(
        "Missing Aspects",
        summary.get("missing_aspects", 0)
    )

    st.divider()

    # ======================================
    # QUALITY TRENDS
    # ======================================

    st.markdown("### Evaluation Quality Trends")

    if history_records:
        trend_df = build_history_dataframe(history_records)

        if "Date" in trend_df.columns:
            trend_df["Date"] = pd.to_datetime(
                trend_df["Date"],
                errors="coerce"
            )

            valid_trends = trend_df.dropna(subset=["Date"])

            if not valid_trends.empty:
                valid_trends["Date"] = (
                    valid_trends["Date"].dt.date
                )

                daily_trend = (
                    valid_trends.groupby("Date")["Score"]
                    .mean()
                    .reset_index()
                    .set_index("Date")
                )

                st.line_chart(daily_trend)

            else:
                st.info(
                    "Date information is unavailable for quality trends."
                )

        else:
            st.info("No date information is available.")

    else:
        st.info(
            "No evaluation history available yet. "
            "Complete evaluations to generate quality trends."
        )

    st.divider()

    # ======================================
    # BATCH HISTORY
    # ======================================

    st.markdown("### Batch Evaluation History")

    if batches:
        batch_df = pd.DataFrame(batches)
        st.dataframe(
            batch_df,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No batch evaluation history available.")

    st.divider()
    # ==========================================
# M4.2 — DOWNLOAD PDF BATCH REPORT
# ==========================================

st.markdown("### 📄 Download Batch Evaluation Report")

try:
    batch_response = requests.get(
        DASHBOARD_BATCHES_URL,
        timeout=30
    )
    batch_data = extract_list(
    batch_response.json(),
    ["batches", "records", "items", "history"]
)
    valid_batches = [
        batch for batch in batch_data
        if batch.get("batch_id")
    ]

    if valid_batches:

        batch_options = {
            (
                f"Batch {batch['batch_id']} "
                f"({batch.get('total_records', 0)} records)"
            ): batch["batch_id"]
            for batch in valid_batches
        }

        selected_batch = st.selectbox(
            "Select Batch",
            options=list(batch_options.keys()),
            key="pdf_batch_select"
        )

        selected_batch_id = batch_options[selected_batch]

        if st.button(
            "📥 Generate PDF Report",
            type="primary",
            key="generate_pdf_report"
        ):

            with st.spinner("Generating PDF report..."):

                pdf_response = requests.get(
                    f"{BASE_URL}/reports/batch/{selected_batch_id}/pdf",
                    timeout=60
                )

                pdf_response.raise_for_status()

                st.download_button(
                    label="⬇️ Download PDF Report",
                    data=pdf_response.content,
                    file_name=f"batch_report_{selected_batch_id}.pdf",
                    mime="application/pdf",
                    key="download_pdf_report"
                )

    else:
        st.info(
            "No batch evaluations found. "
            "Complete a batch evaluation to generate a PDF report."
        )

except requests.exceptions.RequestException as error:
    st.error(f"Unable to generate PDF report: {error}")

    # ======================================
    # EVALUATION HISTORY
    # ======================================

    st.markdown("### Individual Evaluation History")

    if history_records:
        history_df = build_history_dataframe(history_records)

        if "Verdict" in history_df.columns:
            verdict_options = [
                "All",
                "Pass",
                "Needs Improvement",
                "Fail"
            ]

            selected_verdict = st.selectbox(
                "Filter by Verdict",
                verdict_options
            )

            if selected_verdict != "All":
                history_df = history_df[
                    history_df["Verdict"] == selected_verdict
                ]

        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No individual evaluation records available.")


# ==========================================
# MAIN TABS
# ==========================================

single_tab, batch_tab, dashboard_tab = st.tabs([
    "📝 Single Evaluation",
    "📂 Batch CSV Evaluation",
    "📊 Scoring Dashboard"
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

            with st.spinner(
                "Evaluating AI response using four judge agents..."
            ):

                try:
                    response = requests.post(
                        API_URL,
                        json=payload,
                        timeout=300
                    )

                    response.raise_for_status()
                    data = response.json()

                    st.success("Evaluation completed successfully!")

                    if data.get("evaluation_id"):
                        st.caption(
                            f"Saved Evaluation ID: {data['evaluation_id']}"
                        )

                    display_evaluation(
                        data.get("evaluation", {})
                    )

                except requests.exceptions.Timeout:
                    st.error("Evaluation timed out. Please try again.")

                except requests.exceptions.ConnectionError:
                    st.error(
                        "Cannot connect to backend. "
                        "Please check whether FastAPI is running."
                    )

                except requests.exceptions.RequestException as error:
                    st.error(f"API error: {error}")

                except Exception as error:
                    st.error(f"Unexpected error: {error}")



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

            st.dataframe(
                df.head(10),
                use_container_width=True
            )

            required_columns = ["question", "ai_response"]

            missing_columns = [
                column for column in required_columns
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
                                    min(int(progress), 100)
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

                            col1.metric("Total Records", total_records)
                            col2.metric("Successful", successful)
                            col3.metric("Failed", failed)

                            # BATCH STATISTICS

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

                                evaluation = record.get("evaluation") or {}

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

                            # INDIVIDUAL RECORD DETAILS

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

                            # DOWNLOAD RESULTS

                            export_rows = []

                            for record in results:

                                row = {
                                    "record": record.get("record"),
                                    "status": record.get("status"),
                                    "error": record.get("error")
                                }

                                evaluation = record.get("evaluation") or {}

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

                                    row[f"{agent_name}_score"] = (
                                        agent.get("score")
                                    )

                                    row[f"{agent_name}_reasoning"] = (
                                        agent.get("reasoning")
                                    )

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

                        except Exception as error:
                            st.error(
                                f"Batch evaluation error: {error}"
                            )

        except Exception as error:
            st.error(f"Unable to read CSV file: {error}")
            # ==========================================
# SCORING DASHBOARD — M4.1
# ==========================================

with dashboard_tab:

    st.write(
        "View evaluation performance, verdict distribution, "
        "dimension scores, hallucination frequency, and evaluation trends."
    )

    try:
        display_dashboard()

    except requests.exceptions.ConnectionError:
        st.error(
            "Cannot connect to the backend. "
            "Please make sure FastAPI is running."
        )

    except Exception as error:
        st.error(f"Unable to load dashboard: {error}")
       