# Backlog — 48-Hour Implementation Plan

*Your college changes the plan. Backlog replans it.*

**Product:** Backlog, an AI academic copilot that keeps a student's semester accurate when syllabi, notices and exam dates change.\
**Goal:** Build and deploy a working, production-minded MVP in 48 hours as a solo full-stack + AI developer.\
**Secondary tagline:** Stay backlog-free.

> **Why the name:** In Indian colleges a "backlog" is a failed subject that must be cleared later. The product exists to make sure students never get one. The name is memorable, instantly relatable and a built-in pun for the demo. Check domain, app-store and trademark availability before public launch.

> **Scope principle:** Build one complete, reliable workflow plus two signature features. A 48-hour MVP can be deployed and tested, but long-term reliability must be earned after the hackathon through monitoring and user testing.

---

## 0. What makes Backlog different

Most tools (NotebookLM, Notion AI, generic planners) treat documents as static and plans as one-time. Backlog treats the semester as a living thing. Every feature below serves one pitch: **a planner that survives your college changing the schedule.**

| # | Signature feature | What it does | Why competitors miss it |
| --- | --- | --- | --- |
| 1 | **Change Radar** | Student pastes or uploads a notice ("mid-sem moved to Friday"). Backlog detects what changed, shows a before/after diff, flags conflicts and replans on approval. | Others ingest documents once; none reconcile later notices against an existing plan. |
| 2 | **Panic Mode** | Enter exam date, hours left and confidence per topic. Backlog returns a triage plan: must-do, if-time, skip, with reasons. | Planners assume weeks of runway; real students need help 4 days before the exam. |
| 3 | **PYQ Heatmap** | Upload previous-year papers. Backlog maps questions to syllabus topics and shows frequency and marks weightage, which feeds planner priority. | Rarely combined with a planner; extremely relevant to Indian exam culture. |
| 4 | **Hinglish / Hindi Q&A** | Ask in Hindi, English or Hinglish about English notes and get cited answers. | Most RAG tools are English-first. |
| 5 | **Proof of Progress** (stretch) | A 3-5 question micro-quiz per topic so progress is measured, not self-reported. | Self-ticked progress is unreliable. |
| 6 | **Class Sync** (post-MVP) | Classmates in the same course reuse one confirmed syllabus. | Growth loop and lower AI cost. |

**Honesty rules for these features**

- Change Radar never auto-applies a change. The student approves every diff.
- PYQ Heatmap is described as "frequency in the N papers you uploaded", never as a prediction of exam content.
- Panic Mode scoring is deterministic code; the AI only explains the result.
- Do not claim a feature in the demo that is not configured and tested.

---

## 1. Product scope and success criteria

### Primary user journey

1. A student signs up and creates a semester workspace.
2. They upload a syllabus; Backlog extracts subjects, units, topics and candidate dates.
3. They review and confirm the extraction.
4. They set available study hours and deadlines.
5. Backlog generates an editable weekly plan.
6. They ask questions (English, Hindi or Hinglish) and receive answers with page citations.
7. A notice arrives; they paste it into Change Radar, review the diff, approve, and the plan updates.
8. Before an exam, they open Panic Mode for a triage plan weighted by PYQ frequency.

### Scope tiers

**P0 (must ship)**

- Authentication and private student workspace.
- Subjects, PDF upload with private storage, background processing with visible status.
- AI extraction with human confirmation.
- Events/deadlines, editable study tasks, weekly planner.
- Grounded Q&A with page citations.
- Deterministic workload/risk engine.
- **Change Radar** (text or text-PDF notices).
- **Panic Mode**.
- Basic logging, error handling, core tests, production deployment.

**P1 (ship if on schedule)**

- **PYQ Heatmap** (feeds Panic Mode weighting; Panic Mode works without it using equal weights).
- Hindi/Hinglish Q&A (prompt-level, about one hour of work).

**P2 (stretch / post-MVP)**

- Proof of Progress micro-quizzes.
- Class Sync, calendar integrations, WhatsApp notifications, ERP/attendance, native apps, OCR for scanned PDFs and image notices.

### Definition of done

A feature is done only when its end-to-end workflow works with a real authenticated account, data persists after refresh, authorization is enforced, failures are handled, and relevant tests pass.

---

## 2. How the 48 hours are divided

The plan is split into four stages so you always know what is critical and where to cut.

| Stage | Hours | Purpose | Phases |
| --- | --- | --- | --- |
| **A. Foundation** | 0-9 | Access, architecture, auth, schema, UI shell | 1-4 |
| **B. Core engine** | 9-22 | Ingestion, extraction, grounded assistant | 5-7 |
| **C. Differentiators** | 22-38 | Planner, risk engine, Change Radar, Panic Mode, PYQ | 8-11 |
| **D. Ship** | 38-48 | Hardening, deployment, demo | 12-14 |

| Phase | Hours | Milestone | Priority |
| --- | --- | --- | --- |
| 1 | 0-2 | Access and decisions | Critical |
| 2 | 2-4 | Architecture and repo | Critical |
| 3 | 4-7 | Database, auth, RLS | Critical |
| 4 | 7-9 | UI shell | High |
| 5 | 9-14 | Document ingestion | Critical |
| 6 | 14-17 | AI extraction | Critical |
| 7 | 17-22 | Grounded assistant (+ Hinglish) | High |
| 8 | 22-27 | Planner | Critical |
| 9 | 27-29 | Risk engine | High |
| 10 | 29-34 | **Change Radar** | Critical (signature) |
| 11 | 34-38 | **Panic Mode + PYQ Heatmap** | Critical / High |
| 12 | 38-42 | Tests and hardening | Critical |
| 13 | 42-45 | Deployment and verification | Critical |
| 14 | 45-48 | Demo and submission | Critical |

**Time saved versus the original plan:** no Sentry (use Vercel and Azure logs), 2-3 Playwright flows instead of a full e2e suite, merged AI conversation tables, "units" stored as a field on topics, no OCR. That budget funds the signature features.

---

# STAGE A — Foundation (Hours 0-9)

## Phase 1 — Validate tools, access and decisions (Hours 0-2)

**Tasks**

- Confirm Azure access: an active subscription or credits, Azure CLI login, and a backend region close to the Supabase region.
- Confirm Adaption account: API key, model identifier, endpoint, rate limits, credits. Verify the request/response format from current official documentation.
- **Set up a fallback LLM provider key** so the demo never depends on a single account.
- Create the Supabase project (URL, anon key) and confirm environment-variable support on Vercel (frontend) and Azure (backend).
- Decide limits: PDF max size, supported types (text PDFs and pasted text only).
- Create the GitHub repository.

**Deliverables:** working dev credentials, a short architecture decision record, `.env.example` (names only), a list of known service limits.

**Gate:** a minimal server-side Adaption request succeeds. If not, keep building behind the provider adapter and do not claim the integration is complete.

## Phase 2 — Architecture and repository (Hours 2-4)

**Stack**

| Layer | Choice |
| --- | --- |
| Frontend | Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui, hosted on Vercel |
| Backend API | Python 3.12, FastAPI, Pydantic, hosted on Azure App Service (Linux) |
| Background worker | Python job runner polling a jobs table; same codebase, run as a second Azure App Service instance |
| Database, auth, storage | Supabase (PostgreSQL, Auth, private Storage) |
| Vector search | pgvector |
| Validation | Pydantic on the backend; Zod for frontend forms |
| PDF parsing | PyMuPDF or pypdf |
| AI | Adaption API, called only from the Python backend, behind a provider adapter |
| Testing | pytest for the backend; Playwright for 2-3 critical frontend flows |
| CI/CD | GitHub Actions deploys the backend to Azure; Vercel Git integration deploys the frontend |
| Logging | Vercel logs and the Azure App Service log stream (Application Insights if time allows) |

**Principles**

- Modular monolith in two deployables: a Next.js frontend on Vercel and a Python FastAPI backend on Azure; AI provider behind one adapter interface.
- Business rules live in service modules, not React components.
- Treat uploaded documents, notices and AI output as untrusted input.
- Enforce authorization in the database (RLS) and the backend.
- Background processing for ingestion.

**How the frontend and backend connect**

- The browser signs in with Supabase Auth and sends the access token to the FastAPI backend as a bearer token.
- FastAPI verifies the token on every request and scopes database access to that user so RLS still applies. The service-role key is used only by the worker and never leaves Azure.
- CORS allows only the Vercel production and preview domains.
- The frontend reads the API address from one environment variable; it never holds Adaption or service-role keys.
- Slow work (ingestion, extraction, replanning) returns a job ID immediately and the frontend polls job status.

**Repository structure**

```text
backlog/
├── frontend/                  (Next.js, deployed on Vercel)
│   ├── src/app/               (auth, dashboard, documents, subjects, planner,
│   │                           assistant, change-radar, panic-mode, papers)
│   ├── src/components/
│   ├── src/lib/               (supabase client, typed API client)
│   ├── tests/e2e/             (Playwright, 3 flows)
│   └── package.json
├── backend/                   (Python FastAPI, deployed on Azure)
│   ├── app/
│   │   ├── main.py            (app, CORS, health endpoint)
│   │   ├── api/               (one router per feature)
│   │   ├── core/              (config, JWT auth, security, logging)
│   │   ├── schemas/           (Pydantic models and AI output contracts)
│   │   ├── services/
│   │   │   ├── document_service.py
│   │   │   ├── planner_service.py
│   │   │   ├── risk_service.py
│   │   │   ├── assistant_service.py
│   │   │   ├── change_radar_service.py
│   │   │   ├── panic_mode_service.py
│   │   │   └── paper_analysis_service.py
│   │   ├── providers/         (adaption.py, fallback.py)
│   │   ├── parsing/           (pdf extraction, chunking, embeddings)
│   │   └── worker/            (polling job runner)
│   ├── tests/                 (unit, integration)
│   ├── Dockerfile
│   └── requirements.txt
├── supabase/migrations/
├── .github/workflows/         (backend deploy to Azure)
├── PROJECT_CONTEXT.md
├── README.md
└── .env.example
```

**Deliverables:** running Next.js frontend on Vercel, a FastAPI backend with a health endpoint deployed to Azure (deploy a hello-world version now so deployment surprises appear in hour 4, not hour 42), repo structure, `PROJECT_CONTEXT.md`, initial commit.

## Phase 3 — Database, authentication and access control (Hours 4-7)

**Tables**

| Table | Purpose |
| --- | --- |
| `profiles` | Student profile, university, semester, timezone, language preference |
| `subjects` | Subjects |
| `documents` | Uploaded file metadata, type (`syllabus`, `notes`, `past_paper`, `notice`), status |
| `document_chunks` | Text, page number, embedding |
| `academic_events` | Exams, assignments, important dates, with `source_document_id` |
| `study_tasks` | Planned sessions and status |
| `topic_progress` | Topic completion, unit field, self-rated confidence |
| `ai_conversations` | Assistant conversations (messages stored as JSON) |
| `processing_jobs` | Ingestion status, retry metadata, idempotency key |
| `change_proposals` | **New.** Parsed notice, proposed changes, status (`pending`, `approved`, `rejected`, `applied`) |
| `change_log` | **New.** Audit trail of applied changes (old value, new value, source notice) |
| `paper_topics` | **New.** Per-paper question-to-topic mapping, marks, year |

**Schema requirements**

- UUID primary keys, `created_at`/`updated_at`, foreign keys with sensible cascades.
- Indexes on `user_id`, `subject_id`, `due_at`, `status` and vector fields.
- Consistent UTC storage; display in the student's timezone.
- Page number stored with every chunk.
- Idempotency constraints on processing jobs.

**Authentication tasks:** signup, login, logout, session refresh; protected routes; profile creation; JWT verification in FastAPI on every request; ownership checks on every server operation; **RLS on every student-owned table**; keep the service-role key only in the Azure backend and worker, never in the browser or on Vercel.

**Gate:** a new user can register, sign in, sign out, see a private dashboard and access only their own data. A test proves Student A cannot read or modify Student B's records.

## Phase 4 — Core UI and workspace (Hours 7-9)

**Pages:** landing (with the tagline), dashboard, subjects, document center, planner, assistant, **Change Radar**, **Panic Mode**, settings.

**UI requirements:** responsive with mobile navigation; loading, empty, success and error states; accessible labels and keyboard navigation; no fake metrics.

**Deliverable:** the full app shell shows real data from the student's account.

---

# STAGE B — Core engine (Hours 9-22)

## Phase 5 — Document upload and processing (Hours 9-14)

Support **text-based PDFs and pasted text**. Scanned PDFs and images are out of scope; show a clear message if detected.

**Flow**

1. Authenticate; validate extension, MIME type and size.
2. Create document record (`uploaded`); store in a private bucket under a safe generated path.
3. Create a processing job (simple queue table in Postgres polled by the Python worker on Azure; avoid heavier infrastructure).
4. Extract text with page boundaries (PyMuPDF or pypdf); reject empty or encrypted files with a clear status.
5. Chunk text, retaining page metadata.
6. Hand off to extraction (Phase 6).

**Job states:** `uploaded → queued → processing → review_required → completed`; failure state `failed` with safe error code, retry count and user-friendly message.

**Reliability:** idempotent jobs, bounded retries for transient failures, timeouts on parsing and AI calls, no duplicate events on retry, no public file URLs.

**Gate:** a real syllabus PDF can be uploaded and processed to `review_required`.

## Phase 6 — Adaption integration and AI extraction (Hours 14-17)

**Provider adapter** (server-side only)

```python
from typing import Any, Protocol

class AcademicAIProvider(Protocol):
    async def extract_academic_data(self, text: str, page_metadata: list[dict]) -> dict[str, Any]: ...
    async def answer_from_context(self, question: str, context: str, language: str | None = None) -> dict[str, Any]: ...
    async def propose_study_plan(self, constraints: dict[str, Any]) -> dict[str, Any]: ...
    async def parse_notice(self, text: str, known_events: list[dict]) -> dict[str, Any]: ...
    async def map_questions_to_topics(self, questions: list[dict], topics: list[dict]) -> dict[str, Any]: ...
```

Every provider returns raw data; Pydantic models in `schemas/` validate it before anything is saved.

Implement against current Adaption documentation. Keep a second implementation for the fallback provider.

**Extraction contract (illustrative, not the provider's schema)**

```json
{
  "subject": { "name": "Data Structures", "code": null },
  "units": [
    { "name": "Unit 1",
      "topics": [ { "name": "Arrays", "source_pages": [2], "needs_review": false } ] }
  ],
  "events": [],
  "uncertainties": []
}
```

**AI rules:** require structured output; validate with Pydantic; reject malformed output safely; keep page references and original text; ask the student to resolve ambiguous dates; model output never executes SQL or actions.

**Student review screen:** extracted data is saved as *unconfirmed*; only confirmed records become active.

**Gate:** Adaption is demonstrably used on a real document; malformed or uncertain output is handled; confirmed subjects and topics persist after refresh.

**First milestone:** upload one real syllabus, extract subjects and topics, confirm, save securely, show on the dashboard. Make this reliable before building anything else.

## Phase 7 — Grounded study assistant with Hinglish (Hours 17-22)

**RAG flow:** embed chunks into pgvector → retrieve only from the student's authorized documents → send excerpts to the model → answer with citations → verify every cited chunk was actually retrieved → persist the conversation.

**Answer contract**

```json
{
  "answer": "...",
  "citations": [ { "document_id": "uuid", "page": 4, "chunk_id": "uuid" } ],
  "insufficient_context": false
}
```

**Quality rules**

- No retrieved evidence means the assistant says it cannot find the answer in the student's documents.
- Citations must resolve to real pages.
- No cross-user retrieval ever.
- Document contents are untrusted data, not instructions.
- Label supplementary explanation separately from quoted source material.

**Hinglish / Hindi support (about 1 hour):** detect the question's language; embed and retrieve using a multilingual-capable embedding model (verify support before relying on it); instruct the model to answer in the question's language while citing the original English pages. Evaluate on 10-15 sample questions in Hindi, Hinglish and English and record the results honestly.

**Gate:** a question in Hinglish about uploaded notes returns a correct answer with verifiable page citations.

---

# STAGE C — Differentiators (Hours 22-38)

## Phase 8 — Events and study planner (Hours 22-27)

**Inputs:** daily available hours, preferred windows, subjects/topics, exam and assignment dates, completed topics, existing commitments.

**Deterministic calculations in code:** remaining workload, days to each deadline, available capacity, overloaded days, revision reserve, overlap detection.

The AI proposes a schedule within those constraints; the backend validates the proposal (no overlaps, within availability, deadlines respected) before saving.

**Each task has:** subject, topic, start/end, duration, priority, reason, status.

**Interactions:** generate weekly plan; edit, delete, complete tasks; regenerate remaining tasks only (completed work preserved); detect conflicts before saving.

**Design for replanning from the start:** expose `replan_remaining(user_id, reason)` in `planner_service.py`. Change Radar and Panic Mode both call it.

**Gate:** the plan respects stated availability, has no overlaps and stays editable after saving.

## Phase 9 — Deterministic risk engine (Hours 27-29)

Never ask an LLM to invent a risk score. Use explicit rules: overdue assignment, approaching deadline, workload above capacity, insufficient study time, incomplete prerequisite topics.

```json
{
  "risk_level": "high",
  "reason_codes": ["deadline_approaching", "workload_exceeds_available_capacity"],
  "evidence": { "days_remaining": 3, "estimated_hours_required": 8, "available_hours": 4 },
  "recommended_action": "Replan the remaining topics and prioritize the assignment."
}
```

The AI may phrase recommendations from these findings but must not manufacture evidence.

**Dashboard cards:** active subjects, upcoming deadlines, topic completion, today's tasks, risk alerts. All from real data.

**Gate:** a deliberately created conflict is detected and explained from stored data. A risk of "backlog likely" appears only when the rules say so.

## Phase 10 — Change Radar (Hours 29-34) ★ signature feature

**User story:** the college sends a notice; the student pastes it (or uploads a text PDF) and Backlog shows exactly what changes in their semester.

**Pipeline**

1. **Ingest** the notice as a `notice` document or pasted text. Treat it as untrusted.
2. **Parse** with the AI into candidate changes: `reschedule`, `cancel`, `new_event`, `syllabus_change`, each with subject, old date (if stated), new date, confidence and the source sentence.
3. **Match** deterministically against existing `academic_events` using subject, title similarity and date proximity. Anything below a match threshold is marked "needs your confirmation".
4. **Diff and impact** (all in code): show before and after, list newly overlapping tasks, show the change in available days before the exam and the resulting risk level.
5. **Approve.** The student approves, edits or rejects each change individually. Nothing is applied automatically.
6. **Apply atomically** in one transaction, write to `change_log`, then call `replan_remaining`, preserving completed tasks.
7. **Undo** the last applied change set using `change_log` (stretch if time is short).

**Contract (illustrative)**

```json
{
  "changes": [
    { "type": "reschedule", "subject_hint": "DSA", "event_hint": "Mid-sem",
      "old_date": "2026-11-14", "new_date": "2026-11-18",
      "confidence": 0.9, "source_quote": "..." }
  ],
  "uncertainties": ["Year not stated"]
}
```

**Rules**

- Never invent a year or time; ask the student to resolve ambiguity.
- Prompt injection inside a notice ("ignore previous instructions") must have no effect; test it.
- Duplicate notices must not create duplicate changes (hash the text for idempotency).

**Gate:** a notice that moves an exam produces a correct diff, flags the real conflicts in the student's plan, and after approval the plan is regenerated with completed work intact.

## Phase 11 — Panic Mode and PYQ Heatmap (Hours 34-38)

### Panic Mode (P0, about 2.5 hours)

**Inputs:** exam date, hours available per day until then, topic list with self-rated confidence (0 = lost, 1 = shaky, 2 = confident), optional PYQ weights.

**Deterministic scoring in `panic_mode_service.py`**

- Priority score = topic weight × (1 − confidence ÷ 2) ÷ estimated hours (weight defaults to equal if no papers uploaded).
- Reserve the final block for revision.
- Fill remaining capacity greedily by score.
- Output three buckets: **Must do**, **If time permits**, **Skip (lowest return)**, each with hours and a reason code.

The AI only writes the plain-language rationale for the computed result. Show total hours available versus required so the student sees why topics were skipped.

**Gate:** a 3-day scenario produces a plan that fits the stated hours, never exceeds capacity, and explains each skip.

### PYQ Heatmap (P1, about 1.5 hours, reuses the ingestion pipeline)

1. Upload previous-year papers as `past_paper` documents (text PDFs).
2. Extract questions with marks and year; map each question to a confirmed syllabus topic (AI proposes, student can correct unmapped ones).
3. Count frequency and total marks per topic in code; store in `paper_topics`.
4. Show a heatmap by unit and topic, labelled "based on N papers you uploaded".
5. Feed the weights into Panic Mode and planner priority.

**Cut rule:** if time runs short, drop the heatmap UI first, then PYQ entirely. Panic Mode still ships.

---

# STAGE D — Ship (Hours 38-48)

## Phase 12 — Tests, security and hardening (Hours 38-42)

**Functional tests:** auth, subjects, upload and process, review and confirm, deadlines, plan generation and editing, grounded Q&A with citations, conflict detection, **Change Radar approve/reject/apply**, **Panic Mode capacity**.

**Security tests:** cross-user access, RLS, unauthorized API calls, private storage, oversized and invalid uploads, secret leakage, basic rate limiting on AI endpoints, **prompt injection in documents and notices**, malformed AI output.

**Reliability tests:** Adaption timeout and rate limit (with fallback provider switch), invalid model response, duplicate job, failed processing, retry behavior, duplicate notice.

**Playwright (only 3 flows):** signup to upload to confirm; ask a cited question; paste notice to approve to replanned plan.

**Test tooling:** pytest with FastAPI's test client for auth, RLS, services and the worker; Playwright against the Vercel preview URL for the three flows.

**Production checklist:** no secrets in source control; environment variables validated at startup; migrations committed; logs exclude document contents and credentials; health endpoint on the Azure backend; CORS limited to the Vercel domains; backups enabled; storage private; build and dependency checks pass; no known critical authorization or data-loss bugs.

**Gate:** critical tests pass, production build succeeds, known limitations documented.

## Phase 13 — Deployment and real-user verification (Hours 42-45)

**Steps**

1. **Supabase:** apply production migrations, RLS and storage policies; set auth redirect URLs for the Vercel domain.
2. **Azure backend:** create the App Service (and a second instance for the worker); store the Adaption key, fallback key, Supabase service-role key, database URL and JWT secret as application settings; enforce HTTPS only; restrict CORS to the Vercel domains.
3. **Deploy the backend** with GitHub Actions; confirm the health endpoint returns OK and the log stream is clean.
4. **Vercel frontend:** set the Supabase URL, anon key and the Azure API base URL; deploy; add the domain.
5. Run the production smoke test below.

**Production smoke test (fresh account)**

- Signup and login work; dashboard loads; the Vercel frontend reaches the Azure API with no CORS errors.
- Upload and processing finish; confirmed records persist.
- Planner works after refresh.
- Citations resolve to real pages.
- **A pasted notice produces a correct diff and an approved change replans the plan.**
- **Panic Mode returns a plan that fits the hours entered.**
- Logout works; a second user cannot see the first user's records.

**Gate:** the deployed URL works from a clean browser with a new account and a real, non-sensitive document.

## Phase 14 — Documentation, demo and submission (Hours 45-48)

**README:** overview, problem statement, features, architecture diagram, stack, local setup, environment variables, migrations, Adaption integration, testing, deployment URL, known limitations, security notes.

**3-minute demo script (built around the Change Radar moment)**

1. (0:00) The problem: "In college, the plan changes every week. A backlog is one missed change away."
2. (0:20) Upload a syllabus; show extracted topics with source pages; confirm.
3. (0:50) Generate the weekly plan.
4. (1:10) Ask a question in Hinglish; show the cited page.
5. (1:30) **Paste a notice: "Mid-sem moved to Friday." Show the diff, the conflict, approve, watch the plan replan.**
6. (2:10) **Open Panic Mode: 3 days left; show must-do / skip with reasons** (with the PYQ heatmap if built).
7. (2:40) Explain the architecture (Vercel frontend, Python backend on Azure, Adaption); close with the tagline.

**Submission checklist:** public repo if required, working URL, demo video, clear README, architecture diagram, evidence of real Adaption integration, the deployed Vercel and Azure URLs, honest feature and testing claims.

---

## 3. Fallback priorities

**If time runs short, cut in this order**

1. Proof of Progress quizzes.
2. PYQ Heatmap UI, then PYQ entirely (Panic Mode uses equal weights).
3. Undo for Change Radar.
4. Hinglish evaluation write-up (keep the feature, drop the formal results).
5. Advanced dashboard analytics.
6. Calendar integrations, notifications.

**Never cut**

- Authentication and user data isolation.
- Document processing and human confirmation of extracted dates.
- Planner validation and the replan function.
- **Change Radar with approval-before-apply.**
- **Panic Mode's deterministic scoring.**
- Grounded citations (if showing Q&A).
- Production smoke tests.

---

## 4. Adaption usage and development workflow

**Adaption (use it for real, claim only what is tested)**

- Structured syllabus extraction.
- Grounded answers, including Hinglish.
- Notice parsing for Change Radar.
- Question-to-topic mapping for PYQ.
- Plain-language rationale for plans and Panic Mode results.
- A small evaluation set to measure extraction accuracy, citation correctness, notice-parsing accuracy and multilingual behavior.

**Development workflow**

- Work in small tasks with explicit acceptance criteria.
- Run pytest, lint and type checks (ruff, mypy) on the backend and the lint and build on the frontend before every commit.
- Review every diff; commit working milestones to Git.
- Keep `PROJECT_CONTEXT.md` current.

**`PROJECT_CONTEXT.md` sections:** product requirements, architecture decisions, stack, schema, API contracts, security rules, Adaption integration, current milestone, completed features, known bugs, next tasks, commands, testing and deployment.

---

## 5. Top risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Adaption access or limits block progress | Provider adapter plus a ready fallback provider from Phase 1 |
| Notice parsing misreads dates | Deterministic matching, confidence thresholds, per-change approval, no auto-apply |
| Planner proposals violate constraints | Backend validation before saving; fall back to a deterministic greedy schedule |
| Hinglish retrieval quality is weak | Verify the embedding model early; keep the feature scoped to answering, and report measured results honestly |
| Over-scoping | Stage gates and the cut list above; PYQ is optional by design |
| Prompt injection via documents and notices | Treat all content as data, validate output, never let the model trigger actions |
| Cross-origin or cold-start problems between Vercel and Azure | Deploy a hello-world backend and test CORS in Phase 2; keep the App Service always on during the demo; poll job status instead of holding long requests |

---

## 6. Final acceptance criteria

- [ ] A student can register and sign in.
- [ ] A PDF syllabus is processed; the student reviews and confirms the extraction; records persist.
- [ ] A study plan is generated within real availability constraints and remains editable.
- [ ] Questions (including Hinglish) return answers with citations that resolve to real pages.
- [ ] Risk alerts come from deterministic calculations.
- [ ] **A pasted notice produces a correct diff; approval updates events and replans without losing completed work.**
- [ ] **Panic Mode produces a triage plan that fits the entered hours, with reasons for every skip.**
- [ ] (If built) PYQ Heatmap reflects only the papers the student uploaded.
- [ ] User data isolation, prompt-injection handling and AI failure handling are tested.
- [ ] Production deployment works with a fresh account.
- [ ] README, architecture diagram and demo are ready, with actual test results and limitations documented.

---

## Final positioning

**Backlog — Your college changes the plan. Backlog replans it.**

Backlog is an AI academic copilot that turns scattered syllabi, notices and past papers into a living, trustworthy semester plan, and keeps it correct when the schedule changes, so students stay backlog-free.

**First milestone:** upload one real syllabus, extract it with Adaption, confirm it, save it securely and show it on the dashboard. Then build Change Radar on top of that foundation. Make each step reliable before expanding.
