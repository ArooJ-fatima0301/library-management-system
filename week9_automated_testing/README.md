# Library Management System — Week 9: Automated Testing with pytest

| Academic detail | Value |
|---|---|
| Course | Software Construction and Development |
| Project | Library Management System |
| Student | Arooj Fatima |
| Registration number | BSSE-S24-091 |
| University | Superior University, Lahore |
| Milestone | Week 9 — Automated Testing |

**Implementation result** — 244 of 244 collected pytest items passed in the primary run. The suite also reproduced a JSON decoding defect before the correction and verified both affected readers afterward.

## Contents

1. [Project overview](#project-overview)
2. [Week 9 objectives](#week-9-objectives)
3. [Previous milestone foundation](#previous-milestone-foundation)
4. [Why automated testing is necessary](#why-automated-testing-is-necessary)
5. [Week 8 versus Week 9 comparison](#week-8-versus-week-9-comparison)
6. [Instructor lecture concepts and implementation mapping](#instructor-lecture-concepts-and-implementation-mapping)
7. [Application features and business rules](#application-features-and-business-rules)
8. [Complete directory structure](#complete-directory-structure)
9. [Application and testing architecture](#application-and-testing-architecture)
10. [Development environment and dependencies](#development-environment-and-dependencies)
11. [Installation and application execution](#installation-and-application-execution)
12. [Pytest configuration and test discovery](#pytest-configuration-and-test-discovery)
13. [Permanent test module responsibilities](#permanent-test-module-responsibilities)
14. [Shared fixtures and test isolation](#shared-fixtures-and-test-isolation)
15. [Arrange-Act-Assert](#arrange-act-assert)
16. [Normal, invalid and boundary test cases](#normal,-invalid-and-boundary-test-cases)
17. [Parameterized testing](#parameterized-testing)
18. [Exception testing with pytest.raises](#exception-testing-with-pytestraises)
19. [Instructor laboratory demonstrations](#instructor-laboratory-demonstrations)
20. [Regression-driven W9-01 correction](#regression-driven-w9-01-correction)
21. [Temporary JSON integration testing](#temporary-json-integration-testing)
22. [Controlled persistence failure testing](#controlled-persistence-failure-testing)
23. [Application-boundary and menu testing](#application-boundary-and-menu-testing)
24. [Complete pytest execution commands](#complete-pytest-execution-commands)
25. [Actual permanent test results](#actual-permanent-test-results)
26. [Historical regression verification](#historical-regression-verification)
27. [Architecture and workspace preservation](#architecture-and-workspace-preservation)
28. [Known limitations and deferred requirements](#known-limitations-and-deferred-requirements)
29. [Academic viva questions and answers](#academic-viva-questions-and-answers)
30. [Conclusion](#conclusion)

## Project overview

The Library Management System is an offline terminal application for a single librarian. It maintains a catalogue, membership and loan history in JSON. Week 9 adds a permanent pytest suite that can check a change from the input prompt through to the saved records.

A useful example is the last available copy. The suite checks the number of copies, the member's loan, the due date and the save count. It then checks what happens when another member requests that title.

## Week 9 objectives

- Write discoverable tests with meaningful names, independent state and repeatable dates.
- Exercise normal operations, invalid inputs and boundaries through public interfaces.
- Distinguish returned business decisions from raised exceptions and verify both.
- Combine fast in-memory tests with temporary JSON integration tests and controlled terminal sessions.
- Reproduce a defect, verify its correction and run the complete suite before committing changes.

## Previous milestone foundation

Weeks 1–3 established a working procedural system, cohesive functions and readable guard clauses. Week 4 separated presentation, business logic and persistence. Week 5 encapsulated book, member and loan state. Week 6 introduced member policies and interchangeable storage. Week 7 added defensive checks. Week 8 established exception boundaries and controlled shutdown.

The published Week 8 milestone is the starting point for this independent copy. A caller can already supply storage and dates, so the tests can control both without redesigning the service.

## Why automated testing is necessary

A success message alone cannot show whether an issue created two loans, saved twice or calculated the wrong deadline. A manual demonstration can also miss a rejected operation that changed inventory. Automated tests compare the observable result and the resulting state under repeatable conditions.

For example, two books may have the same normalized ISBN but different historical spellings. A regression test protects exact lookup and verifies that ambiguous requests leave the collection unchanged.

## Week 8 versus Week 9 comparison

| Area | Week 8 | Week 9 |
|---|---|---|
| Verification | Isolated implementation harnesses | Ten permanent test modules plus historical reruns |
| Discovery | Harness-specific execution | Local `pytest.ini` and import checks |
| Preparation | Individual harness setup | Shared function-scoped fixtures |
| JSON integers beyond the interpreter limit | A raw `ValueError` could escape | W9-01 translates the failure in both readers |
| Production design | Service, domain models and injected storage | Same design and public interfaces |

W9-01 is the only production correction. The remaining additions support development and automated testing.

## Instructor lecture concepts and implementation mapping

| Lecture concept | Application in this milestone |
|---|---|
| Naming and discovery | `test_*.py` modules and descriptive `test_*` functions |
| Arrange–Act–Assert | Four issuing demonstrations separate preparation, action and checks |
| Reusable fixtures | Fresh books, members, loans, dates and storage |
| Parameterization | Multiple values exercise one rule with separate outcomes |
| Boundary testing | Final copy, borrowing limits, calendar overflow and decimal length |
| Expected exceptions | `pytest.raises` checks type, message or original cause |
| Regression testing | W9-01 and earlier ISBN, inventory and persistence scenarios |
| Integration testing | Temporary JSON files and controlled command-line sessions |
| Complete-suite verification | Normal execution followed by supplementary checks |

## Application features and business rules

| Option | Menu operation |
|---:|---|
| 1 | Add book |
| 2 | Remove book |
| 3 | Register member |
| 4 | Deactivate member |
| 5 | Issue book |
| 6 | Return book |
| 7 | Search books |
| 8 | Member loan history |
| 9 | Report: issued books |
| 10 | Report: overdue loans |
| 11 | Edit book |
| 12 | Edit member |
| 0 | Exit |

The policies in [data/settings.json](data/settings.json) are loaded at startup. Restart after changing them.

| Member | Maximum active loans | Days per loan |
|---|---:|---:|
| Student | 3 | 14 |
| Staff | 5 | 30 |

- The default overdue fine is **Rs. 10 per late day**. Returning on or before the deadline costs zero. Completed loans retain their recorded fines.
- New inventory is limited to **1,000 copies per book** by default. Historical totals above the limit may remain or decrease. A new total must cover all borrowed copies.
- New ISBNs use 10 or 13 ASCII characters with digits throughout, except that an ISBN-10 may end in X. Normalization removes spaces and hyphens and uppercases letters. Existing identifiers resolve by exact spelling first, then by a unique normalized match. Ambiguous alternatives are rejected. Loans retain the stored spelling.
- Eligibility checks identity, active membership, available stock, borrowing capacity and duplicate active loans in that order. The enquiry returns `(allowed, reason, book, loan_days)` without saving. Actual issuing raises `BookNotAvailableError` at the no-copy condition.
- A book with an open loan cannot be removed. Open loans need existing books and members, unique active member–ISBN pairs and matching inventory. Completed history can outlive catalogue entries.
- Search checks title, author, category and ISBN without regard to case. A blank query lists all books. Explicit checks reject invalid quantities, Boolean substitutes for integers and inconsistent dates.

## Complete directory structure

```text
week9_automated_testing/
├── .gitignore
├── README.md
├── requirements-dev.txt
├── pytest.ini
├── display.py
├── exceptions.py
├── fines.py
├── library.py
├── main.py
├── settings.py
├── storage.py
├── validation.py
├── data/
│   └── settings.json
├── models/
│   ├── __init__.py
│   ├── book.py
│   ├── loan.py
│   └── member.py
└── tests/
    ├── conftest.py
    ├── test_validation.py
    ├── test_fines.py
    ├── test_book.py
    ├── test_member.py
    ├── test_loan.py
    ├── test_library.py
    ├── test_settings.py
    ├── test_storage.py
    ├── test_display.py
    └── test_main.py
```

These are the 28 milestone files. The running application can generate `data/books.json`, `data/members.json` and `data/loans.json`. The [ignore rules](.gitignore) exclude those records, bytecode, pytest caches and temporary artifacts. The settings file is retained.

## Application and testing architecture

### Application dependencies

Arrows show direct application imports. The model package initializer has no outgoing imports.

```mermaid
flowchart TD
    book["models.book"]
    member["models.member"]
    loan["models.loan"]
    init["models.__init__"]
    main --> display
    main --> library
    main --> storage
    main --> settings
    main --> exceptions
    display --> validation
    library --> book
    library --> member
    library --> loan
    library --> fines
    library --> validation
    library --> storage
    library --> exceptions
    storage --> book
    storage --> member
    storage --> loan
    storage --> exceptions
    loan --> fines
    loan --> validation
    book --> validation
    member --> validation
    member --> settings
    fines --> settings
    fines --> validation
    validation --> settings
    settings --> exceptions
```

[main.py](main.py) selects the backend and dispatches terminal commands. [display.py](display.py) handles prompts and formatting. [Library](library.py) coordinates domain objects, validation, dates and fines. It imports state checks from [storage.py](storage.py) and uses an injected object with callable `load` and `save` methods. `JsonStorage` works with files. `InMemoryStorage` saves independent snapshots. Both implement `Storage`.

[exceptions.py](exceptions.py) has no application dependencies. `BookNotAvailableError`, `ConfigurationError` and `StorageError` inherit from `Exception`. `StorageLoadError` and `StorageSaveError` specialize `StorageError` so callers can distinguish a failed startup from a failed save.

### Testing dependencies

```mermaid
flowchart TD
    Config["pytest.ini"] --> Runner["pytest discovery"]
    Runner --> Tests["10 test modules"]
    Fixtures["conftest.py fixtures and origin checks"] --> Tests
    Tests --> Models["Models, validation and fines"]
    Tests --> Service["Library operations"]
    Tests --> CLI["Display and main sessions"]
    Tests --> Files["Settings and JSON storage tests"]
    Service --> Memory["InMemoryStorage"]
    CLI --> Controlled["Fixed dates, simulated input and captured output"]
    Files --> Temp["tmp_path files"]
    Files --> Faults["Controlled I/O failures"]
```

Tests call the application. Production modules use only the standard library and local application code. A unit test can call a calculation directly. An integration test can save a complete state, reload it and compare the reconstructed objects.

## Development environment and dependencies

| Component | Verified implementation environment |
|---|---|
| Operating system | Windows 64-bit |
| Python | 3.15.2 |
| pytest | 9.2.0 |
| pip | 26.3.1 |
| Active virtual environment | None |
| Additional installations during implementation | None |
| Coverage tooling | None detected |

The application targets Python 3.10 or later. Only Python 3.15.2 was tested. Python 3.10–3.14 remain unverified. The sole declared development dependency in [requirements-dev.txt](requirements-dev.txt) is

```text
pytest>=9.0,<10
```

## Installation and application execution

From the repository root in Windows PowerShell, enter this milestone.

```powershell
Set-Location .\week9_automated_testing
```

To use the live application, run the following command. Successful changes can write records under the module-relative `data` directory.

```powershell
py main.py
```

For development, install the declared dependency only if a compatible pytest is missing.

```powershell
py -m pip install -r requirements-dev.txt
```

The tests run independently of an interactive application session.

## Pytest configuration and test discovery

[pytest.ini](pytest.ini) contains the following configuration.

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_functions = test_*
pythonpath = .
```

| Setting | Effect |
|---|---|
| `testpaths` | Start default collection in `tests/` |
| `python_files` | Discover files matching `test_*.py` |
| `python_functions` | Discover functions matching `test_*` |
| `pythonpath` | Add the milestone directory to the import path |

Run pytest from the Week 9 directory in a fresh process. The repository root and earlier weeks contain modules with repeated names. Mixing implementations can load the wrong service or create incompatible model classes.

The following code blocks labeled with Python source locations are contiguous excerpts. Surrounding lines are omitted. The import check stops collection with a clear error if a resolved file falls outside its expected location.

[tests/conftest.py, line 11](tests/conftest.py#L11)

```python
ROOT = Path(__file__).resolve().parents[1]
for name in ("exceptions", "settings", "validation", "fines", "models",
             "models.book", "models.member", "models.loan", "storage",
             "library", "display", "main"):
    module = import_module(name)
    path = ROOT.joinpath(*name.split("."))
    expected = path / "__init__.py" if name == "models" else path.with_suffix(".py")
    if Path(module.__file__).resolve() != expected:
        raise pytest.UsageError(f"Expected {expected}, imported {module.__file__}")
```

A separate test checks the model identities used by storage, member inheritance and the exception hierarchy.

## Permanent test module responsibilities

| Test module | Collected items | Responsibility |
|---|---:|---|
| [test_validation.py](tests/test_validation.py) | 41 | Text, quantities, ISBN formats, date types and record fields |
| [test_fines.py](tests/test_fines.py) | 17 | Calendar arithmetic, late days, rates and overflow |
| [test_book.py](tests/test_book.py) | 17 | Construction, inventory transitions, protected fields and legacy stock |
| [test_member.py](tests/test_member.py) | 16 | Member factories, polymorphic policies and protected identity |
| [test_loan.py](tests/test_loan.py) | 24 | Chronology, single closing, protected history and stored fines |
| [test_library.py](tests/test_library.py) | 42 | Catalogue, membership, borrowing, returns, reports and rejection safety |
| [test_settings.py](tests/test_settings.py) | 16 | Missing, partial, malformed and oversized configuration |
| [test_storage.py](tests/test_storage.py) | 29 | State consistency, snapshot isolation, JSON round trips and failures |
| [test_display.py](tests/test_display.py) | 6 | Formatting, retry, normalization and preservation of raw text |
| [test_main.py](tests/test_main.py) | 36 | Menu sessions, model identity, exception hierarchy and exit behavior |
| **Total** | **244** | **Ten modules** |

Each parameter set contributes a separate collected item. One function definition can therefore account for several items.

## Shared fixtures and test isolation

[tests/conftest.py](tests/conftest.py) provides twelve shared fixtures. Each test receives fresh mutable state. Within a test, dependent fixtures use the same requested objects.

| Fixture | Purpose |
|---|---|
| `fixed_date` | Set 1 January 2026 as a repeatable starting date |
| `book` | Supply a two-copy book |
| `student` | Supply an active student with ID s |
| `staff` | Supply an active staff member with ID t |
| `loan` | Create an open student loan due fourteen days later |
| `memory_storage` | Start with independent empty collections |
| `empty_library` | Inject the empty backend into the service |
| `populated_storage` | Save an initial book and members and observe later saves |
| `populated_library` | Load the populated backend into a fresh service |
| `settings_path` | Redirect the configuration reader to a temporary path |
| `json_storage` | Construct a JSON backend rooted in `tmp_path` |
| `oversized_integer` | Supply a large JSON token and restore the integer limit after use |

[tests/conftest.py, line 29](tests/conftest.py#L29)

```python
@pytest.fixture
def fixed_date():
    return date(2026, 1, 1)


@pytest.fixture
def book():
    return Book("9780132350884", "Clean Code", "Martin", "Software", 2)
```

[tests/conftest.py, line 64](tests/conftest.py#L64)

```python
@pytest.fixture
def populated_storage(book, student, staff):
    backend = storage.InMemoryStorage([book], [student, staff])
    backend.save = Mock(wraps=backend.save)
    return backend


@pytest.fixture
def populated_library(populated_storage):
    return library.Library(populated_storage)
```

`Mock(wraps=backend.save)` counts calls while still running the real save. Tests combining a loan and book take a copy first or use the issue operation to maintain consistent stock. A fixture's changes cannot carry over through a shared library instance.

The module-local `isolated_session` fixture applies automatically to application-boundary tests.

[tests/test_main.py, line 21](tests/test_main.py#L21)

```python
@pytest.fixture(autouse=True)
def isolated_session(monkeypatch, tmp_path, fixed_date):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main, "date", Mock(today=Mock(return_value=fixed_date)))
```

The reverse module-order run gives additional evidence of independence. It covers one alternative ordering and cannot establish independence under every possible order.

## Arrange-Act-Assert

**Arrange** a known state, **act** once on the behavior under study, then **assert** the result and side effects. In this case the member exists but the requested ISBN does not.

[tests/test_library.py, line 59](tests/test_library.py#L59)

```python
def test_issue_unknown_book_returns_safe_rejection(populated_storage, fixed_date):
    # Arrange
    service = Library(populated_storage)
    before = snapshot(service)

    # Act
    result = service.issue_book("s", "unknown", fixed_date)

    # Assert
    assert result == (False, "Member or book not found.")
    assert not service.loans
    assert snapshot(service) == before
    populated_storage.save.assert_not_called()
```

`snapshot` serializes each item in the three public collections. Copying the lists alone would leave references to mutable objects and could hide an unwanted change. The final assertion checks that the rejected request never reached persistence.

## Normal, invalid and boundary test cases

The date calculation is easiest to understand at the point where the rule changes. Returning a day early or exactly on the deadline incurs no charge. One day later the member owes Rs. 10.

[tests/test_fines.py, line 8](tests/test_fines.py#L8)

```python
@pytest.mark.parametrize("offset, days", [(-2, 0), (0, 0), (1, 1), (5, 5)])
def test_return_relative_to_deadline(fixed_date, offset, days):
    returned = fixed_date + timedelta(days=offset)
    assert fines.calculate_days_late(fixed_date, returned) == days
    assert fines.is_overdue(fixed_date, returned) is (days > 0)
    assert fines.calculate_fine(days) == 10 * days
```

An invalid value can look like a number. Python allows Booleans in many integer operations, but the inventory requires an actual positive integer.

[tests/test_validation.py, line 8](tests/test_validation.py#L8)

```python
@pytest.mark.parametrize("value, valid", [
    (1, True), (0, False), (-1, False), (True, False), (False, False),
    (1.5, False), ("2", False), (None, False),
])
def test_quantity_requires_positive_integer(value, valid):
    assert v.is_valid_quantity(value) is valid
```

The input helper accepts Unicode decimal digits, rejects superscript digits and limits conversion to 640 digits. Parsing and stock policy are separate decisions. For example, `1001` is valid numeric input but exceeds the default new inventory limit.

## Parameterized testing

`pytest.mark.parametrize` runs a shared rule for named sets of input and expected output. Here the last two rows represent the same number with different lengths. That isolates the length boundary from the value of the number.

[tests/test_validation.py, line 16](tests/test_validation.py#L16)

```python
@pytest.mark.parametrize("text, expected", [
    (" 42 ", 42), ("٢", 2), ("²", None), ("", None), ("abc", None),
    ("0", None), ("-2", None), ("1.0", None), (2, None),
    pytest.param("0" * 639 + "1", 1, id="640-digits"),
    pytest.param("0" * 640 + "1", None, id="641-digits"),
])
def test_decimal_input(text, expected):
    assert v.parse_positive_int(text) == expected
```

The identifiers `640-digits` and `641-digits` make failures readable without printing hundreds of leading zeroes. Other tests use the same technique for borrowing limits, member classes, invalid dates and persistence failures.

## Exception testing with pytest.raises

A known book with no available copies reaches the custom exception branch during issuing. The test first creates a valid borrowing relationship so that an inconsistent fixture cannot cause an unrelated failure.

[tests/test_library.py, line 40](tests/test_library.py#L40)

```python
def test_issue_unavailable_book_raises_book_not_available_error(populated_storage, fixed_date):
    # Arrange
    service = Library(populated_storage)
    assert service.update_book(ISBN, "Title", "A", "C", 1)[0]
    assert service.issue_book("s", ISBN, fixed_date)[0]
    before = snapshot(service)
    saves = populated_storage.save.call_count

    # Act
    with pytest.raises(BookNotAvailableError) as caught:
        service.issue_book("t", ISBN, fixed_date)

    # Assert
    assert str(caught.value) == "No copy of this book is available."
    assert service.get_book(ISBN).available_copies == 0
    assert snapshot(service) == before
    assert populated_storage.save.call_count == saves
```

`pytest.raises` fails if the expected exception does not occur. Inspecting `caught.value` checks the actual message. The final assertions verify that the unsuccessful second issue left both inventory and loan history untouched and made no additional save.

## Instructor laboratory demonstrations

All four demonstrations are in [test_library.py](tests/test_library.py). Each row describes one independent test.

| Test | Arrange | Act | Assert |
|---|---|---|---|
| `test_issue_book_creates_loan_and_reduces_available_copies` | Active student and two copies | Issue on 1 January 2026 | One open loan due 15 January, one available copy, one save and matching reloaded state |
| `test_issue_unavailable_book_raises_book_not_available_error` | A student holds the only copy | Staff request it | `BookNotAvailableError`, meaningful message, unchanged state and save count |
| `test_issue_unknown_book_returns_safe_rejection` | Registered student and absent ISBN | Request the missing book | Ordinary unsuccessful result, no loan, no change and no save |
| `test_issue_book_succeeds_when_another_copy_is_available` | One of two copies already borrowed | A second member requests the title | Success, two borrowers, zero available copies, a 30-day staff deadline and two saves across the two issues |

The unknown-book guard runs before the availability check. It returns a safe decision because there is no resolved book to inspect. A loan against a title alone cannot establish that all copies are out.

[tests/test_library.py, line 23](tests/test_library.py#L23)

```python
def test_issue_book_creates_loan_and_reduces_available_copies(populated_storage, fixed_date):
    # Arrange
    service = Library(populated_storage)

    # Act
    success, message = service.issue_book("s", ISBN, fixed_date)

    # Assert
    assert success and "2026-01-15" in message
    loan, = service.open_loans()
    assert (loan.member_id, loan.isbn, loan.issue_date) == ("s", ISBN, fixed_date)
    assert loan.due_date == fixed_date + timedelta(days=14)
    assert service.get_book(ISBN).available_copies == 1
    populated_storage.save.assert_called_once()
    assert snapshot(Library(populated_storage)) == snapshot(service)
```

The four tests ran separately during implementation. **4 passed in 0.25 seconds**, exit status 0.

## Regression-driven W9-01 correction

### Reproducing the defect

A JSON integer can exceed Python's configured conversion limit before application policy validation begins. Both readers handled JSON syntax errors, but the decoder raised a plain `ValueError` for this input. It escaped the startup diagnostics. The 640-digit interactive quantity guard does not run when reading JSON.

Two permanent tests wrote actual temporary JSON documents with a 5,000-digit token. They required the application exception, the original cause, the affected filename and unchanged input.

[tests/test_settings.py, line 9](tests/test_settings.py#L9)

```python
def test_oversized_configuration_integer(settings_path, oversized_integer):
    raw = '{"daily_fine_rate":' + oversized_integer + '}'
    settings_path.write_text(raw, encoding="utf-8")
    with pytest.raises(ConfigurationError) as caught:
        settings.load_settings()
    assert type(caught.value.__cause__) is ValueError
    assert "settings.json" in str(caught.value)
    assert settings_path.read_text(encoding="utf-8") == raw
```

[tests/test_storage.py, line 11](tests/test_storage.py#L11)

```python
def test_oversized_record_integer(json_storage, tmp_path, oversized_integer):
    path = tmp_path / "books.json"
    raw = '[{"total_copies":' + oversized_integer + '}]'
    path.write_text(raw, encoding="utf-8")
    with pytest.raises(StorageLoadError) as caught:
        json_storage.load()
    assert type(caught.value.__cause__) is ValueError
    assert "books.json" in str(caught.value)
    assert path.read_text(encoding="utf-8") == raw
```

The fixture temporarily sets the interpreter limit to 640 digits. `finally` restores the previous value even when a test fails. On a runtime without the configurable limit API, tests requesting this fixture skip with a reason. The application does not change the interpreter limit.

[tests/conftest.py, line 88](tests/conftest.py#L88)

```python
@pytest.fixture
def oversized_integer():
    if not hasattr(sys, "set_int_max_str_digits"):
        pytest.skip("This Python has no configurable integer conversion limit")
    previous = sys.get_int_max_str_digits()
    try:
        sys.set_int_max_str_digits(640)
        yield "9" * 5000
    finally:
        sys.set_int_max_str_digits(previous)
```

### RED

Before the correction, both tests raised this decoder diagnostic during the targeted run.

```text
ValueError: Exceeds the limit (640 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
```

```text
2 failed in 0.55s
Exit status: 1
```

### Correction

Each reader previously returned `json.load(file)` directly inside `with file`. These are the two replacement blocks, including the existing context manager.

[settings.py, line 35](settings.py#L35)

```python
    with file:
        try:
            return json.load(file)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise
        except ValueError as error:
            raise ConfigurationError(f"Cannot decode data/settings.json: {error}") from error
```

[storage.py, line 116](storage.py#L116)

```python
        with file:
            try:
                return json.load(file)
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise
            except ValueError as error:
                raise StorageLoadError(f"Cannot decode {file_name}: {error}") from error
```

Both `UnicodeDecodeError` and `json.JSONDecodeError` are subclasses of `ValueError`. Re-raising them first retains the existing encoding and syntax diagnostics. Other decoding-time value errors become `ConfigurationError` or `StorageLoadError`. The `from error` clause preserves the original cause for diagnosis. File opening, policy checks and record reconstruction remain outside these narrow handlers.

The change added five net lines per reader, ten in total. Regression-driven development here describes W9-01 specifically.

### GREEN

The same two tests passed without weakened assertions. Separate startup tests also check that invalid inputs stop the session before the menu.

```text
2 passed in 0.09s
Exit status: 0
```

```mermaid
flowchart LR
    R["RED: two raw ValueError failures"] --> C["Translate at the two JSON readers"]
    C --> G["GREEN: same two tests pass"]
    G --> S["Complete normal suite: 244 passed"]
```

## Temporary JSON integration testing

Pytest supplies a different temporary directory for each requesting test. The configuration fixture redirects the settings path. The storage fixture passes the directory to the real JSON backend.

[tests/conftest.py, line 76](tests/conftest.py#L76)

```python
@pytest.fixture
def settings_path(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "SETTINGS_FILE", path)
    return path


@pytest.fixture
def json_storage(tmp_path):
    return storage.JsonStorage(tmp_path)
```

The round trip below starts without record files. Taking a copy keeps availability consistent with the open loan. The reloaded values match the originals while belonging to different objects.

[tests/test_storage.py, line 44](tests/test_storage.py#L44)

```python
def test_physical_json_round_trip(json_storage, tmp_path, book, student, loan):
    assert json_storage.load() == ([], [], [])
    book.title = "Café"
    book.take_copy()
    json_storage.save([book], [student], [loan])
    assert {p.name for p in tmp_path.iterdir()} == {"books.json", "members.json", "loans.json"}
    for group, expected in zip(json_storage.load(), (book, student, loan)):
        actual, = group
        assert actual is not expected and actual.to_dict() == expected.to_dict()
```

The tests also cover missing and partial settings, nested policy merging, unknown keys, malformed JSON, invalid UTF-8 and oversized integers. Reconstruction tests exercise duplicate identifiers, invalid dates and member classifications, duplicate active loans, missing references and inconsistent inventory. Completed loans may retain history after a catalogue entry disappears. Invalid-input tests compare bytes or text to detect accidental overwrites.

**Selected execution** — 33 passed, 48 deselected in 1.18 seconds. This selection includes physical temporary files, deliberately missing files and controlled startup cases. Actual application records remained untouched.

## Controlled persistence failure testing

Tests simulate failures without filling a disk or changing operating system permissions. They inject errors during serialization preparation, directory creation, reading, opening, writing and closing. The collection tests select each of `books.json`, `members.json` and `loans.json` in turn. They verify the original exception cause and ensure no subsequent collection is attempted.

[tests/test_storage.py, line 102](tests/test_storage.py#L102)

```python
def test_preparation_failure_precedes_writes(json_storage, tmp_path, monkeypatch):
    error = TypeError("cannot serialize")
    monkeypatch.setattr(storage.json, "dumps", Mock(side_effect=error))
    with pytest.raises(StorageSaveError, match="prepare") as caught:
        json_storage.save([], [], [])
    assert caught.value.__cause__ is error
    assert not list(tmp_path.iterdir())
```

This example forces preparation to fail before the first write. An independent snapshot test checks that an invalid in-memory replacement leaves the previous snapshot readable. Application tests interrupt preparation and each collection write to verify the warning and exit status.

**Selected execution** — 24 passed, 41 deselected in 1.00 seconds. This group also exercises failed saves through the mutating menu handlers.

## Application-boundary and menu testing

[Display tests](tests/test_display.py) supply repeatable input using `monkeypatch`. The `capsys` fixture captures the printed explanation. The test checks that the prompt retries and returns the correct normalized value.

[tests/test_display.py, line 18](tests/test_display.py#L18)

```python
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
```

[Session tests](tests/test_main.py) exercise all twelve commands, invalid selections and exit. Search and the three history or report commands run without saving. After an unavailable request, the caller displays an explanation and accepts the next choice.

| Mutating command | Successful persistence | Failed persistence |
|---|---|---|
| 1 Add book | Passed | Passed |
| 2 Remove book | Passed | Passed |
| 3 Register member | Passed | Passed |
| 4 Deactivate member | Passed | Passed |
| 5 Issue book | Passed | Passed |
| 6 Return book | Passed | Passed |
| 11 Edit book | Passed | Passed |
| 12 Edit member | Passed | Passed |

Each operation makes exactly one save attempt. Successful sessions show the operation result and allow normal exit. A failed save can follow a live mutation. The session warns that records may be inconsistent, suppresses the success message and ends without retrying or displaying another menu.

[tests/test_main.py, line 63](tests/test_main.py#L63)

```python

    status = session(monkeypatch, backend, [*answers, "0"])
    output = capsys.readouterr().out

    backend.save.assert_called_once()
    if failed:
        assert status == 1
        assert "Save failed" in output and "inconsistent" in output
        assert message not in output and "Goodbye" not in output
        assert output.count("0. Exit") == 1
```

| Session outcome | Status |
|---|---:|
| Normal exit or ordinary EOF during input | 0 |
| Recognized configuration, record-loading or save failure | 1 |
| Keyboard interruption during input, startup loading or saving | 130 |

Interrupted saving requires the persistence warning because earlier files may already have changed. Unexpected programming errors and intentional `SystemExit` remain visible.

## Complete pytest execution commands

Run each command in Windows PowerShell from `week9_automated_testing`. Each invocation starts a fresh interpreter. `-B` disables bytecode generation and `-p no:cacheprovider` disables pytest's cache. Temporary JSON tests still use `tmp_path`.

### Collection and primary suite

```powershell
py -B -m pytest -p no:cacheprovider --collect-only -q
py -B -m pytest -p no:cacheprovider -ra
```

### Individual module

```powershell
py -B -m pytest -p no:cacheprovider tests/test_library.py -v
```

### Four laboratory tests

Use the following single command to select exactly the four node IDs.

```powershell
py -B -m pytest -p no:cacheprovider -q `
    tests/test_library.py::test_issue_book_creates_loan_and_reduces_available_copies `
    tests/test_library.py::test_issue_unavailable_book_raises_book_not_available_error `
    tests/test_library.py::test_issue_unknown_book_returns_safe_rejection `
    tests/test_library.py::test_issue_book_succeeds_when_another_copy_is_available
```

### Two W9-01 regression tests

```powershell
py -B -m pytest -p no:cacheprovider -q `
    tests/test_settings.py::test_oversized_configuration_integer `
    tests/test_storage.py::test_oversized_record_integer
```

### Supplementary optimized run

```powershell
py -B -O -m pytest -p no:cacheprovider -ra
```

## Actual permanent test results

The figures here and in the examples above are recorded Week 9 implementation results. README preparation used static checks. The primary suite is the normal run.

| Execution | Outcome | Duration | Exit status |
|---|---|---:|---:|
| Discovery | 244 tests collected | 1.04 s | 0 |
| Complete normal suite | 244 passed | 5.45 s | 0 |
| Optimized suite | 244 passed, 1 warning | 4.56 s | 0 |
| Reverse module order | 244 passed | 3.68 s | 0 |
| `test_validation.py` alone | 41 passed | 0.44 s | 0 |
| `test_library.py` alone | 42 passed | 0.50 s | 0 |

| Mode | Collected | Passed | Failed | Errors | Skipped | Expected failures | Unexpected passes | Warnings |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Normal | 244 | 244 | 0 | 0 | 0 | 0 | 0 | 0 |
| Optimized | 244 | 244 | 0 | 0 | 0 | 0 | 0 | 1 |

**100% of collected permanent tests passed during normal execution.** That pass rate describes the selected behaviors. Source-line and branch coverage were not measured.

Under `-O`, pytest issued one `PytestConfigWarning` because the interpreter ignores ordinary assertions outside rewritten test modules or plugins. Required application validation uses explicit checks. The optimized and reverse-order runs repeat the same items. Selected runs overlap the complete suite and do not increase its unique item count.

## Historical regression verification

### Adapted harnesses rerun during Week 9 implementation

The historical source discovery helper targeted Week 9 and excluded `tests/` when enumerating application modules. This kept the twelve production modules separate from the eleven test-related Python files. Previously approved fixture and exception adaptations were retained. No business-behavior expectation was weakened.

| Suite | Result |
|---|---:|
| Original regression | 164/164 |
| Supplementary regression | 69/69 |
| Modularity | 25/26 |
| Additional Week 4 | 81/81 |
| Existing Week 5 | 67/67 |
| Focused Week 5 | 49/49 |
| Week 6-specific | 59/59 |
| Additional Week 6 | 53/53 |
| Total | 567/568 |

The sole unsuccessful expectation was automatic migration of combined historical JSON. It remains deferred and is excluded from the ordinary permanent suite.

| Other rerun group | Outcome |
|---|---|
| Week 7 focused | Normal 299/299 and optimized 299/299 |
| Eligibility and encapsulation | Independent eligibility 27/27 and protected attributes 18/18 |
| Week 8 exploratory | 52/52 |
| Week 8 focused | Harness A 77/77, B 29/29 and C 30/30, totaling 136/136 |
| Menu and compilation | 17/17 |
| Mutations | Successful handlers 8/8 and failed-save scenarios 8/8 |
| Successful persistence | 8 logical saves and 24 simulated collection writes |

### Earlier unchanged historical evidence

The original unchanged harnesses were not rerun in Week 9. Their earlier 568 fixed checks comprised 175 passes, four failed assertions, one interrupted check and 388 unreached checks. These figures describe earlier expectations and are separate from the Week 9 results. Historical checks and permanent pytest items overlap and must be reported separately.

## Architecture and workspace preservation

All 23 Python files compiled during implementation. The application contributes twelve modules. The other eleven comprise ten test modules and `conftest.py`. Physical application lines include comments and blank lines.

| Measurement | Week 8 | Week 9 |
|---|---:|---:|
| Application modules | 12 | 12 |
| Physical application lines | 1,300 | 1,310 |
| Module-level application functions | 60 | 60 |
| Application classes | 9 | 9 |
| Custom exception classes | 5 | 5 |
| Total application-source classes | 14 | 14 |
| Abstract application classes | 2 | 2 |
| Concrete application subclasses | 4 | 4 |
| Methods | 86 | 86 |
| Abstract methods | 4 | 4 |
| Abstract method implementations | 8 | 8 |
| Constructors | 6 | 6 |
| Property getters | 21 | 21 |
| Property setters | 3 | 3 |
| Read-only properties | 18 | 18 |
| Class methods | 2 | 2 |
| Static methods | 0 | 0 |
| Internal dependency edges | 26 | 26 |
| Internal assertions | 3 | 3 |
| Circular dependencies | 0 | 0 |
| Third-party runtime dependencies | 0 | 0 |
| Permanent pytest items | 0 | 244 |

The independent milestone added 28 files to the original 82, giving 110 workspace files outside Git metadata. All 82 originals were preserved. During implementation only `.gitignore`, `settings.py` and `storage.py` changed among the fifteen copies. This documentation step replaces the provisional Week 9 README. The production code remains independent of pytest.

## Known limitations and deferred requirements

- Passing the selected tests cannot establish exhaustive correctness. No line or branch coverage measurement was taken. Only Python 3.15.2 was exercised, with one expected warning under optimization.
- Automatic combined JSON migration remains deferred. ISBN checksum validation, a GUI, web and database integration, and later-week academic concepts are outside this milestone.
- Session termination limits further actions after a failed save. It provides no automatic rollback, atomic multi-file transaction, interrupted-save recovery, automatic backup or restoration. Concurrent-write protection is outside scope.
- Temporary files and simulated failures cannot establish physical disk durability or crash recovery.

## Academic viva questions and answers

| Question | Answer |
|---|---|
| What is automated testing? | Executable checks compare actual behavior with expected results and can be repeated after changes. |
| Why use pytest? | It discovers the tests, supplies fixtures and reports the failing input and assertion. |
| What is a fixture? | A reusable preparation step that provides data or resources such as a fresh library. |
| What is Arrange–Act–Assert? | Prepare a state, perform an operation and check its effects. |
| What is parameterization? | Run the same test with several input and expected-result combinations. |
| What is boundary testing? | Test where behavior changes, such as the final available copy or digits 640 and 641. |
| What is regression testing? | Repeat a check after a change to detect a returning defect or lost behavior. |
| What does `pytest.raises` do? | It checks that the enclosed action raises the expected exception type. |
| What does `monkeypatch` do? | It temporarily replaces a value or function, then restores it after the test. |
| What is `capsys`? | A fixture for reading captured standard output and error streams. |
| Why use `tmp_path`? | It lets the real JSON reader and writer work on disposable files away from live records. |
| Why keep tests independent? | An earlier issue, return or failed save must not determine the starting inventory for another test. |
| Why use fixed dates? | Due dates and fines remain repeatable regardless of the day the suite runs. |
| How are imports verified? | The fixture module compares each resolved module file with its expected Week 9 path. |
| What was W9-01? | A large JSON integer raised a raw conversion error before the application could explain the startup failure. |
| How was W9-01 reproduced and corrected? | Two temporary files contained 5,000-digit numbers under a 640-digit limit. Both readers now translate the decoder error and preserve the cause. |
| Why test unknown and unavailable books differently? | Missing identity returns a rejection. The availability exception requires a resolved book with no stock. |
| Why is pytest a development dependency? | Only the tests and their runner need it. The librarian can use the application without it. |
| How does pass rate differ from coverage? | Pass rate counts successful test items. Coverage measures which source lines or branches executed. |
| Why count normal and optimized runs once? | Both modes exercise the same collected items under different interpreter settings. |
| What happens after a failed save? | The application warns about possible inconsistency and ends the session without another attempt. |
| What are the main limitations? | The system uses separate JSON files without transactions or crash recovery. The evidence covers one interpreter and selected behaviors. |

## Conclusion

Week 9 turns the library's existing rules into repeatable examples. The issuing tests show why identity, stock, loan history and persistence must be checked together. W9-01 shows how two small failing tests can guide a focused correction. The complete suite then checks that the change preserves the behavior already established in earlier weeks.
