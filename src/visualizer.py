import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from config import COLORS


def _empty_figure(message: str) -> go.Figure:
    figure = go.Figure()
    figure.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
    )
    figure.update_layout(height=350, xaxis={"visible": False}, yaxis={"visible": False})
    return figure


def performance_distribution_chart(distribution: pd.DataFrame) -> go.Figure:
    if distribution.empty:
        return _empty_figure("No performance data available")
    figure = px.bar(
        distribution,
        x="performance_band",
        y="students",
        color="performance_band",
        color_discrete_map=COLORS,
        text="students",
        title="Students by Performance Band",
        labels={"performance_band": "Performance Band", "students": "Students"},
    )
    figure.update_traces(textposition="outside")
    figure.update_layout(height=380, showlegend=False)
    return figure


def attention_distribution_chart(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty_figure("No attention data available")
    counts = df["attention_flag"].value_counts().reindex(["Yes", "No"], fill_value=0)
    distribution = counts.rename_axis("attention_flag").reset_index(name="students")
    figure = px.bar(
        distribution,
        x="attention_flag",
        y="students",
        color="attention_flag",
        color_discrete_map={"Yes": "#C0152F", "No": "#21808D"},
        text="students",
        title="Students Needing Attention",
        labels={"attention_flag": "Needs Attention", "students": "Students"},
    )
    figure.update_traces(textposition="outside")
    figure.update_layout(height=380, showlegend=False)
    return figure


def attendance_vs_marks_chart(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty_figure("No student data available")
    hover = [column for column in ["student_id", "name", "semester"] if column in df.columns]
    figure = px.scatter(
        df,
        x="attendance_percentage",
        y="total_marks",
        color="performance_band",
        color_discrete_map=COLORS,
        hover_data=hover,
        title="Attendance vs Total Marks",
        labels={
            "attendance_percentage": "Attendance (%)",
            "total_marks": "Total Marks",
        },
        opacity=0.75,
    )
    figure.update_layout(height=420)
    return figure


def semester_trend_chart(summary: pd.DataFrame) -> go.Figure:
    if summary.empty:
        return _empty_figure("No semester data available")
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=summary["semester"],
            y=summary["avg_total_marks"],
            mode="lines+markers",
            name="Average Total Marks",
            line={"color": "#21808D", "width": 3},
        )
    )
    figure.add_trace(
        go.Scatter(
            x=summary["semester"],
            y=summary["avg_attendance"],
            mode="lines+markers",
            name="Average Attendance (%)",
            line={"color": "#E68157", "width": 3, "dash": "dash"},
            yaxis="y2",
        )
    )
    figure.update_layout(
        title="Semester Trends",
        xaxis_title="Semester",
        yaxis_title="Average Total Marks",
        yaxis2={
            "title": "Average Attendance (%)",
            "overlaying": "y",
            "side": "right",
        },
        height=420,
        hovermode="x unified",
    )
    return figure


def parental_involvement_chart(summary: pd.DataFrame) -> go.Figure:
    if summary.empty:
        return _empty_figure("No parental involvement data available")
    figure = px.bar(
        summary,
        x="parental_involvement",
        y="avg_total_marks",
        text="avg_total_marks",
        title="Average Marks by Parental Involvement",
        labels={
            "parental_involvement": "Parental Involvement",
            "avg_total_marks": "Average Total Marks",
        },
    )
    figure.update_traces(marker_color="#21808D", textposition="outside")
    figure.update_layout(height=420, showlegend=False)
    return figure


def correlation_heatmap(matrix: pd.DataFrame) -> go.Figure:
    if matrix.empty:
        return _empty_figure("No numeric data available")
    figure = go.Figure(
        data=go.Heatmap(
            z=matrix.values,
            x=matrix.columns,
            y=matrix.index,
            colorscale="RdBu",
            zmid=0,
            text=matrix.round(2).values,
            texttemplate="%{text}",
            textfont={"size": 9},
            colorbar={"title": "Correlation"},
        )
    )
    figure.update_layout(title="Numeric Correlation Heatmap", height=500)
    return figure


def study_hours_distribution_chart(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty_figure("No study-hours data available")
    figure = px.histogram(
        df,
        x="study_hours_per_week",
        color="performance_band",
        color_discrete_map=COLORS,
        barmode="overlay",
        opacity=0.7,
        nbins=15,
        title="Study Hours by Performance Band",
        labels={"study_hours_per_week": "Study Hours per Week"},
    )
    figure.update_layout(height=420)
    return figure


def gender_marks_chart(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty_figure("No gender data available")
    figure = px.box(
        df,
        x="gender",
        y="total_marks",
        color="gender",
        title="Marks Distribution by Gender",
        labels={"gender": "Gender", "total_marks": "Total Marks"},
        points="all",
    )
    figure.update_layout(height=420, showlegend=False)
    return figure
