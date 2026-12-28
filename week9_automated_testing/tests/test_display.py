from unittest.mock import Mock

import pytest

import display


def test_book_loan_and_overdue_formatting(book, loan):
    assert book.title in display.format_book(book)
    assert "available: 2 of 2" in display.format_book(book)
    assert "on loan" in display.format_loan(loan)
    text = display.format_overdue_entry({"loan": loan, "days_late": 2, "fine": 20})
    assert "days late: 2" in text and "fine: Rs. 20" in text
    loan.close(loan.due_date, 0)
    assert "returned 2026-01-15" in display.format_loan(loan)


@pytest.mark.parametrize("ask, args, answers, expected, warning", [
    (display.ask_text, ("Name",), [" ", " Name "], "Name", "empty"),
    (display.ask_positive_int, ("Copies",), ["²", "1001", "٢"], 2, "limit"),
    (display.ask_member_type, (), ["other", " STAFF "], "staff", "student"),
    (display.ask_isbn, (), ["bad", "0-8044-2957-x"], "080442957X", "ASCII"),
])
def test_retry_until_valid(monkeypatch, capsys, ask, args, answers, expected, warning):
    prompt = Mock(side_effect=answers)
    monkeypatch.setattr("builtins.input", prompt)
    assert ask(*args) == expected
    assert prompt.call_count == len(answers)
    assert warning in capsys.readouterr().out


def test_raw_and_optional_input(monkeypatch):
    monkeypatch.setattr("builtins.input", Mock(side_effect=[" old-x ", " ", " New "]))
    assert display.ask_raw_text("ISBN") == " old-x "
    assert display.ask_optional_text("Title", "Old") == "Old"
    assert display.ask_optional_text("Title", "Old") == "New"
