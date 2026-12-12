# Enhancement Three: Databases

[Back to the ePortfolio home page](index.md)

- **Artifact:** Grazioso Salvare Animal Rescue Dashboard, Version 3.0
- **Original course:** CS 340, Client/Server Development (October 2025)
- **Original code:** [original](https://github.com/beccahammond/CS499-Capstone/tree/main/original)
- **Enhanced code:** [enhancement-3-databases](https://github.com/beccahammond/CS499-Capstone/tree/main/enhancement-3-databases)
- **Narrative (Word):** [CS 499 Module 5-2 Narrative 3 Becca Hammond](narratives/CS%20499%20Module%205-2%20Narrative%203%20Becca%20Hammond.docx)
- **Course outcomes:** 3, 4 and 5

## The Artifact

The dashboard helps Grazioso Salvare staff find search and rescue candidates in about 10,000 Austin Animal Center records stored in MongoDB. This enhancement focuses on the database and the CRUD module that talks to it.

## Why I Selected It

The whole project depends on MongoDB, and the database side had barely changed since CS 340. The rescue queries had no index, so MongoDB read every document for every filter. The breed chart pulled matching records into Python to count them. The collection had no rules about what a record could contain, and `update()` or `delete()` with an empty filter would change or remove every animal. The dashboard also logged in with an account that could write to the whole database, even though it only reads.

## What I Changed

- **Compound index:** On `sex_upon_outcome`, `breed` and `age_upon_outcome_in_weeks`, ordered by MongoDB's equality, sort, range guideline.
- **Aggregation pipeline:** `$match`, `$group`, `$sort` and `$limit` count breeds on the server, so MongoDB returns at most 10 documents. A summary line shows each rescue type's candidate count.
- **Schema validation:** `$jsonSchema` validators on the animals and rescue profile collections. The same schema is checked in the CRUD module, so a bad record gets a clear list of problems. It found one existing record with an age of -7.04 weeks.
- **Rescue profiles in the database:** The criteria live in a `rescue_profiles` collection with its own validator and a unique index on the name, so staff can change a rule without a code change.
- **Least-privilege accounts:** A read-only dashboard role that can only run `find` on two collections, and a maintenance role that can edit records but can't drop collections or change indexes, validators or users. The dashboard warns at startup if its account can write.
- **Safer CRUD:** Empty filters are refused on update and delete, and `$where`, `$function`, `$accumulator`, `$out` and `$merge` are blocked.

MongoDB's `explain("executionStats")` output on the real data:

| Query | Documents examined, no index | With index | Plan with index |
|---|---|---|---|
| Water | 10,000 | 18 | FETCH > IXSCAN |
| Mountain | 10,000 | 15 | FETCH > IXSCAN |
| Disaster | 10,000 | 21 | FETCH > IXSCAN |

## Course Outcomes

- **Outcome 3:** The index is designed around the dashboard's queries and measured with `explain()`. The trade-off is that every insert and update also updates the index, which is worth it for a dashboard that reads far more than it writes.
- **Outcome 4:** Standard database techniques (a compound index, an aggregation pipeline, schema validation, custom roles and a collection for business rules), backed by 200 tests. Ten of them run against a real MongoDB server to confirm the index is used, bad documents are rejected and the dashboard account can't write.
- **Outcome 5:** The dashboard can no longer change data even if its code has a bug, JavaScript operators are blocked, and an empty filter can't wipe out the collection.

## Reflection

The biggest thing I learned is how to prove a database change works instead of assuming it does. Reading `explain()` output showed exactly how many keys and documents MongoDB touched and which plan it chose. Validating the existing data taught me something similar: I didn't know the dataset had a negative age until the schema found it.

The main challenges were testing features mongomock doesn't support, which I solved with integration tests against a real server, reading MongoDB 8's explain format for aggregations, and choosing the moderate validation level so the bad record can still be fixed with an update.

## Feedback and Outcomes

My instructor's feedback on this milestone confirmed the compound index, aggregation pipelines, schema validation, database-driven rescue profiles and role-based access control, and it didn't request any changes, so the code stayed as submitted. This enhancement fully met outcomes 3, 4 and 5. Outcomes 1 and 2 were not the focus of this enhancement, and Enhancement One, the code review and my professional self-assessment cover them. Because the feedback didn't include suggestions, I used the final review to polish the portfolio myself: I gave the code folders one consistent naming pattern, moved the original CS 340 code into its own folder, and replaced the database password left in the original notebook with REDACTED. The real password was also changed, so the old value no longer works.
