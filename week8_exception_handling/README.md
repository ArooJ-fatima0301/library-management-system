# Library Management System | Week 8
**Exception and Error Handling** · Software Construction and Development · Superior University, Lahore

## Contents

1. [Project overview](#project-overview)
2. [Learning objectives](#learning-objectives)
3. [Project structure](#project-structure)
4. [Architecture and dependency direction](#architecture-and-dependency-direction)
5. [Custom exception hierarchy](#custom-exception-hierarchy)
6. [Raising and handling unavailable-book exceptions](#raising-and-handling-unavailable-book-exceptions)
7. [Instructor laboratory demonstrations](#instructor-laboratory-demonstrations)
8. [Configuration and startup exception handling](#configuration-and-startup-exception-handling)
9. [Storage loading and record validation](#storage-loading-and-record-validation)
10. [Storage saving and session safety](#storage-saving-and-session-safety)
11. [Terminal interruption and exit statuses](#terminal-interruption-and-exit-statuses)
12. [Exception chaining and context managers](#exception-chaining-and-context-managers)
13. [Defensive programming and previous functionality](#defensive-programming-and-previous-functionality)
14. [Business rules and application menu](#business-rules-and-application-menu)
15. [Running the application](#running-the-application)
16. [Week 8 implementation improvements](#week-8-implementation-improvements)
17. [Architecture statistics](#architecture-statistics)
18. [Verification results](#verification-results)
19. [Known limitations and deferred work](#known-limitations-and-deferred-work)
20. [Learning outcomes and milestone conclusion](#learning-outcomes-and-milestone-conclusion)

## Project overview

This offline terminal application helps one librarian manage a catalogue, register members, issue and return books, calculate overdue fines and review loans. It stores records in JSON.

Week 8 extends the approved **Week 7 Defensive Programming** baseline. Validation prevents invalid operations. Exception handling decides what to do when an operation cannot finish. For example, the librarian can continue after requesting an unavailable book. A failed save ends the session because the records may disagree.

## Learning objectives

An error is a problem such as malformed JSON or a broken assumption. An exception is a Python object that signals a condition and transfers control to a handler. A routine business decision can also be expressed by returning a result.

By tracing an issue request from the menu to storage, students can learn to:

- Raise a custom exception at the point where a condition is known and use inheritance to group related failures.
- Follow propagation up the call stack to the caller that can respond. Catch a specific type and use `else` for results returned normally.
- Translate low-level failures with `raise ... from ...` while retaining the original cause.
- Manage file lifetimes with `with` and choose whether to continue, stop startup or terminate a session.
- Keep unexpected programming defects visible for diagnosis.

## Project structure

The milestone contains 15 files. [exceptions.py](exceptions.py) is the only new module. Its five exception classes are counted separately from the nine application classes.

| File | Responsibility |
|---|---|
| [main.py](main.py) | Connect storage to the service, dispatch menu actions and control exit status |
| [display.py](display.py) | Prompt, retry invalid input and format output |
| [library.py](library.py) | Apply catalogue, membership and circulation rules through `Library` |
| [exceptions.py](exceptions.py) | Define the shared exception types |
| [validation.py](validation.py) | Check values and normalize identifiers |
| [settings.py](settings.py) | Locate data and load borrowing, inventory and fine policies |
| [fines.py](fines.py) | Calculate due dates and overdue charges |
| [storage.py](storage.py) | Validate combined state and provide `Storage`, `JsonStorage` and `InMemoryStorage` |
| [models/__init__.py](models/__init__.py) | Mark the models package |
| [models/book.py](models/book.py) | Manage `Book` inventory transitions |
| [models/member.py](models/member.py) | Define `Member`, `StudentMember` and `StaffMember` borrowing behavior |
| [models/loan.py](models/loan.py) | Maintain `Loan` dates, return state and fine |
| [data/settings.json](data/settings.json) | Supply the current policy values |
| [.gitignore](.gitignore) | Exclude generated records and local artifacts |
| [README.md](README.md) | Explain the milestone and its evidence |

## Architecture and dependency direction

Each arrow points from an importing module to a direct application dependency. The graph has 12 modules and 26 edges. The package initializer stands alone.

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

`main` chooses the backend. The presentation layer collects input and shows results. The service coordinates domain objects without terminal I/O. `Library` imports state checks from `storage` and depends on the injected `load` and `save` interface. Neither concrete backend is required by the service. A compatible duck-typed backend can also be supplied.

Validation uses configured limits. The independent `exceptions` module can be imported before settings are read, so even a startup failure has a known exception type.

## Custom exception hierarchy

Week 6 used inheritance to specialize members and storage. Here, inheritance lets a caller recognize a family of storage failures while keeping separate responses for loading and saving.

```mermaid
classDiagram
    Exception <|-- BookNotAvailableError
    Exception <|-- ConfigurationError
    Exception <|-- StorageError
    StorageError <|-- StorageLoadError
    StorageError <|-- StorageSaveError
```

The following Python blocks are contiguous excerpts. Surrounding code is omitted. The docstrings in [exceptions.py](exceptions.py) define each responsibility.

[exceptions.py, line 4](exceptions.py#L4)

```python
class BookNotAvailableError(Exception):
    """An issue request reached a book with no available copies."""


class ConfigurationError(Exception):
    """An existing settings file could not supply a valid policy."""


class StorageError(Exception):
    """A library persistence operation failed."""


class StorageLoadError(StorageError):
    """Stored records could not be read or reconstructed safely."""


class StorageSaveError(StorageError):
    """A save failed and the session must stop."""
```

## Raising and handling unavailable-book exceptions

An eligibility enquiry returns `(allowed, reason, book, loan_days)` without changing records, saving or prompting. Both paths use the same private evaluator. Only an actual issue request sets `issuing=True`. The availability branch raises before a copy is taken or a loan is added.

[library.py, line 195](library.py#L195)

```python
    def check_borrowing_eligibility(self, member_id, isbn):
        """Return permission, reason, resolved book and duration without issuing."""
        return self._evaluate_borrowing(member_id, isbn, issuing=False)

    def _evaluate_borrowing(self, member_id, isbn, *, issuing):
        member = self.get_member(member_id)
        book = self.get_book(isbn)
        if member is None or book is None:
            return False, "Member or book not found.", None, None
        if not member.is_active:
            return False, "Member is not active.", None, None
        if not book.is_available():
            reason = "No copy of this book is available."
            if issuing:
                raise BookNotAvailableError(reason)
            return False, reason, None, None
        if self._count_open_loans(member_id) >= member.max_books():
            return False, "Borrowing limit reached.", None, None
        if self.find_open_loan(member_id, book.isbn) is not None:
            return False, "Member already has this title.", None, None
        return True, "", book, member.loan_days()

    def issue_book(self, member_id, isbn, today):
        allowed, reason, book, loan_days = self._evaluate_borrowing(
            member_id, isbn, issuing=True
        )
        if not allowed:
            return False, reason
        if not can_calculate_due_date(today, loan_days):
            return False, "Invalid issue date or loan period."
```

Read the guards from top to bottom. Missing members and unresolved books (including ambiguous matches) come first, then inactive membership, unavailable stock, the borrowing limit and a duplicate active loan. A successful check supplies the resolved book and loan duration. An invalid issue date still returns an ordinary rejection.

The caller in [main.py](main.py) collects input before entering `try`. Only `BookNotAvailableError` is handled here. The `else` branch displays both successful and unsuccessful ordinary results. This keeps a predictable decision such as an unknown member easy to display and lets storage failures propagate.

[main.py, line 94](main.py#L94)

```python
def handle_issue_book(library):
    member_id = display.ask_text("Member ID: ")
    isbn = display.ask_raw_text("Book ISBN: ")
    today = date.today()
    try:
        result = library.issue_book(member_id, isbn, today)
    except BookNotAvailableError as error:
        display.show_message(str(error))
    else:
        show_result(result)
```

## Instructor laboratory demonstrations

Use option 5 with an active member who has borrowing capacity and no duplicate loan, varying the requested book. These messages come from the approved verification run.

| Request | Observed message | Effect |
|---|---|---|
| Available book | `Book issued. Due date: 2027-01-11` | One loan and one save |
| No available copies | `No copy of this book is available.` | Caller catches the exception. No mutation or save. The menu remains usable. |
| Unknown book | `Member or book not found.` | Lookup stops before attribute access. No `AttributeError` or save. |
| Another member holds one of two copies | `Book issued. Due date: 2027-01-11` | The last available copy is issued and saved. |

The displayed date is an example. The application calculates the due date from the issue date and the member's loan duration.

## Configuration and startup exception handling

`main.py` imports the exception types first, then loads settings before importing modules that consume policy values. The command-line entry point can therefore report a configuration failure even before `main()` runs. A module import lets that exception propagate to its caller.

A missing `data/settings.json` or an empty object uses defaults. Partial student and staff policies merge with independent default dictionaries. Unknown keys survive the merge. Reading uses UTF-8. An inaccessible file, malformed text, invalid structure or invalid policy produces a diagnostic identifying the settings file. Startup stops before the menu or any application save. Invalid settings are never silently replaced.

[settings.py, line 57](settings.py#L57)

```python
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
```

## Storage loading and record validation

`JsonStorage` reads each UTF-8 collection. An absent file contributes an empty list. All three lists must still form a consistent library. A missing members file, for example, cannot justify an open loan without a member.

[storage.py, line 119](storage.py#L119)

```python
    def _load_collection(self, file_name):
        try:
            return self._read_list(file_name)
        except UnicodeDecodeError as error:
            raise StorageLoadError(f"{file_name} must be UTF-8.") from error
        except json.JSONDecodeError as error:
            raise StorageLoadError(f"Invalid JSON in {file_name}: {error}") from error
        except OSError as error:
            raise StorageLoadError(f"Cannot read {file_name}: {error}") from error
```

Reconstruction checks array structure, required fields, member classifications, dates and unique identifiers. It rejects open loans with missing references and inventory that disagrees with active loans. Recognized reconstruction failures become `StorageLoadError`. Startup reports the problem without opening the menu, skipping records, repairing data or saving.

A backend without callable `load` and `save` methods, or one returning invalid object types, is an integration defect. The resulting `TypeError` remains visible.

## Storage saving and session safety

The service can mutate live state before requesting a save. Storage prepares and validates a serializable snapshot before writing. `InMemoryStorage` replaces its previous snapshot only after preparation succeeds.

[storage.py, line 79](storage.py#L79)

```python
def _prepare_save(books, members, loans):
    try:
        return _prepare(books, members, loans)
    except (TypeError, ValueError) as error:
        raise StorageSaveError(f"Cannot prepare library records: {error}") from error
```

The JSON path writes three UTF-8 collections in order. Directory creation, opening, writing and closing can all fail.

```mermaid
flowchart TD
    A[Live mutation] --> B[Prepare and validate snapshot]
    B --> C[Create data directory if needed]
    C --> D[Write books.json]
    D --> E[Write members.json]
    E --> F[Write loans.json]
    F --> G[Return success and resume menu]
    B -->|Failure| H[StorageSaveError]
    C -->|Failure| H
    D -->|Failure| H
    E -->|Failure| H
    F -->|Failure| H
    I[Keyboard interruption during save] --> H
    H --> J[Warn about possible inconsistency]
    J --> K{Interrupted?}
    K -->|Yes| L[Exit 130]
    K -->|No| M[Exit 1]
```

If writing members fails, the books file may already contain the new inventory while the loans file still contains old loans. The session handler in `main.py` warns the librarian and stops without reporting success, retrying, saving again or offering another operation.

[main.py, line 175](main.py#L175)

```python
    try:
        return run_menu(library)
    except StorageSaveError as error:
        display.show_message(f"Save failed: {error}")
        display.show_message("Live or stored records may be inconsistent. "
                             "Closing the session. Check the files before restarting.")
        return 130 if isinstance(error.__cause__, KeyboardInterrupt) else 1
    except EOFError:
        display.show_message("Input ended. Closing the application.")
        return 0
    except KeyboardInterrupt:
        display.show_message("Input interrupted. Closing the application.")
        return 130
```

## Terminal interruption and exit statuses

| Event | Exit status |
|---|---:|
| Normal menu exit | 0 |
| Ordinary end of input (EOF) | 0 |
| Keyboard interruption during input | 130 |
| Recognized configuration failure | 1 |
| Recognized record-loading failure | 1 |
| Recognized save failure | 1 |
| Interrupted configuration loading | 130 |
| Interrupted record loading | 130 |
| Interrupted saving | 130 |

EOF or Ctrl+C while answering a prompt closes the session without completing the input or triggering an extra save. During persistence, the service chains the interruption to `StorageSaveError`. An input-cancellation message would hide the risk of partial writes.

The main guard uses `raise SystemExit(main())` to pass the status to the operating system. Intentional `SystemExit` propagates.

## Exception chaining and context managers

In the preparation excerpt above, `raise StorageSaveError(...) from error` keeps the original `TypeError` or `ValueError` in `__cause__`. The traceback can explain both the failed operation and its cause. The session handler also checks the cause to identify interrupted saves.

[storage.py, line 129](storage.py#L129)

```python
    def _write_list(self, file_name, items):
        with open(self._path(file_name), "w", encoding="utf-8") as file:
            json.dump(items, file, indent=2)
```

The `with` statement calls the file's exit method when the block ends, including when writing raises. A second `finally` block for the same cleanup would be redundant. Closing can itself fail. Context management cannot undo partial writes or guarantee that cleanup succeeds.

## Defensive programming and previous functionality

- New inventory defaults to a maximum of 1,000 copies per book. An older total above the configured limit may stay unchanged or decrease.
- Strict checks distinguish integers from Booleans, enforce real dates and limit numeric input to 640 digits before conversion.
- Lookup tries the exact stored ISBN first. A unique normalized match can ignore spaces, hyphens and case, including an ISBN-10 ending in X or x. Ambiguous matches are rejected. Loans keep the exact stored ISBN.
- Protected attributes restrict direct edits. Unique loan identifiers, chronological dates, valid fines and inventory consistent with open loans protect the combined state.
- Dependency injection allows independent storage snapshots in memory. Changing a live object does not silently change a saved snapshot.
- Three internal assertions check assumptions. Required checks use explicit conditions that still execute when Python removes assertions under `-O`.

## Business rules and application menu

| Member | Maximum active loans | Loan duration |
|---|---:|---:|
| Student | 3 | 14 days |
| Staff | 5 | 30 days |

The configured fine is PKR 10 per overdue day. Inactive members cannot borrow. A member cannot hold two open loans for the same ISBN. A book with an active loan cannot be removed.

| Option | Action |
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

## Running the application

Use Python **3.10 or later** with the standard library. The approved verification environment used Python 3.15.2. From the repository root in Windows PowerShell, run

```powershell
Set-Location .\week8_exception_handling
py main.py
```

The application resolves `data/` relative to the settings module, independently of the shell's working directory. The included `data/settings.json` contains

```json
{
  "daily_fine_rate": 10,
  "max_copies_per_book": 1000,
  "student": {"max_books": 3, "loan_days": 14},
  "staff": {"max_books": 5, "loan_days": 30}
}
```

Restart the application after changing settings. The first successful JSON save can create `data/books.json`, `data/members.json` and `data/loans.json`. Git ignores these generated records, `__pycache__/`, `*.pyc`, `.vscode/` and `*.tmp`. The settings file is retained.

## Week 8 implementation improvements

| Finding | Improvement |
|---|---|
| W8-01 | Raise `BookNotAvailableError` during issue while preserving independent eligibility. |
| W8-02 | Handle availability locally and display ordinary results in `else`. |
| W8-03 | Close deliberately on EOF or keyboard interruption. |
| W8-04 | Handle settings failures before dependent imports start the menu. |
| W8-05 | Translate configuration reading and policy errors with their causes. |
| W8-06 | Identify unreadable or malformed UTF-8 JSON collections. |
| W8-07 | Reject invalid reconstructed records and inconsistent combined state. |
| W8-08 | Translate preparation and persistence failures into `StorageSaveError`. |
| W8-09 | Warn and terminate after failed or interrupted saving. |
| W8-10 | Distinguish a refused inventory transition from unavailable stock. |

If `Book.take_copy()` returns false despite positive availability, issuing returns `Could not take a copy. Check the inventory.` without adding a loan or saving. Unexpected failures such as `AssertionError`, `AttributeError` and unrelated `RuntimeError` propagate so their tracebacks remain available.

## Architecture statistics

Physical lines include comments and blank lines. Dependency counts include direct application imports only. Concrete application subclasses exclude exception types.

| Measurement | Week 7 | Week 8 |
|---|---:|---:|
| Milestone files | 14 | 15 |
| Python modules | 11 | 12 |
| Physical Python source lines | 1166 | 1300 |
| Module-level functions | 56 | 60 |
| Application classes | 9 | 9 |
| Custom exception classes | 0 | 5 |
| Total classes | 9 | 14 |
| Abstract application classes | 2 | 2 |
| Concrete application subclasses | 4 | 4 |
| Methods | 84 | 86 |
| Abstract methods | 4 | 4 |
| Abstract method implementations | 8 | 8 |
| Constructors | 6 | 6 |
| Property getters | 21 | 21 |
| Property setters | 3 | 3 |
| Read-only properties | 18 | 18 |
| Class methods | 2 | 2 |
| Static methods | 0 | 0 |
| Internal dependency edges | 22 | 26 |
| Internal assertions | 3 | 3 |
| Circular dependencies | 0 | 0 |
| Third-party runtime dependencies | 0 | 0 |

## Verification results

These results come from the **approved implementation verification**. Documentation finalization used static inspection only. The groups overlap and include repeated execution modes, so their totals cannot be added to obtain a unique test count.

### Historical expectations

Of 568 fixed original checks, 175 passed, four assertions failed, one check was interrupted and 388 were unreached. Counting the interrupted check with unreached checks gives 389. The four failed expectations concerned the module count, graph nodes, graph edges and automatic migration. An unavailable issue raised the new exception before the old tuple check could finish.

The separate adapted runs updated module and import expectations, supported explicit UTF-8 in file mocks and checked translated exceptions with their causes. Unavailable requests had to raise the exact exception with the expected message, unchanged state and zero saves. Earlier fixture adaptations supplied consistent inventory, valid references and matching model classes, or simulated corruption after valid construction.

| Adapted suite | Passed |
|---|---:|
| Original regression | 164/164 |
| Supplementary regression | 69/69 |
| Modularity | 25/26 |
| Additional Week 4 | 81/81 |
| Existing Week 5 | 67/67 |
| Focused Week 5 | 49/49 |
| Week 6 specific | 59/59 |
| Additional Week 6 | 53/53 |
| **Total** | **567/568** |

Automatic combined JSON migration was the sole unsuccessful adapted expectation. It remains deferred.

### Focused and exploratory evidence

| Group | Results |
|---|---|
| Week 7 protections | Normal 299/299, optimized 299/299, independent eligibility 27/27, protected attributes 18/18 |
| Week 8 exploratory | Issue 10/10, quantity 8/8, terminal 2/2, configuration 9/9, loading 14/14, persistence 9/9. Total **52/52** |
| Week 8 focused | Harness A (application boundaries) 77/77, B (persistence) 29/29, C (startup) 30/30. Total **136/136** |

Eight successful mutation handlers produced eight logical saves and 24 simulated collection writes. All eight failed-save handler scenarios ended the session as required. The approved verification found zero unexpected regressions.

## Known limitations and deferred work

The application provides **diagnostic session safety**. It reports a failed save and prevents further operations in that session. It has no automatic rollback, atomic multi-file transaction, interrupted-save recovery, automatic backup or restoration, or concurrent-write protection. Simulated filesystem failures cannot establish physical durability.

Automatic combined JSON migration and ISBN checksum validation remain outside this milestone. There is no GUI, web interface or database integration. Permanent automated tests are planned for Week 9.

## Learning outcomes and milestone conclusion

Weeks 1–3 established procedural operations, focused functions and readable guards. Weeks 4–6 separated modules, encapsulated domain state and introduced interchangeable storage and borrowing policies. Week 7 added defensive validation. Week 8 uses those boundaries to decide where to raise, where to handle and when to stop.

A librarian can correct an unavailable request immediately. A failed save requires inspection before restarting. Explaining that difference is the central learning outcome. Week 9 will use automated testing to check these contracts.
