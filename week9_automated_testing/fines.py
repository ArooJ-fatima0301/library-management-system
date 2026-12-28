"""Dates and fines: pure calculation functions. No printing, no files."""
from datetime import date, timedelta

from settings import DAILY_FINE_RATE
from validation import is_date, is_nonnegative_int, is_valid_quantity


def to_date(text):
    """Convert a stored 'YYYY-MM-DD' text into a date."""
    if not isinstance(text, str):
        raise TypeError("Expected a date string.")
    parsed = date.fromisoformat(text)
    if parsed.isoformat() != text:
        raise ValueError("Expected YYYY-MM-DD.")
    return parsed


def can_calculate_due_date(issue_date, loan_days):
    return (is_date(issue_date) and is_valid_quantity(loan_days)
            and loan_days <= (date.max - issue_date).days)


def calculate_due_date(issue_date, loan_days):
    if not can_calculate_due_date(issue_date, loan_days):
        raise ValueError("Invalid issue date or loan period.")
    return issue_date + timedelta(days=loan_days)


def calculate_days_late(due_date, return_date):
    """Days after the due date. Returning on the due date is 0 days late."""
    if not is_date(due_date) or not is_date(return_date):
        raise ValueError("Expected date-only values.")
    return max(0, (return_date - due_date).days)


def calculate_fine(days_late, daily_rate=DAILY_FINE_RATE):
    if not is_nonnegative_int(days_late) or not is_nonnegative_int(daily_rate):
        raise ValueError("Days late and daily rate must be nonnegative integers.")
    return days_late * daily_rate


def is_overdue(due_date, today):
    return calculate_days_late(due_date, today) > 0
