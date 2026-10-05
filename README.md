# CS 340 Animal Shelter Dashboard

This SNHU CS 340 artifact helps Grazioso Salvare identify animal shelter dogs
for rescue training. Python and MongoDB provide the data layer through the
reusable `AnimalShelter` CRUD class. A Dash/Jupyter notebook displays animal
records, rescue radio filters, a breed pie chart, and a selected animal's map.
The existing layout and Water, Mountain/Wilderness, Disaster/Tracking, and
Reset queries are retained for CS 499 Milestone Four, Database Enhancement.

## Database enhancements

- Environment configuration replaces credentials embedded in the notebook.
  The historical Word README's credential example is sanitized too.
- `CRUD_Python_Module_.py` is renamed to `CRUD_Python_Module.py` to match the
  existing import; there is only one CRUD implementation.
- Connection settings are configurable. Keyword credentials avoid connection
  URI interpolation. A startup ping verifies connectivity/authentication;
  server-selection and connection timeouts are each five seconds.
- `ensure_indexes()` explicitly creates one named compound index. It is a
  setup operation rather than an automatic dashboard privilege requirement.
- `read(query, projection=None, limit=None)` accepts optional server-side
  projection and a positive limit. Startup retrieves at most 100 records;
  every dashboard read excludes `_id` while retaining other table/map fields.
  `prevent_initial_call=True` prevents the Reset callback from immediately
  defeating that bound. Selecting Reset after a rescue filter still loads all
  records. A small notice explains the initial preview.
- CRUD validates dictionaries; create/update reject empty data. Empty update
  and delete queries require explicit `allow_all=True`. Successful returns
  remain True/list/counts; invalid input raises `ValueError` and PyMongo
  failures consistently raise `DatabaseError`.
- Logging identifies failed operations without recording driver messages,
  queries, documents, passwords, or connection strings. Raw driver exception
  chaining is suppressed in displayed tracebacks.
- `unittest` coverage uses mocks for MongoDB and executes the notebook's real
  rescue callback body without importing Dash or launching a server.

## Configuration

Set the environment **before launching Jupyter**, so its kernel inherits it.
`.env.example` is reference material only; it is not loaded automatically.
No dotenv dependency is required. Local `.env` files are ignored by Git.

| Variable | Requirement or development default |
| --- | --- |
| `MONGODB_USERNAME` | Required; no default |
| `MONGODB_PASSWORD` | Required; no default |
| `MONGODB_HOST` | `localhost`; one hostname, not a URI |
| `MONGODB_PORT` | `27017`; integer from 1 through 65535 |
| `MONGODB_DATABASE` | `aac` |
| `MONGODB_COLLECTION` | `animals` |
| `MONGODB_AUTH_SOURCE` | `admin`; use the database where the user was created |

Explicit constructor arguments override the environment. Existing
`AnimalShelter(username, password)` callers remain supported. Missing or blank
credentials fail before a connection is attempted. Never paste real secrets
into the notebook, documentation, shell scripts, or tracked files.

Example PowerShell session using interactive credential entry:

```powershell
$credential = Get-Credential -Message 'MongoDB credentials'
$env:MONGODB_USERNAME = $credential.UserName
$env:MONGODB_PASSWORD = $credential.GetNetworkCredential().Password
$env:MONGODB_AUTH_SOURCE = 'admin'
jupyter notebook ProjectTwoDashboard.ipynb
```

Use the existing AAC outcomes collection or import it in your MongoDB
environment first. The dataset and database provisioning are not included in
this repository. Use a read-only account for the dashboard, a separate account
for CRUD writes when needed, and an account with `createIndex` permission for
the setup step. Enable MongoDB authentication and restrict server network access.
Remote production use needs transport security; this small artifact supplies
local development connection settings rather than a production TLS deployment.

## Index setup and design

With an authorized setup account supplied through the environment, run once:

```sh
python -c "from CRUD_Python_Module import AnimalShelter; db = AnimalShelter(); print(db.ensure_indexes()); db.client.close()"
```

The exact ascending index is:

```python
[("animal_type", 1), ("sex_upon_outcome", 1),
 ("breed", 1), ("age_upon_outcome_in_weeks", 1)]
# name: rescue_type_sex_breed_age
```

All three rescue queries constrain animal type and sex by equality, breed by
a small `$in` list (three or five breeds), and age by an inclusive range.
Equality fields precede breed membership and the age range. There is no
server-side sort. This follows MongoDB's
[equality/range index guidance](https://www.mongodb.com/docs/manual/tutorial/equality-sort-range-guideline/).
The index is nonunique because these values naturally repeat. Repeated calls
with the same name/specification are safe; conflicting index specifications
raise `DatabaseError`. Indexes cost storage and maintenance on writes. This
index is intended to support rescue queries; it does not make an unfiltered
Reset selective. No database latency or scan reduction was benchmarked.

## Run the dashboard

Use Python 3 and the existing project's JupyterDash-compatible environment.
For a fresh environment, the following versions retain the original API:

```sh
python -m pip install pymongo pandas plotly notebook "dash>=2,<3" "jupyter-dash==0.4.2" "dash-leaflet>=0.1,<1"
jupyter notebook ProjectTwoDashboard.ipynb
```

Set the configuration, open the notebook from this directory, and run its
first cell. Follow the generated Dash/proxy address. JupyterDash is a legacy
dependency; a fresh installation should be verified in the target Jupyter or
Codio environment. No framework migration is part of this enhancement.
The optional logo is absent from the original repository, so the existing
text fallback remains. The historical `CS340_ProjectTwo_README.docx` retains
the original write-up/screenshots; this Markdown README describes current setup.

## Tests and verification

Only PyMongo is needed for the mocked tests; neither MongoDB nor Dash is needed:

```sh
python -m pip install pymongo
python -B -m unittest discover -s tests -v
python -B tests/verify_syntax.py
git diff --check
```

The suite checks environment parsing/defaults/overrides, missing credentials,
input validation, explicit bulk-write opt-in, return values, projection and
limit forwarding, cursor cleanup, index definition, safe database failures,
bounded notebook startup, all three rescue queries and Reset, notebook output
clearing, and old credential removal including Word XML. Syntax verification
compiles Python files and notebook cells in memory without adding caches.

Optional live verification (with credentials and imported data available):

```sh
python -c "from CRUD_Python_Module import AnimalShelter; db = AnimalShelter(); print('Connection verified; preview count:', len(db.read({}, projection={'_id': 0}, limit=5))); print('Index present:', 'rescue_type_sex_breed_age' in db.collection.index_information()); db.client.close()"
```

After setup, verify filter query plans with MongoDB `explain('executionStats')`
in your database environment. Record keys/documents examined and timings
before making any performance claims. Manually check the preview, each rescue
filter, Reset, table sorting/filtering/selection, chart, and map in Jupyter.
Live checks are separate from the automated suite and have not been claimed
as passing unless recorded in the enhancement summary.

## Remaining limitations

Reset and rescue results remain unbounded and are processed in memory. Table
pagination is client-side. The initial preview is an unsorted subset and does
not represent the full dataset. Table columns still come from initial data;
an empty or heterogeneous collection can need schema-specific UI handling.
Input checks do not enforce a shelter record schema or server-side validator;
nonempty queries can still match many records. There is no production secret
manager, TLS configuration API, or production-scale benchmark. The original
notebook architecture and legacy dashboard dependencies remain.

Credentials were removed from current files, but original Git history is
preserved as requested and still contains the old example. If those credentials
were used for a real account, rotate them in that MongoDB environment.

## Original CS 340 reflection
How do you write programs that are maintainable, readable, and adaptable?

I write maintainable, readable, and adaptable programs by organizing code into reusable parts, using clear naming, and separating responsibilities. In this course, the best example was the CRUD Python module from Project One. Instead of placing MongoDB logic directly inside every notebook or dashboard callback, I created a reusable AnimalShelter class that handled create, read, update, and delete operations in one place. This made the code easier to test, easier to debug, and easier to reuse in Project Two when I connected the dashboard widgets to the database. One major advantage of working this way was that I did not have to rewrite database connection logic for every dashboard feature. In the future, this CRUD module could be reused in other dashboards, scripts, or applications that need to work with the same MongoDB database.

How do you approach a problem as a computer scientist?

I approach a problem as a computer scientist by breaking it into smaller parts, identifying the required inputs and outputs, and then building and testing each part step by step. In this project, I first focused on the database itself, then on the CRUD module, then on the dashboard login, then on the data table, map, filters, and charts. This approach was different from some earlier assignments because this project required integration across multiple layers, not just one isolated script. I had to think about how MongoDB, Python, Pandas, Dash, and callbacks all worked together. In the future, I would continue using a step-by-step process, testing each layer early, and making sure the design matches the client’s requirements before adding more features.

What do computer scientists do, and why does it matter?

Computer scientists design systems that organize data, automate tasks, solve problems, and help people make better decisions. Their work matters because technology is most useful when it turns complex information into something practical and understandable. In this project, I created a dashboard that helps Grazioso Salvare quickly identify dogs that match specific rescue-training categories. Instead of manually reviewing raw records, the company can now use filters, tables, charts, and maps to find useful information faster. This kind of work matters because it improves efficiency, reduces errors, and helps organizations make better decisions based on data.
