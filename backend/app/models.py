from datetime import date

from sqlalchemy import Date, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Project(Base):
    __tablename__ = "project"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)

    budgets: Mapped[list["DisciplineBudget"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class DisciplineBudget(Base):
    __tablename__ = "discipline_budget"
    __table_args__ = (UniqueConstraint("project_id", "discipline"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("project.id"), nullable=False)
    discipline: Mapped[str] = mapped_column(String, nullable=False)
    budget_hours: Mapped[float] = mapped_column(Float, nullable=False)

    project: Mapped[Project] = relationship(back_populates="budgets")


class Person(Base):
    __tablename__ = "person"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    weekly_capacity: Mapped[float] = mapped_column(Float, default=40.0, nullable=False)


class TimeEntry(Base):
    __tablename__ = "time_entry"
    __table_args__ = (UniqueConstraint("project_id", "discipline", "person_id", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("project.id"), nullable=False)
    discipline: Mapped[str] = mapped_column(String, nullable=False)
    person_id: Mapped[int] = mapped_column(ForeignKey("person.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    hours: Mapped[float] = mapped_column(Float, nullable=False)
