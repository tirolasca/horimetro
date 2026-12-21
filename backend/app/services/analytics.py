"""Consultas ao banco que alimentam os endpoints, usando as regras de services/burn.py."""
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import DisciplineBudget, Person, Project, TimeEntry
from . import burn

_SEVERITY = {burn.Status.OK: 0, burn.Status.ATTENTION: 1, burn.Status.CRITICAL: 2}


def project_burn(db: Session, project: Project, today: date) -> list[dict]:
    spent = dict(
        db.execute(
            select(TimeEntry.discipline, func.sum(TimeEntry.hours))
            .where(TimeEntry.project_id == project.id, TimeEntry.date <= today)
            .group_by(TimeEntry.discipline)
        ).all()
    )
    window_start = today - timedelta(weeks=burn.WINDOW_WEEKS)
    recent = dict(
        db.execute(
            select(TimeEntry.discipline, func.sum(TimeEntry.hours))
            .where(
                TimeEntry.project_id == project.id,
                TimeEntry.date > window_start,
                TimeEntry.date <= today,
            )
            .group_by(TimeEntry.discipline)
        ).all()
    )

    rows = []
    for budget in sorted(project.budgets, key=lambda b: b.discipline):
        spent_h = float(spent.get(budget.discipline, 0.0))
        fc = burn.forecast(budget.budget_hours, spent_h, float(recent.get(budget.discipline, 0.0)), today, project.end_date)
        pct = burn.consumed_pct(budget.budget_hours, spent_h)
        status = burn.status_for(pct, fc.overrun_risk)
        rows.append(
            {
                "project_id": project.id,
                "project": project.name,
                "discipline": budget.discipline,
                "budget_hours": budget.budget_hours,
                "spent_hours": round(spent_h, 1),
                "consumed_pct": pct,
                "weekly_rate": fc.weekly_rate,
                "depletion_date": fc.depletion_date.isoformat() if fc.depletion_date else None,
                "project_end": project.end_date.isoformat(),
                "overrun_risk": fc.overrun_risk,
                "status": status.value,
            }
        )
    return rows


def project_summaries(db: Session, org_id: int, today: date) -> list[dict]:
    summaries = []
    for project in db.scalars(select(Project).where(Project.org_id == org_id).order_by(Project.name)):
        rows = project_burn(db, project, today)
        budget = sum(r["budget_hours"] for r in rows)
        spent = sum(r["spent_hours"] for r in rows)
        worst = max((burn.Status(r["status"]) for r in rows), key=_SEVERITY.get, default=burn.Status.OK)
        summaries.append(
            {
                "id": project.id,
                "name": project.name,
                "start_date": project.start_date.isoformat(),
                "end_date": project.end_date.isoformat(),
                "budget_hours": budget,
                "spent_hours": round(spent, 1),
                "consumed_pct": burn.consumed_pct(budget, spent),
                "status": worst.value,
            }
        )
    return summaries


def alerts(db: Session, org_id: int, today: date) -> list[dict]:
    items = []
    for project in db.scalars(select(Project).where(Project.org_id == org_id)):
        for row in project_burn(db, project, today):
            if row["status"] == burn.Status.OK.value:
                continue
            if row["status"] == burn.Status.CRITICAL.value:
                reason = f"{row['consumed_pct']}% das horas consumidas"
            elif row["overrun_risk"]:
                reason = f"projeção de esgotar em {row['depletion_date']}, antes do fim do projeto ({row['project_end']})"
            else:
                reason = f"{row['consumed_pct']}% das horas consumidas"
            items.append({**row, "reason": reason})
    return sorted(items, key=lambda r: (-_SEVERITY[burn.Status(r["status"])], -r["consumed_pct"]))


def overallocation(db: Session, org_id: int, week: str | None = None, today: date | None = None) -> list[dict]:
    query = select(Person.name, TimeEntry.date, TimeEntry.hours).join(TimeEntry).where(Person.org_id == org_id)
    if today is not None:
        query = query.where(TimeEntry.date <= today)
    rows = db.execute(query).all()
    capacity = {p.name: p.weekly_capacity for p in db.scalars(select(Person).where(Person.org_id == org_id))}
    found = burn.find_overallocation([(n, d, h) for n, d, h in rows], capacity)
    return [r for r in found if week is None or r["week"] == week]
