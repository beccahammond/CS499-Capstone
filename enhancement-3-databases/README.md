# Grazioso Salvare Animal Rescue Dashboard

**CS 499 Enhancement Three: Databases (Version 3.0)**
Becca Hammond, November 2026

Version 1.0 was Enhancement One: Software Design and Engineering. Version 2.0 was Enhancement Two: Algorithms and Data Structures.

This dashboard helps Grazioso Salvare find shelter dogs that are good candidates for search-and-rescue training. It reads Austin Animal Center records from MongoDB and lets staff filter by rescue type (water, mountain or wilderness, disaster or tracking), with a data table, a breed chart and a map of the selected animal.

I originally built it in CS 340 as a Jupyter notebook. For CS 499, I rebuilt it as a standalone Python web app with a modular structure, environment-based settings, real error handling and automated tests.

## Project structure

```
app.py                         Entry point: loads settings, connects, starts the server
setup_database.py              One-time database setup, run as an administrator
grazioso/
    config.py                  Loads settings from environment variables or .env
    exceptions.py              Custom errors used across the app
    layout.py                  Dash page layout (view)
    callbacks.py               Dash callbacks (controller)
    data/animal_shelter.py     CRUD module for MongoDB (model)
    data/schema.py             $jsonSchema rules for animals and rescue profiles
    data/profile_repository.py Loads rescue profiles from MongoDB
    data/database_setup.py     Index, validators, profiles, roles and users
    services/rescue_filters.py Rescue profiles, breed weights and queries
    services/pipelines.py      Aggregation pipeline for the breed chart
    services/ranking.py        Suitability scoring and top-k ranking with a min-heap
    services/cache.py          Least-recently-used cache with expiry
assets/                        Logo, served by Dash
benchmarks/                    Timing for Version 2.0 and explain() output for Version 3.0
tests/                         pytest tests (use mongomock, no database needed)
.github/workflows/tests.yml    Runs the tests on every push
```

## Setup

You need Python 3.11 or newer and a MongoDB server with the Austin Animal Center data loaded into the `aac` database's `animals` collection.

1. Install the packages:
   ```
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in at least `DB_USER` and `DB_PASSWORD`. `.env` is in `.gitignore`, so the password stays out of GitHub.
3. Set up the database (see the next section).
4. Start the dashboard:
   ```
   python app.py
   ```
5. Open http://127.0.0.1:8050 in a browser.

If a required setting is missing, the app stops and says which one. If MongoDB can't be reached, the page shows a "Database unavailable" message instead of hanging.

## Setting up the database

Run this once, as an administrator:

```
python setup_database.py
```

It creates the compound index, installs the schema validators, loads the default rescue profiles into the `rescue_profiles` collection, and creates two users. It asks for any password missing from `.env`. Running it again is safe: it updates what exists and never overwrites profiles staff have changed.

| Account | Role | Can do |
|---|---|---|
| `dashboard_reader` | `graziosoDashboardReader` | Read `animals` and `rescue_profiles`. Nothing else. |
| `shelter_admin` | `graziosoMaintainer` | Read, insert, update and delete in those two collections. Can't drop collections or change indexes, validators or users. |
| Your administrator | `root` | Runs `setup_database.py`. |

After setup, set `DB_USER=dashboard_reader` and its password in `.env`. The dashboard logs a warning at startup if its account can change data.

The script also lists existing records that break the schema. In the Austin Animal Center data, one record (animal_id A749253) has an age of -7.04 weeks because its birth date is after its outcome date. The validator uses `validationLevel: "moderate"`, so that record can still be fixed with an update.

### Turning on authorization

Users and roles only protect the data when MongoDB makes clients log in. The setup script warns if authorization is off. To turn it on for a Windows install:

1. In mongosh, create an administrator first:
   `db.getSiblingDB("admin").createUser({user: "siteAdmin", pwd: passwordPrompt(), roles: ["root"]})`
2. Add this to `mongod.cfg` (in the MongoDB `bin` folder):
   ```
   security:
     authorization: enabled
   ```
3. Restart the MongoDB service.
4. Put `siteAdmin` in `SETUP_DB_USER` and `SETUP_DB_PASSWORD` for later runs of the setup script.

## Settings

| Variable | Default | Notes |
|---|---|---|
| `DB_USER` | none | Required |
| `DB_PASSWORD` | none | Required |
| `DB_HOST` | `localhost` | |
| `DB_PORT` | `27017` | |
| `DB_NAME` | `aac` | |
| `DB_COLLECTION` | `animals` | |
| `DB_AUTH_SOURCE` | `admin` | Database the user was created in |
| `DB_TIMEOUT_MS` | `5000` | How long to wait for MongoDB before giving up |
| `APP_HOST` | `127.0.0.1` | |
| `APP_PORT` | `8050` | |
| `APP_DEBUG` | `false` | |
| `LOG_LEVEL` | `INFO` | |
| `SETUP_DB_USER`, `SETUP_DB_PASSWORD` | none | Only for `setup_database.py`. Blank if authorization is off. |
| `DASHBOARD_DB_USER`, `DASHBOARD_DB_PASSWORD` | `dashboard_reader` | Created by `setup_database.py` |
| `MAINTENANCE_DB_USER`, `MAINTENANCE_DB_PASSWORD` | `shelter_admin` | Created by `setup_database.py` |

## Running the tests

```
python -m pytest -v
```

Most tests use mongomock in place of a real database, so they run anywhere without a password. `tests/test_mongodb_integration.py` checks the index, validators and user permissions against a real server. It only runs when `MONGO_TEST_URI` points to one, using a root account:

```
set MONGO_TEST_URI=mongodb://siteAdmin:password@localhost:27017/?authSource=admin
python -m pytest
```

It uses its own `grazioso_test` database and drops it afterward. GitHub Actions runs every test on each push, with a MongoDB 8.0 container for the integration tests.

## Running the benchmark

```
python benchmarks/benchmark_enhancement_two.py --csv path/to/aac_shelter_outcomes.csv
python benchmarks/benchmark_enhancement_two.py --live
```

`--csv` loads the data into mongomock. `--live` uses the MongoDB in `.env`. Mongomock has no real indexes, so it scans the whole collection for every query, and the page timings from `--csv` are slower than a real server would give. Use `--live` for real page timings.

## Enhancement Three: what changed in Version 3.0

| Area | Version 2.0 | Version 3.0 |
|---|---|---|
| Rescue queries | Read every document (COLLSCAN) | Compound index on `sex_upon_outcome`, `breed`, `age_upon_outcome_in_weeks`, ordered by MongoDB's equality, sort, range rule |
| Breed chart | Every matching record sent to Python and counted there | `$match`, `$group`, `$sort`, `$limit` pipeline; MongoDB returns at most 10 documents |
| Candidate counts | Not shown | Summary line with an indexed count for each rescue type |
| Data rules | None; `create()` accepted any non-empty dict | `$jsonSchema` validators on both collections, and the same schema checked in the CRUD module |
| Rescue criteria | Python constants | `rescue_profiles` collection with its own validator and a unique index on `name` |
| Accounts | One `readWrite` account for everything | Read-only dashboard account and a maintenance account without admin rights |
| Unsafe operations | `update({})` and `delete({})` changed every record | Empty filters refused; `$where`, `$function`, `$accumulator`, `$out` and `$merge` refused |

`python benchmarks/explain_queries.py` prints MongoDB's explain output with and without the index. On the 10,000 record dataset with MongoDB 8.3:

| Query | Documents examined, no index | Documents examined, with index | Plan with index |
|---|---|---|---|
| Water | 10,000 | 18 | FETCH > IXSCAN |
| Mountain | 10,000 | 15 | FETCH > IXSCAN |
| Disaster | 10,000 | 21 | FETCH > IXSCAN |
| Disaster breed chart | 10,000 | 21 | GROUP > FETCH > IXSCAN |

The trade-off is that every insert and update also updates the index. The dashboard reads far more often than anyone writes, so the faster reads are worth it.

## Enhancement Two: what changed in Version 2.0

| Area | CS 340 / Version 1.0 | Version 2.0 | Time |
|---|---|---|---|
| Rescue results | Every match, unranked | Weighted suitability score; top 10 kept in a min-heap of size k while the cursor streams | O(n log k) instead of O(n log n) for a full sort; O(k) memory |
| Breed matching | Exact names; the water list had "Labrador Retriever Mix" but not the purebred | Purebred and " Mix" for every preferred breed through `$in` | Same query cost |
| Availability | Euthanized and deceased dogs could appear | `outcome_type` `$nin` Euthanasia, Died, Disposal, Missing | Same query cost |
| Reset view | All records loaded into a DataFrame on every change | Keyset pagination on `_id`, 10 records per request | O(log n + s) per page with the `_id` index, instead of O(n) |
| Breed chart | pandas `value_counts` on whatever was in the table | One streaming `Counter` pass, `heapq.nlargest` for the top 10, cached | O(n + b log 10), then O(1) on a cache hit |
| Repeat requests | Database queried every time | `OrderedDict` cache, 64 entries, 60 second expiry | O(1) get, put and eviction |
| Map | Selected row looked up by converting the table to a DataFrame | Direct list index | O(1) instead of O(n) |

Measured on the 10,000 record dataset (median of 15 runs, mongomock): choosing the top 10 from one million scores took 254 ms with a full sort and 15 ms with the heap. Water rescue went from 17 matches (2 of them unavailable) to 16 available candidates, mountain from 5 to 12 and disaster from 4 to 19.

## Enhancement One: what changed from the CS 340 version

| Code review finding | Change |
|---|---|
| Database password hard-coded in the notebook | Loaded from environment variables; `.env.example` and `.gitignore` added |
| Credentials built into the connection string | Passed to `MongoClient` as arguments |
| No connection timeout | Configurable timeout and a ping at startup |
| CRUD methods hid errors by returning `False`, `[]` or `0` | Errors are logged and raised as `DatabaseError` |
| Everything in one notebook cell; needed `jupyter_dash` | Split into model, view, controller and service modules; runs with `python app.py` |
| Rescue criteria hard-coded in an if/elif chain | Named constants in `rescue_filters.py` |
| Unknown filter values returned the whole collection | Raise `UnknownRescueTypeError` and show a message |
| `read()` didn't support a projection, as its design required | `read(query, projection)`; `_id` left out by the database instead of dropped twice in pandas |
| Logo opened without checking it existed, and never closed | Served from `assets/`, with a check and a warning if missing |
| Unused imports, debug code, outdated comments, typos | Removed or rewritten |
| `print()` for errors | `logging` throughout |
| Chart title said "Preferred Breeds" for any results | "Top 10 Breeds in Current Results" |
| No automated tests | pytest tests (61 in Version 1.0, 118 in Version 2.0, 200 in Version 3.0) and a GitHub Actions workflow |
