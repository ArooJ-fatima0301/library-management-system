# Library Management System — Week 1

**Software Construction and Development · Superior University, Lahore**

This introductory semester project lets a librarian manage books, members and loans from a terminal. This README describes the corrected [Week 1 program](library.py) on `main`. The original `week1` tag points to `7a828a0`. The later commit `f0f29c0` corrected quantity validation and ISBN searching.

## Run

Use Python 3.10 or later. From the repository root in Windows PowerShell, run

```powershell
Set-Location .\week1_introduction
py library.py
```

The program opens `library_data.json` using a relative filename. **The working directory determines where records are loaded and saved.** Starting in this folder keeps Week 1 data separate from other versions.

## Learning objectives and structure

Practice procedural Python with descriptive names, lists, dictionaries, loops and conditions. Trace how an input changes inventory and how a saved loan appears in a report.

The single script keeps three lists of dictionaries named `books`, `members` and `loans`. [`main()`](library.py#L245) loads records and dispatches menu choices. A missing data file starts an empty library. [The storage functions](library.py#L16) read and write all three collections in one JSON object. Successful changes are saved during the operation.

## Menu

| Option | Operation |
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
| 0 | Exit |

## Borrowing and returns

| Member type | Maximum active loans | Loan duration |
|---|---:|---:|
| Student | 3 | 14 days |
| Staff | 5 | 30 days |

[Issuing](library.py#L112) requires an existing active member, a matching book and an available copy. A member cannot hold two open loans for the same ISBN. A successful issue subtracts one available copy and calculates the due date from today's date. A book with an active loan cannot be removed.

[Returning](library.py#L167) closes the matching open loan and restores one copy. The default fine is **Rs. 10 per overdue day**. A return on or before the due date costs nothing. For example, three late days cost Rs. 30.

## Corrections and limitations

- [Adding a book](library.py#L34) requires a positive whole number of copies. The program checks for decimal digits and a maximum length of 640 digits before integer conversion. Zero, negative, empty, nonnumeric and excessively long inputs return to the menu without adding a record. The 640-digit safeguard limits input length.
- [Search](library.py#L192) matches partial title, author, category and ISBN text without regard to case. A lowercase `x` can find an ISBN ending in uppercase `X`. Other operations still compare stored ISBN strings exactly after trimming input.
- Week 1 checks for duplicate ISBNs but does not enforce ISBN format or reject every blank field. It has no editing commands, configurable inventory ceiling or recovery from malformed JSON. The menu functions combine prompts, rules and persistence, which makes isolated testing difficult. [Week 2](../week2_good_functions/README.md) introduces smaller functions and editing.
