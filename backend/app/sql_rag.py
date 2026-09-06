"""Analytical RAG: LLM -> cleaned read-only SQL -> result narration."""
import re
import sqlite3
from .config import settings
from .llm import prompt_chain

SCHEMA = """claims(claim_id, patient_id, patient_name, department, claim_type,
diagnosis_code, insurer, claimed_amount, approved_amount, status, submitted_date,
resolved_date); maintenance_tickets(ticket_id, equipment_name, equipment_id,
category, campus, issue_type, fault_code, raised_by, raised_date, resolved_date,
status, resolution_note)"""


def extract_sql(raw: str) -> str:
    match = re.search(r"```(?:sql)?\s*(.*?)```", raw, flags=re.I | re.S)
    sql = (match.group(1) if match else raw).strip()
    match = re.search(r"\b(SELECT|WITH)\b.*?(?:;|$)", sql, flags=re.I | re.S)
    if not match:
        raise ValueError("The model did not return a SQL query")
    sql = match.group(0).strip().rstrip(";")
    if ";" in sql or not re.match(r"^(SELECT|WITH)\b", sql, re.I):
        raise ValueError("Only a single read-only SELECT query is permitted")
    return sql


def sql_rag_chain(question: str) -> str:
    """Translate, sanitize, run, and narrate an analytical question."""
    raw_sql = prompt_chain("You write one SQLite SELECT query only, with no explanation or markdown. Schema:\n" + SCHEMA).invoke({"input": question})
    sql = extract_sql(raw_sql)
    with sqlite3.connect(settings.db_path) as conn:
        conn.set_authorizer(lambda action, *_: sqlite3.SQLITE_DENY if action in {sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE, sqlite3.SQLITE_DROP_TABLE} else sqlite3.SQLITE_OK)
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        columns = [column[0] for column in cursor.description]
    return prompt_chain("Answer accurately and briefly from this SQL result. Do not invent facts.").invoke({"input": f"Question: {question}\nColumns: {columns}\nRows: {rows}"})
