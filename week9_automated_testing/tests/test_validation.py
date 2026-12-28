from datetime import date, datetime

import pytest

import validation as v


@pytest.mark.parametrize("value, valid", [
    (1, True), (0, False), (-1, False), (True, False), (False, False),
    (1.5, False), ("2", False), (None, False),
])
def test_quantity_requires_positive_integer(value, valid):
    assert v.is_valid_quantity(value) is valid


@pytest.mark.parametrize("text, expected", [
    (" 42 ", 42), ("٢", 2), ("²", None), ("", None), ("abc", None),
    ("0", None), ("-2", None), ("1.0", None), (2, None),
    pytest.param("0" * 639 + "1", 1, id="640-digits"),
    pytest.param("0" * 640 + "1", None, id="641-digits"),
])
def test_decimal_input(text, expected):
    assert v.parse_positive_int(text) == expected


def test_parsing_and_inventory_limit_are_separate(monkeypatch):
    assert v.allowed_total(1000)
    assert v.parse_positive_int("1001") == 1001
    assert not v.allowed_total(1001)
    monkeypatch.setattr(v, "MAX_COPIES", 4)
    assert not v.allowed_total(5)
    assert v.allowed_total(5, current=6)
    assert not v.allowed_total(7, current=6)


@pytest.mark.parametrize("isbn", ["1234567890", "080442957X", "0-8044 2957-x", "9780132350884"])
def test_supported_isbn_formats(isbn):
    assert v.is_valid_isbn(isbn)


@pytest.mark.parametrize("isbn", [None, "", "123", "12345678X9", "123456789012X", "١234567890"])
def test_invalid_isbn(isbn):
    assert not v.is_valid_isbn(isbn)


def test_normalization_preserves_leading_zero():
    assert v.normalize_isbn(" 0-8044 2957-x ") == "080442957X"


@pytest.mark.parametrize("value", [None, "   ", 5])
def test_required_text(value):
    assert v.is_non_empty(" A ")
    assert not v.is_non_empty(value)
    with pytest.raises(ValueError, match="title"):
        v.require_text("title", value)


@pytest.mark.parametrize("record, error", [([], TypeError), ({}, ValueError)])
def test_required_fields(record, error):
    with pytest.raises(error):
        v.require_record(record, "book", ["isbn"])


def test_date_only():
    assert v.is_date(date(2024, 2, 29))
    assert not v.is_date(datetime(2024, 2, 29))
    assert not v.is_date("2024-02-29")


@pytest.mark.parametrize("kind, valid", [("student", True), ("staff", True), ("guest", False), (None, False)])
def test_member_classification(kind, valid):
    assert v.is_valid_member_type(kind) is valid
