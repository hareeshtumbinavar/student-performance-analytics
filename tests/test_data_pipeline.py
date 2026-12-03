import pandas as pd

from src.data_pipeline import run_data_pipeline


def make_row(**overrides):
    row = {
        "student_id": "STU001",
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
    row.update(overrides)
    return row


def test_performance_bands_and_attention_flags():
    df = pd.DataFrame(
        [
            make_row(student_id="S1", internal_marks=95, external_marks=95),
            make_row(student_id="S2", internal_marks=60, external_marks=60),
            make_row(student_id="S3", internal_marks=30, external_marks=30),
        ]
    )

    clean_df, report = run_data_pipeline(df)

    assert len(clean_df) == 3
    assert report["quality_score"] == 100.0
    assert clean_df["performance_band"].tolist() == ["High", "Medium", "Low"]
    assert clean_df["attention_flag"].tolist() == ["No", "No", "Yes"]


def test_non_numeric_values_are_rejected():
    df = pd.DataFrame(
        [
            make_row(student_id="S1"),
            make_row(student_id="S2", age="abc"),
        ]
    )

    clean_df, report = run_data_pipeline(df)

    assert len(clean_df) == 1
    assert report["rejected_rows"] == 1
    assert any(issue["column"] == "age" for issue in report["row_issues"])


def test_duplicate_student_ids_are_rejected():
    df = pd.DataFrame(
        [
            make_row(student_id="S1"),
            make_row(student_id="S1"),
        ]
    )

    clean_df, report = run_data_pipeline(df)

    assert len(clean_df) == 1
    assert report["rejected_rows"] == 1
    assert any(
        issue["column"] == "student_id" for issue in report["row_issues"]
    )


def test_categories_are_normalised():
    df = pd.DataFrame(
        [
            make_row(
                student_id="S1",
                gender="male",
                parental_education="high school",
                parental_involvement="low",
            )
        ]
    )

    clean_df, _ = run_data_pipeline(df)

    assert clean_df.iloc[0]["gender"] == "M"
    assert clean_df.iloc[0]["parental_education"] == "High School"
    assert clean_df.iloc[0]["parental_involvement"] == "Low"
