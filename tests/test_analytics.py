import pandas as pd

from src.analytics import (
    attention_students,
    correlation_matrix,
    performance_distribution,
    semester_summary,
    summary_metrics,
)
from src.data_pipeline import run_data_pipeline


def processed_df():
    df = pd.DataFrame(
        [
            {
                "student_id": "S1",
                "name": "One",
                "gender": "M",
                "age": 20,
                "semester": 5,
                "internal_marks": 95,
                "external_marks": 95,
                "attendance_percentage": 90,
                "assignment_completion_rate": 90,
                "study_hours_per_week": 15,
                "parental_education": "Bachelors",
                "parental_involvement": "High",
            },
            {
                "student_id": "S2",
                "name": "Two",
                "gender": "F",
                "age": 19,
                "semester": 6,
                "internal_marks": 30,
                "external_marks": 30,
                "attendance_percentage": 60,
                "assignment_completion_rate": 50,
                "study_hours_per_week": 8,
                "parental_education": "Masters",
                "parental_involvement": "Low",
            },
        ]
    )
    clean_df, _ = run_data_pipeline(df)
    return clean_df


def test_summary_metrics():
    metrics = summary_metrics(processed_df())

    assert metrics["total_students"] == 2
    assert metrics["high_count"] == 1
    assert metrics["low_count"] == 1
    assert metrics["attention_count"] == 1
    assert metrics["attention_pct"] == 50.0


def test_performance_distribution_contains_all_bands():
    distribution = performance_distribution(processed_df())

    assert distribution["performance_band"].tolist() == ["High", "Medium", "Low"]
    assert distribution["students"].tolist() == [1, 0, 1]


def test_semester_summary_and_attention_students():
    df = processed_df()

    assert len(semester_summary(df)) == 2
    assert attention_students(df)["student_id"].tolist() == ["S2"]


def test_empty_inputs_are_safe():
    empty = pd.DataFrame()

    assert summary_metrics(empty)["total_students"] == 0
    assert performance_distribution(empty).empty
    assert correlation_matrix(empty).empty
