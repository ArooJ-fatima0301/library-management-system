"""Storage: the only module that reads and writes the JSON data files."""
import json
import os

from settings import DATA_DIR

FILE_NAMES = {
    "books": "books.json",
    "members": "members.json",
    "loans": "loans.json",
}


def _path(name):
    return os.path.join(DATA_DIR, FILE_NAMES[name])


def _read_list(name):
    try:
        with open(_path(name)) as file:
            return json.load(file)
    except FileNotFoundError:
        return []


def load_data():
    """Return {'books': [...], 'members': [...], 'loans': [...]}."""
    return {name: _read_list(name) for name in FILE_NAMES}


def save_data(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    for name in FILE_NAMES:
        with open(_path(name), "w") as file:
            json.dump(data[name], file, indent=2)
