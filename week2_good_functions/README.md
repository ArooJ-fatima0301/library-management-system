# Week 2 — Writing Good Functions

Library Management System · Software Construction and Development · Superior University, Lahore

This offline terminal application lets one librarian manage books and members,
issue and return books, search the catalogue, and view loan history and overdue reports.
Press Enter at the search prompt to list all books.

## Run Week 2

From the repository root, use PowerShell with Python 3.10 or later.
The application uses only the standard library.

```powershell
Set-Location week2_good_functions
py library.py
```

The program reads and saves `library_data.json` in the **current working directory**.
The commands above keep Week 2 data in this folder. Running
`py week2_good_functions/library.py` from the repository root instead uses the
root data file. With no file present, the program starts empty and creates the
file on the first successful save.

## Learning objectives and design

Week 2 builds on Week 1 by giving each function a focused responsibility,
passing records explicitly, and separating decisions from input, printing and saving.
Book and member editing are available through menu options 11 and 12.

Validation and lookup functions check inputs and locate records. Record builders
create dictionaries. Catalogue, member and loan operations return results to menu
handlers. Date and fine helpers serve both returns and reports. Formatting helpers
produce text, while storage functions load and save JSON.

Three helpers illustrate these objectives.

- `is_valid_quantity()` checks that an inventory count is a positive integer and excludes Booleans.
- `matching_books()` finds equivalent ISBNs across case, spaces and hyphens.
  The lookup prefers an exact stored identifier and rejects ambiguous alternatives.
- `check_borrowing_eligibility()` checks membership, availability, limits and duplicate
  loans without changing records. It returns the decision, reason, book and loan duration.
  `issue_book()` creates the loan and updates availability after approval.

## Borrowing rules

| Member | Maximum active loans | Loan period |
|---|---:|---:|
| Student | 3 | 14 days |
| Staff | 5 | 30 days |

Only active members may borrow available books. A member cannot have two open
loans for the same book. The default fine is PKR 10 per day after the due date.

## Six defects resolved

1. Quantity parsing rejects unsupported numeric characters before conversion.
2. Inputs longer than 640 digits are rejected before integer conversion.
3. New books accept ISBN-10 ending in `X` or `x`, numeric ISBN-10 and numeric ISBN-13.
4. Existing Week 1 identifiers such as `1234` remain usable without rewriting stored ISBNs.
5. Direct add and update operations reject invalid quantities before changing inventory.
6. New ISBNs require ASCII digits in numeric positions.

## Verification and limitations

All **164 isolated checks passed**, covering parsing, inventory, members, loans,
legacy ISBN collisions, searching, menus and JSON round trips. These checks ran
in memory with simulated storage. There is no permanent pytest suite yet.

ISBN validation checks format only. Week 3 covers control flow, Week 4 covers
modules, configuration and storage paths, and Weeks 5–6 introduce classes and
abstraction. Weeks 7–9 cover defensive validation, error handling, safer file
writes and permanent pytest tests.
