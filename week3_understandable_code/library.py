"""Library Management System - Week 3: writing understandable code.

Guard clauses and named conditions explain borrowing decisions.
Menu handlers share the steps for reporting results and saving changes.
"""
import json
from datetime import date, timedelta

DATA_FILE = "library_data.json"
DAILY_FINE_RATE = 10
VALID_ISBN_LENGTHS = (10, 13)
MAX_QUANTITY_INPUT_DIGITS = 640  # Conversion safeguard, not a stock limit.
BORROWING_RULES = {
    "student": {"max_books": 3, "loan_days": 14},
    "staff": {"max_books": 5, "loan_days": 30},
}


# ---------------------------------------------------------------- validation
def is_non_empty(text):
    """Return True if the text has at least one visible character."""
    return len(text.strip()) > 0


def normalize_isbn(isbn):
    """Remove separators and uppercase the ISBN, e.g. 0-8044-2957-x becomes 080442957X."""
    return isbn.replace("-", "").replace(" ", "").strip().upper()


def is_valid_isbn(isbn):
    """Check new ISBN format without checking the checksum."""
    if not isinstance(isbn, str):
        return False
    isbn = normalize_isbn(isbn)
    if len(isbn) not in VALID_ISBN_LENGTHS or not isbn.isascii():
        return False
    if len(isbn) == 10 and isbn.endswith("X"):
        return isbn[:9].isdigit()
    return isbn.isdigit()


def is_valid_member_type(member_type):
    return isinstance(member_type, str) and member_type in BORROWING_RULES


def parse_positive_int(text):
    """Return the number as an int, or None if it is not a positive whole number."""
    text = text.strip()
    if not text.isdecimal() or len(text) > MAX_QUANTITY_INPUT_DIGITS:
        return None
    number = int(text)
    return number if number > 0 else None


def is_valid_quantity(quantity):
    """Only positive integers count as copies. Exclude Boolean values."""
    return type(quantity) is int and quantity > 0


# ------------------------------------------------------------ dates and fines
def to_date(text):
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


# ----------------------------------------------------------- record builders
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
    """Prefer a unique exact identifier when legacy records share a normalized ISBN."""
    matches = matching_books(books, isbn)
    exact_matches = [book for book in matches if book["isbn"] == isbn]
    if len(exact_matches) == 1:
        return exact_matches[0]
    if len(matches) == 1:
        return matches[0]
    return None


def find_member(members, member_id):
    for member in members:
        if member["member_id"] == member_id:
            return member
    return None


def find_open_loan(loans, member_id, isbn):
    """Match the resolved book's stored ISBN exactly, including any separators."""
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
# Named conditions: each one answers a single yes/no question.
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


def get_member_loans(loans, member_id):
    return [loan for loan in loans if loan["member_id"] == member_id]


def get_overdue_loans(loans, today):
    return [loan for loan in get_open_loans(loans)
            if is_overdue(to_date(loan["due_date"]), today)]


# ----------------------------------------------------------------- formatting
def format_book(book):
    return (f"{book['isbn']} | {book['title']} | {book['author']} | {book['category']}"
            f" | available: {book['available_copies']} of {book['total_copies']}")


def format_loan(loan):
    status = f"returned {loan['return_date']}" if loan["return_date"] else "on loan"
    return (f"Loan {loan['loan_id']} | Member {loan['member_id']} | ISBN {loan['isbn']}"
            f" | issued {loan['issue_date']} | due {loan['due_date']} | {status}")


def format_overdue_loan(loan, today):
    days_late = calculate_days_late(to_date(loan["due_date"]), today)
    return f"{format_loan(loan)} | days late: {days_late} | fine: Rs. {calculate_fine(days_late)}"


# ---------------------------------------------------------------------- storage
def load_data():
    try:
        with open(DATA_FILE) as file:
            return json.load(file)
    except FileNotFoundError:
        return {"books": [], "members": [], "loans": []}


def save_data(data):
    with open(DATA_FILE, "w") as file:
        json.dump(data, file, indent=2)


# ------------------------------------------------------------- user interaction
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


def ask_positive_int(prompt):
    while True:
        number = parse_positive_int(input(prompt))
        if number is not None:
            return number
        print("Please enter a whole number greater than 0.")


def ask_isbn(prompt="ISBN: "):
    while True:
        isbn = normalize_isbn(input(prompt))
        if is_valid_isbn(isbn):
            return isbn
        print("Enter 10 or 13 digits, or 9 digits followed by X.")


def ask_member_type():
    while True:
        member_type = input("Type (student/staff): ").strip().lower()
        if is_valid_member_type(member_type):
            return member_type
        print("Type must be student or staff.")


def show_result_and_save(result, data):
    """Print the message of a (success, message) result and save if it succeeded."""
    success, message = result
    print(message)
    if success:
        save_data(data)


def print_lines(lines, empty_message):
    if not lines:
        print(empty_message)
    for line in lines:
        print(line)


def handle_add_book(data):
    isbn = ask_isbn()
    title = ask_text("Title: ")
    author = ask_text("Author: ")
    category = ask_text("Category: ")
    copies = ask_positive_int("Number of copies: ")
    result = add_book(data["books"], isbn, title, author, category, copies)
    show_result_and_save(result, data)


def handle_edit_book(data):
    isbn = input("ISBN of the book to edit: ")
    book = find_book(data["books"], isbn)
    if book is None:
        print("Book not found.")
        return
    title = ask_optional_text("Title", book["title"])
    author = ask_optional_text("Author", book["author"])
    category = ask_optional_text("Category", book["category"])
    copies = ask_positive_int(f"Total copies (currently {book['total_copies']}): ")
    result = update_book(data["books"], isbn, title, author, category, copies)
    show_result_and_save(result, data)


def handle_remove_book(data):
    isbn = input("ISBN of the book to remove: ")
    result = remove_book(data["books"], isbn)
    show_result_and_save(result, data)


def handle_register_member(data):
    member_id = ask_text("Member ID: ")
    name = ask_text("Name: ")
    contact = ask_text("Contact: ")
    member_type = ask_member_type()
    result = register_member(data["members"], member_id, name, contact, member_type)
    show_result_and_save(result, data)


def handle_edit_member(data):
    member_id = ask_text("Member ID to edit: ")
    member = find_member(data["members"], member_id)
    if member is None:
        print("Member not found.")
        return
    name = ask_optional_text("Name", member["name"])
    contact = ask_optional_text("Contact", member["contact"])
    result = update_member(data["members"], member_id, name, contact)
    show_result_and_save(result, data)


def handle_deactivate_member(data):
    member_id = ask_text("Member ID to deactivate: ")
    result = deactivate_member(data["members"], member_id)
    show_result_and_save(result, data)


def handle_issue_book(data):
    member_id = ask_text("Member ID: ")
    isbn = input("Book ISBN: ")
    result = issue_book(data["books"], data["members"], data["loans"],
                        member_id, isbn, date.today())
    show_result_and_save(result, data)


def handle_return_book(data):
    member_id = ask_text("Member ID: ")
    isbn = input("Book ISBN: ")
    result = return_book(data["books"], data["loans"], member_id, isbn, date.today())
    show_result_and_save(result, data)


def handle_search_books(data):
    keyword = input("Search (title, author, category or ISBN): ")
    results = search_books(data["books"], keyword)
    print_lines([format_book(book) for book in results], "No books found.")


def handle_member_loans(data):
    loans = get_member_loans(data["loans"], ask_text("Member ID: "))
    print_lines([format_loan(loan) for loan in loans], "No loans found for this member.")


def handle_issued_report(data):
    loans = get_open_loans(data["loans"])
    print_lines([format_loan(loan) for loan in loans], "No books are currently issued.")


def handle_overdue_report(data):
    today = date.today()
    loans = get_overdue_loans(data["loans"], today)
    print_lines([format_overdue_loan(loan, today) for loan in loans], "No overdue loans.")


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


MENU_ACTIONS = {
    "1": handle_add_book,
    "2": handle_remove_book,
    "3": handle_register_member,
    "4": handle_deactivate_member,
    "5": handle_issue_book,
    "6": handle_return_book,
    "7": handle_search_books,
    "8": handle_member_loans,
    "9": handle_issued_report,
    "10": handle_overdue_report,
    "11": handle_edit_book,
    "12": handle_edit_member,
}


def main():
    data = load_data()
    while True:
        show_menu()
        choice = input("Choose an option: ").strip()
        if choice == "0":
            print("Goodbye.")
            return
        action = MENU_ACTIONS.get(choice)
        if action is None:
            print("Invalid choice. Please enter a number from the menu.")
            continue
        action(data)


if __name__ == "__main__":
    main()
