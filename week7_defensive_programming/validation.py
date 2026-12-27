"""Validation: small functions that check input. No printing, no files."""
from datetime import date, datetime

from settings import BORROWING_RULES, MAX_COPIES, VALID_ISBN_LENGTHS

MAX_QUANTITY_INPUT_DIGITS = 640  # Integer conversion safeguard, not a stock limit.


def is_non_empty(text):
    """Return True if the text has at least one visible character."""
    return isinstance(text, str) and bool(text.strip())


def require_text(field, value):
    if not is_non_empty(value):
        raise ValueError(f"{field} must be nonempty text.")


def require_record(data, kind, fields):
    if not isinstance(data, dict):
        raise TypeError(f"{kind} record must be a dictionary.")
    for field in fields:
        if field not in data:
            raise ValueError(f"Missing {kind} field: {field}")


def is_date(value):
    return isinstance(value, date) and not isinstance(value, datetime)


def is_nonnegative_int(value):
    return type(value) is int and value >= 0


def allowed_total(quantity, current=0):
    """Allow legacy totals above the limit to stay unchanged or decrease."""
    return is_valid_quantity(quantity) and quantity <= max(current, MAX_COPIES)


def normalize_isbn(isbn):
    """Remove separators and uppercase the ISBN, e.g. 0-8044-2957-x becomes 080442957X."""
    if not isinstance(isbn, str):
        return ""
    return isbn.replace("-", "").replace(" ", "").strip().upper()


def is_valid_isbn(isbn):
    """Check new ISBN format without checking the checksum."""
    if not isinstance(isbn, str):
        return False
    isbn = normalize_isbn(isbn)
    if len(isbn) not in VALID_ISBN_LENGTHS or not isbn.isascii():
        return False
    if len(isbn) == 10 and isbn.endswith("X"):
        return isbn[:9].isdigit()
    return isbn.isdigit()


def is_valid_member_type(member_type):
    return isinstance(member_type, str) and member_type in BORROWING_RULES


def parse_positive_int(text):
    """Return the number as an int, or None if it is not a positive whole number."""
    if not isinstance(text, str):
        return None
    text = text.strip()
    if not text.isdecimal() or len(text) > MAX_QUANTITY_INPUT_DIGITS:
        return None
    number = int(text)
    return number if number > 0 else None


def is_valid_quantity(quantity):
    """Only positive integers count as copies. Exclude Boolean values."""
    return type(quantity) is int and quantity > 0
