"""Storage: the only module that reads and writes the JSON data files."""
import json
import os

from library import Library
from models.book import Book
from models.loan import Loan
from models.member import Member
from settings import DATA_DIR


def _path(file_name):
    return os.path.join(DATA_DIR, file_name)


def _read_list(file_name):
    try:
        with open(_path(file_name)) as file:
            return json.load(file)
    except FileNotFoundError:
        return []


def _write_list(file_name, items):
    with open(_path(file_name), "w") as file:
        json.dump(items, file, indent=2)


def load_library():
    """Build a Library from the JSON files (empty lists if they do not exist yet)."""
    books = [Book.from_dict(item) for item in _read_list("books.json")]
    members = [Member.from_dict(item) for item in _read_list("members.json")]
    loans = [Loan.from_dict(item) for item in _read_list("loans.json")]
    return Library(books, members, loans)


def save_library(library):
    os.makedirs(DATA_DIR, exist_ok=True)
    _write_list("books.json", [book.to_dict() for book in library.books])
    _write_list("members.json", [member.to_dict() for member in library.members])
    _write_list("loans.json", [loan.to_dict() for loan in library.loans])
