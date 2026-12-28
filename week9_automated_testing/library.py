"""Library: holds the books, members and loans and applies the borrowing rules.

The Library never prints or reads input. It does not know how data is stored:
it only uses the Storage interface it is given. Ordinary operations return
(success, message). Issuing an unavailable book and failed saves raise exceptions.
"""
from exceptions import BookNotAvailableError, StorageSaveError
from fines import calculate_due_date, calculate_fine, can_calculate_due_date
from models.book import Book
from models.loan import Loan
from models.member import MEMBER_CLASSES, create_member
from storage import consistency_error, validate_state
from validation import (allowed_total, is_date, is_non_empty, is_valid_isbn,
                        is_valid_member_type, is_valid_quantity, normalize_isbn,
                        require_text)


class Library:
    def __init__(self, storage):
        if not all(callable(getattr(storage, op, None)) for op in ("load", "save")):
            raise TypeError("Storage requires callable load and save methods.")
        state = storage.load()
        validate_state(state)
        books, members, loans = state
        self._storage = storage
        self._books = list(books)
        self._members = list(members)
        self._loans = list(loans)

    def _state_error(self):
        # A shallow view still exposes domain methods such as take_copy and close.
        return consistency_error(self._books, self._members, self._loans)

    def _save(self):
        try:
            self._storage.save(self.books, self.members, self.loans)
        except KeyboardInterrupt as error:
            raise StorageSaveError("Saving was interrupted.") from error
        except (OSError, EOFError) as error:
            # A compatible injected backend may report a raw I/O failure.
            raise StorageSaveError(f"Cannot save library records: {error}") from error

    # ------------------------------------------------------- read-only views
    @property
    def books(self):
        return list(self._books)

    @property
    def members(self):
        return list(self._members)

    @property
    def loans(self):
        return list(self._loans)

    # ----------------------------------------------------------------- lookups
    def _matching_books(self, isbn):
        key = normalize_isbn(isbn)
        return [book for book in self._books if normalize_isbn(book.isbn) == key]

    def get_book(self, isbn):
        """Prefer exact historical spelling and reject ambiguous alternatives."""
        if not is_non_empty(isbn):
            return None
        exact = [book for book in self._books if book.isbn == isbn]
        if exact:
            return exact[0] if len(exact) == 1 else None
        matches = self._matching_books(isbn)
        return matches[0] if len(matches) == 1 else None

    def get_member(self, member_id):
        if not is_non_empty(member_id):
            return None
        for member in self._members:
            if member.member_id == member_id:
                return member
        return None

    def find_open_loan(self, member_id, isbn):
        if not is_non_empty(member_id) or not is_non_empty(isbn):
            return None
        for loan in self._loans:
            if loan.member_id == member_id and loan.isbn == isbn and loan.is_open():
                return loan
        return None

    def _count_open_loans(self, member_id):
        return len([loan for loan in self._loans
                    if loan.member_id == member_id and loan.is_open()])

    def _next_loan_id(self):
        return max((loan.loan_id for loan in self._loans), default=0) + 1

    # --------------------------------------------------------------- catalogue
    def add_book(self, isbn, title, author, category, copies):
        if not is_valid_quantity(copies):
            return False, "Copies must be a positive integer."
        if not allowed_total(copies):
            return False, "Copies exceed the configured limit."
        if not is_valid_isbn(isbn):
            return False, "Invalid ISBN."
        isbn = normalize_isbn(isbn)
        if self._matching_books(isbn):
            return False, "A book with this ISBN already exists."
        if not all(is_non_empty(value) for value in (title, author, category)):
            return False, "Title, author and category are required."
        error = self._state_error()
        if error:
            return False, error
        self._books.append(Book(isbn, title, author, category, copies))
        self._save()
        return True, "Book added."

    def update_book(self, isbn, title, author, category, total_copies):
        book = self.get_book(isbn)
        if book is None:
            return False, "Book not found."
        if not all(is_non_empty(value) for value in (title, author, category)):
            return False, "Title, author and category are required."
        error = self._state_error()
        if error:
            return False, error
        if not book.set_total_copies(total_copies):
            if not is_valid_quantity(total_copies):
                return False, "Copies must be a positive integer."
            if not allowed_total(total_copies, book.total_copies):
                return False, "Copies exceed the configured limit."
            return False, (f"Copies cannot be fewer than the "
                           f"{book.copies_on_loan()} currently on loan.")
        book.update_details(title, author, category)
        self._save()
        return True, "Book updated."

    def remove_book(self, isbn):
        book = self.get_book(isbn)
        if book is None:
            return False, "Book not found."
        if book.copies_on_loan() > 0 or any(
                loan.isbn == book.isbn and loan.is_open() for loan in self._loans):
            return False, "This book has active loans and cannot be removed."
        error = self._state_error()
        if error:
            return False, error
        self._books.remove(book)
        self._save()
        return True, "Book removed."

    def search_books(self, keyword):
        """List queries reject invalid inputs with ValueError. Blank text lists all books."""
        if not isinstance(keyword, str):
            raise ValueError("Search keyword must be text.")
        keyword = keyword.strip().lower()
        return [book for book in self._books if book.matches(keyword)]

    # ----------------------------------------------------------------- members
    def register_member(self, member_id, name, contact, member_type):
        if self.get_member(member_id) is not None:
            return False, "A member with this ID already exists."
        if not is_valid_member_type(member_type) or member_type not in MEMBER_CLASSES:
            return False, "Type must be student or staff."
        if not all(is_non_empty(value) for value in (member_id, name, contact)):
            return False, "Member ID, name and contact are required."
        error = self._state_error()
        if error:
            return False, error
        self._members.append(create_member(member_type, member_id, name, contact))
        self._save()
        return True, "Member registered."

    def update_member(self, member_id, name, contact):
        member = self.get_member(member_id)
        if member is None:
            return False, "Member not found."
        if not is_non_empty(name) or not is_non_empty(contact):
            return False, "Name and contact are required."
        error = self._state_error()
        if error:
            return False, error
        member.update_details(name, contact)
        self._save()
        return True, "Member updated."

    def deactivate_member(self, member_id):
        member = self.get_member(member_id)
        if member is None:
            return False, "Member not found."
        error = self._state_error()
        if error:
            return False, error
        member.deactivate()
        self._save()
        return True, "Member deactivated."

    # ------------------------------------------------------------------- loans
    def check_borrowing_eligibility(self, member_id, isbn):
        """Return permission, reason, resolved book and duration without issuing."""
        return self._evaluate_borrowing(member_id, isbn, issuing=False)

    def _evaluate_borrowing(self, member_id, isbn, *, issuing):
        member = self.get_member(member_id)
        book = self.get_book(isbn)
        if member is None or book is None:
            return False, "Member or book not found.", None, None
        if not member.is_active:
            return False, "Member is not active.", None, None
        if not book.is_available():
            reason = "No copy of this book is available."
            if issuing:
                raise BookNotAvailableError(reason)
            return False, reason, None, None
        if self._count_open_loans(member_id) >= member.max_books():
            return False, "Borrowing limit reached.", None, None
        if self.find_open_loan(member_id, book.isbn) is not None:
            return False, "Member already has this title.", None, None
        return True, "", book, member.loan_days()

    def issue_book(self, member_id, isbn, today):
        allowed, reason, book, loan_days = self._evaluate_borrowing(
            member_id, isbn, issuing=True
        )
        if not allowed:
            return False, reason
        if not can_calculate_due_date(today, loan_days):
            return False, "Invalid issue date or loan period."
        due_date = calculate_due_date(today, loan_days)
        error = self._state_error()
        if error:
            return False, error
        loan = Loan(self._next_loan_id(), member_id, book.isbn, today, due_date)
        if not book.take_copy():
            return False, "Could not take a copy. Check the inventory."
        self._loans.append(loan)
        self._save()
        return True, f"Book issued. Due date: {due_date.isoformat()}"

    def return_book(self, member_id, isbn, today):
        book = self.get_book(isbn)
        if book is None:
            return False, "Book not found or ISBN is ambiguous."
        loan = self.find_open_loan(member_id, book.isbn)
        if loan is None:
            return False, "No open loan found for this member and book."
        if not is_date(today) or today < loan.issue_date or book.copies_on_loan() <= 0:
            return False, "Cannot return this copy. Check the return date and inventory."
        error = self._state_error()
        if error:
            return False, error
        days_late = loan.days_late(today)
        fine = calculate_fine(days_late)
        if not book.return_copy():
            return False, "No borrowed copy to return."
        if not loan.close(today, fine):
            book.take_copy()
            return False, "Could not close this loan."
        self._save()
        message = "Book returned."
        if fine > 0:
            message += f" Late by {days_late} day(s). Fine: Rs. {fine}"
        return True, message

    # ----------------------------------------------------------------- reports
    def member_loans(self, member_id):
        require_text("member_id", member_id)
        return [loan for loan in self._loans if loan.member_id == member_id]

    def open_loans(self):
        return [loan for loan in self._loans if loan.is_open()]

    def overdue_report(self, today):
        """Return one entry per overdue loan with its days late and fine."""
        if not is_date(today):
            raise ValueError("Expected a date for the report.")
        report = []
        for loan in self._loans:
            if loan.is_overdue(today):
                days_late = loan.days_late(today)
                report.append({"loan": loan, "days_late": days_late,
                               "fine": calculate_fine(days_late)})
        return report
