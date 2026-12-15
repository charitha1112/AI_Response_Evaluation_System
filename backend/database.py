import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "evaluation_history.db"


def get_connection():
    connection = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=30
    )
    connection.row_factory = sqlite3.Row
    return connection


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS batches (
                batch_id TEXT PRIMARY KEY,
                evaluation_type TEXT NOT NULL,
                total_records INTEGER DEFAULT 0,
                successful_records INTEGER DEFAULT 0,
                failed_records INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id TEXT,
                record_number INTEGER,
                evaluation_type TEXT NOT NULL,
                question TEXT,
                ai_response TEXT,
                reference_answer TEXT,
                source TEXT,
                status TEXT NOT NULL,
                final_score REAL,
                grade TEXT,
                verdict TEXT,
                relevance_score REAL,
                accuracy_score REAL,
                hallucination_score REAL,
                completeness_score REAL,
                critical_hallucination INTEGER DEFAULT 0,
                contradiction_detected INTEGER DEFAULT 0,
                evaluation_json TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(batch_id) REFERENCES batches(batch_id)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_evaluations_batch
            ON evaluations(batch_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_evaluations_created
            ON evaluations(created_at)
        """)

        connection.commit()


# ==========================================
# CREATE BATCH HISTORY
# ==========================================

def create_batch(batch_id, total_records, evaluation_type="batch"):

    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO batches (
                batch_id,
                evaluation_type,
                total_records,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            batch_id,
            evaluation_type,
            total_records,
            created_at
        ))

        connection.commit()


# ==========================================
# SAVE EVALUATION RESULT
# ==========================================

def save_evaluation(
    question,
    ai_response,
    evaluation,
    reference_answer=None,
    source=None,
    batch_id=None,
    record_number=None,
    evaluation_type="single",
    status="Success",
    error=None
):

    evaluation = evaluation or {}

    verdict = evaluation.get("final_verdict", {})
    agents = evaluation.get("evaluation_results", {})

    def get_score(agent_name):

        try:
            return float(
                agents.get(agent_name, {}).get("score", 0)
            )
        except (TypeError, ValueError):
            return None

    final_score = verdict.get("final_score")

    try:
        final_score = float(final_score) if final_score is not None else None
    except (TypeError, ValueError):
        final_score = None

    evaluation_json = json.dumps(
        evaluation,
        ensure_ascii=False
    )

    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO evaluations (
                batch_id,
                record_number,
                evaluation_type,
                question,
                ai_response,
                reference_answer,
                source,
                status,
                final_score,
                grade,
                verdict,
                relevance_score,
                accuracy_score,
                hallucination_score,
                completeness_score,
                critical_hallucination,
                contradiction_detected,
                evaluation_json,
                error,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            batch_id,
            record_number,
            evaluation_type,
            question,
            ai_response,
            reference_answer,
            source,
            status,
            final_score,
            verdict.get("grade"),
            verdict.get("status"),
            get_score("relevance"),
            get_score("accuracy"),
            get_score("hallucination"),
            get_score("completeness"),
            int(bool(verdict.get("critical_hallucination", False))),
            int(bool(verdict.get("contradiction_detected", False))),
            evaluation_json,
            error,
            created_at
        ))

        connection.commit()

        return cursor.lastrowid


# ==========================================
# UPDATE BATCH SUMMARY
# ==========================================

def complete_batch(batch_id, successful_records, failed_records):

    completed_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        connection.execute("""
            UPDATE batches
            SET successful_records = ?,
                failed_records = ?,
                completed_at = ?
            WHERE batch_id = ?
        """, (
            successful_records,
            failed_records,
            completed_at,
            batch_id
        ))

        connection.commit()


# ==========================================
# RETRIEVE EVALUATION HISTORY
# ==========================================

def get_all_evaluations():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM evaluations
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_all_batches():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM batches
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(row) for row in rows]