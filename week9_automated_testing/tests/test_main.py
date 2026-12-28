import runpy
import sys
from datetime import timedelta
from pathlib import Path
from unittest.mock import Mock

import pytest

import exceptions
import main
import storage
from library import Library
from models.book import Book
from models.loan import Loan
from models.member import Member, StaffMember, StudentMember


ISBN = "9780132350884"


@pytest.fixture(autouse=True)
def isolated_session(monkeypatch, tmp_path, fixed_date):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main, "date", Mock(today=Mock(return_value=fixed_date)))


def session(monkeypatch, backend, answers):
    monkeypatch.setattr(main, "JsonStorage", lambda path: backend)
    monkeypatch.setattr("builtins.input", Mock(side_effect=answers))
    return main.main()


def test_imported_models_and_exception_hierarchy():
    assert storage.Book is Book and storage.Loan is Loan and storage.Member is Member
    assert StudentMember.__bases__ == StaffMember.__bases__ == (Member,)
    for cls in (exceptions.ConfigurationError, exceptions.BookNotAvailableError, exceptions.StorageError):
        assert cls.__bases__ == (Exception,)
    for cls in (exceptions.StorageLoadError, exceptions.StorageSaveError):
        assert cls.__bases__ == (exceptions.StorageError,)


MUTATIONS = [
    (["1", "080442957X", "T", "A", "C", "2"], "Book added."),
    (["2", ISBN], "Book removed."),
    (["3", "new", "N", "C", "staff"], "Member registered."),
    (["4", "s"], "Member deactivated."),
    (["5", "s", ISBN], "Book issued."),
    (["6", "s", ISBN], "Book returned."),
    (["11", ISBN, "Edited", "", "", "3"], "Book updated."),
    (["12", "s", "Simon", ""], "Member updated."),
]


@pytest.mark.parametrize("answers, message", MUTATIONS)
@pytest.mark.parametrize("failed", [False, True], ids=["saved", "save-failed"])
def test_mutation_session(monkeypatch, capsys, populated_storage, fixed_date, answers, message, failed):
    backend = populated_storage
    if answers[0] == "6":
        assert Library(backend).issue_book("s", ISBN, fixed_date)[0]
        backend.save.reset_mock()
    if failed:
        backend.save.side_effect = PermissionError("locked")

    status = session(monkeypatch, backend, [*answers, "0"])
    output = capsys.readouterr().out

    backend.save.assert_called_once()
    if failed:
        assert status == 1
        assert "Save failed" in output and "inconsistent" in output
        assert message not in output and "Goodbye" not in output
        assert output.count("0. Exit") == 1
        if answers[0] == "5":
            # Live changes may precede a failed save.
            assert len(backend.save.call_args.args[2]) == 1
            assert not backend.load()[2]
    else:
        assert status == 0 and message in output and "Goodbye" in output
        assert [[x.to_dict() for x in group] for group in backend.load()] == [
            [x.to_dict() for x in group] for group in backend.save.call_args.args]


def test_reports_invalid_selection_and_exit(monkeypatch, capsys, populated_storage, fixed_date):
    service = Library(populated_storage)
    service.issue_book("s", ISBN, fixed_date - timedelta(days=16))
    populated_storage.save.reset_mock()
    status = session(monkeypatch, populated_storage, ["?", "7", "", "8", "s", "9", "10", "0"])
    output = capsys.readouterr().out
    assert status == 0 and "Invalid choice" in output and "Goodbye" in output
    assert "Clean Code" in output and output.count("Loan 1 |") == 3
    assert "days late: 2" in output and "fine: Rs. 20" in output
    populated_storage.save.assert_not_called()


def test_availability_and_unknown_book_keep_menu_usable(monkeypatch, capsys, populated_storage, fixed_date):
    service = Library(populated_storage)
    service.update_book(ISBN, "Last copy", "A", "C", 1)
    service.issue_book("s", ISBN, fixed_date)
    populated_storage.save.reset_mock()
    answers = ["5", "t", ISBN, "5", "t", "missing", "7", "", "0"]
    assert session(monkeypatch, populated_storage, answers) == 0
    output = capsys.readouterr().out
    assert "No copy of this book is available." in output
    assert "Member or book not found." in output and "Last copy" in output
    populated_storage.save.assert_not_called()


@pytest.mark.parametrize("prefix", [[], ["5", "s"]])
@pytest.mark.parametrize("error, status", [(EOFError, 0), (KeyboardInterrupt, 130)])
def test_input_termination(monkeypatch, capsys, populated_storage, prefix, error, status):
    assert session(monkeypatch, populated_storage, [*prefix, error()]) == status
    assert "Closing" in capsys.readouterr().out
    populated_storage.save.assert_not_called()


@pytest.mark.parametrize("failure", [AssertionError, AttributeError, RuntimeError, SystemExit])
def test_unexpected_failure_propagates(monkeypatch, populated_storage, failure):
    populated_storage.save.side_effect = failure()
    with pytest.raises(failure):
        session(monkeypatch, populated_storage, ["5", "s", ISBN])


def test_interrupt_while_loading(monkeypatch, capsys, populated_storage):
    monkeypatch.setattr(populated_storage, "load", Mock(side_effect=KeyboardInterrupt))
    assert session(monkeypatch, populated_storage, []) == 130
    assert "0. Exit" not in capsys.readouterr().out
    populated_storage.save.assert_not_called()


@pytest.mark.parametrize("stage", ["prepare", "books.json", "members.json", "loans.json"])
def test_interrupted_persistence(monkeypatch, capsys, json_storage, stage):
    original = storage.json.dump

    def interrupt(items, stream, **options):
        if Path(stream.name).name == stage:
            raise KeyboardInterrupt
        original(items, stream, **options)

    if stage == "prepare":
        monkeypatch.setattr(storage.json, "dumps", Mock(side_effect=KeyboardInterrupt))
    else:
        monkeypatch.setattr(storage.json, "dump", interrupt)
    save = Mock(wraps=json_storage.save)
    monkeypatch.setattr(json_storage, "save", save)
    assert session(monkeypatch, json_storage, [*MUTATIONS[0][0], "0"]) == 130
    output = capsys.readouterr().out
    assert "Save failed" in output and "inconsistent" in output
    assert "Input interrupted" not in output and "Book added." not in output
    assert output.count("0. Exit") == 1
    save.assert_called_once()


@pytest.mark.parametrize("mode, expected", [("malformed", 1), ("interrupt", 130)])
def test_configuration_startup(monkeypatch, tmp_path, capsys, mode, expected):
    raw = b"{"
    run_invalid_config(monkeypatch, tmp_path, capsys, raw, expected, mode == "interrupt")


def run_invalid_config(monkeypatch, tmp_path, capsys, raw, status, interrupted=False):
    # Run the real entry point with a fresh settings import and a temporary data path.
    path = tmp_path / "settings.json"
    path.write_bytes(raw)
    source = Path(main.__file__).parent

    def read_config(filename, *args, **kwargs):
        assert Path(filename).name == "settings.json"
        if interrupted:
            raise KeyboardInterrupt
        return path.open(*args, **kwargs)

    monkeypatch.delitem(sys.modules, "settings")
    monkeypatch.setattr("builtins.open", read_config)
    with pytest.raises(SystemExit) as caught:
        runpy.run_path(str(source / "main.py"), run_name="__main__")
    assert caught.value.code == status
    output = capsys.readouterr().out
    assert "0. Exit" not in output
    assert ("interrupted" if interrupted else "settings.json") in output
    assert path.read_bytes() == raw and list(tmp_path.iterdir()) == [path]


def test_oversized_configuration_stops_startup(monkeypatch, tmp_path, capsys, oversized_integer):
    raw = ('{"daily_fine_rate":' + oversized_integer + '}').encode()
    run_invalid_config(monkeypatch, tmp_path, capsys, raw, 1)


def test_invalid_records_stop_startup(tmp_path, capsys, oversized_integer):
    path = tmp_path / "books.json"
    raw = ("[" + oversized_integer + "]").encode()
    path.write_bytes(raw)
    assert main.main() == 1
    output = capsys.readouterr().out
    assert "books.json" in output and "0. Exit" not in output
    assert path.read_bytes() == raw and list(tmp_path.iterdir()) == [path]
