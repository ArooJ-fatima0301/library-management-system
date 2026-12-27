"""Main: connects the display, the library rules and the storage.

This module contains no print or input calls. It only decides what happens next.
"""
from datetime import date

import display
import library
import storage


def show_result_and_save(result, data):
    """Show the message of a (success, message) result and save if it succeeded."""
    success, message = result
    display.show_message(message)
    if success:
        storage.save_data(data)


def handle_add_book(data):
    isbn = display.ask_isbn()
    title = display.ask_text("Title: ")
    author = display.ask_text("Author: ")
    category = display.ask_text("Category: ")
    copies = display.ask_positive_int("Number of copies: ")
    result = library.add_book(data["books"], isbn, title, author, category, copies)
    show_result_and_save(result, data)


def handle_edit_book(data):
    isbn = display.ask_raw_text("ISBN of the book to edit: ")
    book = library.find_book(data["books"], isbn)
    if book is None:
        display.show_message("Book not found.")
        return
    title = display.ask_optional_text("Title", book["title"])
    author = display.ask_optional_text("Author", book["author"])
    category = display.ask_optional_text("Category", book["category"])
    copies = display.ask_positive_int(f"Total copies (currently {book['total_copies']}): ")
    result = library.update_book(data["books"], isbn, title, author, category, copies)
    show_result_and_save(result, data)


def handle_remove_book(data):
    isbn = display.ask_raw_text("ISBN of the book to remove: ")
    result = library.remove_book(data["books"], isbn)
    show_result_and_save(result, data)


def handle_register_member(data):
    member_id = display.ask_text("Member ID: ")
    name = display.ask_text("Name: ")
    contact = display.ask_text("Contact: ")
    member_type = display.ask_member_type()
    result = library.register_member(data["members"], member_id, name, contact, member_type)
    show_result_and_save(result, data)


def handle_edit_member(data):
    member_id = display.ask_text("Member ID to edit: ")
    member = library.find_member(data["members"], member_id)
    if member is None:
        display.show_message("Member not found.")
        return
    name = display.ask_optional_text("Name", member["name"])
    contact = display.ask_optional_text("Contact", member["contact"])
    result = library.update_member(data["members"], member_id, name, contact)
    show_result_and_save(result, data)


def handle_deactivate_member(data):
    member_id = display.ask_text("Member ID to deactivate: ")
    result = library.deactivate_member(data["members"], member_id)
    show_result_and_save(result, data)


def handle_issue_book(data):
    member_id = display.ask_text("Member ID: ")
    isbn = display.ask_raw_text("Book ISBN: ")
    result = library.issue_book(data["books"], data["members"], data["loans"],
                                member_id, isbn, date.today())
    show_result_and_save(result, data)


def handle_return_book(data):
    member_id = display.ask_text("Member ID: ")
    isbn = display.ask_raw_text("Book ISBN: ")
    result = library.return_book(data["books"], data["loans"], member_id, isbn, date.today())
    show_result_and_save(result, data)


def handle_search_books(data):
    keyword = display.ask_raw_text("Search (title, author, category or ISBN): ")
    display.show_books(library.search_books(data["books"], keyword))


def handle_member_loans(data):
    member_id = display.ask_text("Member ID: ")
    loans = library.get_member_loans(data["loans"], member_id)
    display.show_loans(loans, "No loans found for this member.")


def handle_issued_report(data):
    loans = library.get_open_loans(data["loans"])
    display.show_loans(loans, "No books are currently issued.")


def handle_overdue_report(data):
    report = library.get_overdue_report(data["loans"], date.today())
    display.show_overdue_report(report)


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
    data = storage.load_data()
    while True:
        display.show_menu()
        choice = display.ask_choice()
        if choice == "0":
            display.show_message("Goodbye.")
            return
        action = MENU_ACTIONS.get(choice)
        if action is None:
            display.show_message("Invalid choice. Please enter a number from the menu.")
            continue
        action(data)


if __name__ == "__main__":
    main()
