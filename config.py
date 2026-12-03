from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_FILE = BASE_DIR / "student_data.db"
DATABASE_URL = f"sqlite:///{DATABASE_FILE.as_posix()}"

REQUIRED_COLUMNS = [
    "student_id",
    "name",
    "gender",
    "age",
    "semester",
    "internal_marks",
    "external_marks",
    "attendance_percentage",
    "assignment_completion_rate",
    "study_hours_per_week",
    "parental_education",
    "parental_involvement",
]

NUMERIC_COLUMNS = [
    "age",
    "semester",
    "internal_marks",
    "external_marks",
    "attendance_percentage",
    "assignment_completion_rate",
    "study_hours_per_week",
]

CATEGORICAL_COLUMNS = [
    "gender",
    "parental_education",
    "parental_involvement",
]

DERIVED_COLUMNS = [
    "total_marks",
    "performance_pct",
    "performance_band",
    "attention_flag",
]

EXPORT_COLUMNS = REQUIRED_COLUMNS + DERIVED_COLUMNS

VALID_RANGES = {
    "age": (15, 30),
    "semester": (1, 8),
    "internal_marks": (0, 100),
    "external_marks": (0, 100),
    "attendance_percentage": (0, 100),
    "assignment_completion_rate": (0, 100),
    "study_hours_per_week": (5, 40),
}

VALID_CATEGORIES = {
    "gender": ["M", "F", "Other"],
    "parental_education": ["High School", "Bachelors", "Masters", "PhD"],
    "parental_involvement": ["Low", "Medium", "High"],
}

CATEGORY_ALIASES = {
    "gender": {
        "m": "M",
        "male": "M",
        "f": "F",
        "female": "F",
        "other": "Other",
    },
    "parental_education": {
        "high school": "High School",
        "bachelors": "Bachelors",
        "bachelor": "Bachelors",
        "masters": "Masters",
        "master": "Masters",
        "phd": "PhD",
    },
    "parental_involvement": {
        "low": "Low",
        "medium": "Medium",
        "high": "High",
    },
}

MAX_COMPONENT_MARKS = 100.0
PERFORMANCE_LOW_MAX = 60.0
PERFORMANCE_MEDIUM_MAX = 80.0
ATTENTION_ATTENDANCE_MIN = 75.0
ATTENTION_ASSIGNMENT_MIN = 70.0

COLORS = {
    "High": "#21808D",
    "Medium": "#E68157",
    "Low": "#C0152F",
}
