# Week 3 — Writing Understandable Code

Library Management System · Software Construction and Development · Superior University, Lahore

This offline Python application lets one librarian manage a catalogue, members
and loans from the terminal. Week 3 makes the rules easier to follow while
preserving the behavior established in [Week 2](../week2_good_functions/README.md).

## Run Week 3

Start PowerShell in the repository root. Use Python 3.10 or later with the
Windows `py` launcher. No external packages are required.

```powershell
Set-Location .\week3_understandable_code
py library.py
```

**The working directory determines which data file you use.** The commands
above keep books, members and loans in `week3_understandable_code/library_data.json`.
If the file is absent, the application starts with empty collections and creates
it on the first successful save. Running `py .\week3_understandable_code\library.py`
from the repository root shares the root `library_data.json` and can change that
data. Change into the weekly folder first to keep the snapshots separate.

## Menu and borrowing rules

| Option | Operation | Option | Operation |
|---:|---|---:|---|
| 1 | Add book | 7 | Search books |
| 2 | Remove book | 8 | Member loan history |
| 3 | Register member | 9 | Report: issued books |
| 4 | Deactivate member | 10 | Report: overdue loans |
| 5 | Issue book | 11 | Edit book |
| 6 | Return book | 12 | Edit member |
| 0 | Exit | | |

| Member | Maximum active loans | Loan period |
|---|---:|---:|
| Student | 3 | 14 days |
| Staff | 5 | 30 days |

Only active members can borrow available copies. Each member may have one
active loan per book. Returns restore one copy and incur **PKR 10 per overdue
day**, with no fine on the due date. Removal checks available copies against
the total, so it protects issued books when inventory counts are consistent.

## Learning objectives in the code

Week 2 separated terminal interaction from reusable, cohesive functions with
one responsibility and explicit inputs and outputs. Week 3 builds on that
design by making decisions, their order and their effects visible. The examples
below come from [library.py](library.py).

### Name the borrowing rules

```python
def has_free_copy(book):
    return book["available_copies"] > 0


def has_reached_limit(loans, member_id, max_books):
    return count_open_loans(loans, member_id) >= max_books


def has_active_loan_for_book(loans, member_id, isbn):
    return find_open_loan(loans, member_id, isbn) is not None
```

These predicates turn simple Boolean expressions into questions about stock,
borrowing limits and active loans. The last name makes clear that the rule
concerns a specific book, even when different books share a title.

### Use guard clauses to explain eligibility

The opening checks in `check_borrowing_eligibility()` handle failures early.

```python
    if member is None or book is None:
        return False, "Member or book not found.", None, None
    if not member["is_active"]:
        return False, "Member is not active.", None, None
    if not has_free_copy(book):
        return False, "No copy of this book is available.", None, None
```

The function checks, in order, that both records exist, the member is active,
a copy is available, the member is below the borrowing limit and there is no
duplicate active loan. The first failure returns immediately. For example, an
inactive member never reaches the availability check. This keeps the successful
path flat and preserves which message the librarian sees first.

The result is `(allowed, reason, book, loan_days)`. The Boolean gives the decision.
On rejection, `reason` explains why and the last two values are `None`. On success,
the reason is empty and the last two values identify the resolved book and loan
duration. Evaluation changes no records and performs no input, printing or saving.
After approval, `issue_book()` calculates the due date, creates the loan using
the stored ISBN and decreases availability by one.

### Short-circuit a condition

```python
def is_valid_member_type(member_type):
    return isinstance(member_type, str) and member_type in BORROWING_RULES
```

Python evaluates the right side of `and` only if the type check succeeds.
A list, for example, is rejected before Python tries to use it as a dictionary key.

### Separate matching from searching

```python
def book_matches(book, keyword):
    """True if the keyword appears in the title, author, category or ISBN."""
    fields = [book["title"], book["author"], book["category"], book["isbn"]]
    return any(keyword in field.lower() for field in fields)


def search_books(books, keyword):
    keyword = keyword.strip().lower()
    return [book for book in books if book_matches(book, keyword)]
```

`book_matches()` names the rule for one record. `search_books()` prepares the
keyword once and selects matching records. Partial matches ignore case. Press
Enter or type only whitespace to display the whole catalogue.

### Make menu flow explicit

`MENU_ACTIONS` maps the 12 menu choices to handler functions. After handling
exit separately, `main()` looks up the selected action.

```python
        action = MENU_ACTIONS.get(choice)
        if action is None:
            print("Invalid choice. Please enter a number from the menu.")
            continue
        action(data)
```

An invalid choice returns control to the menu loop. A valid choice calls its
handler directly, replacing the long Week 2 `if/elif` chain.

### Share the result and save decision

```python
def show_result_and_save(result, data):
    """Print the message of a (success, message) result and save if it succeeded."""
    success, message = result
    print(message)
    if success:
        save_data(data)
```

Eight handlers share this sequence. The names `success` and `message` explain
the two parts of the result, and the condition makes the save rule explicit.

## Ten corrections that restored Week 2 behavior

| Finding | Restored behavior |
|---|---|
| W3-01 | Quantity parsing accepts decimal characters, rejects invalid or overlong text before conversion and retries invalid input. |
| W3-02 | Adding and editing require positive integers, excluding Booleans. Edits preserve borrowed copies and allow zero available copies. |
| W3-03 | New ISBNs accept 10 or 13 ASCII digits, or nine ASCII digits followed by X or x. Spaces, hyphens and case are normalized. |
| W3-04 | Existing identifiers such as `1234` remain usable without rewriting stored records. |
| W3-05 | A unique exact ISBN takes priority. Ambiguous alternatives are rejected, keeping loans tied to the intended record. |
| W3-06 | New books cannot duplicate any equivalent normalized ISBN. |
| W3-07 | Registration rejects unsupported member types even when called directly. |
| W3-08 | Empty and whitespace-only menu searches display all books. |
| W3-09 | Returns resolve the book and active loan before changing either record. |
| W3-10 | Borrowing eligibility can be evaluated independently of issuing a book. |

## Code quality comparison

| Measurement | Finalized Week 2 | Original Week 3 | Corrected Week 3 |
|---|---:|---:|---:|
| Source lines | 544 | 502 | 544 |
| Functions | 60 | 61 | 64 |
| `main()` complexity | 15 | 4 | 4 |
| `issue_book()` complexity | 2 | 7 | 2 |
| `is_valid_isbn()` complexity | 7 | 2 | 6 |
| `search_books()` complexity | 4 | 3 | 3 |
| Independent eligibility | Yes | No | Yes |

Cyclomatic complexity values are estimates from Python's abstract syntax tree
(AST). They count decision paths, including Boolean branches and comprehensions.
Python represents `elif` chains as nested `if` nodes, so measured nesting can
exceed visible indentation. Eligibility retained an estimated complexity of 7
from finalized Week 2 while its measured conditional depth fell from 5 to 1.

Restoring ISBN validation raised its estimate from 2 to 6 because the original
Week 3 code omitted required checks. Fewer lines or branches alone cannot
establish code quality. The key question is whether readers can follow the
rules and whether the application still applies them correctly.

## Verification

| Verification suite | Passed | Failed | Unexecuted |
|---|---:|---:|---:|
| Original regression checks | 164 | 0 | 0 |
| Supplementary checks | 69 | 0 | 0 |
| **Total** | **233** | **0** | **0** |

The original checks included **15/15 independent eligibility checks**. The
combined coverage included all menu operations and exit, validation precedence,
short-circuit evaluation, and protection against unintended record changes.
In separate return scenarios, selecting `978-0132350884` or `9780132350884`
updated only the selected book and its loan. An orphaned loan with a missing
book was rejected without mutation.

These isolated in-memory checks had some overlapping coverage. Simulated
storage confirmed one save per successful state-changing operation and no save
for rejected operations in the tested cases. The checks do not establish
exhaustive correctness or verify physical disk recovery.

## Limitations and future work

The application remains a single procedural Python file with no classes.
Storage depends on the working directory. The 640-digit quantity limit protects
integer conversion and does not define a practical stock limit. ISBN validation
omits checksums. Protection against corrupted historical records is limited.
There is no permanent pytest suite yet.

| Week | Planned focus |
|---:|---|
| 4 | Modularity and separation of concerns |
| 5 | Classes and objects |
| 6 | Abstraction and polymorphism |
| 7 | Defensive programming |
| 8 | Exception and error handling |
| 9 | Unit testing with pytest |

## Conclusion

Week 3 makes borrowing decisions easier to trace through named conditions and
early returns. The menu mapping and shared save rule reduce repetition while
preserving established Week 2 behavior across the verified scenarios.
