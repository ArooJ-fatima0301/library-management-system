# Library Management System — Development Guide (Weeks 1–9)

**Software Construction and Development · Superior University, Lahore**

This semester project follows one offline, single-librarian application from a procedural program to a tested Python system. Each weekly directory runs independently. Use [Week 9](week9_automated_testing/README.md) for the latest application and the permanent test suite.

## Open the project

If you already have a checkout, open its root folder in VS Code and start PowerShell there. For a fresh checkout, run these commands from the parent directory.

```powershell
git clone https://github.com/ArooJ-fatima0301/library-management-system.git
Set-Location .\library-management-system
```

The root contains the [project README](README.md), this guide, the shared [.gitignore](.gitignore), a [procedural Week 1 copy](library.py) and the nine milestone directories. Running the root script starts the introductory version.

## Run a milestone

The application targets Python 3.10 or later and uses the standard library. From the repository root, start the latest version with

```powershell
Set-Location .\week9_automated_testing
py main.py
```

For an earlier milestone, open its directory first. Use `py library.py` for Weeks 1–3 and `py main.py` for Weeks 4–9. Each link below opens that week's README.

| Week and directory | Entry point | What to look for |
|---|---|---|
| [1 · week1_introduction](week1_introduction/README.md) | `library.py` | Follow an issue from terminal input through stock changes to a JSON save. |
| [2 · week2_good_functions](week2_good_functions/README.md) | `library.py` | Separate input, calculation and business decisions. Book and member editing appear as options 11 and 12. |
| [3 · week3_understandable_code](week3_understandable_code/README.md) | `library.py` | Read eligibility guards in rejection order and trace menu dispatch. |
| [4 · week4_modularity](week4_modularity/README.md) | `main.py` | Follow imports across presentation, validation, rules and persistence. |
| [5 · week5_classes_objects](week5_classes_objects/README.md) | `main.py` | Observe how book, member and loan objects protect their state. |
| [6 · week6_abstraction_polymorphism](week6_abstraction_polymorphism/README.md) | `main.py` | Compare student and staff policies and substitute an in-memory backend. |
| [7 · week7_defensive_programming](week7_defensive_programming/README.md) | `main.py` | Check types, limits, dates and consistency across records. |
| [8 · week8_exception_handling](week8_exception_handling/README.md) | `main.py` | Compare a recoverable issue request with a failed save that ends the session. |
| [9 · week9_automated_testing](week9_automated_testing/README.md) | `main.py` | Run permanent pytest tests and study the oversized JSON integer regression. |

## Trace a borrowing decision across the weeks

### Functions and readable decisions

In Week 1, a single function asks questions, checks eligibility, changes records and saves them. In Week 2, ask what one result each helper promises. For example, [`parse_positive_int`](week2_good_functions/library.py#L44) returns a positive integer or `None`. [`issue_book`](week2_good_functions/library.py#L260) delegates eligibility and returns a success flag and message.

Week 3 gives individual decisions names such as `has_free_copy`, `has_reached_limit` and `has_active_loan_for_book`. The [eligibility function](week3_understandable_code/library.py#L257) can answer an enquiry without issuing a book. Its first guards prevent access to missing objects and establish which message the librarian sees first.

```python
    if member is None or book is None:
        return False, "Member or book not found.", None, None
    if not member["is_active"]:
        return False, "Member is not active.", None, None
```

### Modules, objects and interchangeable policies

In Week 4, [main.py](week4_modularity/main.py) connects display, library and storage. Display uses validation. The service in [library.py](week4_modularity/library.py) uses validation, fines and settings. Validation and fines also depend on settings. [settings.py](week4_modularity/settings.py) reads the policy JSON and [storage.py](week4_modularity/storage.py) uses the configured data directory for book, member and loan records.

Week 5 groups the domain classes in the `models` package. [Book](week5_classes_objects/models/book.py) owns this inventory transition. The caller receives a Boolean and the count cannot fall below zero through this method.

```python
    def take_copy(self):
        """Take one copy off the shelf. Return False if no copy is available."""
        if not self.is_available():
            return False
        self._available_copies -= 1
        return True
```

Week 6 uses inheritance for policy differences. The [member classes](week6_abstraction_polymorphism/models/member.py) expose the concrete class's `MEMBER_TYPE` through the `member_type` property. The same method call obtains the appropriate limit for either member type.

```python
class StudentMember(Member):
    MEMBER_TYPE = "student"

    def max_books(self):
        return BORROWING_RULES["student"]["max_books"]
```

Storage illustrates composition. [Library](week6_abstraction_polymorphism/library.py) receives a backend with `load` and `save` operations. [JsonStorage and InMemoryStorage](week6_abstraction_polymorphism/storage.py) implement that interface. These Python snippets are exact excerpts from their linked milestones.

### Validation, exceptions and regression tests

Week 7 checks values before mutation and validates complete state. For example, borrowed stock must match open loans. ISBN lookup prefers the exact stored identifier, accepts a unique normalized alternative and rejects ambiguity.

Week 8 separates ordinary business decisions from failures requiring a handler. A missing book returns an unsuccessful result. Issuing a resolved book with no available copies raises `BookNotAvailableError`, which the interactive caller catches so the menu can continue.

The [exception hierarchy](week8_exception_handling/exceptions.py) also defines `ConfigurationError` and `StorageError` as direct subclasses of `Exception`, alongside `BookNotAvailableError`. `StorageLoadError` and `StorageSaveError` inherit from `StorageError`. Recognized configuration and record-loading failures stop startup. A failed save warns of possible inconsistency and ends the session.

Week 9 added ten permanent test modules and shared fixtures. Two regression tests exposed an oversized integer escaping JSON decoding as a raw `ValueError`. The configuration and record readers now translate that failure while preserving its cause.

## Data and safe verification

Weeks 1–3 use `library_data.json` relative to the working directory. From Week 4 onward, each milestone uses `data/settings.json` for policy and separate `books.json`, `members.json` and `loans.json` files in its data directory. Preserve earlier data. Automatic migration from the combined file is deferred.

The [Week 9 settings](week9_automated_testing/data/settings.json) allow students three books for 14 days and staff five for 30 days. The default overdue charge is Rs. 10 per day. New inventory is limited to 1,000 copies per book. Restart after changing policy.

For safe practice, use the tests with fixed dates, fresh objects and temporary JSON directories. From `week9_automated_testing`, install [development dependencies](week9_automated_testing/requirements-dev.txt) only if needed.

```powershell
py -m pip install -r requirements-dev.txt
```

Run the full suite before committing changes. The second command focuses on return dates and fines without changing live loans.

```powershell
py -B -m pytest -p no:cacheprovider -ra
py -B -m pytest -p no:cacheprovider tests/test_fines.py -v
```

The recorded Week 9 normal run passed **244 of 244 permanent pytest items** on Python 3.15.2. This is a **100% test pass rate**. Neither line nor branch coverage was measured. Only Python 3.15.2 was tested. The supplementary optimized run repeated the same items with one warning about disabled assertions outside rewritten modules. Passing tests cannot establish exhaustive correctness. Pytest is a development dependency only.

## Git workflow

Use repository-local identity settings only if needed. Replace both placeholders with your own values before running these examples.

```powershell
git config user.name "YOUR_NAME"
git config user.email "YOUR_VERIFIED_OR_NOREPLY_EMAIL"
```

Review the existing history and local changes from the repository root.

```powershell
git status --short --branch
git log --oneline --decorate
git tag --list "week*"
git diff
```

For a focused change, review untracked files separately, stage only the approved paths and inspect `git diff --cached`, `git diff --cached --check` and `git diff --cached --name-status` before committing. Keep generated records, caches and local instructions out of publication.

The annotated tags `week1` through `week9` preserve existing snapshots. The original `week1` tag predates the quantity and ISBN fixes on `main`. Leave all existing tags in place. Recent milestone publications verified the remote branch and unused tag name, created a focused commit and an annotated tag on that commit, pushed both atomically and checked the remote references. Documentation housekeeping needs no new weekly tag.

## Limits of the current system

This is a single-user terminal system. Separate JSON writes can leave partial changes. A warning and session shutdown provide no automatic rollback, atomic multi-file save, interrupted-save recovery, backup, restoration or concurrent-write protection. Simulated failures cannot establish physical disk durability. ISBN checks cover format only. Checksum validation, GUI, web and database integration and later coursework remain outside the published milestones.
