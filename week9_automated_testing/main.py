"""Main: connects the display and the Library, and chooses the storage.

Startup diagnostics can precede the configuration-dependent display module.
"""
from datetime import date

from exceptions import (BookNotAvailableError, ConfigurationError,
                        StorageLoadError, StorageSaveError)

# Load settings before importing the modules that consume them.
try:
    from settings import DATA_DIR
except ConfigurationError as error:
    if __name__ != "__main__":
        raise
    print(f"Cannot start the library: {error}")
    raise SystemExit(1) from error
except KeyboardInterrupt as error:
    if __name__ != "__main__":
        raise
    print("Configuration loading interrupted. Closing the application.")
    raise SystemExit(130) from error

import display
from library import Library
from storage import JsonStorage


def show_result(result):
    """Show the message of a (success, message) result. The Library saves by itself."""
    _success, message = result
    display.show_message(message)


def handle_add_book(library):
    isbn = display.ask_isbn()
    title = display.ask_text("Title: ")
    author = display.ask_text("Author: ")
    category = display.ask_text("Category: ")
    copies = display.ask_positive_int("Number of copies: ")
    result = library.add_book(isbn, title, author, category, copies)
    show_result(result)


def handle_edit_book(library):
    isbn = display.ask_raw_text("ISBN of the book to edit: ")
    book = library.get_book(isbn)
    if book is None:
        display.show_message("Book not found.")
        return
    title = display.ask_optional_text("Title", book.title)
    author = display.ask_optional_text("Author", book.author)
    category = display.ask_optional_text("Category", book.category)
    copies = display.ask_positive_int(
        f"Total copies (currently {book.total_copies}): ", book.total_copies
    )
    result = library.update_book(isbn, title, author, category, copies)
    show_result(result)


def handle_remove_book(library):
    isbn = display.ask_raw_text("ISBN of the book to remove: ")
    result = library.remove_book(isbn)
    show_result(result)


def handle_register_member(library):
    member_id = display.ask_text("Member ID: ")
    name = display.ask_text("Name: ")
    contact = display.ask_text("Contact: ")
    member_type = display.ask_member_type()
    result = library.register_member(member_id, name, contact, member_type)
    show_result(result)


def handle_edit_member(library):
    member_id = display.ask_text("Member ID to edit: ")
    member = library.get_member(member_id)
    if member is None:
        display.show_message("Member not found.")
        return
    name = display.ask_optional_text("Name", member.name)
    contact = display.ask_optional_text("Contact", member.contact)
    result = library.update_member(member_id, name, contact)
    show_result(result)


def handle_deactivate_member(library):
    member_id = display.ask_text("Member ID to deactivate: ")
    result = library.deactivate_member(member_id)
    show_result(result)


def handle_issue_book(library):
    member_id = display.ask_text("Member ID: ")
    isbn = display.ask_raw_text("Book ISBN: ")
    today = date.today()
    try:
        result = library.issue_book(member_id, isbn, today)
    except BookNotAvailableError as error:
        display.show_message(str(error))
    else:
        show_result(result)


def handle_return_book(library):
    member_id = display.ask_text("Member ID: ")
    isbn = display.ask_raw_text("Book ISBN: ")
    result = library.return_book(member_id, isbn, date.today())
    show_result(result)


def handle_search_books(library):
    keyword = display.ask_raw_text("Search (title, author, category or ISBN): ")
    display.show_books(library.search_books(keyword))


def handle_member_loans(library):
    member_id = display.ask_text("Member ID: ")
    loans = library.member_loans(member_id)
    display.show_loans(loans, "No loans found for this member.")


def handle_issued_report(library):
    loans = library.open_loans()
    display.show_loans(loans, "No books are currently issued.")


def handle_overdue_report(library):
    report = library.overdue_report(date.today())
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


def run_menu(library):
    while True:
        display.show_menu()
        choice = display.ask_choice()
        if choice == "0":
            display.show_message("Goodbye.")
            return 0
        action = MENU_ACTIONS.get(choice)
        if action is None:
            display.show_message("Invalid choice. Please enter a number from the menu.")
            continue
        action(library)


def main():
    """Exit 0 on normal completion or EOF, 1 on failure, 130 on interruption."""
    try:
        library = Library(JsonStorage(DATA_DIR))
    except StorageLoadError as error:
        display.show_message(f"Cannot start the library: {error}")
        return 1
    except KeyboardInterrupt:
        display.show_message("Record loading interrupted. Closing the application.")
        return 130

    try:
        return run_menu(library)
    except StorageSaveError as error:
        display.show_message(f"Save failed: {error}")
        display.show_message("Live or stored records may be inconsistent. "
                             "Closing the session. Check the files before restarting.")
        return 130 if isinstance(error.__cause__, KeyboardInterrupt) else 1
    except EOFError:
        display.show_message("Input ended. Closing the application.")
        return 0
    except KeyboardInterrupt:
        display.show_message("Input interrupted. Closing the application.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
