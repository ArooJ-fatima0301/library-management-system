from datetime import date, timedelta

import pytest

from models.loan import Loan


@pytest.mark.parametrize("field, value", [
    ("loan_id", 0), ("loan_id", -1), ("loan_id", True), ("member_id", ""),
    ("isbn", ""), ("issue_date", None), ("due_date", "2026-01-02"),
    ("due_date", date(2025, 12, 31)), ("return_date", date(2025, 12, 31)),
    ("fine", 1), ("fine", -1), ("fine", False),
])
def test_invalid_loan(field, value, fixed_date):
    values = dict(loan_id=1, member_id="s", isbn="x", issue_date=fixed_date, due_date=fixed_date)
    values[field] = value
    with pytest.raises(ValueError):
        Loan(**values)


def test_same_day_due_date_and_open_round_trip(fixed_date):
    loan = Loan(1, "s", "x", fixed_date, fixed_date)
    restored = Loan.from_dict(loan.to_dict())
    assert restored.is_open() and restored.fine == 0
    assert not restored.is_overdue(fixed_date)
    assert restored.is_overdue(fixed_date + timedelta(days=1))


def test_close_once_preserves_historical_fine(loan):
    late = loan.due_date + timedelta(days=2)
    assert loan.days_late(late) == 2
    assert loan.close(late, 17)
    before = loan.to_dict()
    assert not loan.close(late, 20)
    assert loan.to_dict() == before
    restored = Loan.from_dict(before)
    assert restored.fine == 17 and not restored.is_overdue(late)


@pytest.mark.parametrize("returned, fine", [(None, 0), (date(2025, 12, 31), 0), (date(2026, 1, 1), -1)])
def test_invalid_close_preserves_state(loan, returned, fine):
    before = loan.to_dict()
    assert not loan.close(returned, fine)
    assert loan.to_dict() == before


@pytest.mark.parametrize("field", ["loan_id", "member_id", "isbn", "issue_date", "due_date", "return_date", "fine"])
def test_protected_loan_history(loan, field):
    with pytest.raises(AttributeError):
        setattr(loan, field, None)
