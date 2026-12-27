"""Library: the business rules. No printing, no input, no file access.

Every function receives the data it needs and returns a result, so it can be
tested on its own. Operations return (success, message).
"""
from fines import calculate_days_late, calculate_due_date, calculate_fine
from fines import is_overdue, to_date
from settings import BORROWING_RULES
from validation import (is_valid_isbn, is_valid_member_type, is_valid_quantity,
                        normalize_isbn)


# ------------------------------------------------------------ record builders
def create_book(isbn, title, author, category, copies):
    return {
        "isbn": isbn,
        "title": title,
        "author": author,
        "category": category,
        "total_copies": copies,
        "available_copies": copies,
    }


def create_member(member_id, name, contact, member_type):
    return {
        "member_id": member_id,
        "name": name,
        "contact": contact,
        "type": member_type,
        "is_active": True,
    }


def create_loan(loan_id, member_id, isbn, issue_date, due_date):
    return {
        "loan_id": loan_id,
        "member_id": member_id,
        "isbn": isbn,
        "issue_date": issue_date.isoformat(),
        "due_date": due_date.isoformat(),
        "return_date": None,
        "fine": 0,
    }


# -------------------------------------------------------------------- lookups
def matching_books(books, isbn):
    key = normalize_isbn(isbn)
    return [book for book in books if normalize_isbn(book["isbn"]) == key]


def find_book(books, isbn):
    """Resolve the exact stored identifier before trying normalized alternatives."""
    exact = [book for book in books if book["isbn"] == isbn]
    if exact:
        return exact[0] if len(exact) == 1 else None
    matches = matching_books(books, isbn)
    return matches[0] if len(matches) == 1 else None


def find_member(members, member_id):
    for member in members:
        if member["member_id"] == member_id:
            return member
    return None


def find_open_loan(loans, member_id, isbn):
    """Use the resolved book's stored identifier to distinguish legacy records."""
    for loan in loans:
        if (loan["member_id"] == member_id and loan["isbn"] == isbn
                and loan["return_date"] is None):
            return loan
    return None


def get_open_loans(loans):
    return [loan for loan in loans if loan["return_date"] is None]


def count_open_loans(loans, member_id):
    return len([loan for loan in get_open_loans(loans) if loan["member_id"] == member_id])


def get_borrowing_rules(member_type):
    return BORROWING_RULES[member_type]


def next_loan_id(loans):
    return len(loans) + 1


# ------------------------------------------------------------ catalogue logic
def add_book(books, isbn, title, author, category, copies):
    if not is_valid_quantity(copies):
        return False, "Copies must be a positive integer."
    if not is_valid_isbn(isbn):
        return False, "Invalid ISBN."
    isbn = normalize_isbn(isbn)
    if matching_books(books, isbn):
        return False, "A book with this ISBN already exists."
    books.append(create_book(isbn, title, author, category, copies))
    return True, "Book added."


def update_book(books, isbn, title, author, category, total_copies):
    book = find_book(books, isbn)
    if book is None:
        return False, "Book not found."
    if not is_valid_quantity(total_copies):
        return False, "Copies must be a positive integer."
    copies_on_loan = book["total_copies"] - book["available_copies"]
    if total_copies < copies_on_loan:
        return False, f"Copies cannot be fewer than the {copies_on_loan} currently on loan."
    book["title"] = title
    book["author"] = author
    book["category"] = category
    book["total_copies"] = total_copies
    book["available_copies"] = total_copies - copies_on_loan
    return True, "Book updated."


def remove_book(books, isbn):
    book = find_book(books, isbn)
    if book is None:
        return False, "Book not found."
    if book["available_copies"] < book["total_copies"]:
        return False, "This book has active loans and cannot be removed."
    books.remove(book)
    return True, "Book removed."


def book_matches(book, keyword):
    """True if the keyword appears in the title, author, category or ISBN."""
    fields = [book["title"], book["author"], book["category"], book["isbn"]]
    return any(keyword in field.lower() for field in fields)


def search_books(books, keyword):
    keyword = keyword.strip().lower()
    return [book for book in books if book_matches(book, keyword)]


# ----------------------------------------------------------------- member logic
def register_member(members, member_id, name, contact, member_type):
    if find_member(members, member_id) is not None:
        return False, "A member with this ID already exists."
    if not is_valid_member_type(member_type):
        return False, "Type must be student or staff."
    members.append(create_member(member_id, name, contact, member_type))
    return True, "Member registered."


def update_member(members, member_id, name, contact):
    member = find_member(members, member_id)
    if member is None:
        return False, "Member not found."
    member["name"] = name
    member["contact"] = contact
    return True, "Member updated."


def deactivate_member(members, member_id):
    member = find_member(members, member_id)
    if member is None:
        return False, "Member not found."
    member["is_active"] = False
    return True, "Member deactivated."


# ----------------------------------------------------------------- loan logic
def has_free_copy(book):
    return book["available_copies"] > 0


def has_reached_limit(loans, member_id, max_books):
    return count_open_loans(loans, member_id) >= max_books


def has_active_loan_for_book(loans, member_id, isbn):
    return find_open_loan(loans, member_id, isbn) is not None


def check_borrowing_eligibility(books, members, loans, member_id, isbn):
    """Return (allowed, reason, book, loan_days) without modifying records."""
    member = find_member(members, member_id)
    book = find_book(books, isbn)
    if member is None or book is None:
        return False, "Member or book not found.", None, None
    if not member["is_active"]:
        return False, "Member is not active.", None, None
    if not has_free_copy(book):
        return False, "No copy of this book is available.", None, None

    rules = get_borrowing_rules(member["type"])
    if has_reached_limit(loans, member_id, rules["max_books"]):
        return False, "Borrowing limit reached.", None, None
    if has_active_loan_for_book(loans, member_id, book["isbn"]):
        return False, "Member already has this title.", None, None
    return True, "", book, rules["loan_days"]


def issue_book(books, members, loans, member_id, isbn, today):
    allowed, reason, book, loan_days = check_borrowing_eligibility(
        books, members, loans, member_id, isbn)
    if not allowed:
        return False, reason

    due_date = calculate_due_date(today, loan_days)
    loans.append(create_loan(next_loan_id(loans), member_id, book["isbn"], today, due_date))
    book["available_copies"] -= 1
    return True, f"Book issued. Due date: {due_date.isoformat()}"


def return_book(books, loans, member_id, isbn, today):
    book = find_book(books, isbn)
    if book is None:
        return False, "Book not found or ISBN is ambiguous."
    loan = find_open_loan(loans, member_id, book["isbn"])
    if loan is None:
        return False, "No open loan found for this member and book."
    days_late = calculate_days_late(to_date(loan["due_date"]), today)
    fine = calculate_fine(days_late)
    loan["return_date"] = today.isoformat()
    loan["fine"] = fine
    book["available_copies"] += 1
    message = "Book returned."
    if fine > 0:
        message += f" Late by {days_late} day(s). Fine: Rs. {fine}"
    return True, message


# --------------------------------------------------------------------- reports
def get_member_loans(loans, member_id):
    return [loan for loan in loans if loan["member_id"] == member_id]


def get_overdue_loans(loans, today):
    return [loan for loan in get_open_loans(loans)
            if is_overdue(to_date(loan["due_date"]), today)]


def get_overdue_report(loans, today):
    """Return one entry per overdue loan with its days late and fine."""
    report = []
    for loan in get_overdue_loans(loans, today):
        days_late = calculate_days_late(to_date(loan["due_date"]), today)
        report.append({"loan": loan, "days_late": days_late,
                       "fine": calculate_fine(days_late)})
    return report
