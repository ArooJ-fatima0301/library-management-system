"""Storage: the contract for saving data, and the ways of keeping it.

The Library depends on the Storage interface, not on JSON. Any class that
follows the contract can be used in its place (for example JsonStorage for
the real program, InMemoryStorage for tests).
"""
import json
import os
from abc import ABC, abstractmethod

from models.book import Book
from models.loan import Loan
from models.member import member_from_dict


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
        self._data_dir = data_dir

    def _path(self, file_name):
        return os.path.join(self._data_dir, file_name)

    def _read_list(self, file_name):
        try:
            with open(self._path(file_name)) as file:
                return json.load(file)
        except FileNotFoundError:
            return []

    def _write_list(self, file_name, items):
        with open(self._path(file_name), "w") as file:
            json.dump(items, file, indent=2)

    def load(self):
        books = [Book.from_dict(item) for item in self._read_list("books.json")]
        members = [member_from_dict(item) for item in self._read_list("members.json")]
        loans = [Loan.from_dict(item) for item in self._read_list("loans.json")]
        return books, members, loans

    def save(self, books, members, loans):
        os.makedirs(self._data_dir, exist_ok=True)
        self._write_list("books.json", [book.to_dict() for book in books])
        self._write_list("members.json", [member.to_dict() for member in members])
        self._write_list("loans.json", [loan.to_dict() for loan in loans])


class InMemoryStorage(Storage):
    """Snapshot records in memory and reconstruct independent objects on load."""

    def __init__(self, books=None, members=None, loans=None):
        self.save(books or [], members or [], loans or [])

    def load(self):
        books = [Book.from_dict(item) for item in self._books]
        members = [member_from_dict(item) for item in self._members]
        loans = [Loan.from_dict(item) for item in self._loans]
        return books, members, loans

    def save(self, books, members, loans):
        self._books = [book.to_dict() for book in books]
        self._members = [member.to_dict() for member in members]
        self._loans = [loan.to_dict() for loan in loans]
