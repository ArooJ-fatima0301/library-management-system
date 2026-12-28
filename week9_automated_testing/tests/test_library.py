from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from exceptions import BookNotAvailableError
from library import Library
from models.book import Book
from models.loan import Loan
from storage import InMemoryStorage


ISBN = "9780132350884"
OTHER = "080442957X"


def snapshot(service):
    return [[item.to_dict() for item in group]
            for group in (service.books, service.members, service.loans)]


def test_issue_book_creates_loan_and_reduces_available_copies(populated_storage, fixed_date):
    # Arrange
    service = Library(populated_storage)

    # Act
    success, message = service.issue_book("s", ISBN, fixed_date)

    # Assert
    assert success and "2026-01-15" in message
    loan, = service.open_loans()
    assert (loan.member_id, loan.isbn, loan.issue_date) == ("s", ISBN, fixed_date)
    assert loan.due_date == fixed_date + timedelta(days=14)
    assert service.get_book(ISBN).available_copies == 1
    populated_storage.save.assert_called_once()
    assert snapshot(Library(populated_storage)) == snapshot(service)


def test_issue_unavailable_book_raises_book_not_available_error(populated_storage, fixed_date):
    # Arrange
    service = Library(populated_storage)
    assert service.update_book(ISBN, "Title", "A", "C", 1)[0]
    assert service.issue_book("s", ISBN, fixed_date)[0]
    before = snapshot(service)
    saves = populated_storage.save.call_count

    # Act
    with pytest.raises(BookNotAvailableError) as caught:
        service.issue_book("t", ISBN, fixed_date)

    # Assert
    assert str(caught.value) == "No copy of this book is available."
    assert service.get_book(ISBN).available_copies == 0
    assert snapshot(service) == before
    assert populated_storage.save.call_count == saves


def test_issue_unknown_book_returns_safe_rejection(populated_storage, fixed_date):
    # Arrange
    service = Library(populated_storage)
    before = snapshot(service)

    # Act
    result = service.issue_book("s", "unknown", fixed_date)

    # Assert
    assert result == (False, "Member or book not found.")
    assert not service.loans
    assert snapshot(service) == before
    populated_storage.save.assert_not_called()


def test_issue_book_succeeds_when_another_copy_is_available(populated_storage, fixed_date):
    # Arrange
    service = Library(populated_storage)
    assert service.issue_book("s", ISBN, fixed_date)[0]
    assert service.get_book(ISBN).available_copies == 1

    # Act
    success, _ = service.issue_book("t", ISBN, fixed_date)

    # Assert
    assert success
    assert {loan.member_id for loan in service.open_loans()} == {"s", "t"}
    assert service.find_open_loan("t", ISBN).due_date == fixed_date + timedelta(days=30)
    assert service.get_book(ISBN).available_copies == 0
    assert populated_storage.save.call_count == 2


def test_catalogue_and_membership_persist(empty_library, memory_storage):
    service = empty_library
    assert service.add_book("0-8044-2957-x", "T", "A", "C", 2)[0]
    assert service.update_book(OTHER, "Edited", "B", "D", 3)[0]
    for kind in ("student", "staff"):
        assert service.register_member(kind, "Name", "123", kind)[0]
    assert service.update_member("student", "Updated", "456")[0]
    assert service.deactivate_member("staff")[0]
    restored = Library(memory_storage)
    assert restored.get_member("student").name == "Updated"
    assert not restored.get_member("staff").is_active
    assert restored.get_book(OTHER).title == "Edited"
    assert restored.get_book(OTHER).total_copies == 3
    assert restored.remove_book(OTHER)[0]
    assert Library(memory_storage).books == []


@pytest.mark.parametrize("operation, args", [
    ("add_book", (OTHER, "T", "A", "C", 0)),
    ("add_book", (OTHER, "T", "A", "C", 1001)),
    ("add_book", (OTHER, "", "A", "C", 1)),
    ("add_book", ("legacy", "T", "A", "C", 1)),
    ("add_book", ("978-0132350884", "T", "A", "C", 1)),
    ("update_book", (ISBN, "", "A", "C", 1)),
    ("update_book", (ISBN, "T", "A", "C", True)),
    ("remove_book", ("unknown",)),
    ("register_member", ("s", "N", "1", "student")),
    ("register_member", ("new", "N", "1", "guest")),
    ("register_member", ("new", " ", "1", "student")),
    ("update_member", ("s", "", "1")),
    ("update_member", ("unknown", "N", "1")),
    ("deactivate_member", ("unknown",)),
    ("issue_book", ("unknown", ISBN, date(2026, 1, 1))),
    ("issue_book", ("s", ISBN, date.max)),
    ("issue_book", ("s", ISBN, None)),
])
def test_rejection_does_not_save(populated_library, populated_storage, operation, args):
    before = snapshot(populated_library)
    success, message = getattr(populated_library, operation)(*args)
    assert not success and message
    assert snapshot(populated_library) == before
    populated_storage.save.assert_not_called()


@pytest.mark.parametrize("keyword", ["", "  ", "CLEAN", "mart", "soft", "23508"])
def test_search_fields(populated_library, keyword):
    assert populated_library.search_books(keyword) == populated_library.books


@pytest.mark.parametrize("query, value", [("search_books", None), ("member_loans", " "), ("overdue_report", 1)])
def test_invalid_queries(populated_library, query, value):
    with pytest.raises(ValueError):
        getattr(populated_library, query)(value)


def test_list_views_are_in_independent_containers(populated_library, fixed_date):
    service = populated_library
    service.issue_book("s", ISBN, fixed_date)
    service.books.clear()
    service.members.clear()
    service.loans.clear()
    assert (len(service.books), len(service.members), len(service.loans)) == (1, 2, 1)


def test_exact_legacy_identity_and_ambiguous_return(book, student, fixed_date):
    variant = Book("978-0132350884", "Other", "A", "C", 1)
    legacy = Book("legacy", "Old", "A", "C", 1)
    backend = InMemoryStorage([book, variant, legacy], [student])
    backend.save = Mock(wraps=backend.save)
    service = Library(backend)
    assert service.get_book(ISBN).title == book.title
    assert service.get_book("legacy").title == "Old"
    assert service.issue_book("s", variant.isbn, fixed_date)[0]
    assert service.loans[0].isbn == variant.isbn
    ambiguous = "978 0132350884"
    before = snapshot(service)
    assert service.get_book(ambiguous) is None
    assert not service.issue_book("s", ambiguous, fixed_date)[0]
    assert not service.return_book("s", ambiguous, fixed_date)[0]
    assert snapshot(service) == before
    backend.save.assert_called_once()
    assert service.return_book("s", variant.isbn, fixed_date)[0]


def test_normalized_lookup_and_sparse_history(book, student, fixed_date):
    history = [Loan(i, "s", "old", fixed_date, fixed_date, fixed_date) for i in (2, 9)]
    service = Library(InMemoryStorage([book], [student], history))
    assert service.issue_book("s", "978-0132350884", fixed_date)[0]
    assert service.find_open_loan("s", ISBN).loan_id == 10


@pytest.mark.parametrize("member, limit", [("s", 3), ("t", 5)])
def test_limit_precedes_duplicate(populated_library, populated_storage, member, limit, fixed_date):
    service = populated_library
    for i in range(limit):
        code = str(1000000000 + i)
        assert service.add_book(code, "T", "A", "C", 2)[0]
        assert service.issue_book(member, code, fixed_date)[0]
    before = snapshot(service)
    saves = populated_storage.save.call_count
    for isbn in (ISBN, code):
        assert service.issue_book(member, isbn, fixed_date) == (False, "Borrowing limit reached.")
    assert snapshot(service) == before
    assert populated_storage.save.call_count == saves


def test_eligibility_and_rejection_order(populated_library, populated_storage, fixed_date):
    service = populated_library
    check = service.check_borrowing_eligibility
    assert check("s", ISBN) == (True, "", service.get_book(ISBN), 14)
    populated_storage.save.assert_not_called()
    service.issue_book("s", ISBN, fixed_date)
    before = snapshot(service)
    assert service.issue_book("s", ISBN, fixed_date) == (False, "Member already has this title.")
    assert not service.remove_book(ISBN)[0]
    assert snapshot(service) == before
    populated_storage.save.assert_called_once()
    service.issue_book("t", ISBN, fixed_date)
    assert not service.update_book(ISBN, "T", "A", "C", 1)[0]
    assert check("s", ISBN) == (False, "No copy of this book is available.", None, None)
    service.deactivate_member("s")
    before = snapshot(service)
    assert service.issue_book("s", ISBN, fixed_date) == (False, "Member is not active.")
    assert check("s", "missing")[1] == "Member or book not found."
    assert snapshot(service) == before
    assert populated_storage.save.call_count == 3


def test_refused_transition(populated_library, populated_storage, monkeypatch, fixed_date):
    before = snapshot(populated_library)
    monkeypatch.setattr(populated_library.get_book(ISBN), "take_copy", lambda: False)
    assert populated_library.issue_book("s", ISBN, fixed_date) == (
        False, "Could not take a copy. Check the inventory.")
    assert snapshot(populated_library) == before
    populated_storage.save.assert_not_called()


@pytest.mark.parametrize("offset, fine", [(-1, 0), (0, 0), (3, 30)])
def test_return_history_and_reports(populated_library, populated_storage, fixed_date, offset, fine):
    service = populated_library
    service.issue_book("s", ISBN, fixed_date)
    loan, = service.open_loans()
    returned = loan.due_date + timedelta(days=offset)
    report = [{"loan": loan, "days_late": offset, "fine": fine}] if fine else []
    assert service.overdue_report(returned) == report
    before = snapshot(service)
    assert not service.return_book("t", ISBN, returned)[0]
    assert not service.return_book("s", ISBN, fixed_date - timedelta(days=1))[0]
    assert snapshot(service) == before
    populated_storage.save.assert_called_once()
    assert service.return_book("s", ISBN, returned)[0]
    assert loan.fine == fine and loan.return_date == returned
    assert service.get_book(ISBN).available_copies == 2
    assert service.member_loans("s") == [loan]
    assert not service.open_loans() and not service.overdue_report(returned)
    before = snapshot(service)
    assert not service.return_book("s", ISBN, returned)[0]
    assert snapshot(service) == snapshot(Library(populated_storage)) == before
    assert populated_storage.save.call_count == 2


def test_duck_typed_backend_and_model_origins(book, student, loan):
    backend = SimpleNamespace(load=lambda: ([book], [student], []), save=Mock())
    service = Library(backend)
    assert type(service.get_book(ISBN)) is Book
    assert type(loan) is Loan
    assert service.get_member("s") is student
    with pytest.raises(TypeError):
        Library(SimpleNamespace(load=lambda: (["wrong"], [], []), save=Mock()))
    with pytest.raises(TypeError):
        Library(None)
