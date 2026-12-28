# Library Management System

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Command-line application](https://img.shields.io/badge/Interface-CLI-334155)
![JSON persistence](https://img.shields.io/badge/Persistence-JSON-7353BA)
![Week 9 completed](https://img.shields.io/badge/Week_9-completed-16704A)
![pytest 244 passing tests](https://img.shields.io/badge/pytest-244_passing-16704A)
![Software Construction and Development](https://img.shields.io/badge/Course-Software_Construction_and_Development-245578)

An offline, menu-driven Python application for a single librarian. Track copies by ISBN, issue books to students and staff, and see which loans are overdue.

**[Run Week 9](#getting-started)** · [Explore the weekly versions](#weekly-development-roadmap) · [Read the development guide](GUIDE.md)

## Contents

- [Project overview](#project-overview) · [Current status](#current-status) · [Key features](#key-features)
- [Getting started](#getting-started) · [Business rules](#business-rules) · [Automated testing](#automated-testing)
- [Technology stack](#technology-stack) · [Architecture](#architecture) · [Repository structure](#repository-structure)
- [Weekly development roadmap](#weekly-development-roadmap) · [Documentation](#documentation)
- [Known limitations](#known-limitations) · [Future development](#future-development) · [Author](#author)

## Project overview

Each weekly directory preserves a working stage of the same semester project. Follow the issue-book operation across versions to see how a procedural workflow evolved into a library service with member-specific borrowing policies, input checks, explicit exceptions and automated tests.

## Current status

**Weeks 1–9 are implemented, tested, documented and published.** [Week 9](week9_automated_testing/README.md) is the latest implementation. Later milestones await instructor lectures. The badges summarize the recorded Week 9 milestone.

## Key features

- **Catalogue** — Add, edit and remove books. Search by title, author, category or ISBN. A blank search lists the entire catalogue.
- **Membership** — Register students and staff, edit names and contact details, deactivate members and review individual loan histories.
- **Circulation** — Issue and return copies, track availability, assign due dates and calculate overdue fines.
- **Reports** — List all issued books or focus on overdue loans.
- **Persistence and reliability** — Save records locally in JSON. Defensive checks protect inventory consistency, exception handlers report failures and automated regression tests exercise successful and rejected operations.

## Getting started

Install Git and Python 3.10 or later with the Windows Python launcher. In PowerShell, run the following commands.

```powershell
git clone https://github.com/ArooJ-fatima0301/library-management-system.git
cd library-management-system
Set-Location .\week9_automated_testing
py main.py
```

Choose **1** to add a book, **3** to register a member and **5** to issue the book. Use **9** to check the issued-books report and **0** to exit. The menu runs offline with the Python standard library alone.

## Business rules

The [Week 9 settings](week9_automated_testing/data/settings.json) define these defaults.

| Member type | Maximum active loans | Loan duration |
| --- | ---: | ---: |
| Student | 3 | 14 days |
| Staff | 5 | 30 days |

- **Fines** accrue at **PKR 10 per overdue day**. A return on the due date costs nothing. Three days late costs PKR 30.
- **Inventory** accepts 1–1,000 copies per new ISBN. An existing total above the configured maximum may stay unchanged or decrease. An edit must leave enough copies to cover all active loans.
- **Issuing** requires an active member below their limit and an available copy. A member may have only one active loan per ISBN.
- **Returns and removal** — Issuing reduces availability by one and returning restores one copy. Books with active loans cannot be removed.

## Automated testing

From `week9_automated_testing`, install the [development requirements](week9_automated_testing/requirements-dev.txt) and run the [test suite](week9_automated_testing/tests/).

```powershell
py -m pip install -r requirements-dev.txt
py -B -m pytest -p no:cacheprovider -ra
```

The [Week 9 report](week9_automated_testing/README.md) records the following normal run with **Python 3.15.2** and **pytest 9.2.0**.

| Test modules | Permanent tests collected | Passed | Failed | Errors | Skipped | Pass rate |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 244 | 244 | 0 | 0 | 0 | 100% |

The pass rate measures how many collected tests passed. Source line and branch coverage were not measured.

## Technology stack

| Role | Tools | Purpose |
| --- | --- | --- |
| Runtime | Python 3.10+ and standard library | Terminal input, dates, business logic and file handling |
| Persistence | JSON | Local books, members, loans and configuration |
| Development only | pytest | Automated regression testing |
| Version control and publishing | Git and GitHub | Commit history, weekly tags and published documentation |
| Optional editor | VS Code | Editing and running Python from an integrated terminal |

## Architecture

[main.py](week9_automated_testing/main.py) constructs the [Library service](week9_automated_testing/library.py) with a JSON backend. The service applies borrowing rules and checks record consistency before saving. The arrows show calls, configuration sources and error handling. Dashed arrows show test dependencies.

```mermaid
flowchart TD
    subgraph App["Week 9 application"]
        UI["Terminal · main.py and display.py"] --> Service["Library"]
        UI -->|constructs| JSONStore["JsonStorage"]
        Service --> Models["Book, Loan, Member, StudentMember and StaffMember"]
        Service --> Checks["validation.py and fines.py"]
        Checks --> Config["settings.py"]
        Config --> Settings["data/settings.json"]
        Service --> Store["Storage interface"]
        JSONStore -->|implements| Store
        Memory["InMemoryStorage"] -->|implements| Store
        JSONStore --> Files["books.json, members.json and loans.json"]
        Service -->|raises| Errors["Domain and storage exceptions"]
        JSONStore -->|raises| Errors
        Errors -->|handled by| UI
    end
    subgraph Tests["Automated testing"]
        Suite["pytest · 10 test modules"] --> Fixtures["conftest.py fixtures"]
    end
    Suite -.-> Service
    Fixtures -.-> Memory
    Suite -.-> JSONStore
```

The [storage module](week9_automated_testing/storage.py) provides both backends. Tests use fresh in-memory state and temporary paths for file operations. The terminal catches `BookNotAvailableError` during issuing and reports configuration, load and save failures.

## Repository structure

Selected tracked files and directories are shown below.

```text
library-management-system/
├── README.md
├── GUIDE.md
├── library.py
├── week1_introduction/
├── week2_good_functions/
├── week3_understandable_code/
├── week4_modularity/
├── week5_classes_objects/
├── week6_abstraction_polymorphism/
├── week7_defensive_programming/
├── week8_exception_handling/
└── week9_automated_testing/
    ├── README.md
    ├── main.py
    ├── display.py
    ├── library.py
    ├── models/
    ├── validation.py
    ├── fines.py
    ├── exceptions.py
    ├── settings.py
    ├── storage.py
    ├── data/
    │   └── settings.json
    ├── pytest.ini
    ├── requirements-dev.txt
    └── tests/
```

The root [library.py](library.py) preserves the historical Week 1 baseline. Start the latest version with [Week 9 main.py](week9_automated_testing/main.py).

## Weekly development roadmap

| Week | Academic topic | Major contribution | Status | Documentation |
| ---: | --- | --- | --- | --- |
| 1 | Introduction to software construction | Built the first procedural menu and saved records to JSON. | Complete | [Week 1 README](week1_introduction/README.md) |
| 2 | Writing good functions | Split operations into focused functions with explicit inputs and results. | Complete | [Week 2 README](week2_good_functions/README.md) |
| 3 | Writing understandable code | Used guard clauses and named conditions to simplify decisions. | Complete | [Week 3 README](week3_understandable_code/README.md) |
| 4 | Modularity and separation of concerns | Separated the menu, library operations, storage and validation. | Complete | [Week 4 README](week4_modularity/README.md) |
| 5 | Classes and objects | Moved book, member and loan state into domain objects. | Complete | [Week 5 README](week5_classes_objects/README.md) |
| 6 | Abstraction and polymorphism | Introduced member subclasses and interchangeable storage implementations. | Complete | [Week 6 README](week6_abstraction_polymorphism/README.md) |
| 7 | Defensive programming | Checked input boundaries and internal consistency. | Complete | [Week 7 README](week7_defensive_programming/README.md) |
| 8 | Exception and error handling | Handled unavailable books and storage failures at the terminal boundary. | Complete | [Week 8 README](week8_exception_handling/README.md) |
| 9 | Unit testing with pytest | Added regression tests with isolated fixtures and temporary storage. | Complete | [Week 9 README](week9_automated_testing/README.md) |

## Documentation

Use the [development guide](GUIDE.md) for project history and the [weekly READMEs](#weekly-development-roadmap) for lecture objectives and implementation decisions. For reproducible testing, see the [test modules](week9_automated_testing/tests/) and [dependency specification](week9_automated_testing/requirements-dev.txt).

## Known limitations

- Automatic migration from the historical combined JSON file to separate record files is deferred.
- Multi-file saves are not atomic. A failed save ends the session without automatic rollback. Check the record files before restarting.
- The application assumes one librarian at a time and provides no concurrent-write protection.
- The recorded suite verifies Python 3.15.2 only. Other target versions and source-code coverage remain unverified.

## Future development

The project will continue incrementally as the instructor introduces new lecture material. Each milestone will preserve earlier versions for comparison.

## Author

**Arooj Fatima** · BSSE-S24-091

Superior University, Lahore

Software Construction and Development · Individual semester project
