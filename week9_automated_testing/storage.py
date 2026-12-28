"""Storage: the contract for saving data, and the ways of keeping it.

The Library depends on the Storage interface, not on JSON. Any class that
follows the contract can be used in its place (for example JsonStorage for
the real program, InMemoryStorage for tests).
"""
import json
import os
from abc import ABC, abstractmethod

from exceptions import StorageLoadError, StorageSaveError
from models.book import Book
from models.loan import Loan
from models.member import Member, member_from_dict


def _unique_ids(items, field):
    identifiers = {getattr(item, field) for item in items}
    if len(identifiers) != len(items):
        raise ValueError(f"Duplicate {field}.")


def consistency_error(books, members, loans):
    """Use exact stored identifiers. Completed loans can outlive catalogue entries."""
    counts = {book.isbn: 0 for book in books}
    member_ids = {member.member_id for member in members}
    active = set()
    for loan in loans:
        if not loan.is_open():
            continue
        if loan.isbn not in counts or loan.member_id not in member_ids:
            return "Open loan references a missing book or member."
        key = (loan.member_id, loan.isbn)
        if key in active:
            return "Duplicate active loan."
        active.add(key)
        counts[loan.isbn] += 1
    for book in books:
        if counts[book.isbn] != book.copies_on_loan():
            return "Inventory does not match active loans."
    return None


def validate_state(state):
    """Check a complete domain state, including results from duck-typed storage."""
    if not isinstance(state, (tuple, list)) or len(state) != 3:
        raise TypeError("Expected books, members and loans.")
    books, members, loans = state
    for items, model, field in ((books, Book, "isbn"), (members, Member, "member_id"),
                                (loans, Loan, "loan_id")):
        if not isinstance(items, (list, tuple)) or not all(isinstance(x, model) for x in items):
            raise TypeError(f"Expected a collection of {model.__name__} objects.")
        _unique_ids(items, field)
    error = consistency_error(books, members, loans)
    if error:
        raise ValueError(error)


def _restore(books, members, loans):
    for name, items in (("books", books), ("members", members), ("loans", loans)):
        if not isinstance(items, list):
            raise TypeError(f"{name} must be a JSON array.")
    state = ([Book.from_dict(item) for item in books],
             [member_from_dict(item) for item in members],
             [Loan.from_dict(item) for item in loans])
    validate_state(state)
    return state


def _prepare(books, members, loans):
    validate_state((books, members, loans))
    snapshot = tuple([item.to_dict() for item in items] for items in (books, members, loans))
    # Validate serialized fields and JSON compatibility before replacing any collection.
    _restore(*snapshot)
    json.dumps(snapshot)
    return snapshot


def _prepare_save(books, members, loans):
    try:
        return _prepare(books, members, loans)
    except (TypeError, ValueError) as error:
        raise StorageSaveError(f"Cannot prepare library records: {error}") from error


class Storage(ABC):
    """The contract every storage must follow."""

    @abstractmethod
    def load(self):
        """Return fresh books, members and loans from the last saved state."""

    @abstractmethod
    def save(self, books, members, loans):
        """Save the current record values independently of later caller edits."""


class JsonStorage(Storage):
    """Keeps the data in books.json, members.json and loans.json."""

    def __init__(self, data_dir):
        if callable(getattr(data_dir, "__fspath__", None)):
            data_dir = data_dir.__fspath__()
        if not isinstance(data_dir, str) or not data_dir.strip() or "\x00" in data_dir:
            raise ValueError("Expected a nonempty data directory path.")
        self._data_dir = data_dir

    def _path(self, file_name):
        return os.path.join(self._data_dir, file_name)

    def _read_list(self, file_name):
        try:
            file = open(self._path(file_name), encoding="utf-8")
        except FileNotFoundError:
            return []
        with file:
            try:
                return json.load(file)
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise
            except ValueError as error:
                raise StorageLoadError(f"Cannot decode {file_name}: {error}") from error

    def _load_collection(self, file_name):
        try:
            return self._read_list(file_name)
        except UnicodeDecodeError as error:
            raise StorageLoadError(f"{file_name} must be UTF-8.") from error
        except json.JSONDecodeError as error:
            raise StorageLoadError(f"Invalid JSON in {file_name}: {error}") from error
        except OSError as error:
            raise StorageLoadError(f"Cannot read {file_name}: {error}") from error

    def _write_list(self, file_name, items):
        with open(self._path(file_name), "w", encoding="utf-8") as file:
            json.dump(items, file, indent=2)

    def load(self):
        books = self._load_collection("books.json")
        members = self._load_collection("members.json")
        loans = self._load_collection("loans.json")
        try:
            return _restore(books, members, loans)
        except (TypeError, ValueError) as error:
            raise StorageLoadError(f"Invalid library records: {error}") from error

    def save(self, books, members, loans):
        records = _prepare_save(books, members, loans)
        try:
            os.makedirs(self._data_dir, exist_ok=True)
        except OSError as error:
            raise StorageSaveError(f"Cannot create data directory: {error}") from error
        for name, items in zip(("books.json", "members.json", "loans.json"), records):
            try:
                self._write_list(name, items)
            except (OSError, TypeError, ValueError) as error:
                raise StorageSaveError(f"Cannot write {name}: {error}") from error


class InMemoryStorage(Storage):
    """Snapshot records in memory and reconstruct independent objects on load."""

    def __init__(self, books=(), members=(), loans=()):
        self._books, self._members, self._loans = _prepare(books, members, loans)

    def load(self):
        return _restore(self._books, self._members, self._loans)

    def save(self, books, members, loans):
        self._books, self._members, self._loans = _prepare_save(books, members, loans)
