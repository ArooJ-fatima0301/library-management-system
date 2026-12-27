# Week 6 — Abstraction and Polymorphism

This sixth incremental academic milestone of the Library Management System explores two questions. How can students and staff borrow under different rules through the same issue operation? How can the same library work with files or memory?

The application lets one librarian manage a catalogue, register members, issue and return books, and check overdue fines from an offline terminal. It uses only the Python standard library.

| Week | Contribution |
| --- | --- |
| 1 | A working procedural application |
| 2 | Good function design with focused responsibilities |
| 3 | Understandable code with clearer names and guard clauses |
| 4 | Modularity across presentation, business rules and persistence |
| 5 | Classes and objects that hold state and manage changes |
| 6 | Abstraction and polymorphism for borrowing policies and storage |

## Running the application

Use Python 3.10 or later. From the repository root in PowerShell, run

```powershell
py week6_abstraction_polymorphism/main.py
```

Alternatively, start from the same root and enter the weekly directory first.

```powershell
Set-Location .\week6_abstraction_polymorphism
py main.py
```

Both commands run the same script. Python can resolve sibling modules from the script directory, and `settings.py` locates the data directory relative to its own file.

## Menu

| Choice | Operation |
| --- | --- |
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

Search matches part of the title, author, category or ISBN without regard to case. Leave the search blank to display the whole catalogue. Member history includes closed loans, while the issued books report lists open loans. In verification, read-only operations and rejected requests triggered no saves.

## Project structure

```text
week6_abstraction_polymorphism/
├── .gitignore
├── README.md
├── data/
│   └── settings.json
├── display.py
├── fines.py
├── library.py
├── main.py
├── models/
│   ├── __init__.py
│   ├── book.py
│   ├── loan.py
│   └── member.py
├── settings.py
├── storage.py
└── validation.py
```

This tree shows the supplied files. The weekly `.gitignore` keeps generated collection files out of version control and leaves `data/settings.json` available to track with the source.

| Module | Responsibility |
| --- | --- |
| `main.py` | Select storage, dispatch menu choices and supply today's date |
| `display.py` | Prompt for input, format records and print results |
| `library.py` | Coordinate catalogue, membership, borrowing, reports and saves |
| `models/__init__.py` | Mark the models package |
| `models/book.py` | Maintain copy counts and match catalogue searches |
| `models/member.py` | Define membership policies and construct concrete members |
| `models/loan.py` | Track loan dates, open status and recorded fines |
| `validation.py` | Check input and normalize ISBNs |
| `fines.py` | Calculate due dates, days late and fines |
| `settings.py` | Resolve paths and merge policy defaults with saved settings |
| `storage.py` | Define the persistence contract and implement both backends |

## Learning objectives and class design

**Abstraction** gives callers a small set of operations with a defined meaning. The abstract base classes `Member` and `Storage` use `ABC` and `@abstractmethod` to specify what concrete subclasses must implement. Through **inheritance**, students and staff share contact and activation behavior. **Method overriding** lets each supply its own policy.

**Composition** brings these objects together. A `Library` manages collections and uses a storage object supplied at construction. This **dependency injection** keeps business rules loosely coupled to persistence. **Encapsulation** puts changes to sensitive values behind operations such as `Book.take_copy()` and `Loan.close()`.

```mermaid
classDiagram
    class Member {
        <<abstract>>
        +max_books()*
        +loan_days()*
    }
    class Storage {
        <<abstract>>
        +load()*
        +save(books, members, loans)*
    }
    Member <|-- StudentMember
    Member <|-- StaffMember
    Storage <|-- JsonStorage
    Storage <|-- InMemoryStorage
    Library o-- "0..*" Book : manages
    Library o-- "0..*" Member : manages
    Library o-- "0..*" Loan : manages
    Library ..> Storage : injected backend
    Loan ..> Book : isbn
    Loan ..> Member : member_id
```

Hollow triangles indicate inheritance. Diamonds mark managed collections. The dependency on storage is supplied by the caller. The two dotted links from `Loan` show logical associations by identifier. A loan stores `isbn` and `member_id`, with no direct references to book or member objects.

| Class | Role and important operations |
| --- | --- |
| `Book` | Represents a catalogue entry. `take_copy`, `return_copy` and `set_total_copies` protect inventory. |
| `Member` | Holds common member details, supports `deactivate` and `update_details`, and requires two policy methods. |
| `StudentMember` | Resolves both policy methods from student settings. |
| `StaffMember` | Resolves both policy methods from staff settings. |
| `Loan` | Represents one issue. `is_open`, `is_overdue` and `close` describe its lifecycle. |
| `Library` | Resolves records, evaluates eligibility, issues and returns books, and produces reports. |
| `Storage` | Specifies how to load and save three collections. |
| `JsonStorage` | Reads and writes JSON arrays in a supplied directory. |
| `InMemoryStorage` | Saves record values and rebuilds objects in memory. |

## Member policies and runtime polymorphism

The following excerpts from `models/member.py` show the shared state, the required methods and their concrete overrides.

```python
class Member(ABC):
    """What every member has and can do."""

    @property
    def member_type(self):
        """Keep the serialized type consistent with the concrete member class."""
        return type(self).MEMBER_TYPE

    def __init__(self, member_id, name, contact, is_active=True):
        self.member_id = member_id
        self.name = name
        self.contact = contact
        self.is_active = is_active

    @abstractmethod
    def max_books(self):
        """How many books this member may hold at the same time."""

    @abstractmethod
    def loan_days(self):
        """How many days this member may keep a book."""
```

```python
class StudentMember(Member):
    MEMBER_TYPE = "student"

    def max_books(self):
        return BORROWING_RULES["student"]["max_books"]

    def loan_days(self):
        return BORROWING_RULES["student"]["loan_days"]


class StaffMember(Member):
    MEMBER_TYPE = "staff"

    def max_books(self):
        return BORROWING_RULES["staff"]["max_books"]

    def loan_days(self):
        return BORROWING_RULES["staff"]["loan_days"]
```

At runtime, Python selects the implementation on the actual member object. Both subclasses are **substitutable** in the eligibility check because both answer the same two questions about limits and duration. The borrowing logic needs no student/staff branch.

Registration validates the type before `create_member` selects a class from `MEMBER_CLASSES`. The read-only `member_type` property derives its value from that class. `to_dict` stores it under the JSON key `type`. When records are loaded, `member_from_dict` passes this value back to the factory, restoring the correct policy even after a restart.

## Storage and dependency injection

From `storage.py`, both implementations follow this contract.

```python
class Storage(ABC):
    """The contract every storage must follow."""

    @abstractmethod
    def load(self):
        """Return fresh books, members and loans from the last saved state."""

    @abstractmethod
    def save(self, books, members, loans):
        """Save the current record values independently of later caller edits."""
```

The application chooses its backend in `main.py` inside `main`.

```python
    library = Library(JsonStorage(DATA_DIR))
```

```mermaid
classDiagram
    class Storage {
        <<abstract>>
    }
    Storage <|-- JsonStorage
    Storage <|-- InMemoryStorage
    Library ..> Storage : calls load and save
    Library --> JsonStorage : supplied by main
```

The solid arrow shows the concrete object held in the running application. Only `main.py` selects it. `Library` calls the two methods without checking the backend's ancestry. This is **duck typing**. A verification-only substitute can supply compatible methods and preserve snapshot semantics without inheriting from `Storage`. Such a substitute is outside the nine application classes.

## Collection ownership and snapshots

From `library.py`, the constructor copies the three list containers. The `books` property illustrates how all three public collection views work.

```python
    def __init__(self, storage):
        self._storage = storage
        books, members, loans = storage.load()
        self._books = list(books)
        self._members = list(members)
        self._loans = list(loans)

    def _save(self):
        self._storage.save(self.books, self.members, self.loans)

    # ------------------------------------------------------- read-only views
    @property
    def books(self):
        return list(self._books)
```

Clearing a returned list leaves the library's list intact. Its elements still refer to the same domain objects within that library. A change to one of those objects is visible through another view. These shallow copies protect list structure without providing deep immutability.

The following methods of `InMemoryStorage` in `storage.py` establish a separate boundary between libraries.

```python
    def load(self):
        books = [Book.from_dict(item) for item in self._books]
        members = [member_from_dict(item) for item in self._members]
        loans = [Loan.from_dict(item) for item in self._loans]
        return books, members, loans

    def save(self, books, members, loans):
        self._books = [book.to_dict() for book in books]
        self._members = [member.to_dict() for member in members]
        self._loans = [loan.to_dict() for loan in loans]
```

Each save takes a snapshot of serialized record values. Each load reconstructs fresh objects. If two libraries load the same snapshot, an unsaved change in one stays local. Explicitly saving establishes a new snapshot for subsequent loads. An already loaded library retains its own objects. There is no concurrent-write conflict resolution.

## Borrowing workflow

`Library.check_borrowing_eligibility` returns `(allowed, reason, book, loan_days)`. It performs no terminal interaction, record changes or saves. The first failed guard determines the reason. These consecutive methods in `library.py` show exactly where the decision becomes an issue.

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

    def issue_book(self, member_id, isbn, today):
        allowed, reason, book, loan_days = self.check_borrowing_eligibility(member_id, isbn)
        if not allowed:
            return False, reason
        due_date = calculate_due_date(today, loan_days)
        if not book.take_copy():
            return False, "No copy of this book is available."
        self._loans.append(Loan(self._next_loan_id(), member_id, book.isbn, today, due_date))
        self._save()
        return True, f"Book issued. Due date: {due_date.isoformat()}"
```

```mermaid
flowchart TD
    A{Member and book found?} -->|Yes| B{Active member?}
    B -->|Yes| C{Copy available?}
    C -->|Yes| D{Below limit?}
    D -->|Yes| E{Duplicate open loan?}
    E -->|No| F[Eligible with book and loan days]
    A -->|No| R[Reject without saving]
    B -->|No| R
    C -->|No| R
    D -->|No| R
    E -->|Yes| R
    F --> G{Due date calculated and copy taken?}
    G -->|No copy| R
    G -->|Yes| H[Append loan with stored ISBN and save once]
```

The due date is the issue date plus the selected loan period. A duplicate means an open loan for the same member and exact stored book identity. Using `book.isbn` keeps the new loan linked to the resolved record even when the input spelling differs.

## Business rules and configuration

By default, students may hold 3 active loans for 14 days each. Staff may hold 5 for 30 days each. Returning on the due date costs nothing. Each day after it costs PKR 10 by default, so a return three days late costs PKR 30.

- Inactive members cannot borrow. An issue requires an available copy, room under the member's limit and no duplicate active loan.
- A book with an active loan cannot be removed. Inventory totals must be positive integers. Editing stock preserves the borrowed count. For example, if two copies are on loan, changing the total to five leaves three available.
- A return requires a matching book and open loan, a return date and a borrowed copy. If closing fails after the copy is restored, the library reverses the inventory change. Ordinary return operations cannot overwrite a completed loan's read-only return date and fine.

The included `data/settings.json` configures both policies and the daily rate.

```json
{
  "daily_fine_rate": 10,
  "student": {
    "max_books": 3,
    "loan_days": 14
  },
  "staff": {
    "max_books": 5,
    "loan_days": 30
  }
}
```

`load_settings` merges partial overrides into fresh dictionaries for each member type. Overriding only `student.loan_days` preserves the student limit, the staff policy and the fine rate. The defaults remain independent of the merged policies. A missing settings file uses the defaults. Module initialization establishes the active rules and rate. **Restart the application after changing settings.**

## Validation and historical ISBNs

Quantity input is trimmed and checked with `isdecimal()` before conversion. Unicode decimal digits such as `٣` are accepted. Empty input, signs, decimal points, superscript digits and strings longer than 640 digits fail before conversion. Zero fails the positivity check. The 640-digit safeguard protects integer conversion. A realistic stock ceiling remains a separate business decision. Direct inventory operations also reject Boolean quantities.

For a **new book**, normalization removes spaces and hyphens, trims surrounding whitespace and converts letters to uppercase. The accepted forms are 13 ASCII digits, 10 ASCII digits, or 9 ASCII digits followed by `X` (including input `x`). The check covers format only. The library rejects a new ISBN if any stored identifier normalizes to the same value.

For an **existing book**, edit, remove, issue and return prompts pass the raw identifier to lookup. A unique exact match wins. Multiple exact matches are ambiguous. Without an exact match, only a single normalized match succeeds. This preserves historical spellings and the loans that refer to them.

| Input when both historical records exist | Result |
| --- | --- |
| `978-0132350884` | Select the hyphenated record |
| `9780132350884` | Select the unhyphenated record |
| `978 0132350884` | Reject because both records normalize to this key |

Catalogue searches use substring matching separately from identity lookup. A blank or whitespace-only query matches every book.

## Persistence and record compatibility

`JsonStorage` uses the module-relative `data/` directory selected by the application. Each missing collection file loads as an empty list. Each generated file contains a JSON array of objects with the following fields.

| File | Record fields |
| --- | --- |
| `data/books.json` | `isbn`, `title`, `author`, `category`, `total_copies`, `available_copies` |
| `data/members.json` | `member_id`, `name`, `contact`, `type`, `is_active` |
| `data/loans.json` | `loan_id`, `member_id`, `isbn`, `issue_date`, `due_date`, `return_date`, `fine` |

ISBNs and member IDs are strings. Copy counts and loan IDs are integers. Membership uses a Boolean active flag and a `student` or `staff` type. Loan dates use ISO `YYYY-MM-DD` strings. An open loan has a `null` return date and initially zero fine. `Loan.from_dict` restores date objects, `Book.from_dict` restores both counts, and the member factory restores the concrete subclass.

Each successful mutating library operation calls the injected backend once. For JSON this means three separate collection writes. Settings are separate. The writes are non-atomic, so interruption can leave inconsistent files. Compatible record fields allow reconstruction from the expected collections. The application neither converts an older combined JSON file automatically nor transfers records between weeks.

## Changes from the original Week 6 implementation

| Area | Correction | Result |
| --- | --- | --- |
| Input | W6-01 | Restored safe decimal quantity parsing and the conversion guard. |
| Inventory | W6-02 | Restored positive integer checks and preserved borrowed counts during edits. |
| Catalogue | W6-03 | Restored ASCII ISBN format checks including final X. |
| Catalogue | W6-04 | Resolved historical identities exactly first and rejected ambiguous matches and equivalent new duplicates. |
| Catalogue | W6-05 | Preserved raw existing-book input and used stored ISBNs for loan operations. |
| Catalogue | W6-06 | Restored blank searches for the entire catalogue. |
| Loans | W6-07 | Separated the polymorphic eligibility decision from issuing. |
| Loans | W6-08 | Rejected orphaned or inconsistent returns before closing loans. |
| Membership | W6-09 | Validated member types before factory lookup. |
| Settings | W6-10 | Merged nested overrides independently of defaults. |
| Encapsulation | W6-11 | Protected copy counts behind guarded inventory methods that report success. |
| Encapsulation | W6-12 | Prevented repeat closure and protected completed return details. |
| Ownership | W6-13 | Gave each library its own lists and exposed shallow views. |
| Ownership | W6-14 | Isolated in-memory saves and loads through record snapshots. |
| Membership | W6-15 | Kept the serialized type consistent with the concrete member class. |

Optional registry restructuring (W6-16) remains outside this milestone.

## Verification results

These figures come from the approved implementation verification report. They describe isolated checks run before documentation finalization. Some assertions overlap. The subtotals are cumulative and the checks are separate from the planned permanent pytest suite.

| Suite | Executed | Passed |
| --- | ---: | ---: |
| Original regression | 164 | 164 |
| Supplementary regression | 69 | 69 |
| Original modularity | 26 | 25 |
| Additional Week 4 | 81 | 81 |
| Existing Week 5 | 67 | 67 |
| Additional Week 5 focused | 49 | 49 |
| Historical subtotal | 456 | 455 |
| Original Week 6-specific | 59 | 59 |
| Required subtotal | 515 | 514 |
| Additional Week 6 focused | 53 | 53 |
| Overall | 568 | 567 |

**567 of 568 checks passed (99.82%).** There were zero unexpected failures and zero unexecuted checks. The one accepted deferred expectation was automatic combined JSON migration in the original modularity checks. The historical subtotal includes all 27 previously unexecuted eligibility checks.

All 11 modules compiled. Verification exercised all 12 menu operations and exit. Eight successful mutations produced eight logical saves and 24 simulated collection writes. These results do not establish physical disk reliability, interrupted-write recovery or exhaustive correctness.

## Source statistics

Physical lines include comments and blank lines. Standalone functions are module-level definitions. Methods count definitions directly in each class, including constructors, abstract declarations, property getters and overrides. The specialized counts overlap. Internal dependencies count distinct directed module pairs.

| Metric | Count |
| --- | ---: |
| Python modules | 11 |
| Physical Python source lines | 878 |
| Standalone functions | 44 |
| Classes | 9 |
| Abstract classes | 2 |
| Concrete subclasses | 4 |
| Class-defined methods | 67 |
| Abstract methods | 4 |
| Concrete abstract-method overrides | 8 |
| Explicit constructors | 6 |
| Read-only properties | 8 |
| Class methods | 2 |
| Static methods | 0 |
| Internal dependency relationships | 18 |
| Circular dependencies | 0 |
| Third-party runtime dependencies | 0 |

## Limitations and academic roadmap

- **Week 7 — Defensive Programming.** Extend malformed-record and constructor validation and consider realistic inventory limits.
- **Week 8 — Exception Handling.** Develop structured error handling and custom domain exceptions.
- **Week 9 — Unit Testing.** Build permanent, independent pytest tests for normal cases, boundaries and failures.

Other open limitations include ISBN checksum validation, automatic combined JSON migration, automatic weekly data movement, runtime configuration reloading, interrupted-save recovery and concurrent-write conflict resolution.
