"""Loan: one borrowing of one book by one member."""
from fines import calculate_days_late, to_date
from validation import (is_date, is_nonnegative_int, is_valid_quantity,
                        require_record, require_text)


class Loan:
    def __init__(self, loan_id, member_id, isbn, issue_date, due_date,
                 return_date=None, fine=0):
        if not is_valid_quantity(loan_id):
            raise ValueError("Loan ID must be a positive integer.")
        require_text("member_id", member_id)
        require_text("isbn", isbn)
        if not is_date(issue_date) or not is_date(due_date) or due_date < issue_date:
            raise ValueError("Invalid loan issue or due date.")
        if not is_nonnegative_int(fine) or (return_date is None and fine != 0):
            raise ValueError("Invalid loan fine.")
        if return_date is not None and (not is_date(return_date) or return_date < issue_date):
            raise ValueError("Invalid return date.")
        self._loan_id = loan_id
        self._member_id = member_id
        self._isbn = isbn
        self._issue_date = issue_date
        self._due_date = due_date
        self._return_date = return_date
        self._fine = fine

    @property
    def loan_id(self):
        return self._loan_id

    @property
    def member_id(self):
        return self._member_id

    @property
    def isbn(self):
        return self._isbn

    @property
    def issue_date(self):
        return self._issue_date

    @property
    def due_date(self):
        return self._due_date

    @property
    def return_date(self):
        return self._return_date

    @property
    def fine(self):
        return self._fine

    def is_open(self):
        return self.return_date is None

    def is_overdue(self, today):
        if not is_date(today):
            raise ValueError("Expected a date for overdue evaluation.")
        return self.is_open() and today > self.due_date

    def days_late(self, on_date):
        return calculate_days_late(self.due_date, on_date)

    def close(self, return_date, fine):
        if (not self.is_open() or not is_date(return_date)
                or return_date < self.issue_date or not is_nonnegative_int(fine)):
            return False
        self._return_date = return_date
        self._fine = fine
        assert not self.is_open()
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
        require_record(data, "loan", ("loan_id", "member_id", "isbn", "issue_date",
                                      "due_date", "return_date", "fine"))
        returned = data["return_date"]
        return cls(data["loan_id"], data["member_id"], data["isbn"],
                   to_date(data["issue_date"]),
                   to_date(data["due_date"]),
                   to_date(returned) if returned is not None else None,
                   data["fine"])
