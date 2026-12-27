"""Loan: one borrowing of one book by one member."""
from datetime import date

from fines import calculate_days_late


class Loan:
    def __init__(self, loan_id, member_id, isbn, issue_date, due_date,
                 return_date=None, fine=0):
        self.loan_id = loan_id
        self.member_id = member_id
        self.isbn = isbn
        self.issue_date = issue_date
        self.due_date = due_date
        self._return_date = return_date
        self._fine = fine

    @property
    def return_date(self):
        return self._return_date

    @property
    def fine(self):
        return self._fine

    def is_open(self):
        return self.return_date is None

    def is_overdue(self, today):
        return self.is_open() and today > self.due_date

    def days_late(self, on_date):
        return calculate_days_late(self.due_date, on_date)

    def close(self, return_date, fine):
        if not self.is_open() or return_date is None:
            return False
        self._return_date = return_date
        self._fine = fine
        return True

    def to_dict(self):
        return {
            "loan_id": self.loan_id,
            "member_id": self.member_id,
            "isbn": self.isbn,
            "issue_date": self.issue_date.isoformat(),
            "due_date": self.due_date.isoformat(),
            "return_date": self.return_date.isoformat() if self.return_date else None,
            "fine": self.fine,
        }

    @classmethod
    def from_dict(cls, data):
        returned = data["return_date"]
        return cls(data["loan_id"], data["member_id"], data["isbn"],
                   date.fromisoformat(data["issue_date"]),
                   date.fromisoformat(data["due_date"]),
                   date.fromisoformat(returned) if returned else None,
                   data["fine"])
