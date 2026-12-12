# Enhancement One: Software Design and Engineering

[Back to the ePortfolio home page](index.md)

- **Artifact:** Grazioso Salvare Animal Rescue Dashboard
- **Original course:** CS 340, Client/Server Development (October 2025)
- **Original code:** [original](https://github.com/beccahammond/CS499-Capstone/tree/main/original)
- **Enhanced code:** [enhancement-1-software-design](https://github.com/beccahammond/CS499-Capstone/tree/main/enhancement-1-software-design)
- **Narrative (Word):** [Becca Hammond CS 499 Module 3-2 Narrative 1](narratives/Becca%20Hammond%20CS%20499%20Module%203-2%20Narrative%201.docx)
- **Course outcomes:** 1, 2, 4 and 5

## The Artifact

Grazioso Salvare trains dogs for search and rescue, and this dashboard helps their staff find good candidates in about 10,000 Austin Animal Center records stored in MongoDB. Staff pick a rescue type, the table filters to dogs that match that type's breed, sex and age requirements, and a breed chart and a map of the selected dog update to match. The original version was a Python CRUD module and one Jupyter notebook.

## Why I Selected It

The project covers every layer of the work I do as a full stack developer: a database, a data access layer, business rules and an interface people use to make decisions. My code review also gave me a clear list of problems to fix: the database password typed into the notebook, CRUD methods that hid every error, rescue criteria hard-coded inside a callback, and no tests.

## What I Changed

- **Structure:** Rebuilt the notebook as a standalone Python web app split into modules with one job each. The CRUD module is the model, `layout.py` is the view, `callbacks.py` is the controller, and `rescue_filters.py` holds the rescue criteria as named constants.
- **Configuration and security:** Settings, including the database login, load from environment variables. A `.env.example` shows what to fill in, and `.gitignore` keeps the real `.env` out of GitHub. The login goes to MongoClient as arguments instead of being built into a connection string.
- **Error handling:** The app sets a connection timeout and checks the database at startup, so it shows a clear message instead of hanging when MongoDB is down. Database errors are logged and raised as a custom `DatabaseError`, and an unknown rescue type raises an error instead of quietly returning the whole collection.
- **Testing:** 61 pytest tests use mongomock in place of a real database, and a GitHub Actions workflow runs them on every push.
- **Cleanup and documentation:** Removed unused imports and debug code, fixed outdated comments and a chart title that called cats a "preferred breed," and added a header to every file. The README covers setup, settings and testing.

## Course Outcomes

- **Outcome 1:** Another developer can clone the project, set it up from the README and make changes with confidence, because the tests run on every push.
- **Outcome 2:** The README, file headers and comments explain what the code does and why.
- **Outcome 4:** I used tools I would expect on a professional team: a modular package, environment-based configuration, logging, pytest, mongomock and GitHub Actions.
- **Outcome 5:** The password is out of the code, the driver handles the credentials, and failures are visible.

## Reflection

The biggest thing I learned is that code is easier to trust once each piece can be tested on its own. In the notebook, the only way to check a rescue filter was to run the whole dashboard and click through it. Once the criteria lived in their own module and the callbacks called plain functions, I could test each part without a database or a browser, and the suite runs in a few seconds.

The main challenges were that the original code no longer runs on current Dash, since `run_server()` was removed and I had to rebuild the startup, and testing failures, which I handled with mock objects that raise the same errors PyMongo does.

## Feedback and Outcomes

My instructor's feedback on this milestone confirmed the modular structure, configuration management, error handling, startup checks and automated tests, and it didn't request any changes, so the code stayed as submitted. This enhancement fully met outcomes 2, 4 and 5 and partially met outcome 1, through the README, file headers and tests that let another developer work on the project. Outcome 3 was not a focus here, and Enhancement Two covers it. Because the feedback didn't include suggestions, I used the final review to polish the portfolio myself: I gave the code folders one consistent naming pattern, moved the original CS 340 code into its own folder, and replaced the database password left in the original notebook with REDACTED. The real password was also changed, so the old value no longer works.
