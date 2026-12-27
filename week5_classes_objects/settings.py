"""Settings: where the data lives and the library's borrowing rules.

Limits, loan periods and the fine rate are read from data/settings.json,
so the library can change its policy without touching the code.
"""
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")

VALID_ISBN_LENGTHS = (10, 13)

DEFAULT_SETTINGS = {
    "daily_fine_rate": 10,
    "student": {"max_books": 3, "loan_days": 14},
    "staff": {"max_books": 5, "loan_days": 30},
}


def load_settings():
    """Apply saved overrides to fresh copies of the default borrowing policies."""
    try:
        with open(SETTINGS_FILE) as file:
            saved = json.load(file)
    except FileNotFoundError:
        saved = {}
    settings = {**DEFAULT_SETTINGS, **saved}
    for member_type in ("student", "staff"):
        settings[member_type] = {
            **DEFAULT_SETTINGS[member_type],
            **saved.get(member_type, {}),
        }
    return settings


SETTINGS = load_settings()
DAILY_FINE_RATE = SETTINGS["daily_fine_rate"]
BORROWING_RULES = {
    "student": SETTINGS["student"],
    "staff": SETTINGS["staff"],
}
