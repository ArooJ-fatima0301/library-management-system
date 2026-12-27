"""Dates and fines: pure calculation functions. No printing, no files."""
from datetime import date, timedelta

from settings import DAILY_FINE_RATE


def to_date(text):
    """Convert a stored 'YYYY-MM-DD' text into a date."""
    return date.fromisoformat(text)


def calculate_due_date(issue_date, loan_days):
    return issue_date + timedelta(days=loan_days)


def calculate_days_late(due_date, return_date):
    """Days after the due date. Returning on the due date is 0 days late."""
    return max(0, (return_date - due_date).days)


def calculate_fine(days_late, daily_rate=DAILY_FINE_RATE):
    return days_late * daily_rate


def is_overdue(due_date, today):
    return today > due_date
