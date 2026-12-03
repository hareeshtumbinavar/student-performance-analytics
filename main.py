import logging

import pandas as pd
import streamlit as st

from config import DATA_DIR, REQUIRED_COLUMNS, VALID_CATEGORIES, VALID_RANGES
from database import init_db
from src import analytics, repository, visualizer
from src.data_pipeline import load_dataframe, run_data_pipeline
from src.report_generator import generate_csv, generate_excel, generate_pdf

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PAGES = [
    "Upload Data",
    "Data Quality",
    "Analytics Dashboard",
    "Saved Batches",
    "Student History",
    "Help",
]

st.set_page_config(page_title="Student Performance Data Analytics", layout="wide")
st.markdown(
    """
    <style>
        [data-testid="stSidebar"] { display: none; }
        .block-container { padding-top: 2rem; }
        div[data-testid="stMetric"] { border: 1px solid #e6e6e6; border-radius: 8px; padding: 12px; }
    </style>
    """,
    unsafe_allow_html=True,
)

init_db()


def navigate_to(page: str) -> None:
    st.session_state.current_page = page
    st.rerun()


def _sync_selected_page() -> None:
    st.session_state.current_page = st.session_state.nav_page


if "current_page" not in st.session_state:
    st.session_state.current_page = PAGES[0]
if "nav_page" not in st.session_state:
    st.session_state.nav_page = st.session_state.current_page
if st.session_state.nav_page != st.session_state.current_page:
    st.session_state.nav_page = st.session_state.current_page


def render_metric_cards(metrics: dict) -> None:
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Students", metrics["total_students"])
    col2.metric("Average Marks", metrics["avg_total_marks"])
    col3.metric("Average Attendance", f"{metrics['avg_attendance']}%")
    col4.metric("High Performers", metrics["high_count"])
    col5.metric("Need Attention", metrics["attention_count"])


def _selected_values(label: str, values: list) -> list:
    cleaned = [value for value in values if pd.notna(value)]
    return st.multiselect(label, options=sorted(cleaned, key=str))


def render_dashboard(
    df: pd.DataFrame,
    title: str,
    quality_report: dict | None = None,
    enable_save: bool = False,
    source_filename: str | None = None,
) -> None:
    st.markdown(f"## {title}")
    if df is None or df.empty:
        st.warning("No valid records are available to analyze.")
        return

    metrics = analytics.summary_metrics(df)
    render_metric_cards(metrics)

    with st.expander("Filters", expanded=False):
        col1, col2, col3 = st.columns(3)
        col4, col5, col6 = st.columns(3)
        semester_filter = col1.multiselect(
            "Semester", options=sorted(df["semester"].dropna().unique().tolist())
        )
        gender_filter = col2.multiselect(
            "Gender", options=sorted(df["gender"].dropna().unique().tolist())
        )
        education_filter = col3.multiselect(
            "Parental education",
            options=sorted(df["parental_education"].dropna().unique().tolist()),
        )
        involvement_filter = col4.multiselect(
            "Parental involvement",
            options=sorted(df["parental_involvement"].dropna().unique().tolist()),
        )
        band_filter = col5.multiselect(
            "Performance band", options=["High", "Medium", "Low"]
        )
        attention_filter = col6.multiselect("Needs attention", options=["Yes", "No"])

    filtered = df.copy()
    filters = [
        ("semester", semester_filter),
        ("gender", gender_filter),
        ("parental_education", education_filter),
        ("parental_involvement", involvement_filter),
        ("performance_band", band_filter),
        ("attention_flag", attention_filter),
    ]
    for column, selected in filters:
        if selected:
            filtered = filtered[filtered[column].isin(selected)]

    if filtered.empty:
        st.warning("No students match the selected filters.")
        return

    st.caption(f"Showing {len(filtered)} of {len(df)} students")
    overview_tab, performance_tab, cohort_tab, students_tab, export_tab = st.tabs(
        ["Overview", "Performance", "Cohort Analysis", "Students", "Export"]
    )

    with overview_tab:
        col1, col2 = st.columns(2)
        col1.plotly_chart(
            visualizer.performance_distribution_chart(
                analytics.performance_distribution(filtered)
            ),
            width="stretch",
        )
        col2.plotly_chart(
            visualizer.attention_distribution_chart(filtered),
            width="stretch",
        )

    with performance_tab:
        col1, col2 = st.columns(2)
        col1.plotly_chart(
            visualizer.attendance_vs_marks_chart(filtered), width="stretch"
        )
        col2.plotly_chart(
            visualizer.semester_trend_chart(analytics.semester_summary(filtered)),
            width="stretch",
        )

    with cohort_tab:
        col1, col2 = st.columns(2)
        col1.plotly_chart(
            visualizer.parental_involvement_chart(
                analytics.parental_involvement_summary(filtered)
            ),
            width="stretch",
        )
        col2.plotly_chart(
            visualizer.gender_marks_chart(filtered), width="stretch"
        )
        col1.plotly_chart(
            visualizer.study_hours_distribution_chart(filtered),
            width="stretch",
        )
        col2.plotly_chart(
            visualizer.correlation_heatmap(analytics.correlation_matrix(filtered)),
            width="stretch",
        )

    with students_tab:
        st.markdown("### Top students")
        st.dataframe(analytics.top_students(filtered), width="stretch")
        st.markdown("### Students needing attention")
        st.dataframe(analytics.attention_students(filtered), width="stretch")
        st.markdown("### All filtered students")
        st.dataframe(filtered, width="stretch")

    with export_tab:
        csv_bytes, csv_name = generate_csv(filtered)
        excel_bytes, excel_name = generate_excel(filtered)
        pdf_bytes, pdf_name = generate_pdf(filtered, quality_report)
        col1, col2, col3 = st.columns(3)
        col1.download_button("Download CSV", csv_bytes, csv_name, "text/csv")
        col2.download_button(
            "Download Excel",
            excel_bytes,
            excel_name,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        col3.download_button("Download PDF", pdf_bytes, pdf_name, "application/pdf")

    if enable_save:
        st.markdown("---")
        st.markdown("### Save this batch")
        source_name = st.text_input("Batch name")
        notes = st.text_area("Notes")
        if st.button("Save batch", type="primary"):
            success, message, _ = repository.save_batch(
                source_name=source_name,
                source_filename=source_filename,
                df=df,
                quality_report=quality_report or {},
                notes=notes,
            )
            if success:
                st.success(message)
            else:
                st.error(message)


def upload_page() -> None:
    st.markdown("## Upload Data")
    sample_path = DATA_DIR / "sample.csv"
    if sample_path.exists():
        st.download_button(
            "Download sample template",
            sample_path.read_bytes(),
            "sample.csv",
            "text/csv",
        )

    uploaded_file = st.file_uploader("Choose a CSV or XLSX file", type=["csv", "xlsx"])

    with st.expander("Expected data format"):
        st.write("Required columns: " + ", ".join(REQUIRED_COLUMNS))
        for column, bounds in VALID_RANGES.items():
            st.write(f"{column}: {bounds[0]} to {bounds[1]}")
        for column, allowed in VALID_CATEGORIES.items():
            st.write(f"{column}: {', '.join(allowed)}")

    if uploaded_file is None:
        return

    try:
        raw_df = load_dataframe(uploaded_file)
        st.session_state.raw_df = raw_df
        st.session_state.source_filename = uploaded_file.name
        st.success(f"Loaded {len(raw_df)} rows from {uploaded_file.name}")
        st.dataframe(raw_df.head(10), width="stretch")

        if st.button("Validate and process", type="primary"):
            clean_df, quality_report = run_data_pipeline(raw_df)
            st.session_state.clean_df = clean_df
            st.session_state.quality_report = quality_report
            st.success(f"Processed {len(clean_df)} valid rows")
            navigate_to("Data Quality")
    except Exception as error:
        logger.exception("Upload failed")
        st.error(str(error))


def data_quality_page() -> None:
    st.markdown("## Data Quality")
    report = st.session_state.get("quality_report")
    clean_df = st.session_state.get("clean_df")

    if report is None:
        st.info("Upload and process a file first.")
        return

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Rows received", report["total_rows"])
    col2.metric("Valid rows", report["valid_rows"])
    col3.metric("Rejected rows", report["rejected_rows"])
    col4.metric("Quality score", f"{report['quality_score']}%")

    for message in report["errors"]:
        st.error(message)
    for message in report["warnings"]:
        st.warning(message)

    if report["row_issues"]:
        st.markdown("### Row-level issues")
        issues = pd.DataFrame(report["row_issues"])
        st.dataframe(issues.head(100), width="stretch")

    if clean_df is not None and not clean_df.empty:
        st.markdown("### Cleaned data preview")
        st.dataframe(clean_df.head(20), width="stretch")
        if st.button("Open analytics dashboard", type="primary"):
            navigate_to("Analytics Dashboard")


def dashboard_page() -> None:
    clean_df = st.session_state.get("clean_df")
    if clean_df is None:
        st.info("Upload and process a file first.")
        return
    render_dashboard(
        clean_df,
        "Analytics Dashboard",
        quality_report=st.session_state.get("quality_report"),
        enable_save=True,
        source_filename=st.session_state.get("source_filename"),
    )


def saved_batches_page() -> None:
    selected_batch_id = st.session_state.get("selected_batch_id")
    if selected_batch_id:
        batch_detail_page(selected_batch_id)
        return

    st.markdown("## Saved Batches")
    stats = repository.get_repository_stats()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Batches", stats["total_batches"])
    col2.metric("Records", stats["total_records"])
    col3.metric("Unique students", stats["unique_students"])
    col4.metric("Average quality", f"{stats['avg_quality']}%")

    search = st.text_input("Search batches")
    batches = repository.list_batches(search)

    if not batches:
        st.info("No saved batches found.")
        return

    for batch in batches:
        st.markdown(f"### {batch.source_name}")
        st.caption(f"{batch.source_filename} | {batch.created_at}")
        st.write(
            f"Rows: {batch.valid_rows}/{batch.row_count} | "
            f"Quality: {batch.quality_score}%"
        )
        if batch.notes:
            st.write(batch.notes)
        col1, col2 = st.columns([0.15, 0.85])
        if col1.button("View", key=f"view_{batch.id}"):
            st.session_state.selected_batch_id = batch.id
            st.rerun()
        confirmed = col2.checkbox("Confirm delete", key=f"confirm_{batch.id}")
        if col2.button("Delete", disabled=not confirmed, key=f"delete_{batch.id}"):
            success, message = repository.delete_batch(batch.id)
            if success:
                st.success(message)
                st.rerun()
            st.error(message)
        st.markdown("---")


def batch_detail_page(batch_id: int) -> None:
    batch = repository.get_batch(batch_id)
    if batch is None:
        st.session_state.selected_batch_id = None
        st.rerun()
        return

    if st.button("Back to saved batches"):
        st.session_state.selected_batch_id = None
        st.rerun()

    df = repository.get_records_dataframe(batch_id)
    quality_report = {
        "quality_score": batch.quality_score,
        "total_rows": batch.row_count,
        "valid_rows": batch.valid_rows,
        "rejected_rows": batch.row_count - batch.valid_rows,
    }
    render_dashboard(df, batch.source_name, quality_report=quality_report)


def student_history_page() -> None:
    st.markdown("## Student History")
    selected_student_id = st.session_state.get("selected_student_id")

    if selected_student_id:
        if st.button("Back to student search"):
            st.session_state.selected_student_id = None
            st.rerun()
        records = repository.get_student_records(selected_student_id)
        if records.empty:
            st.warning("No records found for this student.")
            return
        st.markdown(f"### {selected_student_id}")
        st.metric("Records", len(records))
        history = records.copy()
        history["batch_date"] = pd.to_datetime(history["batch_date"])
        chart_data = history.set_index("batch_date")[
            ["total_marks", "attendance_percentage"]
        ].sort_index()
        st.line_chart(chart_data)
        st.dataframe(history, width="stretch")
        return

    query = st.text_input("Search by student ID or name")
    results = repository.search_students(query)
    if not query.strip():
        st.info("Enter a student ID or name to search.")
        return
    if results.empty:
        st.info("No students found.")
        return

    matches = results[["student_id", "name"]].drop_duplicates("student_id")
    for _, row in matches.iterrows():
        col1, col2 = st.columns([0.7, 0.3])
        col1.write(f"{row['student_id']} | {row['name']}")
        if col2.button("View history", key=f"student_{row['student_id']}"):
            st.session_state.selected_student_id = row["student_id"]
            st.rerun()


def help_page() -> None:
    st.markdown("## Help")
    st.markdown(
        """
        ### Workflow
        1. Download the sample template or prepare a CSV/Excel file.
        2. Upload the file.
        3. Review the data quality report.
        4. Open the dashboard and apply filters.
        5. Export a report or save the batch to the repository.
        6. Search student history across saved batches.

        ### Derived fields
        - `total_marks`: internal marks plus external marks.
        - `performance_pct`: total marks as a percentage of 200.
        - `performance_band`: High at 80 percent and above, Medium from 60 up to but not including 80, Low below 60.
        - `attention_flag`: Yes when the band is Low, attendance is below 75, or assignment completion is below 70.

        All results are calculated with explicit rules. There is no machine-learning model in this project.
        """
    )


current_page = st.radio(
    "Navigation",
    PAGES,
    key="nav_page",
    on_change=_sync_selected_page,
    horizontal=True,
    label_visibility="collapsed",
)

if current_page == "Upload Data":
    upload_page()
elif current_page == "Data Quality":
    data_quality_page()
elif current_page == "Analytics Dashboard":
    dashboard_page()
elif current_page == "Saved Batches":
    saved_batches_page()
elif current_page == "Student History":
    student_history_page()
else:
    help_page()
