"""Regras de negócio puras (sem banco): consumo, previsão de estouro, status e superalocação."""
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum

WINDOW_WEEKS = 4
ATTENTION_THRESHOLD = 80.0
CRITICAL_THRESHOLD = 100.0


class Status(str, Enum):
    OK = "ok"
    ATTENTION = "attention"
    CRITICAL = "critical"


@dataclass(frozen=True)
class Forecast:
    weekly_rate: float
    depletion_date: date | None
    overrun_risk: bool


def consumed_pct(budget_hours: float, spent_hours: float) -> float:
    if budget_hours <= 0:
        return 0.0 if spent_hours <= 0 else 100.0
    return round(spent_hours / budget_hours * 100, 1)


def weekly_rate(hours_in_window: float, window_weeks: int = WINDOW_WEEKS) -> float:
    """Ritmo médio semanal nas últimas `window_weeks` semanas."""
    return round(hours_in_window / window_weeks, 2)


def forecast(
    budget_hours: float,
    spent_hours: float,
    hours_in_window: float,
    today: date,
    end_date: date,
    window_weeks: int = WINDOW_WEEKS,
) -> Forecast:
    """Projeta a data em que as horas orçadas acabam mantendo o ritmo recente."""
    rate = weekly_rate(hours_in_window, window_weeks)
    remaining = budget_hours - spent_hours

    if remaining <= 0:
        return Forecast(rate, today, overrun_risk=True)
    if rate <= 0:
        return Forecast(rate, None, overrun_risk=False)

    depletion = today + timedelta(days=round(remaining / rate * 7))
    return Forecast(rate, depletion, overrun_risk=depletion < end_date)


def status_for(pct: float, overrun_risk: bool) -> Status:
    if pct >= CRITICAL_THRESHOLD:
        return Status.CRITICAL
    if pct >= ATTENTION_THRESHOLD or overrun_risk:
        return Status.ATTENTION
    return Status.OK


def iso_week_label(d: date) -> str:
    year, week, _ = d.isocalendar()
    return f"{year}-W{week:02d}"


def find_overallocation(
    entries: list[tuple[str, date, float]],
    capacity_by_person: dict[str, float],
) -> list[dict]:
    """entries: (pessoa, data, horas). Retorna semanas em que a soma excede a capacidade."""
    totals: dict[tuple[str, str], float] = {}
    for person, day, hours in entries:
        key = (person, iso_week_label(day))
        totals[key] = totals.get(key, 0.0) + hours

    result = []
    for (person, week), total in totals.items():
        total = round(total, 2)  # evita ruído de ponto flutuante (40.00000001 > 40)
        capacity = capacity_by_person.get(person, 40.0)
        if total > capacity:
            result.append(
                {
                    "person": person,
                    "week": week,
                    "hours": round(total, 1),
                    "capacity": capacity,
                    "excess": round(total - capacity, 1),
                }
            )
    return sorted(result, key=lambda r: (r["week"], -r["excess"]))
