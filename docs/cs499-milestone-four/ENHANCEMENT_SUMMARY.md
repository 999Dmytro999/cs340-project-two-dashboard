# CS 499 Milestone Four Enhancement Summary

## Artifact

CS 340 Animal Shelter Dashboard

Repository: `999Dmytro999/cs340-project-two-dashboard`.
Original HEAD: `3fb041e431d8dcc15b4fd94d5013f7c562743c81`.
The original SHA was recorded before implementation in `original-commit.txt`.
Implementation and initial verification were completed in a local clone without
a commit or push. The user subsequently authorized committing and pushing the
enhancement to the remote repository. Original Git history is preserved.

## Original Functionality

The project used Python and MongoDB, provided create/read/update/delete
operations through `AnimalShelter`, and displayed animal records in a
Dash/Jupyter dashboard. Radio filters selected dogs for Water Rescue,
Mountain/Wilderness Rescue, or Disaster/Tracking. Reset retrieved all records.
A breed pie chart and a map reflected table data and the selected animal.

All four original files were inspected before implementation, including the
Word README's text. The notebook imported `CRUD_Python_Module`, while the only
Python file was actually named `CRUD_Python_Module_.py`; this was a real
filename mismatch in this repository. The original notebook and Word README
both contained a credential example.

## Database Enhancements Implemented

- Renamed and enhanced the existing CRUD module as `CRUD_Python_Module.py`;
  retained one `AnimalShelter` implementation and its four CRUD methods.
- Configuration uses `MONGODB_USERNAME`, `MONGODB_PASSWORD`, `MONGODB_HOST`,
  `MONGODB_PORT`, `MONGODB_DATABASE`, `MONGODB_COLLECTION`, and
  `MONGODB_AUTH_SOURCE`. Optional constructor arguments override the environment.
  Credentials have no defaults. Non-sensitive defaults retain localhost,
  port 27017, database aac, collection animals, and authentication source admin.
- Added `.env.example` with placeholders and `.gitignore` for local environment
  files, Python caches, virtual environments, and notebook checkpoints.
  Environment files are not automatically loaded; no dotenv dependency added.
- Added configuration checks, keyword credentials, five-second selection and
  connection timeouts, startup ping, and connection cleanup on startup failure.
- Added explicit `ensure_indexes()` with one named compound index. The dashboard
  does not create indexes automatically; README documents a setup command with
  a suitably authorized account, allowing a read-only dashboard account.
- Extended `read()` with dictionary projection and positive integer limit.
  Cursor resources are closed, including when iteration fails.
- Notebook startup reads at most 100 records and all notebook reads exclude
  `_id` on the server, retaining other fields for the existing table/map.
  Suppressed the filter callback's initial invocation to avoid an immediate
  full Reset read. A brief preview notice was added without redesigning layout.
- Preserved all original rescue query dictionaries and full Reset behavior
  when selected after a rescue filter. Chart, map, and style callbacks are
  unchanged, verified by comparing their ASTs with the original commit.
- Create requires a nonempty dictionary; read accepts dictionary queries
  including `{}`; update validates query and nonempty values; delete validates
  the query. Empty update/delete queries require boolean `allow_all=True`.
- Successful CRUD return types remain True/list/counts. Validation raises
  `ValueError`; connection, CRUD, and index driver failures raise the same small
  application exception, `DatabaseError`, rather than returning misleading
  empty results or counts. Logging records only the operation, with no raw
  driver messages or displayed exception chains.
- Removed notebook credentials and saved execution output. Sanitized the
  historical Word README's setup text/code example through XML text replacement.
  Only `word/document.xml` changed; all other ZIP parts, including embedded
  screenshots, were verified byte-for-byte unchanged.
- Added 22 `unittest` tests and an in-memory syntax verification script.
  Expanded the Markdown README while preserving the original reflection.

Modified files: `ProjectTwoDashboard.ipynb`, `README.md`,
`CS340_ProjectTwo_README.docx`, and the renamed CRUD module.
Added files: `.env.example`, `.gitignore`, `tests/test_database.py`,
`tests/verify_syntax.py`, `docs/cs499-milestone-four/original-commit.txt`,
and this summary. Git reports the old module as deleted and the new name as
untracked at initial verification because changes had not yet been staged or committed.

## Database Skills Demonstrated

The enhancement retains MongoDB server-side equality, `$in`, and inclusive age
range queries and all CRUD operations. It demonstrates compound index design
based on repeated query predicates, database configuration and credential
separation, bounded reads and projection, connection failure detection,
consistent database error handling, and application-level data-integrity
protections against malformed input and accidental empty-query bulk writes.

## Index Design

Name: `rescue_type_sex_breed_age`. Nonunique ascending definition:

```python
[("animal_type", 1), ("sex_upon_outcome", 1),
 ("breed", 1), ("age_upon_outcome_in_weeks", 1)]
```

All three rescue filters use animal type and sex equality, breed membership
in a small three/five-item `$in` list, and an age range. The equality fields
come first, then breed membership, then the age range, consistent with
[MongoDB index guidance](https://www.mongodb.com/docs/manual/tutorial/equality-sort-range-guideline/).
No query includes a server-side sort. One index targets these shared patterns
without adding separate indexes blindly. Index creation with the same name
and definition is repeatable; conflicts are surfaced through `DatabaseError`.
Index maintenance consumes storage and adds work to database writes.

Index requests were verified using mocks; no live index was installed during
this task. No query-plan or timing benchmark was run, and no measured
performance improvement is claimed. The concrete query changes are a bounded
initial result set, removal of automatic startup Reset retrieval, and server
exclusion of `_id` rather than transferring it for local removal.

## Security Improvements

The notebook now calls `AnimalShelter()` without credential literals. Missing
or blank credentials fail before connecting. Secrets are supplied through the
process environment or explicit constructor arguments and passed as driver
keywords. A hostname check rejects connection URIs. Invalid configuration
messages do not echo input values; driver messages are omitted from logs and
suppressed from displayed tracebacks.

The current working files were scanned for the original password marker,
credential assignments, connection URIs, and the original username. Word XML
was inspected too. Remaining assignments refer to environment/parameter
values, and remaining test credentials/URI are synthetic test fixtures.
No original password remains in current source or Word XML. Existing Git
history still contains the old example because history was not rewritten.
Any real account that used those credentials should have them rotated.

README documents separate read-only/dashboard and setup/write permissions.
Those deployment permissions are guidance, not changes made to a live server.
Authentication and transport security were not provisioned during this task.

## Testing

Executed from the repository directory with a task-local Python 3.12 virtual
environment and PyMongo 4.18.2 (the project's existing database dependency):

```powershell
& '..\..\work\venv\Scripts\python.exe' -B -m unittest discover -s tests -v
& '..\..\work\venv\Scripts\python.exe' -B tests/verify_syntax.py
git -c safe.directory=C:/Users/sonyx/Documents/Codex/2026-10-04/files-pasted-by-the-user-you/outputs/cs340-project-two-dashboard diff --check
```

Results: 22 tests passed. Syntax checks passed for the CRUD module, both test
scripts, and both notebook code cells. Diff whitespace verification passed.
An initial test incorrectly counted the existing logo-file `.read()` as a
database read; its AST selector was corrected to count `db.read()` only, and
the suite was rerun successfully.

The suite verifies defaults and environment parsing, explicit overrides,
required sensitive configuration, blank values, invalid ports/settings,
connection cleanup, safe error tracebacks/logs, CRUD validation, destructive
query protection and opt-in, original success return types, projection/limit,
cursor cleanup including deferred failures, exact repeated index requests,
each original rescue query, Reset, bounded startup/callback suppression,
credential-free notebook construction, cleared outputs, and removal of the
old credential marker from current files including Word XML.

An additional task-local review script compared original/current callback ASTs
and query dictionaries and verified unchanged Word archive parts. A direct
unauthenticated MongoDB ping at localhost:27017 succeeded. No
`MONGODB_USERNAME` or `MONGODB_PASSWORD` was supplied in this task's environment,
so authenticated artifact reads, writes, index creation, and query-plan checks
were not run. No historical credential was reused.

The full dashboard was not launched in Jupyter or Codio; automated callback
checks do not constitute a visual end-to-end run. Word rendering was attempted
with the bundled `render_docx.py` and failed because LibreOffice `soffice.exe`
was unavailable. The credential XML patch is verified, but document visual
layout verification remains unperformed.

## Remaining Limitations

- Reset and rescue result sets remain unbounded; DataFrame/table processing
  and client-side pagination can consume substantial memory.
- Startup preview is unsorted and limited to 100 records; its chart/map
  represent that subset until a filter or Reset is selected.
- The original notebook and legacy JupyterDash architecture remain. Fresh
  dependency installation and browser behavior need target-environment checks.
- Initial table columns derive from sampled data; empty/heterogeneous data
  can require schema-specific UI handling.
- Dictionary validation does not enforce animal-record fields/types or install
  a server-side schema validator. Nonempty queries can still match many records.
- No production secret manager or TLS configuration API; deployment/network
  security and least-privilege users were not configured on a live server.
- Index effectiveness and performance were not benchmarked on a real dataset.
- Authenticated integration and Word visual rendering remain unverified.
- Historical credentials remain in preserved Git history.
