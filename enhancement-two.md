# Enhancement Two: Algorithms and Data Structures

[Back to the ePortfolio home page](index.md)

- **Artifact:** Grazioso Salvare Animal Rescue Dashboard, Version 2.0
- **Original course:** CS 340, Client/Server Development (October 2025)
- **Original code:** [original](https://github.com/beccahammond/CS499-Capstone/tree/main/original)
- **Enhanced code:** [enhancement-2-algorithms-data-structures](https://github.com/beccahammond/CS499-Capstone/tree/main/enhancement-2-algorithms-data-structures)
- **Narrative (Word):** [CS 499 Module 4-2 Narrative 2 Becca Hammond](narratives/CS%20499%20Module%204-2%20Narrative%202%20Becca%20Hammond.docx)
- **Course outcomes:** 3 and 4

## The Artifact

The dashboard helps Grazioso Salvare staff find search and rescue candidates in about 10,000 Austin Animal Center records stored in MongoDB. Staff pick a rescue type, and a table, a breed chart and a map of the selected dog update to match. This enhancement focuses on how the dashboard finds, orders and loads its data.

## Why I Selected It

The original dashboard did the simplest possible thing at every step. It pulled all 10,000 documents into a pandas DataFrame on every load, showed rescue matches in database order with no way to tell which dogs fit best, recounted the breed chart on every table change, and converted the whole table into a DataFrame to read one row for the map. Each of those had a better approach with a cost I could measure.

## What I Changed

| Area | Before | After | Cost |
|---|---|---|---|
| Rescue results | Every match, unranked | Weighted score (60% breed preference, 40% age fit); top 10 kept in a min-heap while the cursor streams | O(n log k) time and O(k) memory, instead of O(n log n) for a full sort |
| Reset view | All records loaded at once | Keyset pagination on `_id`, 10 records per request | O(log n + s) per page at any depth |
| Repeat requests | Database queried every time | Least-recently-used cache on an `OrderedDict`, 60 second expiry | O(1) get, put and eviction |
| Breed chart | pandas on every table change | Streams only the breed field, `heapq.nlargest` for the top 10 | One pass, cached |
| Map | Table converted to a DataFrame | Selected row read by list index | O(1) instead of O(n) |

Writing the scoring also turned up two problems in the original queries. The water rescue list had "Labrador Retriever Mix" but not the purebred Labrador, and every rescue type returned dogs whose outcome was euthanasia or death. The new queries match each preferred breed and its mix and leave out unavailable dogs. On the real data, water rescue went from 17 matches (two unavailable) to 16 available candidates, mountain from 5 to 12, and disaster from 4 to 19.

## Course Outcomes

- **Outcome 3:** The ranking, paging and caching are built on algorithmic principles, with time and space complexity documented in the code, the README and this page. A benchmark compares the old and new approaches on the same data: choosing the top 10 from one million scores took 254 ms with a full sort and 15 ms with the heap. The design also manages trade-offs: the cache can be up to a minute stale, and keyset paging has to walk forward once to reach a page it hasn't seen.
- **Outcome 4:** The work uses standard structures from the Python library (`heapq`, `Counter`, `OrderedDict`, `frozenset`) and 118 automated tests. The heap tests check results against a plain full sort on random data.

## Reflection

The biggest thing I learned is that the right data structure depends on what you need back. A full sort puts everything in order, but staff only need the best 10, and the heap answers that question with less work.

The main challenges were rewriting the Version 1.0 tests around the new rules, fixing a paging bug where forcing `_id` into every projection turned a projection that only hid `_id` into one that only returned `_id`, and measuring fairly, since mongomock has no real indexes. The benchmark has a `--live` option that runs the same comparison against a real MongoDB server.

## Feedback and Outcomes

My instructor's feedback on this milestone confirmed the weighted ranking, min-heap selection, cache and keyset pagination, and it didn't request any changes, so the code stayed as submitted. This enhancement fully met outcomes 3 and 4. Outcomes 1, 2 and 5 were not the focus of this enhancement, and the other two enhancements, the code review and my professional self-assessment cover them. Because the feedback didn't include suggestions, I used the final review to polish the portfolio myself: I gave the code folders one consistent naming pattern, moved the original CS 340 code into its own folder, and replaced the database password left in the original notebook with REDACTED. The real password was also changed, so the old value no longer works.
