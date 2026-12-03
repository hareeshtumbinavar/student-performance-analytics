import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src import repository
from database import Base
from src.data_pipeline import run_data_pipeline


def sample_df():
    df = pd.DataFrame(
        [
            {
                "student_id": "S1",
                "name": "Student One",
                "gender": "M",
                "age": 20,
                "semester": 5,
                "internal_marks": 80,
                "external_marks": 80,
                "attendance_percentage": 90,
                "assignment_completion_rate": 90,
                "study_hours_per_week": 15,
                "parental_education": "Bachelors",
                "parental_involvement": "High",
            }
        ]
    )
    return run_data_pipeline(df)


def test_save_list_load_and_delete_batch(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(
        repository,
        "SessionLocal",
        sessionmaker(bind=engine, autoflush=False, autocommit=False),
    )

    clean_df, quality_report = sample_df()
    success, _, batch_id = repository.save_batch(
        "Demo Batch", "demo.csv", clean_df, quality_report
    )

    assert success
    assert batch_id is not None
    assert len(repository.list_batches()) == 1

    stored = repository.get_records_dataframe(batch_id)
    assert len(stored) == 1
    assert stored.iloc[0]["student_id"] == "S1"
    assert stored.iloc[0]["performance_band"] == "High"

    stats = repository.get_repository_stats()
    assert stats["total_records"] == 1
    assert stats["unique_students"] == 1

    success, _ = repository.delete_batch(batch_id)
    assert success
    assert repository.list_batches() == []


def test_search_students_returns_saved_records(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(
        repository,
        "SessionLocal",
        sessionmaker(bind=engine, autoflush=False, autocommit=False),
    )

    clean_df, quality_report = sample_df()
    repository.save_batch("Demo Batch", "demo.csv", clean_df, quality_report)

    results = repository.search_students("S1")

    assert len(results) == 1
    assert results.iloc[0]["student_id"] == "S1"
