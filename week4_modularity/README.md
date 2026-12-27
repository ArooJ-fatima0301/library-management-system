# Week 4 — Modularity and Separation of Concerns

Library Management System · Software Construction and Development · Superior University, Lahore

## Learning objectives

- **Modularity** divides a program into parts that can be understood separately.
- **Separation of concerns** assigns decisions, terminal interaction and file access to different modules.
- **High cohesion** keeps related work together. For example, due dates and late fees belong in the same module.
- **Loose coupling** lets the librarian's menu change without changing the borrowing rules.
- **Information hiding** keeps file names and JSON reading details inside storage.
- **Explicit interfaces** tell callers which functions to use, what arguments to pass and what results to expect.
- **Dependency direction** lets the coordinator call specialist modules without those modules importing the coordinator.

## Project overview

A librarian uses a terminal menu to manage a catalogue, members and loans. Week 3 kept the procedural functions in one file. Week 4 groups those functions into seven modules. To trace a loan, start with the menu handler, follow the borrowing decision and then see when the records are saved.

## Project structure

```text
week4_modularity/
├── main.py
├── library.py
├── validation.py
├── display.py
├── fines.py
├── storage.py
├── settings.py
├── data/
│   ├── settings.json   (required project configuration)
│   ├── books.json      (generated locally)
│   ├── members.json    (generated locally)
│   └── loans.json      (generated locally)
├── .gitignore
└── README.md
```

Only settings.json ships in the data directory. The three record files appear after a successful save.

## Module responsibilities

| Module | Primary responsibility |
|---|---|
| main.py | Load records, dispatch menu choices and coordinate saves |
| display.py | Prompt the librarian and format terminal output |
| library.py | Apply catalogue, membership and borrowing rules and assemble reports |
| validation.py | Check quantities, identifiers, member types and text |
| fines.py | Calculate dates, overdue days and fines |
| storage.py | Read and write the three JSON collections |
| settings.py | Locate the data directory and load borrowing policies |

## Architecture and dependencies

Each arrow points from a module to a module it imports.

```mermaid
graph TD
    main --> display
    main --> library
    main --> storage
    display --> validation
    library --> validation
    library --> fines
    library --> settings
    validation --> settings
    fines --> settings
    storage --> settings
```

Every path ends at settings, which imports no project module. No path leads back to its starting point, so there are no cycles. Display can catch invalid input early. Library can check the same rules when called directly, without importing display or asking for input.

## Information hiding

The coordinator calls `load_data()` to receive the collections and `save_data(data)` to persist them. Inside storage, `_path()` builds a file path and `_read_list()` reads a collection. The leading underscore signals internal use by convention. Python still permits direct access.

## Application workflow

1. Display shows the menu and collects input.
2. Main dispatches the choice to a handler.
3. Library decides whether the operation is allowed. For example, issuing a book requires an eligible member and an available copy.
4. Shared validation checks inputs, and fines handles independent date and fee calculations.
5. Library returns the result to main, which asks display to show it.
6. Main calls storage after a successful change. Queries need no save. Rejected operations triggered no saves in the verified scenarios.

## Functional features

| Choice | Operation | Choice | Operation |
|---|---|---|---|
| 1 | Add book | 7 | Search books |
| 2 | Remove book | 8 | Member loan history |
| 3 | Register member | 9 | Issued books report |
| 4 | Deactivate member | 10 | Overdue loans report |
| 5 | Issue book | 11 | Edit book |
| 6 | Return book | 12 | Edit member |
| 0 | Exit | | |

## Business rules

| Member | Default maximum active loans | Default loan period |
|---|---:|---:|
| Student | 3 | 14 days |
| Staff | 5 | 30 days |

The default fine is PKR 10 per overdue day. A book returned three days late costs PKR 30. Inactive members cannot borrow. A loan requires an available copy and a member below the borrowing limit. A member cannot hold two active loans for the same ISBN. Removal requires all copies to be available, which protects issued books when inventory counts are consistent.

## Configuration

`data/settings.json` supplies the limits, periods and fine rate above. Missing settings fall back to defaults. Each load builds independent student and staff dictionaries so editing a loaded policy leaves the defaults and other loads unchanged.

For example, this hypothetical partial configuration changes only the student loan period. The student limit stays at three, and the staff policy and fine rate retain their defaults.

```json
{
  "student": {"loan_days": 21}
}
```

Settings load during import. Restart the application to apply configuration changes.

## Storage

Settings locates the data directory relative to its own module, so both launch commands below use the same files. Missing record files initially yield empty collections. One logical save writes books.json, members.json and loans.json separately. Keep these generated records out of Git.

Earlier combined `library_data.json` files are never imported or migrated automatically. Historical ISBN compatibility means the application can resolve older identifiers in records already loaded into memory. It does not transfer those records between storage formats.

## Improvements over Week 3

The historical regression checks preserved the verified Week 3 behavior while moving terminal interaction and persistence out of business operations.

- Shared quantity checks accept positive whole numbers and guard conversion of excessively long input.
- New ISBNs lose spaces and hyphens and use uppercase. Validation accepts 10 or 13 ASCII digits or nine digits followed by X. It rejects normalized duplicates.
- Existing records use exact-first lookup. If two stored identifiers differ only by separators, an exact match selects the intended book. An ambiguous normalized lookup is rejected.
- `check_borrowing_eligibility()` checks a proposed loan independently of issuing it. Returns require a matching book and active loan before records change.
- Nested configuration merging preserves unspecified defaults.

## Running the application

Use Python 3.10 or later with the Windows Python launcher. All runtime dependencies come from the standard library.

From the repository root

```powershell
py week4_modularity/main.py
```

Alternatively, enter the Week 4 directory and run the script there.

```powershell
cd week4_modularity
py main.py
```

## Verification results

| Verification suite | Passed | Failed |
|---|---:|---:|
| Original regression | 164 | 0 |
| Supplementary regression | 69 | 0 |
| Original modularity | 25 | 1 |
| Additional verification | 81 | 0 |
| **Total** | **339** | **1** |

Isolated in-memory checks simulated terminal input and file access. Some groups cover the same behavior. The counts describe checks executed, with no permanent pytest files. The single failed expectation was automatic loading of earlier combined JSON data, which remains deferred.

## Known limitations

- Configuration reads occur during import and changes require a restart.
- Earlier combined files require separate migration.
- ISBN format checks omit checksum verification.
- Physical filesystem persistence, disk failure recovery and recovery from interrupted saves remain unverified.
- Comprehensive validation of malformed data is deferred.

## Future academic progression

| Week | Topic | Next learning goal |
|---|---|---|
| 5 | Classes and Objects | Group state and behavior in books, members and loans |
| 6 | Abstraction and Polymorphism | Express different member policies through a common interface |
| 7 | Defensive Programming | Check boundaries and malformed records |
| 8 | Exception and Error Handling | Handle failures at appropriate module boundaries |
| 9 | Unit Testing with pytest | Turn selected scenarios into repeatable independent tests |
