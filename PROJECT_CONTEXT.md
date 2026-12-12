# Backlog — Project Context

## Product Requirements
**Product:** Backlog — AI academic copilot that keeps a student's semester accurate when syllabi, notices and exam dates change.
**Goal:** Build and deploy a working, production-minded MVP in 48 hours as a solo full-stack + AI developer.
**Tagline:** Your college changes the plan. Backlog replans it.

### Signature Features
1. **Change Radar** — Paste/upload notice → detect changes → show diff → approve → replan
2. **Panic Mode** — Exam date + hours + confidence → deterministic triage plan (must-do/if-time/skip)
3. **PYQ Heatmap** — Upload past papers → map questions to topics → frequency/marks weightage
4. **Hinglish/Hindi Q&A** — Ask in Hindi/Hinglish about English notes → cited answers

### Scope Tiers
- **P0 (must ship):** Auth, document ingestion/extraction, grounded Q&A, planner, Change Radar, Panic Mode, deployment
- **P1 (if time):** PYQ Heatmap, Hinglish Q&A
- **P2 (stretch):** Proof of Progress, Class Sync, calendar integrations, WhatsApp, native apps, OCR

---

## Architecture Decisions
- **Frontend:** Next.js 14 App Router, TypeScript, Tailwind CSS, shadcn/ui components → Vercel
- **Backend:** Python 3.12, FastAPI, Pydantic → Render (Docker)
- **Background Worker:** Same codebase, drained in-process (BackgroundTasks + POST /jobs/process) because the free Render tier has no always-on worker
- **Database/Auth/Storage:** Supabase (PostgreSQL + pgvector, Auth, private Storage)
- **AI Provider:** Adaption API (primary) + fallback provider via adapter pattern
- **Validation:** Pydantic (backend), Zod (frontend)
- **PDF Parsing:** PyMuPDF (fitz)
- **Testing:** pytest (backend), Playwright (3 critical frontend flows)
- **CI/CD:** GitHub Actions (ruff, pytest, import check) + Vercel/Render Git integration
- **Logging:** Render logs + Vercel logs

### Key Principles
- Modular monolith: two deployables (Next.js frontend, Python FastAPI backend)
- AI provider behind single adapter interface
- Business rules in service modules, not React components
- All uploaded content treated as untrusted input
- Authorization enforced in database (RLS) and backend
- Background processing for ingestion/extraction/replanning
- Service-role key only in the Render backend, never in browser/Vercel

---

## Stack
| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14, TypeScript, Tailwind, shadcn/ui |
| Backend | Python 3.12, FastAPI, Pydantic |
| Database | Supabase PostgreSQL + pgvector |
| Auth | Supabase Auth (JWT) |
| Storage | Supabase Storage (private) |
| Vector Search | pgvector |
| AI | Adaption API + fallback |
| PDF | PyMuPDF |
| Testing | pytest, Playwright |
| Deploy | Vercel (FE), Render (BE) |
| CI/CD | GitHub Actions |

---

## Database Schema
### Core Tables
- `profiles` — Student profile, university, semester, timezone, language
- `subjects` — Subjects with code, semester, credits
- `documents` — Uploaded file metadata, type, status, file_hash for idempotency
- `document_chunks` — Text, page_number, chunk_index, embedding (pgvector)
- `academic_events` — Exams, assignments, dates with source_document_id
- `study_tasks` — Planned sessions with status, priority, reason
- `topics` — Units, topics, source_pages, estimated_hours, is_confirmed
- `topic_progress` — Confidence (0-2), is_completed
- `ai_conversations` — Messages stored as JSONB
- `processing_jobs` — Job queue with idempotency_key, status, retry_count
- `change_proposals` — Notice text, parsed changes, status (Change Radar)
- `change_log` — Audit trail of applied changes
- `paper_topics` — Question-to-topic mappings with marks, year (PYQ)

### Security
- RLS on ALL student-owned tables
- Service-role key ONLY in the Render backend
- JWT verification in FastAPI on every request
- Ownership checks on every server operation

---

## API Contracts
### Auth
- `POST /auth/signup` — email, password → access_token, refresh_token
- `POST /auth/login` — email, password → tokens
- `POST /auth/logout` — sign out
- `GET /auth/me` — current user profile
- `PATCH /auth/me` — update profile

### Documents
- `POST /documents/upload` — multipart file + document_type + subject_id
- `GET /documents/{id}` — document metadata
- `POST /documents/{id}/review` — confirm extraction
- `GET /documents/{id}/extraction` — get AI extraction for review

### Subjects
- `POST /subjects` — create subject
- `GET /subjects` — list subjects
- `GET /subjects/{id}` — get subject
- `PATCH /subjects/{id}` — update subject
- `DELETE /subjects/{id}` — soft delete
- `POST /subjects/{id}/topics` — create topic
- `GET /subjects/{id}/topics` — list topics
- `GET /subjects/{id}/units` — units with grouped topics

### Planner
- `POST /planner/events` — create academic event
- `GET /planner/events` — list events
- `PATCH /planner/events/{id}` — update event
- `DELETE /planner/events/{id}` — delete event
- `POST /planner/tasks` — create study task
- `GET /planner/tasks` — list tasks
- `PATCH /planner/tasks/{id}` — update task
- `DELETE /planner/tasks/{id}` — delete task
- `POST /planner/generate` — generate study plan
- `POST /planner/replan` — regenerate remaining
- `GET /planner/risk` — risk summary

### Assistant
- `POST /assistant/ask` — question → answer with citations
- `GET /assistant/conversations` — list conversations
- `GET /assistant/conversations/{id}` — get conversation with messages

### Change Radar
- `POST /change-radar/parse` — notice text → change proposal
- `GET /change-radar/proposals` — list pending proposals
- `GET /change-radar/proposals/{id}` — get proposal
- `GET /change-radar/proposals/{id}/diff` — before/after diff
- `POST /change-radar/proposals/{id}/approve` — approve changes
- `POST /change-radar/proposals/{id}/reject` — reject proposal
- `GET /change-radar/log` — change audit trail

### Panic Mode
- `POST /panic-mode/triage` — exam date, hours, topics → triage plan
- `GET /panic-mode/topics/{subject_id}` — topic details for input

### Papers
- `POST /papers/upload` — upload past paper
- `GET /papers/heatmap/{subject_id}` — PYQ heatmap
- `GET /papers/weights/{subject_id}` — weights for Panic Mode

---

## Security Rules
- All API routes require valid Supabase JWT (Bearer token)
- FastAPI verifies JWT on every request via `get_current_user_id` dependency
- RLS policies enforce user isolation at database level
- Service-role key used ONLY by backend worker for background jobs
- CORS restricted to Vercel domains
- File uploads: max 10MB, PDF/text only, private storage
- No secrets in source control
- Environment variables validated at startup
- Document contents never logged

---

## Adaption Integration
### Provider Adapter Interface
```python
class AcademicAIProvider(Protocol):
    async def extract_academic_data(self, text: str, page_metadata: list[dict]) -> dict[str, Any]
    async def answer_from_context(self, question: str, context: str, language: str | None = None) -> dict[str, Any]
    async def propose_study_plan(self, constraints: dict[str, Any]) -> dict[str, Any]
    async def parse_notice(self, text: str, known_events: list[dict]) -> dict[str, Any]
    async def map_questions_to_topics(self, questions: list[dict], topics: list[dict]) -> dict[str, Any]
```

### Usage
- Structured syllabus extraction (Phase 6)
- Grounded answers with citations (Phase 7)
- Notice parsing for Change Radar (Phase 10)
- Question-to-topic mapping for PYQ (Phase 11)
- Plain-language rationale for plans and Panic Mode

### Fallback Strategy
- Provider adapter supports hot-swap to fallback provider
- Backup provider configured via `NVIDIA_API_KEY`, `NVIDIA_MODEL`
- Automatic switch on Adaption timeout/rate limit

---

## Milestones (all four phases complete)
All four phases are complete and verified against the deployed stack.


### Verified against the deployed stack (41/41, fresh account)
- [x] auth: signup 201, login 200, me 200 (ES256 verified via JWKS)
- [x] upload to ingestion to 12 topics / 3 events with page numbers
- [x] human confirmation persists units and topics
- [x] planner: 17 sessions, zero overlaps; replan preserves completed work
- [x] risk: deterministic reason codes + recommended action
- [x] assistant: answers with citations that resolve to retrieved chunks
- [x] panic mode: must-do 10.0h within a 12.0h budget, reason on every topic
- [x] PYQ: 1 paper to 5 topics mapped, weights feed Panic Mode
- [x] Change Radar: notice parsed, event matched, diff shown, approved, date moved, logged
- [x] 69 offline tests (pytest), ruff clean, 60 routes resolve
- [x] RLS on 13/13 tables, 49 policies, private storage, 0 orphan rows
---

## Commands
```bash
# Frontend (from the repo root)
npm install && npm run dev

# Tests (offline, no DB or network)
cd backend && pytest tests/ -v

# Live smoke script (hits the deployed stack)
cd backend && python tests/e2e_live.py

# Lint / typecheck
cd backend && ruff check .    # mypy is blocked by an App Control policy locally
npm run lint
npm run build
```

---

## Deployment
- **Frontend:** Vercel (auto-deploy from main branch)
- **Backend:** Render via GitHub push
- **Queue:** drained in-process (BackgroundTasks + POST /jobs/process); worker/runner.py is the standalone entry point
- **Database:** Supabase (managed PostgreSQL)
- **Secrets:** Render dashboard (sync: false) / Vercel Environment Variables

### Required Secrets
- None: secrets live in the Render dashboard only (render.yaml declares them `sync: false`)
- All `.env` variables in the Render dashboard (sync: false) and Vercel
