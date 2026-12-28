import json

import pytest

import settings
from exceptions import ConfigurationError


def test_oversized_configuration_integer(settings_path, oversized_integer):
    raw = '{"daily_fine_rate":' + oversized_integer + '}'
    settings_path.write_text(raw, encoding="utf-8")
    with pytest.raises(ConfigurationError) as caught:
        settings.load_settings()
    assert type(caught.value.__cause__) is ValueError
    assert "settings.json" in str(caught.value)
    assert settings_path.read_text(encoding="utf-8") == raw


@pytest.mark.parametrize("raw", [None, "{}"])
def test_missing_or_empty_defaults(settings_path, raw):
    if raw is not None:
        settings_path.write_text(raw, encoding="utf-8")
    result = settings.load_settings()
    assert result == settings.DEFAULT_SETTINGS
    result["student"]["max_books"] = 99
    assert settings.DEFAULT_SETTINGS["student"]["max_books"] == 3
    assert settings.load_settings()["student"]["max_books"] == 3
    assert settings_path.exists() is (raw is not None)


def test_partial_policies_and_unknown_keys(settings_path):
    policy = {"daily_fine_rate": 0, "future": "é", "student": {"loan_days": 7},
              "staff": {"max_books": 8, "future": True}}
    settings_path.write_text(json.dumps(policy, ensure_ascii=False), encoding="utf-8")
    result = settings.load_settings()
    assert result["daily_fine_rate"] == 0 and result["future"] == "é"
    assert result["student"] == {"max_books": 3, "loan_days": 7}
    assert result["staff"] == {"max_books": 8, "loan_days": 30, "future": True}


@pytest.mark.parametrize("policy, cause", [
    ([], TypeError), ({"student": None}, TypeError), ({"staff": []}, TypeError),
    ({"daily_fine_rate": -1}, ValueError), ({"daily_fine_rate": True}, ValueError),
    ({"max_copies_per_book": 0}, ValueError), ({"student": {"loan_days": 0}}, ValueError),
    ({"staff": {"max_books": False}}, ValueError),
])
def test_invalid_policy_preserved(settings_path, policy, cause):
    raw = json.dumps(policy)
    settings_path.write_text(raw, encoding="utf-8")
    with pytest.raises(ConfigurationError, match="Invalid policy") as caught:
        settings.load_settings()
    assert type(caught.value.__cause__) is cause
    assert settings_path.read_text(encoding="utf-8") == raw


@pytest.mark.parametrize("raw, cause, message", [
    (b"{", json.JSONDecodeError, "Invalid JSON"), (bytes([255]), UnicodeDecodeError, "UTF-8"),
])
def test_bad_settings_bytes(settings_path, raw, cause, message):
    settings_path.write_bytes(raw)
    with pytest.raises(ConfigurationError, match=message) as caught:
        settings.load_settings()
    assert type(caught.value.__cause__) is cause
    assert settings_path.read_bytes() == raw


@pytest.mark.parametrize("failure", [PermissionError, IsADirectoryError])
def test_inaccessible_settings(monkeypatch, settings_path, failure):
    def deny(*args, **kwargs):
        raise failure("denied")

    monkeypatch.setattr(settings, "open", deny, raising=False)
    with pytest.raises(ConfigurationError, match="Cannot read") as caught:
        settings.load_settings()
    assert type(caught.value.__cause__) is failure
