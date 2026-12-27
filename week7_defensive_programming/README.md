# Week 7 — Defensive Programming

## 1. Project overview

This offline terminal application helps a librarian manage books, register members, issue and return copies, and calculate overdue fines. Week 7 builds on the finalized Week 6 application by checking what can enter the system and what must remain true after a change.

Consider a book with five copies and two open loans. Editing the total to three should leave one available. Editing it to one would lose track of a borrowed copy, so the application rejects the request before saving.

[Run the application](#21-running-the-application-and-menu-guide) · [Review the checks](#24-verification-results-and-historical-fixture-compatibility)

## 2. Week 7 learning objectives

- Distinguish valid input from a valid operation and a consistent collection of records.
- Express preconditions and object invariants through explicit checks.
- Test boundary conditions, including historical records that exceed a new policy limit.
- Use postconditions to detect programming mistakes and verify that rejected operations leave state unchanged.

## 3. Evolution from Week 6

Week 6 introduced interchangeable borrowing policies and storage backends. Week 7 keeps those nine classes and adds checks at the points where data enters or changes. A direct caller can bypass the terminal, and a saved record may come from an earlier policy. Each boundary therefore checks the assumptions it needs.

For example, the terminal can check that a quantity is an integer. Only a book knows how many copies are already borrowed, and only the complete set of records can establish whether the inventory agrees with the open loans.

## 4. Project structure

```text
week7_defensive_programming/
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

`main.py` dispatches menu actions and selects storage. `display.py` handles terminal interaction. `library.py` coordinates operations on the three domain modules in the `models` package. `validation.py` provides shared checks, `fines.py` handles dates and charges, `settings.py` initializes policies, and `storage.py` checks and persists complete collections.

## 5. Defensive programming concepts

Defensive programming makes assumptions explicit so invalid data can be rejected before it causes an incorrect change.

| Concept | Example in this application |
| --- | --- |
| Presence validation | A title must contain visible text. |
| Type validation | An active flag must be a Boolean. |
| Range validation | Available copies must lie between zero and total copies. |
| Format validation | New ISBNs use ASCII digits with an optional final X for ISBN-10. |
| Precondition | A return requires a matching open loan. |
| Guard clause | An inactive member receives an early rejection before inventory changes. |
| Object invariant | An open loan has a zero recorded fine. |
| Postcondition | A stock edit preserves the number of copies on loan. |
| Boundary condition | A due date may reach the last representable date but cannot exceed it. |
| Encapsulation | A caller closes a loan through a method that checks both date and fine. |
| Internal assertion | A successful close must leave the loan closed. |
| Defensive dependency validation | An injected backend must have callable load and save operations. |
| Cross-record consistency | Borrowed counts agree with open loans for each stored ISBN. |
| Safe state replacement | All three proposed snapshot collections must pass preparation before replacement. |

## 6. Multi-layer validation architecture

This conceptual diagram groups responsibilities. The arrows show how protections complement one another. Individual calls can enter at different layers, and loading starts at the storage boundary.

```mermaid
flowchart TD
    T[Terminal input validation] --> L[Library operation validation]
    D[Direct caller] --> L
    L --> M[Domain invariants]
    R[Reconstructed records] --> M
    M --> C[Complete-state consistency]
    C --> S[Storage preparation]
```

A valid individual record can still conflict with another record. For instance, two valid member objects with the same ID cannot identify a borrower unambiguously.

## 7. Shared validation helpers

The text predicate checks the type before calling a string method. A whitespace-only identifier fails without changing the spelling of a valid stored identifier.

[`validation.py`, line 9](validation.py#L9) · `is_non_empty`

```python
def is_non_empty(text):
    """Return True if the text has at least one visible character."""
    return isinstance(text, str) and bool(text.strip())
```

Python permits Booleans in many integer expressions. The strict integer check prevents `True` from becoming a copy count of one.

[`validation.py`, line 74](validation.py#L74) · `is_valid_quantity`

```python
def is_valid_quantity(quantity):
    """Only positive integers count as copies. Exclude Boolean values."""
    return type(quantity) is int and quantity > 0
```

A timestamp is also an instance of Python's `date` class. This predicate excludes timestamps from date-only loan fields.

[`validation.py`, line 27](validation.py#L27) · `is_date`

```python
def is_date(value):
    return isinstance(value, date) and not isinstance(value, datetime)
```

## 8. Configurable inventory policy

Three checks serve different purposes.

1. **Conversion safety.** `parse_positive_int` strips outer whitespace, accepts Unicode decimal digits and checks the 640-digit ceiling before converting once. A string can pass this technical check and still exceed the stock limit.
2. **Structural validity.** Total copies must be a positive integer. Available copies must be a nonnegative integer no greater than the total.
3. **Business policy.** The configured default is **1,000 copies per catalogue entry**. A historical total above the limit can stay unchanged or decrease. The application never reduces it automatically.

[`validation.py`, line 35](validation.py#L35) · `allowed_total`

```python
def allowed_total(quantity, current=0):
    """Allow legacy totals above the limit to stay unchanged or decrease."""
    return is_valid_quantity(quantity) and quantity <= max(current, MAX_COPIES)
```

The following verified cases assume the requested total can accommodate every borrowed copy.

| Existing total | Requested total | Expected result |
|---|---:|---|
| New book | 0 | Rejected |
| New book | 1 | Accepted |
| New book | 1000 | Accepted |
| New book | 1001 | Rejected |
| 5432 | 5432 | Accepted |
| 5432 | 5433 | Rejected |
| 5432 | 5000 | Accepted |
| 5000 | 5001 | Rejected |
| 5000 | 1000 | Accepted |
| 1000 | 1001 | Rejected |

When editing, `main.handle_edit_book` passes the current total to `display.ask_positive_int`. This permits legitimate historical values at the prompt. Each reduction lowers the ceiling until the normal configured maximum applies again.

## 9. Book invariants and protected attributes

A book requires meaningful ISBN, title, author and category text. New catalogue additions undergo strict ISBN format checks. Reconstruction accepts meaningful historical identifiers and structurally valid above-limit inventory. Omitting availability at construction means every copy is available. A persisted `null` is an explicitly supplied invalid value.

The ISBN and inventory counts are read-only through the public interface. Validated descriptive setters support individual edits. `update_details` checks the whole proposed edit before assigning fields.

[`models/book.py`, line 91](models/book.py#L91) · `Book.set_total_copies`

```python
    def set_total_copies(self, new_total):
        """Keep the borrowed count unchanged when adjusting valid stock totals."""
        if not allowed_total(new_total, self.total_copies):
            return False
        on_loan = self.copies_on_loan()
        if new_total < on_loan:
            return False
        self._total_copies = new_total
        self._available_copies = new_total - on_loan
        assert self.copies_on_loan() == on_loan
        return True
```

This calculation subtracts the original borrowed count from the new total. The last line checks the resulting postcondition.

## 10. Member validation and preserved polymorphism

Both concrete subclasses inherit the same constructor. A stored string such as `"False"` is truthy in Python, so the constructor checks the actual status type. The member ID, name and contact must contain meaningful text. No specific telephone or email format is required.

[`models/member.py`, line 21](models/member.py#L21) · `Member.__init__`

```python
    def __init__(self, member_id, name, contact, is_active=True):
        require_text("member_id", member_id)
        if type(is_active) is not bool:
            raise TypeError("is_active must be Boolean.")
        self.update_details(name, contact)
        self._member_id = member_id
        self._is_active = is_active
```

The ID, status and class-derived `member_type` are protected properties. `update_details` validates both fields before editing, while `deactivate` changes the status. Reconstruction selects the concrete subclass using the stored `type`. The library calls `member.max_books()` and `member.loan_days()`, letting Python select the student or staff implementation at runtime.

## 11. Loan invariants, date boundaries and fine validation

Each loan has a positive integer ID, meaningful member and ISBN references, and date-only issue and due dates. The due date cannot precede the issue date. A return date is either absent (`None`) or a date on or after issue. An empty date string is invalid.

Before adding a duration, the application checks how many days remain within Python's representable range.

[`fines.py`, line 18](fines.py#L18) · `can_calculate_due_date`

```python
def can_calculate_due_date(issue_date, loan_days):
    return (is_date(issue_date) and is_valid_quantity(loan_days)
            and loan_days <= (date.max - issue_date).days)
```

Recorded fines are nonnegative integers. Open loans carry zero. Reconstructing a completed loan preserves its recorded amount even if the current rate has changed. The public completion method rejects a second closure and validates both proposed values before assignment.

[`models/loan.py`, line 67](models/loan.py#L67) · `Loan.close`

```python
    def close(self, return_date, fine):
        if (not self.is_open() or not is_date(return_date)
                or return_date < self.issue_date or not is_nonnegative_int(fine)):
            return False
        self._return_date = return_date
        self._fine = fine
        assert not self.is_open()
        return True
```

## 12. Library preconditions and rejection conventions

| Interface | Result |
| --- | --- |
| Mutating business operation | `(success, message)`, including a reason for predictable rejection |
| `check_borrowing_eligibility` | `(allowed, reason, book, loan_days)` without mutation, terminal interaction or saving |
| `search_books`, `member_loans`, `overdue_report` | Invalid typed arguments raise `ValueError`. Blank search text lists the catalogue. |
| Ordinary lookup | Returns the matching object or `None` where applicable |

Eligibility checks missing member or book first, then inactive membership, unavailable stock, the borrowing limit and a duplicate open loan. Success supplies the resolved book and the member's loan period. Issuing uses that book's stored ISBN.

The library checks proposed changes and relevant state before mutation. For example, a return before issue leaves the loan and inventory unchanged. Predictable rejections do not request a save. If restoring a copy succeeds but closing the loan returns false, the library reverses the inventory change.

## 13. Unique loan identifier generation

Counting records can reuse an ID after gaps appear. With historical IDs `[9, 1, 3]` the next ID is 10. An empty collection starts at 1. No existing IDs are renumbered.

[`library.py`, line 84](library.py#L84) · `Library._next_loan_id`

```python
    def _next_loan_id(self):
        return max((loan.loan_id for loan in self._loans), default=0) + 1
```

## 14. Configuration validation

`settings.load_settings` requires a JSON object and checks that supplied student and staff policies are objects. A missing file or `{}` uses defaults. Each nested policy merges into a fresh dictionary, so changing only student loan days preserves the student limit and the staff policy. Older settings without the inventory key inherit the default ceiling.

The merged limits and durations must be positive integers. The daily fine rate must be a nonnegative integer. Booleans and numeric strings fail these checks. Invalid supplied values raise built-in errors. Unknown keys are retained without being applied as recognized rules. An empty file is malformed JSON.

Settings are initialized when the module loads. **Restart the application after editing the configuration.**

## 15. Storage and record reconstruction validation

The abstract `Storage` contract defines `load()` and `save(books, members, loans)`. `JsonStorage` uses a directory, while `InMemoryStorage` holds serialized snapshots. The library checks behavior at injection time, so a compatible duck-typed backend can supply the same operations.

[`library.py`, line 18](library.py#L18) · `Library.__init__`

```python
    def __init__(self, storage):
        if not all(callable(getattr(storage, op, None)) for op in ("load", "save")):
            raise TypeError("Storage requires callable load and save methods.")
        state = storage.load()
        validate_state(state)
        books, members, loans = state
```

The backend must return three collections of the appropriate domain objects. For JSON reconstruction, `_restore` requires arrays of dictionary records. The model reconstruction functions check required fields, member classification, dates and domain invariants. Malformed records are rejected without silently skipping or rewriting them.

## 16. Cross-record consistency and historical compatibility

`validate_state` rejects duplicate exact book, member and loan identifiers. Open loans require existing books and members, and each active member/book pair must be unique. For each exact stored ISBN, **total copies − available copies = matching active loans**.

[`storage.py`, line 22](storage.py#L22) · `consistency_error`

```python
def consistency_error(books, members, loans):
    """Use exact stored identifiers. Completed loans can outlive catalogue entries."""
    counts = {book.isbn: 0 for book in books}
    member_ids = {member.member_id for member in members}
    active = set()
    for loan in loans:
        if not loan.is_open():
            continue
        if loan.isbn not in counts or loan.member_id not in member_ids:
            return "Open loan references a missing book or member."
        key = (loan.member_id, loan.isbn)
        if key in active:
            return "Duplicate active loan."
        active.add(key)
        counts[loan.isbn] += 1
    for book in books:
        if counts[book.isbn] != book.copies_on_loan():
            return "Inventory does not match active loans."
    return None
```

If `978-0132350884` and `9780132350884` both exist, each exact spelling selects its own record. The alternative `978 0132350884` has no exact match and normalizes to both, so lookup rejects it. A unique normalized fallback remains valid. New additions cannot create another normalized equivalent.

Completed history may reference a book removed after return. Existing loans remain valid when a member becomes inactive or the borrowing policy changes. Inactive members can return outstanding copies.

## 17. Snapshot isolation and safe replacement

The library copies list containers on load and returns shallow list views. Clearing a view leaves the managed list intact. The objects inside the view still belong to the same library. Separate loads from in-memory storage reconstruct independent objects.

[`storage.py`, line 69](storage.py#L69) · `_prepare`

```python
def _prepare(books, members, loans):
    validate_state((books, members, loans))
    snapshot = tuple([item.to_dict() for item in items] for items in (books, members, loans))
    # Validate serialized fields and JSON compatibility before replacing any collection.
    _restore(*snapshot)
    json.dumps(snapshot)
    return snapshot
```

[`storage.py`, line 134](storage.py#L134) · `InMemoryStorage.save`

```python
    def save(self, books, members, loans):
        self._books, self._members, self._loans = _prepare(books, members, loans)
```

Python evaluates the right-hand side before assigning any collection. In verification, preparation failures in the first, second and third collections each preserved the entire previous snapshot. A successful save sets the values for future loads. Existing consumers retain their own objects.

`JsonStorage` also prepares and checks serializability before starting collection writes. A physical interruption can still leave files out of sync.

## 18. Postconditions and assertions

The inventory guard below rejects an unavailable copy explicitly. The assertion checks the result of a successful transition.

[`models/book.py`, line 71](models/book.py#L71) · `Book.take_copy`

```python
    def take_copy(self):
        """Take one copy off the shelf. Return False if no copy is available."""
        if not self.is_available():
            return False
        self._available_copies -= 1
        assert 0 <= self._available_copies <= self._total_copies
        return True
```

Together with the stock-edit and loan-closure examples above, these are the three application assertions. Python can omit `assert` statements under `-O` optimization. Input, configuration and record validation therefore use explicit conditions that remain active in optimized execution.

## 19. Class architecture and module dependencies

Hollow triangles show inheritance. The library manages collections of domain objects and holds an injected backend. The dotted links from `Loan` represent stored identifiers. A loan holds no direct reference to a `Book` or `Member` object.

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
    Library --> Storage : injected backend
    Loan ..> Book : isbn
    Loan ..> Member : member_id
```

Each arrow in the next diagram represents an internal import from the source module to the module it uses. The package marker has no internal imports.

```mermaid
flowchart LR
    main --> display
    main --> library
    main --> storage
    main --> settings
    display --> validation
    library --> validation
    library --> fines
    library --> storage
    library --> book[models.book]
    library --> member[models.member]
    library --> loan[models.loan]
    storage --> book
    storage --> member
    storage --> loan
    validation --> settings
    fines --> settings
    fines --> validation
    book --> validation
    member --> settings
    member --> validation
    loan --> fines
    loan --> validation
    marker[models.__init__]
```

Four imports account for the increase from 18 to 22 relationships.

- `library → storage` shares `validate_state` and `consistency_error`. The library depends on these helpers while the caller still selects and injects the concrete backend.
- `fines → validation` reuses date and integer checks.
- `models.member → validation` checks required text and record fields.
- `models.loan → validation` checks identifiers, dates, numerical values and record structure.

## 20. Business rules and configuration

The supplied [data/settings.json](data/settings.json) contains the following policy values.

```json
{
  "daily_fine_rate": 10,
  "max_copies_per_book": 1000,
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

Students may hold three active loans for 14 days each. Staff may hold five for 30 days each. A book with an active loan cannot be removed. A valid return on or before the due date incurs no charge. Three days late costs PKR 30 at the default rate. Setting the rate to zero permits fine-free borrowing.

## 21. Running the application and menu guide

The project requires Python 3.10 or later and uses only the standard library. From the repository root in Windows PowerShell, run

```powershell
Set-Location .\week7_defensive_programming
py main.py
```

| Choice | Operation |
|---|---|
| 1 | Add book |
| 2 | Remove book |
| 3 | Register member |
| 4 | Deactivate member |
| 5 | Issue book |
| 6 | Return book |
| 7 | Search books |
| 8 | Member loan history |
| 9 | Issued books report |
| 10 | Overdue loans report |
| 11 | Edit book |
| 12 | Edit member |
| 0 | Exit |

Use choice 7 with an empty search to browse the catalogue. Search matches parts of the title, author, category or ISBN without regard to case. Choice 8 includes completed loans, while choice 9 lists open loans. Invalid selections display a message and return to the menu.

## 22. JSON persistence behavior

`settings.py` resolves the Week 7 `data/` directory relative to the module file. The supplied configuration is intended for version control. The three record files are generated during use and are absent from the supplied tree.

| Path | Purpose |
| --- | --- |
| `data/settings.json` | Included configuration, loaded at startup |
| `data/books.json` | ISBN, descriptive fields and inventory counts |
| `data/members.json` | Member ID, name, contact, classification and active flag |
| `data/loans.json` | Loan ID, member ID, stored ISBN, issue, due and return dates, and fine |

Each missing collection loads as an empty list. The combined state must still pass consistency checks. For example, a missing books file cannot satisfy an existing open loan. Dates use ISO strings, with `null` for an open loan's return date.

A successful mutation requests one logical save. The JSON backend writes three separate arrays. The weekly `.gitignore` excludes those record files, `__pycache__/`, `*.pyc`, `*.tmp` and `.vscode/`. It leaves the settings file eligible for tracking. Records stay within their own milestone.

## 23. Implementation corrections and source statistics

### Approved corrections

Source locations refer to this weekly directory. Model files are under `models/`.

| ID | Previous problem | Defensive change and location | Result |
| --- | --- | --- | --- |
| W7-01 | Impossible inventory at construction | Check types and bounds in `models/book.py:9,119` | Invalid counts and persisted null availability fail |
| W7-02 | Blank book details | Validate all fields in `models/book.py:85` and `library.py:88,107` | Rejected edits preserve prior details |
| W7-03 | Missing member fields | Require text in `models/member.py:21,56` | Both subclasses enforce the same rules |
| W7-04 | Truthy string status | Require Boolean status in `models/member.py:21` | A string cannot activate a member |
| W7-05 | Inconsistent loan records | Check IDs, dates and fine state in `models/loan.py:8,88` | Invalid history fails reconstruction |
| W7-06 | Invalid completion date or fine | Guard `close` in `models/loan.py:67` | Rejected closure leaves the loan unchanged |
| W7-07 | Invalid dates and overflowing arithmetic | Check dates in `fines.py:18,29` and `library.py:204,221,254` | Unrepresentable dates fail before mutation |
| W7-08 | ID reuse after gaps | Use maximum ID in `library.py:84` | Existing IDs remain stable |
| W7-09 | Invalid query types | Guard list queries in `library.py:141,247,254` | Invalid inputs raise a defined error |
| W7-10 | Invalid settings structures | Check dictionaries in `settings.py:28` | Malformed structures fail before use |
| W7-11 | Invalid policy numbers | Validate merged values in `settings.py:23,28` | Strings, Booleans and invalid ranges fail |
| W7-12 | Invalid stored records | Check arrays and required fields in `storage.py:58` and `validation.py:19` | Invalid records cannot load silently |
| W7-13 | Duplicate identifiers | Check exact IDs in `storage.py:16,43` | Duplicate identities fail validation |
| W7-14 | Broken references and stock mismatches | Reconcile open loans in `storage.py:22` | Inconsistent state is rejected |
| W7-15 | Incompatible storage inputs | Check backend in `library.py:18` and collections and paths in `storage.py:43,93,128` | Compatible substitutes remain usable |
| W7-16 | Partial snapshot replacement | Prepare all records in `storage.py:69,134` | Failed preparation preserves the snapshot |
| W7-17 | Predictable failure after mutation | Check state and arguments in `library.py:29,88,107,204,221` | Verified rejections make no save |
| W7-18 | Uncontrolled field assignment | Protect properties in `models/book.py:26`, `models/member.py:30` and `models/loan.py:29` | Invalid public assignments fail |

### Source measurements

Physical lines include comments and blank lines. Standalone functions are module-level definitions. Class-defined methods include constructors, getters, setters and abstract declarations. The categories overlap. Dependency counts use distinct directed module pairs.

| Metric | Week 6 | Week 7 |
|---|---:|---:|
| Python modules | 11 | 11 |
| Physical source lines | 878 | 1166 |
| Standalone functions | 44 | 56 |
| Classes | 9 | 9 |
| Abstract classes | 2 | 2 |
| Concrete subclasses | 4 | 4 |
| Class-defined methods | 67 | 84 |
| Abstract methods | 4 | 4 |
| Concrete overrides | 8 | 8 |
| Explicit constructors | 6 | 6 |
| Property getters | 8 | 21 |
| Validated setters | 0 | 3 |
| Read-only properties | 8 | 18 |
| Class methods | 2 | 2 |
| Static methods | 0 | 0 |
| Internal dependencies | 18 | 22 |
| Circular dependencies | 0 | 0 |
| Third-party runtime dependencies | 0 | 0 |
| Application assertions | 0 | 3 |

## 24. Verification results and historical fixture compatibility

These results come from the Week 7 implementation verification using Python 3.15.2, simulated terminal interaction and isolated in-memory records. Documentation finalization did not rerun the functional suites.

### A. Copied baseline

Before any implementation changes, the unchanged copy of Week 6 passed **567 of 568** historical checks. The only unsuccessful expectation was automatic migration from an older combined JSON file.

### B. Unchanged historical harnesses against Week 7

| Suite | Total | Passed | Failed expectations | Unreached |
|---|---:|---:|---:|---:|
| Original regression | 164 | 54 | 0 | 110 |
| Supplementary regression | 69 | 0 | 0 | 69 |
| Original modularity | 26 | 25 | 1 | 0 |
| Additional Week 4 | 81 | 22 | 1 | 58 |
| Existing Week 5 | 67 | 49 | 0 | 18 |
| Additional Week 5 focused | 49 | 0 | 0 | 49 |
| Original Week 6-specific | 59 | 23 | 0 | 36 |
| Additional Week 6 focused | 53 | 6 | 0 | 47 |
| Total | 568 | 179 | 2 | 387 |

The two failed expectations were the deferred combined JSON migration and the exact Week 6 dependency graph. Section 19 identifies the four added imports. Some suites stopped while building fixtures because Week 7 rejected their setup. The **387 unreached checks** did not execute and receive no pass credit.

### C. Separately adapted historical verification

The separate run supplied compatible starting records and exercised selected downstream guards in isolation. Some deliberately damaged states were introduced in the test harness after valid initialization. Such checks establish how a guard responds if reached. They do not establish that normal loading accepts the damaged state.

| Historical group | Earlier fixture assumption | Separate adaptation |
| --- | --- | --- |
| Original regression and supplementary returns | Borrowed stock or open loans could be supplied without related collections | Supply matching test records for the procedural adapters |
| Supplementary precedence and Week 5 guards | Invalid status, inventory or duplicate loans could be set up before loading | Prepare isolated state to exercise short-circuit behavior separately |
| Week 4 graph and overrides | The old graph and members with blank fields were accepted | Check the Week 7 graph and use meaningful member details |
| Week 4 historical lookup | A stored ISBN could be reassigned after construction | Construct the book with the intended identifier |
| Week 5 orphan returns | A library could start with missing references | Exercise the return guard independently of reconstruction |
| Week 6 policy overrides | Objects from separate module loads shared class identity | Build fixtures from the same loaded module environment |
| Week 6 snapshot and removal | A loan could change without the corresponding inventory movement | Reconcile stock before saving or loading |

| Suite | Checks | Passed |
|---|---:|---:|
| Original regression | 164 | 164 |
| Supplementary regression | 69 | 69 |
| Original modularity | 26 | 25 |
| Additional Week 4 | 81 | 81 |
| Existing Week 5 | 67 | 67 |
| Additional Week 5 focused | 49 | 49 |
| Original Week 6-specific | 59 | 59 |
| Additional Week 6 focused | 53 | 53 |
| Total | 568 | 567 |

The **adapted pass rate was 99.82%**. Automatic combined JSON migration remained the sole unsuccessful expectation in this run.

### Additional implementation checks

| Verification group | Recorded result |
| --- | --- |
| Exploratory probes | 66/66 scenarios accounted for, including earlier rejections |
| Focused conditions | 299/299 passed in normal execution |
| Optimized execution | The same 299/299 passed with `-O` |
| Independent eligibility | 27/27 passed |
| Protected public assignment | 18/18 passed within the focused checks |
| Compilation | All 11 modules compiled |
| Menu | All 12 operations, exit and invalid selection exercised |
| Simulated persistence | Eight successful mutations, eight logical saves and 24 simulated collection writes |

Verified rejections and read-only operations caused no unintended saves. These checks overlap. Normal and optimized executions cover 299 distinct focused conditions, so counting 598 unique requirements would double-count them.

In the original T01–T02 sequence, the first invalid closure previously left a completed loan. Week 7 rejected T01 and left the loan open. The next valid closure therefore succeeded. A subsequent attempt returned `False`, independently verifying repeated-completion protection. The malformed JSON probe observed `JSONDecodeError`. Recovery remains deferred.

## 25. Known limitations and learning outcomes

Week 7 uses built-in validation errors. Custom domain exceptions such as `BookNotAvailableError` and user-facing handling of filesystem errors and malformed JSON are deferred. There is no interrupted-save recovery, atomic multi-file transaction or concurrent-write protection.

The application does not automatically migrate combined JSON data or move records between weeks. ISBN checks cover format only. Complete-state validation adds processing that has not been benchmarked. Python's underscore-prefixed attributes remain accessible to deliberate manipulation. The isolated checks are neither exhaustive nor a permanent pytest suite, and simulated writes cannot establish physical disk reliability.

The main learning outcome is deciding **where a rule can be enforced**. Focused validation functions and readable guards preserve good function design and understandable code. Module boundaries separate prompts, rules and storage. Classes and objects encapsulate valid transitions, polymorphism selects borrowing policies, and storage abstraction with dependency injection keeps the backend replaceable.

The next planned milestone is **Week 8 — Exception Handling**.
