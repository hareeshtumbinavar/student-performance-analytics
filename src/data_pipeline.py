from pathlib import Path
from typing import Dict, Tuple

import pandas as pd

from config import (
    ATTENTION_ASSIGNMENT_MIN,
    ATTENTION_ATTENDANCE_MIN,
    CATEGORY_ALIASES,
    DERIVED_COLUMNS,
    EXPORT_COLUMNS,
    MAX_COMPONENT_MARKS,
    NUMERIC_COLUMNS,
    PERFORMANCE_LOW_MAX,
    PERFORMANCE_MEDIUM_MAX,
    REQUIRED_COLUMNS,
    VALID_CATEGORIES,
    VALID_RANGES,
)


def load_dataframe(source) -> pd.DataFrame:
    name = getattr(source, "name", str(source))
    suffix = Path(name).suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(source)
    if suffix == ".xlsx":
        return pd.read_excel(source)
    raise ValueError("Unsupported file type. Use CSV or XLSX.")


def _normalise_text(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    for column in result.select_dtypes(include=["object", "string"]).columns:
        result[column] = result[column].apply(
            lambda value: value.strip() if isinstance(value, str) else value
        )
    return result


def _normalise_categories(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    for column, aliases in CATEGORY_ALIASES.items():
        if column not in result.columns:
            continue
        result[column] = result[column].apply(
            lambda value: aliases.get(str(value).strip().lower(), value)
            if pd.notna(value)
            else value
        )
    return result


def _add_row_issue(issues: list, row_number: int, column: str, message: str) -> None:
    issues.append({"row": row_number, "column": column, "issue": message})


def _add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    max_total = MAX_COMPONENT_MARKS * 2
    result["total_marks"] = (
        result["internal_marks"] + result["external_marks"]
    ).round(2)
    result["performance_pct"] = (
        result["total_marks"] / max_total * 100
    ).round(2)
    result["performance_band"] = pd.cut(
        result["performance_pct"],
        bins=[float("-inf"), PERFORMANCE_LOW_MAX, PERFORMANCE_MEDIUM_MAX, float("inf")],
        labels=["Low", "Medium", "High"],
        right=False,
    ).astype(str)
    needs_attention = (
        (result["performance_band"] == "Low")
        | (result["attendance_percentage"] < ATTENTION_ATTENDANCE_MIN)
        | (result["assignment_completion_rate"] < ATTENTION_ASSIGNMENT_MIN)
    )
    result["attention_flag"] = needs_attention.map({True: "Yes", False: "No"})
    return result[EXPORT_COLUMNS]


def run_data_pipeline(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
    errors = []
    warnings = []
    issues = []

    working = _normalise_text(df.copy())
    working = _normalise_categories(working)

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in working.columns]
    if missing_columns:
        errors.append("Missing required columns: " + ", ".join(missing_columns))
        report = _build_report(working, errors, warnings, issues)
        report["valid_rows"] = 0
        report["rejected_rows"] = report["total_rows"]
        report["quality_score"] = 0.0
        return pd.DataFrame(columns=EXPORT_COLUMNS), report

    extra_columns = [column for column in working.columns if column not in REQUIRED_COLUMNS]
    if extra_columns:
        warnings.append("Ignored extra columns: " + ", ".join(extra_columns))

    for column in NUMERIC_COLUMNS:
        converted = pd.to_numeric(working[column], errors="coerce")
        non_numeric = working[column].notna() & converted.isna()
        for position, is_invalid in enumerate(non_numeric):
            if is_invalid:
                _add_row_issue(issues, position + 2, column, "Value must be numeric")
        working[column] = converted

    for column in REQUIRED_COLUMNS:
        missing = working[column].isna()
        missing_count = int(missing.sum())
        if missing_count:
            warnings.append(f"{column}: {missing_count} missing values")
            for position, is_invalid in enumerate(missing):
                if is_invalid:
                    _add_row_issue(issues, position + 2, column, "Value is missing")

    for column, (minimum, maximum) in VALID_RANGES.items():
        invalid = working[column].notna() & (
            (working[column] < minimum) | (working[column] > maximum)
        )
        for position, is_invalid in enumerate(invalid):
            if is_invalid:
                _add_row_issue(
                    issues,
                    position + 2,
                    column,
                    f"Value must be between {minimum} and {maximum}",
                )

    for column, allowed_values in VALID_CATEGORIES.items():
        invalid = working[column].notna() & ~working[column].isin(allowed_values)
        for position, is_invalid in enumerate(invalid):
            if is_invalid:
                _add_row_issue(
                    issues,
                    position + 2,
                    column,
                    "Allowed values: " + ", ".join(allowed_values),
                )

    duplicate_ids = working["student_id"].notna() & working["student_id"].duplicated(
        keep="first"
    )
    for position, is_duplicate in enumerate(duplicate_ids):
        if is_duplicate:
            _add_row_issue(issues, position + 2, "student_id", "Duplicate student ID")

    invalid_rows = {issue["row"] for issue in issues}
    valid_positions = [
        position
        for position in range(len(working))
        if position + 2 not in invalid_rows
    ]
    clean_df = working.iloc[valid_positions].copy()

    if not clean_df.empty:
        clean_df = _add_derived_columns(clean_df)

    if issues:
        errors.append(f"{len(invalid_rows)} rows failed validation and were excluded")

    report = _build_report(working, errors, warnings, issues)
    return clean_df, report


def _build_report(
    working: pd.DataFrame, errors: list, warnings: list, issues: list
) -> Dict:
    total_rows = int(len(working))
    rejected_rows = len({issue["row"] for issue in issues})
    valid_rows = total_rows - rejected_rows
    quality_score = round(valid_rows / total_rows * 100, 2) if total_rows else 0.0
    return {
        "total_rows": total_rows,
        "valid_rows": valid_rows,
        "rejected_rows": rejected_rows,
        "quality_score": quality_score,
        "errors": errors,
        "warnings": warnings,
        "row_issues": issues,
    }


def validate_dataframe(df: pd.DataFrame) -> Dict:
    _, report = run_data_pipeline(df)
    return report
