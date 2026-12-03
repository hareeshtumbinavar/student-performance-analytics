from typing import Dict, List, Optional, Tuple

import pandas as pd
from sqlalchemy import distinct, func, or_
from sqlalchemy.orm import joinedload

from config import EXPORT_COLUMNS
from database import Batch, SessionLocal, StudentRecord


def _record_values(row: pd.Series) -> dict:
    return {
        "student_id": str(row["student_id"]),
        "name": row.get("name"),
        "gender": row.get("gender"),
        "age": int(row["age"]) if pd.notna(row["age"]) else None,
        "semester": int(row["semester"]) if pd.notna(row["semester"]) else None,
        "internal_marks": float(row["internal_marks"]) if pd.notna(row["internal_marks"]) else None,
        "external_marks": float(row["external_marks"]) if pd.notna(row["external_marks"]) else None,
        "total_marks": float(row["total_marks"]) if pd.notna(row["total_marks"]) else None,
        "performance_pct": float(row["performance_pct"]) if pd.notna(row["performance_pct"]) else None,
        "performance_band": row.get("performance_band"),
        "attendance_percentage": float(row["attendance_percentage"]) if pd.notna(row["attendance_percentage"]) else None,
        "assignment_completion_rate": float(row["assignment_completion_rate"]) if pd.notna(row["assignment_completion_rate"]) else None,
        "study_hours_per_week": float(row["study_hours_per_week"]) if pd.notna(row["study_hours_per_week"]) else None,
        "parental_education": row.get("parental_education"),
        "parental_involvement": row.get("parental_involvement"),
        "attention_flag": row.get("attention_flag"),
    }


def _to_dataframe(records: List[StudentRecord], include_batch: bool = True) -> pd.DataFrame:
    columns = (["batch_name", "batch_date"] if include_batch else []) + EXPORT_COLUMNS
    rows = []
    for record in records:
        row = {column: getattr(record, column) for column in EXPORT_COLUMNS}
        if include_batch and record.batch is not None:
            row["batch_name"] = record.batch.source_name
            row["batch_date"] = record.batch.created_at
        rows.append(row)
    return pd.DataFrame(rows, columns=columns)


def save_batch(
    source_name: str,
    source_filename: Optional[str],
    df: pd.DataFrame,
    quality_report: Dict,
    notes: str = "",
) -> Tuple[bool, str, Optional[int]]:
    if not source_name or not source_name.strip():
        return False, "Source name cannot be empty.", None
    if df is None or df.empty:
        return False, "No valid records to save.", None

    with SessionLocal() as session:
        with session.begin():
            batch = Batch(
                source_name=source_name.strip(),
                source_filename=source_filename,
                row_count=int(quality_report.get("total_rows", len(df))),
                valid_rows=int(quality_report.get("valid_rows", len(df))),
                quality_score=float(quality_report.get("quality_score", 100.0)),
                notes=notes or None,
            )
            session.add(batch)
            session.flush()

            for _, row in df.iterrows():
                session.add(StudentRecord(batch_id=batch.id, **_record_values(row)))

        batch_id = batch.id

    return True, f"Batch '{source_name.strip()}' saved with {len(df)} records.", batch_id


def list_batches(search: str = "") -> List[Batch]:
    with SessionLocal() as session:
        query = session.query(Batch)
        if search and search.strip():
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(Batch.source_name.ilike(term), Batch.source_filename.ilike(term))
            )
        batches = query.order_by(Batch.created_at.desc()).all()
        session.expunge_all()
        return batches


def get_batch(batch_id: int) -> Optional[Batch]:
    with SessionLocal() as session:
        batch = session.get(Batch, batch_id)
        if batch is not None:
            session.expunge(batch)
        return batch


def delete_batch(batch_id: int) -> Tuple[bool, str]:
    with SessionLocal() as session:
        with session.begin():
            batch = session.get(Batch, batch_id)
            if batch is None:
                return False, "Batch not found."
            name = batch.source_name
            session.delete(batch)
        return True, f"Batch '{name}' deleted."


def get_records_dataframe(batch_id: int) -> pd.DataFrame:
    with SessionLocal() as session:
        batch = session.get(Batch, batch_id)
        if batch is None:
            return pd.DataFrame(columns=["batch_name", "batch_date"] + EXPORT_COLUMNS)
        records = (
            session.query(StudentRecord)
            .options(joinedload(StudentRecord.batch))
            .filter(StudentRecord.batch_id == batch_id)
            .all()
        )
        return _to_dataframe(records)


def search_students(query: str) -> pd.DataFrame:
    columns = ["batch_name", "batch_date", "student_id", "name", "gender",
               "total_marks", "performance_band", "attention_flag", "attendance_percentage"]
    if not query or not query.strip():
        return pd.DataFrame(columns=columns)

    term = f"%{query.strip().lower()}%"
    with SessionLocal() as session:
        records = (
            session.query(StudentRecord)
            .options(joinedload(StudentRecord.batch))
            .filter(
                or_(
                    func.lower(StudentRecord.student_id).like(term),
                    func.lower(StudentRecord.name).like(term),
                )
            )
            .order_by(StudentRecord.id.desc())
            .limit(100)
            .all()
        )
        return _to_dataframe(records)[columns]


def get_student_records(student_id: str) -> pd.DataFrame:
    with SessionLocal() as session:
        records = (
            session.query(StudentRecord)
            .options(joinedload(StudentRecord.batch))
            .filter(StudentRecord.student_id == student_id)
            .all()
        )
        records.sort(
            key=lambda record: record.batch.created_at if record.batch else record.id,
            reverse=True,
        )
        return _to_dataframe(records)


def get_repository_stats() -> Dict:
    with SessionLocal() as session:
        total_batches = session.query(func.count(Batch.id)).scalar() or 0
        total_records = session.query(func.count(StudentRecord.id)).scalar() or 0
        unique_students = (
            session.query(func.count(distinct(StudentRecord.student_id))).scalar() or 0
        )
        avg_quality = session.query(func.avg(Batch.quality_score)).scalar() or 0.0
        return {
            "total_batches": int(total_batches),
            "total_records": int(total_records),
            "unique_students": int(unique_students),
            "avg_quality": round(float(avg_quality), 2),
        }
