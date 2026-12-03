from typing import Dict

import pandas as pd


def summary_metrics(df: pd.DataFrame) -> Dict:
    total = len(df)
    if total == 0:
        return {
            "total_students": 0,
            "avg_total_marks": 0.0,
            "avg_performance_pct": 0.0,
            "avg_attendance": 0.0,
            "avg_assignment": 0.0,
            "avg_study_hours": 0.0,
            "high_count": 0,
            "medium_count": 0,
            "low_count": 0,
            "attention_count": 0,
            "attention_pct": 0.0,
        }

    attention_count = int((df["attention_flag"] == "Yes").sum())
    return {
        "total_students": total,
        "avg_total_marks": round(float(df["total_marks"].mean()), 2),
        "avg_performance_pct": round(float(df["performance_pct"].mean()), 2),
        "avg_attendance": round(float(df["attendance_percentage"].mean()), 2),
        "avg_assignment": round(float(df["assignment_completion_rate"].mean()), 2),
        "avg_study_hours": round(float(df["study_hours_per_week"].mean()), 2),
        "high_count": int((df["performance_band"] == "High").sum()),
        "medium_count": int((df["performance_band"] == "Medium").sum()),
        "low_count": int((df["performance_band"] == "Low").sum()),
        "attention_count": attention_count,
        "attention_pct": round(attention_count / total * 100, 2),
    }


def performance_distribution(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "performance_band" not in df.columns:
        return pd.DataFrame(columns=["performance_band", "students", "percent"])
    counts = df["performance_band"].value_counts().reindex(
        ["High", "Medium", "Low"], fill_value=0
    )
    result = counts.rename_axis("performance_band").reset_index(name="students")
    total = int(result["students"].sum())
    result["percent"] = (
        (result["students"] / total * 100).round(2) if total else 0.0
    )
    return result


def _group_summary(df: pd.DataFrame, column: str) -> pd.DataFrame:
    if df.empty or column not in df.columns:
        return pd.DataFrame(
            columns=[column, "students", "avg_total_marks", "avg_attendance", "avg_performance_pct"]
        )
    result = (
        df.groupby(column, dropna=False)
        .agg(
            students=("student_id", "count"),
            avg_total_marks=("total_marks", "mean"),
            avg_attendance=("attendance_percentage", "mean"),
            avg_performance_pct=("performance_pct", "mean"),
        )
        .reset_index()
    )
    for field in ["avg_total_marks", "avg_attendance", "avg_performance_pct"]:
        result[field] = result[field].round(2)
    return result


def semester_summary(df: pd.DataFrame) -> pd.DataFrame:
    return _group_summary(df, "semester")


def gender_summary(df: pd.DataFrame) -> pd.DataFrame:
    return _group_summary(df, "gender")


def parental_involvement_summary(df: pd.DataFrame) -> pd.DataFrame:
    return _group_summary(df, "parental_involvement")


def correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "age",
        "semester",
        "internal_marks",
        "external_marks",
        "total_marks",
        "performance_pct",
        "attendance_percentage",
        "assignment_completion_rate",
        "study_hours_per_week",
    ]
    available = [column for column in columns if column in df.columns]
    if not available:
        return pd.DataFrame()
    return df[available].corr(numeric_only=True)


def top_students(df: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    columns = [
        "student_id",
        "name",
        "total_marks",
        "performance_pct",
        "performance_band",
        "attendance_percentage",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)
    return df.sort_values("total_marks", ascending=False)[columns].head(limit)


def attention_students(df: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "student_id",
        "name",
        "total_marks",
        "performance_band",
        "attendance_percentage",
        "assignment_completion_rate",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)
    return df[df["attention_flag"] == "Yes"][columns]
