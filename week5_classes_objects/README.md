# Week 5 — Classes and Objects

Library Management System — Software Construction and Development

## Overview

Issuing a book links three records. A member must be eligible, a book must have an available copy, and a loan must record the correct due date. Week 4 passed dictionaries between functions to do this work. Week 5 groups each record's state with the behavior that depends on it. A `Library` object coordinates the three participants.

The terminal menu, validation, configuration, calculations and JSON storage remain separate modules. This week focuses on object state and collaboration while preserving the established borrowing rules and record fields.

## Learning objectives

- **Classes and objects.** `Book` defines how a catalogue entry behaves. Each entry is a separate instance that can represent several physical copies.
- **Constructors and instance attributes.** Calling a class creates an instance. Its `__init__` method initializes attributes on `self`, the current object.
- **Independent state.** A class-level list would be shared across instances. Each library has its own lists, each book its own inventory, and each loan its own return date and fine.
- **Instance methods and encapsulation.** `book.take_copy()` changes one book. Read-only properties expose its counts. An underscore signals internal use by convention in Python. Descriptive fields such as `title` remain public.
- **Collaboration and ownership.** Library owns its collection structures and delegates decisions about individual records to the appropriate objects.
- **Class methods.** `Member.from_dict()` receives the class as `cls` and reconstructs an instance. A static method receives no implicit class argument. This implementation uses no static methods.

## Week 4 versus Week 5

| Concern | [Week 4](../week4_modularity/) | Week 5 |
|---|---|---|
| Records | Dictionaries from record builders | Book, Member and Loan instances |
| Business operations | Functions receive lists | Library methods use instance collections |
| Inventory | Functions update dictionary counts | Book controls borrowing, returns and stock adjustments |
| Membership policy | `get_borrowing_rules()` | `Member.max_books()` and `Member.loan_days()` |
| Loan state | Functions update ISO date strings | Loan manages date objects and closure |
| Persistence | `load_data()` and `save_data()` handle dictionaries | Models convert records through `to_dict()` and `from_dict()` |
| Collection ownership | The coordinator passes lists to functions | Library copies incoming lists and returns shallow list views |
| Shared behavior | Separate presentation, policy, calculation and storage modules | Same separation, eligibility order and record schema |

## Project directory structure

The existing files are shown below. Paths in this document are relative to `week5_classes_objects/` unless stated otherwise.

```text
week5_classes_objects/
├── .gitignore
├── README.md
├── main.py
├── display.py
├── library.py
├── validation.py
├── settings.py
├── storage.py
├── fines.py
├── data/
│   └── settings.json
└── models/
    ├── __init__.py
    ├── book.py
    ├── member.py
    └── loan.py
```

Only the policy file exists in `data/` at this milestone. A successful save generates `books.json`, `members.json` and `loans.json` there. Git ignores these local collections.

## Module responsibilities

| Module | Responsibility |
|---|---|
| [main.py](main.py) | Load the library, dispatch menu choices and decide when to save |
| [display.py](display.py) | Collect terminal input and format results |
| [library.py](library.py) | Resolve records and coordinate catalogue, membership, lending and reports |
| [validation.py](validation.py) | Check text, quantities, ISBNs and member types |
| [settings.py](settings.py) | Locate data and merge policies |
| [storage.py](storage.py) | Read and write JSON collections and assemble a Library |
| [fines.py](fines.py) | Calculate due dates, overdue days and fines |
| [models/__init__.py](models/__init__.py) | Mark the models package |
| [models/book.py](models/book.py) | Manage catalogue details, matching and stock |
| [models/member.py](models/member.py) | Manage member details, status and policy access |
| [models/loan.py](models/loan.py) | Track borrowing dates, overdue status, closure and fines |

## Class design

| Class | Constructor and state | Collaboration |
|---|---|---|
| `Book` | Stores ISBN, title, author, category and counts. Availability defaults to the total when omitted. | Matches searches and changes inventory when Library issues or returns a copy. |
| `Member` | Stores ID, name, contact, type and active status. Members start active by default. | Supplies the borrowing limit and duration. Editing details preserves identity and type. |
| `Loan` | Stores loan ID, member ID, ISBN, issue and due dates, optional return date and a fine initially set to zero by default. | Reports overdue status, calculates days late and records a completed return. |
| `Library` | Creates a separate list for each optional collection of books, members and loans. | Finds records, checks eligibility, coordinates changes and builds reports. |

The diagram shows all instance fields and selected methods. Solid arrows represent references held in lists. Dotted arrows show the intended associations through stored identifiers. Loan holds no direct Book or Member reference.

```mermaid
classDiagram
    class Library {
        _books
        _members
        _loans
        get_book()
        get_member()
        find_open_loan()
        check_borrowing_eligibility()
        issue_book()
        return_book()
        overdue_report()
    }
    class Book {
        isbn
        title
        author
        category
        _total_copies
        _available_copies
        is_available()
        take_copy()
        return_copy()
        set_total_copies()
        matches()
    }
    class Member {
        member_id
        name
        contact
        member_type
        is_active
        max_books()
        loan_days()
        update_details()
        deactivate()
    }
    class Loan {
        loan_id
        member_id
        isbn
        issue_date
        due_date
        return_date
        fine
        is_open()
        is_overdue()
        days_late()
        close()
    }
    Library "1" --> "0..*" Book : manages
    Library "1" --> "0..*" Member : manages
    Library "1" --> "0..*" Loan : manages
    Loan "0..*" ..> "1" Member : member_id
    Loan "0..*" ..> "1" Book : isbn
```

## Important implementation examples

Each excerpt contains complete methods from the named class. Surrounding class declarations and unrelated methods are omitted.

### Independent inventory and read-only counts

In `models/book.py`, `self` refers to one catalogue entry. An explicitly supplied zero remains zero when a fully borrowed book is reconstructed.

```python
    def __init__(self, isbn, title, author, category, total_copies, available_copies=None):
        self.isbn = isbn
        self.title = title
        self.author = author
        self.category = category
        self._total_copies = total_copies
        self._available_copies = (total_copies if available_copies is None
                                  else available_copies)
```

```python
    @property
    def total_copies(self):
        return self._total_copies

    @property
    def available_copies(self):
        return self._available_copies
```

### Adjusting inventory

If two of five copies are borrowed, increasing the total to seven leaves five available. These Book methods preserve outstanding loans and prevent excessive returns.

```python
    def set_total_copies(self, new_total):
        """Keep the borrowed count unchanged when adjusting valid stock totals."""
        if not is_valid_quantity(new_total):
            return False
        on_loan = self.copies_on_loan()
        if new_total < on_loan:
            return False
        self._total_copies = new_total
        self._available_copies = new_total - on_loan
        return True
```

```python
    def return_copy(self):
        if self._available_copies >= self._total_copies:
            return False
        self._available_copies += 1
        return True
```

### Protecting completed loans

In `models/loan.py`, a second closure leaves the original return date and fine intact.

```python
    def close(self, return_date, fine):
        if not self.is_open() or return_date is None:
            return False
        self.return_date = return_date
        self.fine = fine
        return True
```

### Owning lists and consulting policy

The constructor in `library.py` copies the three lists. Their elements retain their identities.

```python
    def __init__(self, books=None, members=None, loans=None):
        self._books = list(books) if books is not None else []
        self._members = list(members) if members is not None else []
        self._loans = list(loans) if loans is not None else []
```

The policy methods in `models/member.py` supply values for the current member.

```python
    def max_books(self):
        return BORROWING_RULES[self.member_type]["max_books"]

    def loan_days(self):
        return BORROWING_RULES[self.member_type]["loan_days"]
```

### Checking eligibility and issuing a book

These two methods in `library.py` separate the eligibility decision from the operation that changes the records.

```python
    def check_borrowing_eligibility(self, member_id, isbn):
        """Return permission, reason, resolved book and duration without issuing."""
        member = self.get_member(member_id)
        book = self.get_book(isbn)
        if member is None or book is None:
            return False, "Member or book not found.", None, None
        if not member.is_active:
            return False, "Member is not active.", None, None
        if not book.is_available():
            return False, "No copy of this book is available.", None, None
        if self._count_open_loans(member_id) >= member.max_books():
            return False, "Borrowing limit reached.", None, None
        if self.find_open_loan(member_id, book.isbn) is not None:
            return False, "Member already has this title.", None, None
        return True, "", book, member.loan_days()
```

```python
    def issue_book(self, member_id, isbn, today):
        allowed, reason, book, loan_days = self.check_borrowing_eligibility(member_id, isbn)
        if not allowed:
            return False, reason
        due_date = calculate_due_date(today, loan_days)
        if not book.take_copy():
            return False, "No copy of this book is available."
        self._loans.append(Loan(self._next_loan_id(), member_id, book.isbn, today, due_date))
        return True, f"Book issued. Due date: {due_date.isoformat()}"
```

### Converting a member to and from a record

In `models/member.py`, `member_type` maps to the existing JSON key `type`. Calling `cls(...)` reconstructs the member, including an inactive status.

```python
    def to_dict(self):
        return {
            "member_id": self.member_id,
            "name": self.name,
            "contact": self.contact,
            "type": self.member_type,
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(data["member_id"], data["name"], data["contact"],
                   data["type"], data["is_active"])
```

## Encapsulation improvements

Python treats Boolean values as integers in many numeric contexts. `is_valid_quantity()` requires a positive value of exactly type `int` so `True` cannot add a copy. A stock adjustment first checks the proposed total against the number already borrowed. Only a successful adjustment permits the accompanying title, author and category edits.

The read-only inventory properties direct ordinary changes through Book methods. `return_copy()` refuses to exceed the total. `Loan.close()` rejects a missing date or a second closure, protecting the original fine and date.

Shallow copies protect list membership. Clearing a caller's list or a list returned by `library.books` leaves the internal collection intact. Both lists still refer to the same Book, so an intended inventory change remains visible. This distinction lets Library coordinate changes while each object protects its own state.

## Borrowing and returning workflow

### Eligibility and issue

`check_borrowing_eligibility()` returns `(allowed, reason, book, loan_days)` without modifying records, interacting with the terminal or saving data. The first applicable rejection determines the message.

1. The member is missing or the book cannot be resolved uniquely.
2. The member is inactive.
3. No copy is available.
4. The member has reached the borrowing limit.
5. The member already has an active loan for the resolved ISBN.

A rejection returns `False`, a reason and two `None` values. Success returns `True`, an empty reason, the resolved Book and the loan duration. `issue_book()` calculates the due date, takes one copy and appends a Loan with the next ID and the book's stored ISBN. Main displays the result and saves a successful change.

### Return

Library resolves the book first, then finds the member's open loan using the exact stored ISBN. A missing book leaves an orphaned loan open. Library checks the return date is present and inventory shows a borrowed copy before calculating overdue days and the fine.

Library restores one copy and asks the loan to close. If the book rejects the return, the loan stays open. If closure unexpectedly returns `False`, `book.take_copy()` reverses the one inventory increment. This small in-memory correction preserves state on rejection. It provides no recovery from file-write failures.

## ISBN validation and historical identity

For **new books**, the input helper normalizes spaces and hyphens and uppercases letters. The business interface enforces the same format rules. It accepts 10 or 13 ASCII digits, or nine ASCII digits followed by X or x. It rejects an equivalent normalized ISBN already in the catalogue. Checksum verification remains deferred.

For **existing books**, edit, remove, issue and return preserve the raw input. Library accepts a unique exact match first and rejects repeated exact matches. Only when exact lookup finds nothing does it try a unique normalized match. This keeps short historical identifiers such as `1234` accessible without rewriting them.

| Input with both historical records present | Resolution |
|---|---|
| `978-0132350884` | Exact Book A |
| `9780132350884` | Exact Book B |
| `978 0132350884` | Ambiguous alternative, rejected without a save |

Both records normalize to the same text. If one member has both loans open and each book has one of two copies available, returning A must leave B's loan open. The verified availability counts became two for A and one for B. Returning B in a fresh fixture produced the reverse.

## Configuration and business rules

[Default settings](data/settings.json) determine each member's borrowing allowance.

| Member type | Maximum active loans | Loan duration |
|---|---:|---:|
| Student | 3 | 14 days |
| Staff | 5 | 30 days |

The default overdue fine is **PKR 10 per day**. A return on the due date costs nothing. Three days late costs PKR 30. Inactive members cannot borrow, unavailable books cannot be issued, and a member cannot hold duplicate active loans for the same ISBN. Removal is blocked while the inventory counts show borrowed copies.

Settings load during module initialization. Each load builds fresh student and staff dictionaries and merges supplied fields with defaults. Overriding only the student maximum leaves the 14-day duration intact. Editing one loaded policy leaves separate loads and defaults unchanged. Restart the application to apply changes.

## Available application operations

| Choice | Operation | Choice | Operation |
|---|---|---|---|
| 1 | Add book | 7 | Search books |
| 2 | Remove book | 8 | Member loan history |
| 3 | Register member | 9 | Issued books report |
| 4 | Deactivate member | 10 | Overdue loans report |
| 5 | Issue book | 11 | Edit book |
| 6 | Return book | 12 | Edit member |
| 0 | Exit | | |

Search accepts case-insensitive partial matches in the title, author, category or ISBN. A blank or whitespace-only query lists the catalogue.

## How to run

Use Python 3.10 or later. The implementation checks ran locally on Python 3.15.2. The application uses only the standard library.

From the repository root in Windows PowerShell, run the following commands.

```powershell
Set-Location .\week5_classes_objects
py main.py
```

The script calls `main()`, loads the library and displays the menu. Choose `0` to exit.

## JSON persistence

`settings.py` locates `data/` relative to its own file. `storage.load_library()` reads `data/books.json`, `data/members.json` and `data/loans.json`. Missing collection files yield empty lists. Each model's `from_dict()` reconstructs objects before Library receives them.

After a successful change, `main.show_result_and_save()` calls `storage.save_library()` once. Each model's `to_dict()` provides JSON-compatible fields. Loan dates use ISO `YYYY-MM-DD` strings, with `null` for an open loan's return date. Rejected operations and read-only queries skip saving.

One logical save writes three collections sequentially. A failure between writes can leave files out of sync. The Week 4 record schema remains compatible. The application neither moves records between weekly folders nor automatically imports earlier combined `library_data.json` files.

## Corrections and improvements

| Findings | Change and purpose |
|---|---|
| W5-01, W5-02, W5-03 | Safely retry quantity input, reject invalid additions and preserve borrowed copies during edits. |
| W5-04, W5-05 | Validate new ISBNs and resolve existing identifiers with exact matches first. |
| W5-06, W5-07 | Preserve raw lookup input and reject equivalent new entries to protect historical identity. |
| W5-08 | Restore blank catalogue searches while retaining required fields elsewhere. |
| W5-09 | Restore independent eligibility evaluation before changing objects. |
| W5-10 | Verify the book and open loan before a return can change either record. |
| W5-11 | Check argument types before member-type and ISBN operations. |
| W5-12, W5-13 | Merge partial policies into independent defaults for predictable member behavior. |
| W5-14, W5-15 | Let Book reject excess returns and Loan protect completed history. |
| W5-16 | Copy list structures while preserving participating object identities. |

## Final source statistics

Both columns refer to Week 5, before and after the corrections. Physical lines include comments and blank lines. Class-defined methods include constructors, property getters and class methods. Dependencies count distinct directed imports between project modules.

| Metric | Before | After |
|---|---:|---:|
| Python files | 11 | 11 |
| Source lines | 707 | 772 |
| Standalone functions | 45 | 47 |
| Classes | 4 | 4 |
| Class-defined methods | 47 | 49 |
| Constructors | 4 | 4 |
| Read-only properties | 5 | 5 |
| Class methods | 3 | 3 |
| Static methods | 0 | 0 |
| Instance attributes | 21 | 21 |
| Internal dependency relationships | 17 | 18 |
| Circular dependencies | 0 | 0 |
| Third-party runtime dependencies | 0 | 0 |

## Verification results

These historical results come from the Week 5 implementation checks. The documentation review did not rerun the application suites.

| Verification suite | Executed | Passed | Failed |
|---|---:|---:|---:|
| Original regression | 164 | 164 | 0 |
| Supplementary regression | 69 | 69 | 0 |
| Original modularity | 26 | 25 | 1 |
| Additional Week 4 | 81 | 81 | 0 |
| Existing Week 5 | 67 | 67 | 0 |
| **Required subtotal** | **407** | **406** | **1** |
| Additional focused verification | 49 | 49 | 0 |
| **Overall** | **456** | **455** | **1** |

The overall pass rate was **99.78%**, with zero unexpected failures and zero unexecuted checks. The one executed unsuccessful expectation concerned automatic loading of earlier combined JSON files. This limitation was previously accepted and deferred.

- All 27 restored eligibility checks passed and are included in the historical totals.
- All 11 Python files compiled and all 11 modules loaded successfully. No circular dependencies were found.
- The checks exercised all 12 operations and exit. Eight successful mutations produced eight logical saves and 24 simulated collection writes.

The isolated in-memory harnesses simulated terminal interaction and storage. Some groups overlap, so the 456 assertions do not represent 456 independent features. No permanent pytest suite exists yet. Physical disk persistence and failure recovery remain unverified.

## Limitations and future development

The 640-digit quantity input limit protects integer conversion. A realistic inventory ceiling, ISBN checksums and comprehensive validation of malformed constructor inputs and historical records remain open. Automatic combined-file migration, transfers between weekly directories and runtime configuration reloading are unsupported.

| Stage | Next learning goal |
|---|---|
| Week 6 — Abstraction and Polymorphism | Explore common member behavior and specialized borrowing policies. |
| Week 7 — Defensive Programming | Check input boundaries, constructor arguments and record consistency. |
| Week 8 — Exception Handling | Introduce structured error handling and address interrupted saves. |
| Week 9 — Unit Testing | Build a permanent pytest suite for normal, boundary and failure cases. |

## Week 5 learning outcomes

A loan illustrates the division of responsibility. Member supplies the policy, Book controls stock, Loan protects the return history and Library coordinates the change. Each instance retains its own state. The separate menu and storage modules let these objects collaborate while preserving the established lending rules and JSON format.
