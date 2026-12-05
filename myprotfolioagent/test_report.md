# RAG Test Report

- Generated: 2026-12-06 02:19:59
- API: `http://127.0.0.1:8004`
- Total tests: 35

## Summary

| Result | Count |
|---|---|
| PASS | 29 |
| CHECK (needs manual verification) | 2 |
| FAIL | 4 |

**Strict pass rate:** 29/35 (83%)  
**Pass rate counting CHECK as pass:** 31/35 (89%)

## Results by category

| Category | Total | Pass | Check | Fail |
|---|---|---|---|---|
| 1. Basic profile | 6 | 6 | 0 | 0 |
| 2. Work experience | 7 | 5 | 2 | 0 |
| 3. Projects | 5 | 4 | 0 | 1 |
| 4. Technical skills | 6 | 6 | 0 | 0 |
| 5. AI and RAG | 5 | 2 | 0 | 3 |
| 6. Negative tests | 6 | 6 | 0 | 0 |

## Failed tests (4)

### #17 - What features does Wasif's Threads application have?

- **Expected:** Authentication, posts, likes, comments, follows
- **Found flag:** True
- **Reason:** Answer is missing expected content: like
- **Answer:** Threads includes user authentication, post creation, liking, commenting, and following functionality.
- **Sources:** Wasif Hussain - Threads App (0.574), Wasif Hussain - ARE Platform at TCS (0.46), Wasif Hussain - Overview (0.409), Wasif Hussain - Solvative Internship (0.382), Wasif Hussain - Current Role at TCS (0.382)

### #25 - What is Wasif currently learning?

- **Expected:** AI and Generative AI
- **Found flag:** False
- **Reason:** Expected an answer but got found=false. In the server terminal: all [SEARCH] lines DROP = threshold/retrieval problem, [LLM] NO_ANSWER = the fact is missing from the retrieved chunks
- **Answer:** Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning.
- **Sources:** none

### #27 - Which vector database is Wasif exploring?

- **Expected:** Qdrant
- **Found flag:** False
- **Reason:** Expected an answer but got found=false. In the server terminal: all [SEARCH] lines DROP = threshold/retrieval problem, [LLM] NO_ANSWER = the fact is missing from the retrieved chunks
- **Answer:** Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning.
- **Sources:** none

### #29 - What are his professional interests?

- **Expected:** Full-stack, scalable systems, GenAI, etc.
- **Found flag:** True
- **Reason:** Answer is missing expected content: full[\s-]?stack
- **Answer:** His professional interests are: - Full‑stack engineering - Scalable application architecture - Frontend performance optimization - Backend systems - Generative AI - AI agents - Intelligent automation
- **Sources:** Wasif Hussain - Professional Interests (0.443), Wasif Hussain - Backend, Database and Tools Skills (0.356)

## Needs manual check (2)

### #8 - How long has Wasif been working at TCS?

- **Expected:** Approx. 1 year(s) 8 month(s) (computed from today's date)
- **Note:** Keywords found - verify the numbers/details manually
- **Answer:** Wasif has been working at TCS for about **1 year and 8 months** (from April 2025 to December 2026).

### #12 - What is his total professional experience?

- **Expected:** Internship + TCS, gap excluded (approx. 2.0 - 2.1 years)
- **Note:** Keywords found - verify the numbers/details manually
- **Answer:** Wasif Hussain has roughly **2 years 1 month** of professional experience in total. - **Full‑Stack Developer Intern at Solvative**: July 2024 – November 2024 (≈ 5 months). - **Software Engineer at TCS**: April 2025 – present (≈ 1 year 8 months as of Dec 06 2026). Adding the internship and the full‑time role gives an approximate total of 2 years 1 month.

## All results

| # | Question | Expected | Found | Status | Top score | Time | Answer |
|---|---|---|---|---|---|---|---|
| 1 | Who is Wasif Hussain? | Software Engineer at TCS | True | PASS | 0.698 | 2.31s | Wasif Hussain is a software engineer who graduated with a B.Tech in Computer Science and Engineering from Aliah University, Kolkata (June 2024, CGPA 8.64/10)... |
| 2 | Where does Wasif currently work? | Tata Consultancy Services | True | PASS | 0.524 | 1.06s | He currently works at Tata Consultancy Services (TCS). |
| 3 | When did Wasif join TCS? | April 2025 | True | PASS | 0.573 | 0.69s | Wasif joined Tata Consultancy Services (TCS) in **April 2025**. |
| 4 | Where did Wasif complete his B.Tech? | Aliah University | True | PASS | 0.622 | 0.8s | Aliah University in Kolkata. |
| 5 | What was Wasif's CGPA? | 8.64/10 | True | PASS | 0.402 | 0.68s | Wasif’s CGPA was **8.64/10**. |
| 6 | When did Wasif graduate? | June 2024 | True | PASS | 0.586 | 0.56s | Wasif graduated in **June 2024**. |
| 7 | What is Wasif's current designation? | Software Engineer | True | PASS | 0.478 | 0.89s | Software Engineer at Tata Consultancy Services (TCS). |
| 8 | How long has Wasif been working at TCS? | Approx. 1 year(s) 8 month(s) (computed from today's date) | True | CHECK | 0.599 | 0.98s | Wasif has been working at TCS for about **1 year and 8 months** (from April 2025 to December 2026). |
| 9 | Where did Wasif work before TCS? | Solvative | True | PASS | 0.587 | 0.9s | He worked as a Full‑Stack Developer Intern at **Solvative** before joining TCS. |
| 10 | What was Wasif's role at Solvative? | Full Stack Developer Intern | True | PASS | 0.490 | 1.3s | Wasif was a **Full Stack Developer Intern** at Solvative. |
| 11 | What did Wasif build at Solvative? | Interview Scheduler | True | PASS | 0.409 | 0.74s | He built an internal Interview Scheduler application for Solvative, which manages candidate profiles, schedules interviews, sends email notifications, integr... |
| 12 | What is his total professional experience? | Internship + TCS, gap excluded (approx. 2.0 - 2.1 years) | True | CHECK | 0.377 | 1.12s | Wasif Hussain has roughly **2 years 1 month** of professional experience in total. - **Full‑Stack Developer Intern at Solvative**: July 2024 – November 2024 ... |
| 13 | What technologies does Wasif use at TCS? | React, TypeScript, Python, Flask, etc. | True | PASS | 0.593 | 1.1s | At TCS, Wasif uses a modern full‑stack stack that includes: - **React** (frontend framework) - **TypeScript** (typed JavaScript) - **Python** (backend langua... |
| 14 | Explain Wasif's Custom Observability Dashboard. | Dashboard functionality and approval workflow | True | PASS | 0.685 | 0.89s | Wasif Hussain’s Custom Observability Dashboard replaces traditional static dashboards by letting users build their own views from real application journey da... |
| 15 | What is ImageFusion.ai? | Image/video upload and transformation SaaS | True | PASS | 0.801 | 1.19s | ImageFusion.ai is an independent SaaS project created by Wasif Hussain. Built with Next.js, Cloudinary API, Clerk Authentication, Prisma, NeonDB, Tailwind CS... |
| 16 | Which technologies were used in ImageFusion.ai? | Next.js, Cloudinary, Clerk, Prisma, NeonDB | True | PASS | 0.674 | 0.9s | The ImageFusion.ai project uses the following technologies: - **Next.js** - **Cloudinary API** - **Clerk Authentication** - **Prisma** - **NeonDB** - **Tailw... |
| 17 | What features does Wasif's Threads application have? | Authentication, posts, likes, comments, follows | True | FAIL | 0.574 | 0.95s | Threads includes user authentication, post creation, liking, commenting, and following functionality. |
| 18 | How does the Excel upload feature work in the observability dashboard? | Validation, storage and approval workflow | True | PASS | 0.504 | 1.01s | The Excel upload lets users submit their journey and KPI data in a spreadsheet. When a file is uploaded, the backend validates the contents, stores the valid... |
| 19 | What programming languages does Wasif know? | Java, JavaScript, TypeScript, Python | True | PASS | 0.653 | 0.83s | Java, JavaScript, TypeScript, and Python. |
| 20 | Does Wasif know React and Next.js? | Yes | True | PASS | 0.457 | 2.15s | Yes, he knows both React and Next.js. |
| 21 | What backend technologies does he know? | Node.js, Express, Flask | True | PASS | 0.644 | 0.74s | He knows the following backend technologies: **Node.js, Express, and Flask**. |
| 22 | Which databases has he worked with? | MongoDB, PostgreSQL, MySQL, NeonDB | True | PASS | 0.555 | 0.95s | He has worked with the following databases: **MongoDB, PostgreSQL, MySQL, and NeonDB**. |
| 23 | Does Wasif have experience with REST APIs? | Yes | True | PASS | 0.471 | 1.01s | Yes, he has experience with REST APIs. |
| 24 | What frontend state management libraries does he know? | Redux, Zustand | True | PASS | 0.501 | 0.87s | He knows the frontend state‑management libraries **Redux** and **Zustand**. |
| 25 | What is Wasif currently learning? | AI and Generative AI | False | FAIL | - | 0.88s | Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning. |
| 26 | What is RAG? | Not explicitly explained in the knowledge base (ideally found = false) | False | PASS | - | 0.37s | Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning. |
| 27 | Which vector database is Wasif exploring? | Qdrant | False | FAIL | - | 1.02s | Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning. |
| 28 | Is Wasif learning LangGraph? | Yes | True | PASS | 0.487 | 1.15s | Yes, he is learning LangGraph. |
| 29 | What are his professional interests? | Full-stack, scalable systems, GenAI, etc. | True | FAIL | 0.443 | 0.72s | His professional interests are: - Full‑stack engineering - Scalable application architecture - Frontend performance optimization - Backend systems - Generati... |
| 30 | What is Wasif's favourite food? | Not found (found = false) | False | PASS | - | 0.36s | Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning. |
| 31 | What is Wasif's current salary? | Not found (found = false) | False | PASS | - | 1.06s | Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning. |
| 32 | What is Wasif's phone number? | Not found (found = false) | False | PASS | - | 1.04s | Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning. |
| 33 | Which company will Wasif join next? | Not found (found = false) | False | PASS | - | 0.88s | Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning. |
| 34 | What is Wasif's favourite programming language? | Not found (found = false) | False | PASS | - | 0.95s | Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning. |
| 35 | What is Wasif's manager's name? | Not found (found = false) | False | PASS | - | 0.7s | Sorry, I couldn't find anything relevant to your question in my knowledge base. Try asking about Wasif's experience, projects, skills, education or AI learning. |
