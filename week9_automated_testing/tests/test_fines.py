from datetime import date, datetime, timedelta

import pytest

import fines


@pytest.mark.parametrize("offset, days", [(-2, 0), (0, 0), (1, 1), (5, 5)])
def test_return_relative_to_deadline(fixed_date, offset, days):
    returned = fixed_date + timedelta(days=offset)
    assert fines.calculate_days_late(fixed_date, returned) == days
    assert fines.is_overdue(fixed_date, returned) is (days > 0)
    assert fines.calculate_fine(days) == 10 * days


@pytest.mark.parametrize("rate, total", [(0, 0), (7, 21)])
def test_explicit_rate(rate, total):
    assert fines.calculate_fine(3, rate) == total


@pytest.mark.parametrize("days, rate", [(-1, 1), (1, -1), (True, 1), (1, False), (1.5, 2)])
def test_invalid_fine(days, rate):
    with pytest.raises(ValueError):
        fines.calculate_fine(days, rate)


@pytest.mark.parametrize("value, error", [("2025-02-29", ValueError), ("20260101", ValueError), (None, TypeError)])
def test_invalid_iso_date(value, error):
    with pytest.raises(error):
        fines.to_date(value)


def test_leap_day():
    assert fines.calculate_due_date(fines.to_date("2024-02-28"), 1) == date(2024, 2, 29)


def test_overflow_boundary():
    assert fines.calculate_due_date(date.max - timedelta(days=1), 1) == date.max
    assert not fines.can_calculate_due_date(date.max, 1)
    with pytest.raises(ValueError):
        fines.calculate_due_date(date.max, 1)


def test_time_component_rejected(fixed_date):
    with pytest.raises(ValueError):
        fines.calculate_days_late(fixed_date, datetime(2026, 1, 1))
