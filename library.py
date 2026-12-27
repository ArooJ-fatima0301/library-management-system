"""Library Management System - Week 1: first working version.

Everything is in one file on purpose. The program works, but it is rough:
long functions, repeated code and deeply nested ifs. Later weeks improve it.
"""
import json
from datetime import date, timedelta

DATA_FILE = "library_data.json"

books = []
members = []
loans = []


def load_data():
    global books, members, loans
    try:
        with open(DATA_FILE) as file:
            data = json.load(file)
    except FileNotFoundError:
        return
    books = data["books"]
    members = data["members"]
    loans = data["loans"]


def save_data():
    data = {"books": books, "members": members, "loans": loans}
    with open(DATA_FILE, "w") as file:
        json.dump(data, file, indent=2)


def add_book():
    isbn = input("ISBN: ").strip()
    for book in books:
        if book["isbn"] == isbn:
            print("A book with this ISBN already exists.")
            return
    title = input("Title: ")
    author = input("Author: ")
    category = input("Category: ")
    quantity = input("Number of copies: ").strip()
    if not quantity.isdecimal() or len(quantity) > 640:
        print("Enter a positive whole number of up to 640 digits.")
        return
    copies = int(quantity)
    if copies == 0:
        print("Enter at least one copy.")
        return
    books.append({
        "isbn": isbn,
        "title": title,
        "author": author,
        "category": category,
        "total_copies": copies,
        "available_copies": copies,
    })
    save_data()
    print("Book added.")


def remove_book():
    isbn = input("ISBN of the book to remove: ").strip()
    for book in books:
        if book["isbn"] == isbn:
            for loan in loans:
                if loan["isbn"] == isbn and loan["return_date"] is None:
                    print("This book has active loans and cannot be removed.")
                    return
            books.remove(book)
            save_data()
            print("Book removed.")
            return
    print("Book not found.")


def register_member():
    member_id = input("Member ID: ").strip()
    for member in members:
        if member["member_id"] == member_id:
            print("A member with this ID already exists.")
            return
    name = input("Name: ")
    contact = input("Contact: ")
    member_type = input("Type (student/staff): ").strip().lower()
    if member_type != "student" and member_type != "staff":
        print("Type must be student or staff.")
        return
    members.append({
        "member_id": member_id,
        "name": name,
        "contact": contact,
        "type": member_type,
        "is_active": True,
    })
    save_data()
    print("Member registered.")


def deactivate_member():
    member_id = input("Member ID to deactivate: ").strip()
    for member in members:
        if member["member_id"] == member_id:
            member["is_active"] = False
            save_data()
            print("Member deactivated.")
            return
    print("Member not found.")


def issue_book():
    member_id = input("Member ID: ").strip()
    isbn = input("Book ISBN: ").strip()
    member = None
    for m in members:
        if m["member_id"] == member_id:
            member = m
    book = None
    for b in books:
        if b["isbn"] == isbn:
            book = b
    if member is not None and book is not None:
        if member["is_active"]:
            if book["available_copies"] > 0:
                count = 0
                already_has_title = False
                for loan in loans:
                    if loan["member_id"] == member_id and loan["return_date"] is None:
                        count = count + 1
                        if loan["isbn"] == isbn:
                            already_has_title = True
                if member["type"] == "student":
                    limit = 3
                    days = 14
                else:
                    limit = 5
                    days = 30
                if count < limit:
                    if not already_has_title:
                        today = date.today()
                        due = today + timedelta(days=days)
                        loans.append({
                            "loan_id": len(loans) + 1,
                            "member_id": member_id,
                            "isbn": isbn,
                            "issue_date": today.isoformat(),
                            "due_date": due.isoformat(),
                            "return_date": None,
                            "fine": 0,
                        })
                        book["available_copies"] = book["available_copies"] - 1
                        save_data()
                        print("Book issued. Due date:", due.isoformat())
                    else:
                        print("Member already has this title.")
                else:
                    print("Borrowing limit reached.")
            else:
                print("No copy of this book is available.")
        else:
            print("Member is not active.")
    else:
        print("Member or book not found.")


def return_book():
    member_id = input("Member ID: ").strip()
    isbn = input("Book ISBN: ").strip()
    for loan in loans:
        if loan["member_id"] == member_id and loan["isbn"] == isbn and loan["return_date"] is None:
            today = date.today()
            due = date.fromisoformat(loan["due_date"])
            fine = 0
            days_late = 0
            if today > due:
                days_late = (today - due).days
                fine = days_late * 10
            loan["return_date"] = today.isoformat()
            loan["fine"] = fine
            for book in books:
                if book["isbn"] == isbn:
                    book["available_copies"] = book["available_copies"] + 1
            save_data()
            print("Book returned.")
            if fine > 0:
                print("Late by", days_late, "day(s). Fine: Rs.", fine)
            return
    print("No open loan found for this member and book.")


def search_books():
    keyword = input("Search (title, author, category or ISBN): ").strip().lower()
    found = 0
    for book in books:
        if (keyword in book["title"].lower() or keyword in book["author"].lower()
                or keyword in book["category"].lower() or keyword in book["isbn"].lower()):
            print(book["isbn"], "|", book["title"], "|", book["author"], "|",
                  book["category"], "| available:", book["available_copies"],
                  "of", book["total_copies"])
            found = found + 1
    if found == 0:
        print("No books found.")


def show_member_loans():
    member_id = input("Member ID: ").strip()
    found = 0
    for loan in loans:
        if loan["member_id"] == member_id:
            status = "returned " + loan["return_date"] if loan["return_date"] else "on loan"
            print("Loan", loan["loan_id"], "| ISBN", loan["isbn"], "| issued",
                  loan["issue_date"], "| due", loan["due_date"], "|", status)
            found = found + 1
    if found == 0:
        print("No loans found for this member.")


def show_issued_books():
    found = 0
    for loan in loans:
        if loan["return_date"] is None:
            print("Loan", loan["loan_id"], "| Member", loan["member_id"], "| ISBN",
                  loan["isbn"], "| due", loan["due_date"])
            found = found + 1
    if found == 0:
        print("No books are currently issued.")


def show_overdue_loans():
    today = date.today()
    found = 0
    for loan in loans:
        if loan["return_date"] is None:
            due = date.fromisoformat(loan["due_date"])
            if today > due:
                days_late = (today - due).days
                print("Loan", loan["loan_id"], "| Member", loan["member_id"], "| ISBN",
                      loan["isbn"], "| days late:", days_late, "| fine: Rs.", days_late * 10)
                found = found + 1
    if found == 0:
        print("No overdue loans.")


def main():
    load_data()
    while True:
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
        print("0. Exit")
        choice = input("Choose an option: ").strip()
        if choice == "1":
            add_book()
        elif choice == "2":
            remove_book()
        elif choice == "3":
            register_member()
        elif choice == "4":
            deactivate_member()
        elif choice == "5":
            issue_book()
        elif choice == "6":
            return_book()
        elif choice == "7":
            search_books()
        elif choice == "8":
            show_member_loans()
        elif choice == "9":
            show_issued_books()
        elif choice == "10":
            show_overdue_loans()
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("Invalid choice.")


main()
