"""Display: the only module that prints or reads input.

It knows how to ask questions and show results, but it knows nothing about
borrowing rules or files.
"""
from validation import (allowed_total, is_non_empty, is_valid_isbn, is_valid_member_type,
                        normalize_isbn, parse_positive_int)


# ------------------------------------------------------------------ formatting
def format_book(book):
    return (f"{book.isbn} | {book.title} | {book.author} | {book.category}"
            f" | available: {book.available_copies} of {book.total_copies}")


def format_loan(loan):
    status = f"returned {loan.return_date.isoformat()}" if loan.return_date else "on loan"
    return (f"Loan {loan.loan_id} | Member {loan.member_id} | ISBN {loan.isbn}"
            f" | issued {loan.issue_date.isoformat()} | due {loan.due_date.isoformat()}"
            f" | {status}")


def format_overdue_entry(entry):
    return (f"{format_loan(entry['loan'])} | days late: {entry['days_late']}"
            f" | fine: Rs. {entry['fine']}")


# --------------------------------------------------------------------- output
def show_menu():
    print()
    print("===== Library Management System =====")
    print("1. Add book")
    print("2. Remove book")
    print("3. Register member")
    print("4. Deactivate member")
    print("5. Issue book")
    print("6. Return book")
    print("7. Search books")
    print("8. Member loan history")
    print("9. Report: issued books")
    print("10. Report: overdue loans")
    print("11. Edit book")
    print("12. Edit member")
    print("0. Exit")


def show_message(message):
    print(message)


def show_lines(lines, empty_message):
    if not lines:
        print(empty_message)
    for line in lines:
        print(line)


def show_books(books):
    show_lines([format_book(book) for book in books], "No books found.")


def show_loans(loans, empty_message):
    show_lines([format_loan(loan) for loan in loans], empty_message)


def show_overdue_report(report):
    show_lines([format_overdue_entry(entry) for entry in report], "No overdue loans.")


# ---------------------------------------------------------------------- input
def ask_choice():
    return input("Choose an option: ").strip()


def ask_raw_text(prompt):
    """Preserve exact existing identifiers and allow blank search queries."""
    return input(prompt)


def ask_text(prompt):
    while True:
        text = input(prompt).strip()
        if is_non_empty(text):
            return text
        print("This field cannot be empty.")


def ask_optional_text(prompt, current):
    """Ask for new text; pressing Enter keeps the current value."""
    text = input(f"{prompt} [{current}]: ").strip()
    return text if is_non_empty(text) else current


def ask_positive_int(prompt, current=0):
    while True:
        number = parse_positive_int(input(prompt))
        if allowed_total(number, current):
            return number
        if number is None:
            print("Please enter a whole number greater than 0.")
        else:
            print("Quantity exceeds the allowed inventory limit.")


def ask_isbn(prompt="ISBN: "):
    while True:
        isbn = normalize_isbn(input(prompt))
        if is_valid_isbn(isbn):
            return isbn
        print("Enter 10 or 13 ASCII digits, or 9 ASCII digits followed by X.")


def ask_member_type():
    while True:
        member_type = input("Type (student/staff): ").strip().lower()
        if is_valid_member_type(member_type):
            return member_type
        print("Type must be student or staff.")
