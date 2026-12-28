"""Settings: where the data lives and the library's borrowing rules.

Limits, loan periods and the fine rate are read from data/settings.json,
so the library can change its policy without touching the code.
"""
import json
import os

from exceptions import ConfigurationError

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")

VALID_ISBN_LENGTHS = (10, 13)

DEFAULT_SETTINGS = {
    "daily_fine_rate": 10,
    "max_copies_per_book": 1000,
    "student": {"max_books": 3, "loan_days": 14},
    "staff": {"max_books": 5, "loan_days": 30},
}


def _check_number(name, value, minimum):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}.")


def _read_settings():
    try:
        file = open(SETTINGS_FILE, encoding="utf-8")
    except FileNotFoundError:
        return {}
    with file:
        try:
            return json.load(file)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise
        except ValueError as error:
            raise ConfigurationError(f"Cannot decode data/settings.json: {error}") from error


def _merge_settings(saved):
    if not isinstance(saved, dict):
        raise TypeError("Settings must be a JSON object.")
    settings = {**DEFAULT_SETTINGS, **saved}
    for member_type in ("student", "staff"):
        if not isinstance(saved.get(member_type, {}), dict):
            raise TypeError(f"{member_type} policy must be a JSON object.")
        settings[member_type] = {
            **DEFAULT_SETTINGS[member_type],
            **saved.get(member_type, {}),
        }
        for field in ("max_books", "loan_days"):
            _check_number(f"{member_type}.{field}", settings[member_type][field], 1)
    _check_number("daily_fine_rate", settings["daily_fine_rate"], 0)
    _check_number("max_copies_per_book", settings["max_copies_per_book"], 1)
    return settings


def load_settings():
    """Only an absent file or omitted keys should activate the defaults."""
    try:
        saved = _read_settings()
    except UnicodeDecodeError as error:
        raise ConfigurationError("data/settings.json must be UTF-8.") from error
    except json.JSONDecodeError as error:
        raise ConfigurationError(f"Invalid JSON in data/settings.json: {error}") from error
    except OSError as error:
        raise ConfigurationError(f"Cannot read data/settings.json: {error}") from error

    try:
        return _merge_settings(saved)
    except (TypeError, ValueError) as error:
        raise ConfigurationError(f"Invalid policy in data/settings.json: {error}") from error


SETTINGS = load_settings()
MAX_COPIES = SETTINGS["max_copies_per_book"]
DAILY_FINE_RATE = SETTINGS["daily_fine_rate"]
BORROWING_RULES = {
    "student": SETTINGS["student"],
    "staff": SETTINGS["staff"],
}
