"""Fresh Week 9 objects and isolated persistence paths."""
import sys
from datetime import date, timedelta
from importlib import import_module
from pathlib import Path
from unittest.mock import Mock

import pytest


ROOT = Path(__file__).resolve().parents[1]
for name in ("exceptions", "settings", "validation", "fines", "models",
             "models.book", "models.member", "models.loan", "storage",
             "library", "display", "main"):
    module = import_module(name)
    path = ROOT.joinpath(*name.split("."))
    expected = path / "__init__.py" if name == "models" else path.with_suffix(".py")
    if Path(module.__file__).resolve() != expected:
        raise pytest.UsageError(f"Expected {expected}, imported {module.__file__}")

import library
import settings
import storage
from models.book import Book
from models.loan import Loan
from models.member import StaffMember, StudentMember


@pytest.fixture
def fixed_date():
    return date(2026, 1, 1)


@pytest.fixture
def book():
    return Book("9780132350884", "Clean Code", "Martin", "Software", 2)


@pytest.fixture
def student():
    return StudentMember("s", "Sam", "123")


@pytest.fixture
def staff():
    return StaffMember("t", "Taylor", "456")


@pytest.fixture
def loan(book, student, fixed_date):
    return Loan(1, student.member_id, book.isbn, fixed_date, fixed_date + timedelta(days=14))


@pytest.fixture
def memory_storage():
    return storage.InMemoryStorage()


@pytest.fixture
def empty_library(memory_storage):
    return library.Library(memory_storage)


@pytest.fixture
def populated_storage(book, student, staff):
    backend = storage.InMemoryStorage([book], [student, staff])
    backend.save = Mock(wraps=backend.save)
    return backend


@pytest.fixture
def populated_library(populated_storage):
    return library.Library(populated_storage)


@pytest.fixture
def settings_path(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "SETTINGS_FILE", path)
    return path


@pytest.fixture
def json_storage(tmp_path):
    return storage.JsonStorage(tmp_path)


@pytest.fixture
def oversized_integer():
    if not hasattr(sys, "set_int_max_str_digits"):
        pytest.skip("This Python has no configurable integer conversion limit")
    previous = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        yield "9" * 5000
    finally:
        sys.set_int_max_str_digits(previous)
