import pytest

import validation
from models.book import Book


def test_final_copy_and_return_boundaries(book):
    assert book.available_copies == book.total_copies == 2
    assert book.take_copy() and book.take_copy()
    assert not book.is_available()
    assert not book.take_copy()
    assert book.available_copies == 0
    assert book.return_copy() and book.return_copy()
    assert not book.return_copy()
    assert book.copies_on_loan() == 0


@pytest.mark.parametrize("field, value", [
    ("isbn", ""), ("title", " "), ("author", None), ("category", ""),
    ("total_copies", 0), ("total_copies", True), ("total_copies", 1001),
    ("available_copies", -1), ("available_copies", 3), ("available_copies", False),
])
def test_invalid_book(book, field, value):
    data = book.to_dict()
    data[field] = value
    with pytest.raises(ValueError):
        Book(**data)


def test_inventory_preserves_borrowed_count(book):
    book.take_copy()
    assert book.set_total_copies(4)
    assert book.available_copies == 3
    assert book.set_total_copies(1)
    assert book.available_copies == 0
    before = book.to_dict()
    assert not book.set_total_copies(0)
    assert book.to_dict() == before


def test_legacy_record_above_configured_limit(book, monkeypatch):
    monkeypatch.setattr(validation, "MAX_COPIES", 1)
    record = dict(book.to_dict(), isbn="legacy", total_copies=5)
    with pytest.raises(ValueError):
        Book(**record)
    restored = Book.from_dict(record)
    assert restored.to_dict() == record
    assert restored.set_total_copies(5)
    assert restored.set_total_copies(4)
    assert not restored.set_total_copies(5)
    assert not restored.set_total_copies(2)
    assert restored.copies_on_loan() == 3


def test_metadata_and_serialization(book):
    book.update_details("Python", "A", "Languages")
    assert book.matches("python")
    copy = Book.from_dict(book.to_dict())
    assert copy.to_dict() == book.to_dict()
    copy.title = "Other"
    assert book.title == "Python"
    with pytest.raises(ValueError):
        book.author = " "


@pytest.mark.parametrize("field", ["isbn", "total_copies", "available_copies"])
def test_protected_inventory(book, field):
    with pytest.raises(AttributeError):
        setattr(book, field, 99)
