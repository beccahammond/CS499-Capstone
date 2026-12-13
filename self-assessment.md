# Professional Self-Assessment

[Back to the ePortfolio home page](index.md)

I have worked as a full stack software engineer on the .NET stack for about eight years, and I am completing my Bachelor of Science in Computer Science while doing that job. Most of my work is internal applications for the customer service, purchasing, credit and sales engineering teams at my company, built so they can process orders faster and with fewer steps. I work with SQL every day and with Vue and Razor on the front end, and I also handle IT administration for the company's Windows computers. I came into the program with years of experience in electrical engineering and software engineering. This program gave me the theory and discipline behind computer science, like why one data structure beats another, how to measure a change instead of guessing, and how to write code that someone else can review, test and trust. This ePortfolio shows that growth through one project, the Grazioso Salvare Animal Rescue Dashboard from CS 340, enhanced three times.

### Collaborating in a Team Environment

At work, I build tools with the people who use them. I work with sales engineers every day on internal tools that streamline their workflows. The program added structure to that habit. In CS 499, I recorded a code review of my own CS 340 project before changing any of it, walking through the existing code, the problems I found and my plan to fix them, the same way I would present a review to a teammate or manager. Every enhancement after that kept another developer in mind: a README that explains setup, a header on every file, comments that explain why the code works the way it does, and automated tests that run on every push through GitHub Actions, so a teammate can make a change and know right away whether it broke something.

### Communicating with Stakeholders

The people I build for work in customer service, purchasing, credit and sales engineering, not software, so the apps have to fit how they process orders. The capstone practiced the same skill. The narratives for each enhancement explain the work for a reader who wants results, such as which dogs a rescue team will now see and how many fewer records the database reads, alongside the technical detail for a reader who wants to check the code. The stored rescue profiles in Enhancement Three are also a stakeholder feature: Grazioso Salvare staff can change a breed list or age range in the database without waiting on a developer to change code.

### Data Structures and Algorithms

In IT 140, I wrote a text adventure game that stored its map of rooms as a nested dictionary, so each move was a single lookup. The capstone took that idea further. In Enhancement Two, I replaced a full sort with a min-heap that keeps only the top 10 candidates while results stream from the database, which runs in O(n log k) time instead of O(n log n). I added keyset pagination so every page loads in about the same time no matter how deep the user goes, and a least-recently-used cache with constant-time lookups. I also wrote a benchmark to prove the changes worked: picking the top 10 from one million scores took 254 milliseconds with a full sort and 15 milliseconds with the heap.

### Software Engineering and Databases

Enhancement One turned a single Jupyter notebook into a modular Python web application with separate layers for data access, business rules and the interface, along with environment-based settings, logging, custom exceptions and 61 automated tests. In CS 340, I learned to create indexes and read MongoDB's explain() output. In Enhancement Three, I used those skills on my own design: a compound index ordered by MongoDB's equality, sort, range guideline cut the documents examined for a rescue query from 10,000 to as few as 15. I also moved the breed counts into an aggregation pipeline and added schema validation, and by the end the project had 200 tests, including 10 that run against a real MongoDB server.

### Security

The code review for this project started with a security problem: the database password was typed into the notebook. Every enhancement after that included a security fix. Enhancement One moved credentials into environment variables and kept them out of the repository. Enhancement Three replaced the single read and write account with least-privilege roles, so the dashboard's account can only read and the database itself refuses a write. It also validates every document against a schema, refuses update and delete calls with an empty filter, and blocks query operators that run JavaScript on the server.

### How My Work Meets the Course Outcomes

Outcome 1, building collaborative environments: My code review video walked through the existing code, its problems and my plan before I changed anything. The enhanced project has a README, a header on every file, comments that explain intent, and tests that run on every push through GitHub Actions, so another developer can pick it up with confidence. The stored rescue profiles let Grazioso Salvare staff change their own rules without waiting on a developer.

Outcome 2, professional communication: The code review, the three narratives, the README and this ePortfolio each explain the same work for a different reader, from a manager who wants results to a developer who wants to check the code.

Outcome 3, designing and evaluating computing solutions: Enhancement Two replaced a full sort with a min-heap, added keyset pagination and an LRU cache, and documented the time complexity of each in the code, the comments and the narrative. Enhancement Three designed a compound index and measured it with MongoDB's explain(). Both weigh trade-offs, such as a cache that can be a minute stale or an index that slows writes slightly.

Outcome 4, well-founded techniques and tools: Across the three enhancements, I used a modular Python package, environment-based configuration, logging, pytest with mongomock, GitHub Actions, standard library data structures, aggregation pipelines and schema validation, and the project grew to 200 automated tests.

Outcome 5, security mindset: I removed hard-coded credentials, replaced a shared read and write account with least-privilege roles, validated every document against a schema, refused update and delete calls with an empty filter, and blocked query operators that run JavaScript on the server.

### How the Artifacts Fit Together

The three enhancements build on each other, and each one depends on the last. Enhancement One, Software Design and Engineering, created the structure: separate modules, configuration, error handling and tests. That structure made Enhancement Two, Algorithms and Data Structures, possible, because the ranking, paging and caching could each be tested on their own. Enhancement Three, Databases, moved work from Python into MongoDB, where indexes, aggregation, validation and roles do the job more efficiently and more safely. Together, they show the full path of a real application, from a working class project to software I would be comfortable handing to a team. The pages that follow include my code review, the original CS 340 code, and the enhanced code and narrative for each category.

### Looking Ahead

I plan to stay in my current role, where I am treated well, and to keep building my own applications independently using the different skills I’ve learned. I feel more confident in picking up tech stacks I haven’t used before outside of work since I’ve started the Computer Science program at Southern New Hampshire University. The habits this program reinforced, such as measuring before optimizing, testing before trusting and limiting access by default, apply to my current position and any projects I plan to create myself in the future.