from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Batch(Base):
    __tablename__ = "batches"

    id = Column(Integer, primary_key=True)
    source_name = Column(String, nullable=False, index=True)
    source_filename = Column(String, nullable=True)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    row_count = Column(Integer, nullable=False, default=0)
    valid_rows = Column(Integer, nullable=False, default=0)
    quality_score = Column(Float, nullable=False, default=0.0)
    notes = Column(Text, nullable=True)

    records = relationship("StudentRecord", back_populates="batch", cascade="all, delete-orphan")


class StudentRecord(Base):
    __tablename__ = "student_records"
    __table_args__ = (
        UniqueConstraint("batch_id", "student_id", name="uq_batch_student"),
    )

    id = Column(Integer, primary_key=True)
    batch_id = Column(
        Integer,
        ForeignKey("batches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=True)
    gender = Column(String, nullable=True)
    age = Column(Integer, nullable=True)
    semester = Column(Integer, nullable=True)
    internal_marks = Column(Float, nullable=True)
    external_marks = Column(Float, nullable=True)
    total_marks = Column(Float, nullable=True)
    performance_pct = Column(Float, nullable=True)
    performance_band = Column(String, nullable=True)
    attendance_percentage = Column(Float, nullable=True)
    assignment_completion_rate = Column(Float, nullable=True)
    study_hours_per_week = Column(Float, nullable=True)
    parental_education = Column(String, nullable=True)
    parental_involvement = Column(String, nullable=True)
    attention_flag = Column(String, nullable=True)

    batch = relationship("Batch", back_populates="records")


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
