import json
from unittest.mock import Mock

import pytest

import storage
from exceptions import StorageLoadError, StorageSaveError
from storage import InMemoryStorage, Storage


def test_oversized_record_integer(json_storage, tmp_path, oversized_integer):
    path = tmp_path / "books.json"
    raw = '[{"total_copies":' + oversized_integer + '}]'
    path.write_text(raw, encoding="utf-8")
    with pytest.raises(StorageLoadError) as caught:
        json_storage.load()
    assert type(caught.value.__cause__) is ValueError
    assert "books.json" in str(caught.value)
    assert path.read_text(encoding="utf-8") == raw


def test_abstract_and_empty_storage(memory_storage):
    with pytest.raises(TypeError):
        Storage()
    assert memory_storage.load() == ([], [], [])


def test_snapshot_isolation_and_failed_replacement(memory_storage, book, student):
    memory_storage.save([book], [student], [])
    original = book.title
    book.title = "Changed"
    loaded, members, _ = memory_storage.load()
    assert loaded[0].title == original
    members[0].deactivate()
    book.take_copy()
    with pytest.raises(StorageSaveError) as caught:
        memory_storage.save([book], [student], [])
    assert isinstance(caught.value.__cause__, ValueError)
    books, members, _ = memory_storage.load()
    assert books[0].title == original and books[0].available_copies == 2
    assert members[0].is_active


def test_physical_json_round_trip(json_storage, tmp_path, book, student, loan):
    assert json_storage.load() == ([], [], [])
    book.title = "Café"
    book.take_copy()
    json_storage.save([book], [student], [loan])
    assert {p.name for p in tmp_path.iterdir()} == {"books.json", "members.json", "loans.json"}
    for group, expected in zip(json_storage.load(), (book, student, loan)):
        actual, = group
        assert actual is not expected and actual.to_dict() == expected.to_dict()


@pytest.mark.parametrize("raw, cause, message", [
    (b"{", json.JSONDecodeError, "Invalid JSON"), (bytes([255]), UnicodeDecodeError, "UTF-8"),
    (b"{}", TypeError, "array"), (b"[{}]", ValueError, "Missing book"),
])
def test_invalid_external_records(json_storage, tmp_path, raw, cause, message):
    path = tmp_path / "books.json"
    path.write_bytes(raw)
    with pytest.raises(StorageLoadError, match=message) as caught:
        json_storage.load()
    assert type(caught.value.__cause__) is cause
    assert path.read_bytes() == raw


@pytest.mark.parametrize("problem, message", [
    ("books", "Duplicate isbn"), ("members", "Duplicate member_id"),
    ("loans", "Duplicate loan_id"), ("pair", "Duplicate active loan"),
    ("date", "isoformat"), ("type", "Unknown member type"),
    ("orphan", "missing book or member"), ("stock", "Inventory"),
])
def test_invalid_combined_records(json_storage, tmp_path, book, student, loan, problem, message):
    book.take_copy()
    records = {"books": [book.to_dict()], "members": [student.to_dict()], "loans": [loan.to_dict()]}
    if problem in records:
        records[problem] *= 2
    elif problem == "pair":
        records["loans"].append(dict(loan.to_dict(), loan_id=2))
    elif problem == "date":
        records["loans"][0]["due_date"] = "bad"
    elif problem == "type":
        records["members"][0]["type"] = "unknown"
    elif problem == "orphan":
        del records["members"]
    else:
        records["loans"] = []
    for name, rows in records.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(rows), encoding="utf-8")
    with pytest.raises(StorageLoadError, match=message) as caught:
        json_storage.load()
    assert isinstance(caught.value.__cause__, ValueError)


def test_completed_history_without_catalogue(json_storage, loan):
    loan.close(loan.due_date, 0)
    json_storage.save([], [], [loan])
    assert json_storage.load()[2][0].to_dict() == loan.to_dict()


def test_preparation_failure_precedes_writes(json_storage, tmp_path, monkeypatch):
    error = TypeError("cannot serialize")
    monkeypatch.setattr(storage.json, "dumps", Mock(side_effect=error))
    with pytest.raises(StorageSaveError, match="prepare") as caught:
        json_storage.save([], [], [])
    assert caught.value.__cause__ is error
    assert not list(tmp_path.iterdir())


def test_directory_failure(json_storage, monkeypatch):
    error = PermissionError("mkdir")
    monkeypatch.setattr(storage.os, "makedirs", Mock(side_effect=error))
    with pytest.raises(StorageSaveError, match="directory") as caught:
        json_storage.save([], [], [])
    assert caught.value.__cause__ is error


@pytest.mark.parametrize("stage", ["open", "write", "close"])
@pytest.mark.parametrize("target", ["books.json", "members.json", "loans.json"])
def test_collection_failure_stops_writes(json_storage, monkeypatch, stage, target):
    from pathlib import Path
    from unittest.mock import mock_open

    error = OSError("simulated failure")
    attempted = []

    def opening(path, mode, encoding):
        assert mode == "w" and encoding == "utf-8"
        attempted.append(Path(path).name)
        stream = mock_open()()
        if attempted[-1] == target:
            if stage == "open":
                raise error
            if stage == "write":
                stream.write.side_effect = error
            else:
                stream.__exit__.side_effect = error
        return stream

    monkeypatch.setattr(storage, "open", opening, raising=False)
    with pytest.raises(StorageSaveError, match=target) as caught:
        json_storage.save([], [], [])
    assert caught.value.__cause__ is error
    order = ["books.json", "members.json", "loans.json"]
    assert attempted == order[:order.index(target) + 1]


def test_read_failure(json_storage, monkeypatch):
    error = PermissionError("read")
    monkeypatch.setattr(storage, "open", Mock(side_effect=error), raising=False)
    with pytest.raises(StorageLoadError, match="books.json") as caught:
        json_storage.load()
    assert caught.value.__cause__ is error
