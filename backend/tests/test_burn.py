from datetime import date

from app.services import burn

TODAY = date(2026, 12, 15)


def test_consumed_pct():
    assert burn.consumed_pct(200, 50) == 25.0
    assert burn.consumed_pct(0, 0) == 0.0
    assert burn.consumed_pct(0, 5) == 100.0


def test_forecast_projects_depletion_with_recent_rate():
    # 400h restantes, 40h/semana (160h em 4 semanas) -> 10 semanas = 70 dias
    fc = burn.forecast(1000, 600, 160, TODAY, end_date=date(2027, 1, 31))
    assert fc.weekly_rate == 40
    assert fc.depletion_date == date(2027, 2, 23)
    assert fc.overrun_risk is False


def test_forecast_flags_overrun_before_deadline():
    fc = burn.forecast(1000, 600, 160, TODAY, end_date=date(2027, 6, 30))
    assert fc.overrun_risk is True


def test_forecast_without_recent_activity_has_no_date():
    fc = burn.forecast(1000, 100, 0, TODAY, end_date=date(2027, 1, 31))
    assert fc.depletion_date is None
    assert fc.overrun_risk is False


def test_forecast_when_budget_exhausted():
    fc = burn.forecast(100, 120, 40, TODAY, end_date=date(2027, 1, 31))
    assert fc.depletion_date == TODAY
    assert fc.overrun_risk is True


def test_status_thresholds():
    assert burn.status_for(50, False) == burn.Status.OK
    assert burn.status_for(79.9, False) == burn.Status.OK
    assert burn.status_for(80, False) == burn.Status.ATTENTION
    assert burn.status_for(50, True) == burn.Status.ATTENTION
    assert burn.status_for(100, False) == burn.Status.CRITICAL
    assert burn.status_for(130, True) == burn.Status.CRITICAL


def test_overallocation_by_iso_week():
    entries = [
        ("Bruno", date(2026, 12, 7), 25),   # semana 50
        ("Bruno", date(2026, 12, 8), 20),   # semana 50 -> 45h
        ("Ana", date(2026, 12, 7), 40),     # exatamente a capacidade: ok
        ("Bruno", date(2026, 12, 14), 10),  # semana 51 -> ok
    ]
    result = burn.find_overallocation(entries, {"Bruno": 40, "Ana": 40})
    assert result == [{"person": "Bruno", "week": "2026-W50", "hours": 45.0, "capacity": 40, "excess": 5.0}]
