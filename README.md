# Student Performance Data Analytics

A Streamlit data project that turns raw student CSV/Excel files into validated, analyzed, and reusable datasets. The project focuses on data engineering and data analytics workflows: ingestion, validation, transformation, relational storage, quality reporting, dashboards, and exports.

There is no machine-learning model. Every derived value is calculated with explicit, documented rules.

## What the project does

1. Loads student data from CSV or XLSX files.
2. Validates schema, data types, ranges, categories, missing values, and duplicate student IDs.
3. Rejects invalid rows and produces a row-level data quality report.
4. Cleans and normalizes text and categorical values.
5. Derives analytical fields with transparent rules.
6. Displays interactive dashboards and filtered student tables.
7. Saves validated batches to SQLite and supports student history across batches.
8. Exports the currently filtered dataset as CSV and Excel, plus a summary PDF report.

## Project structure

```text
main.py                          Streamlit application
config.py                        Schema, ranges, categories, and thresholds
database.py                      SQLite engine and relational tables
src/data_pipeline.py             Validation, cleaning, and derived fields
src/analytics.py                 KPI and grouping functions
src/visualizer.py                Plotly charts
src/repository.py                SQLite save/search/delete helpers
src/report_generator.py          CSV, Excel, and summary PDF exports
tests/                           Unit tests
data/sample.csv                  Demo template (5 rows)
data/sample_students.csv         Larger demo dataset
data/test_students.csv           Normal test dataset
data/test_students_low_marks.csv Low-marks test dataset
requirements.txt                 Dependency list
.gitignore                       Ignored generated files
student_data.db                  SQLite database (created on first run)
```

## Data contract

Required columns:

```text
student_id, name, gender, age, semester,
internal_marks, external_marks,
attendance_percentage, assignment_completion_rate,
study_hours_per_week,
parental_education, parental_involvement
```

Numeric ranges:

| Column | Valid range |
| --- | --- |
| age | 15 to 30 |
| semester | 1 to 8 |
| internal_marks | 0 to 100 |
| external_marks | 0 to 100 |
| attendance_percentage | 0 to 100 |
| assignment_completion_rate | 0 to 100 |
| study_hours_per_week | 5 to 40 |

Allowed categories:

```text
gender: M, F, Other
parental_education: High School, Bachelors, Masters, PhD
parental_involvement: Low, Medium, High
```

Common aliases such as `male`, `high school`, and `low` are normalized automatically.

## Derived fields

| Field | Rule |
| --- | --- |
| `total_marks` | `internal_marks + external_marks` |
| `performance_pct` | `total_marks / 200 * 100` |
| `performance_band` | High at 80 or above, Medium from 60 up to but not including 80, Low below 60 |
| `attention_flag` | Yes when the band is Low, attendance is below 75, or assignment completion is below 70 |

## Relational schema

```text
batches
  id
  source_name
  source_filename
  created_at
  row_count
  valid_rows
  quality_score
  notes

student_records
  id
  batch_id
  student_id
  name
  gender
  age
  semester
  internal_marks
  external_marks
  total_marks
  performance_pct
  performance_band
  attendance_percentage
  assignment_completion_rate
  study_hours_per_week
  parental_education
  parental_involvement
  attention_flag
```

`batches` has a one-to-many relationship with `student_records`. Each student ID is unique within a batch.

## Setup

Python 3.10 or newer is required.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The SQLite database (`student_data.db`) is created automatically when the app starts.

## Run the app

```powershell
.\.venv\Scripts\python.exe -m streamlit run main.py
```

## Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Suggested demonstration flow

1. Run the app.
2. Download the sample template from the Upload Data page, or use `data/sample.csv`.
3. Upload the downloaded template or the repository file.
4. Review the Data Quality page.
5. Open the Analytics Dashboard and apply filters.
6. Try `data/test_students.csv` and `data/test_students_low_marks.csv`.
7. Export CSV or Excel data, or a summary PDF report.
8. Save the batch.
9. Search a student from the Student History page.

## Portfolio focus

This project demonstrates:

- data ingestion from multiple file formats
- schema and data-quality validation
- deterministic feature engineering
- relational data modeling with SQLAlchemy and SQLite
- reusable analytics functions
- interactive business-style dashboards
- batch persistence and historical student lookup
- export pipelines for CSV and Excel, plus summary PDF reports
- unit tests for core data logic
