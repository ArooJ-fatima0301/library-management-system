"""Library: holds the books, members and loans and applies the borrowing rules.

The Library never prints or reads input. It does not know how data is stored:
it only uses the Storage interface it is given. Its operations return
(success, message) so the caller decides what to show.
"""
from fines import calculate_due_date, calculate_fine
from models.book import Book
from models.loan import Loan
from models.member import MEMBER_CLASSES, create_member
from validation import (is_valid_isbn, is_valid_member_type, is_valid_quantity,
                        normalize_isbn)


class Library:
    def __init__(self, storage):
        self._storage = storage
        books, members, loans = storage.load()
        self._books = list(books)
        self._members = list(members)
        self._loans = list(loans)

    def _save(self):
        self._storage.save(self.books, self.members, self.loans)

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
        if not isinstance(isbn, str):
            return None
        exact = [book for book in self._books if book.isbn == isbn]
        if exact:
            return exact[0] if len(exact) == 1 else None
        matches = self._matching_books(isbn)
        return matches[0] if len(matches) == 1 else None

    def get_member(self, member_id):
        for member in self._members:
            if member.member_id == member_id:
                return member
        return None

    def find_open_loan(self, member_id, isbn):
        for loan in self._loans:
            if loan.member_id == member_id and loan.isbn == isbn and loan.is_open():
                return loan
        return None

    def _count_open_loans(self, member_id):
        return len([loan for loan in self._loans
                    if loan.member_id == member_id and loan.is_open()])

    def _next_loan_id(self):
        return len(self._loans) + 1

    # --------------------------------------------------------------- catalogue
    def add_book(self, isbn, title, author, category, copies):
        if not is_valid_quantity(copies):
            return False, "Copies must be a positive integer."
        if not is_valid_isbn(isbn):
            return False, "Invalid ISBN."
        isbn = normalize_isbn(isbn)
        if self._matching_books(isbn):
            return False, "A book with this ISBN already exists."
        self._books.append(Book(isbn, title, author, category, copies))
        self._save()
        return True, "Book added."

    def update_book(self, isbn, title, author, category, total_copies):
        book = self.get_book(isbn)
        if book is None:
            return False, "Book not found."
        if not book.set_total_copies(total_copies):
            if not is_valid_quantity(total_copies):
                return False, "Copies must be a positive integer."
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
        self._books.remove(book)
        self._save()
        return True, "Book removed."

    def search_books(self, keyword):
        keyword = keyword.strip().lower()
        return [book for book in self._books if book.matches(keyword)]

    # ----------------------------------------------------------------- members
    def register_member(self, member_id, name, contact, member_type):
        if self.get_member(member_id) is not None:
            return False, "A member with this ID already exists."
        if not is_valid_member_type(member_type) or member_type not in MEMBER_CLASSES:
            return False, "Type must be student or staff."
        self._members.append(create_member(member_type, member_id, name, contact))
        self._save()
        return True, "Member registered."

    def update_member(self, member_id, name, contact):
        member = self.get_member(member_id)
        if member is None:
            return False, "Member not found."
        member.update_details(name, contact)
        self._save()
        return True, "Member updated."

    def deactivate_member(self, member_id):
        member = self.get_member(member_id)
        if member is None:
            return False, "Member not found."
        member.deactivate()
        self._save()
        return True, "Member deactivated."

    # ------------------------------------------------------------------- loans
    def check_borrowing_eligibility(self, member_id, isbn):
        """Return permission, reason, resolved book and duration without issuing."""
        member = self.get_member(member_id)
        book = self.get_book(isbn)
        if member is None or book is None:
            return False, "Member or book not found.", None, None
        if not member.is_active:
            return False, "Member is not active.", None, None
        if not book.is_available():
            return False, "No copy of this book is available.", None, None
        if self._count_open_loans(member_id) >= member.max_books():
            return False, "Borrowing limit reached.", None, None
        if self.find_open_loan(member_id, book.isbn) is not None:
            return False, "Member already has this title.", None, None
        return True, "", book, member.loan_days()

    def issue_book(self, member_id, isbn, today):
        allowed, reason, book, loan_days = self.check_borrowing_eligibility(member_id, isbn)
        if not allowed:
            return False, reason
        due_date = calculate_due_date(today, loan_days)
        if not book.take_copy():
            return False, "No copy of this book is available."
        self._loans.append(Loan(self._next_loan_id(), member_id, book.isbn, today, due_date))
        self._save()
        return True, f"Book issued. Due date: {due_date.isoformat()}"

    def return_book(self, member_id, isbn, today):
        book = self.get_book(isbn)
        if book is None:
            return False, "Book not found or ISBN is ambiguous."
        loan = self.find_open_loan(member_id, book.isbn)
        if loan is None:
            return False, "No open loan found for this member and book."
        if today is None or book.copies_on_loan() <= 0:
            return False, "Cannot return this copy. Check the return date and inventory."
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
        return [loan for loan in self._loans if loan.member_id == member_id]

    def open_loans(self):
        return [loan for loan in self._loans if loan.is_open()]

    def overdue_report(self, today):
        """Return one entry per overdue loan with its days late and fine."""
        report = []
        for loan in self._loans:
            if loan.is_overdue(today):
                days_late = loan.days_late(today)
                report.append({"loan": loan, "days_late": days_late,
                               "fine": calculate_fine(days_late)})
        return report
