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
- **Background Worker:** Same codebase, second Azure App Service instance, polls `processing_jobs` table
- **Database/Auth/Storage:** Supabase (PostgreSQL + pgvector, Auth, private Storage)
- **AI Provider:** Adaption API (primary) + fallback provider via adapter pattern
- **Validation:** Pydantic (backend), Zod (frontend)
- **PDF Parsing:** PyMuPDF (fitz)
- **Testing:** pytest (backend), Playwright (3 critical frontend flows)
- **CI/CD:** GitHub Actions → Azure (backend), Vercel Git integration (frontend)
- **Logging:** Render logs + Vercel logs

### Key Principles
- Modular monolith: two deployables (Next.js frontend, Python FastAPI backend)
- AI provider behind single adapter interface
- Business rules in service modules, not React components
- All uploaded content treated as untrusted input
- Authorization enforced in database (RLS) and backend
- Background processing for ingestion/extraction/replanning
- Service-role key only in Azure backend/worker, never in browser/Vercel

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
| Deploy | Vercel (FE), Azure App Service (BE) |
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
- Service-role key ONLY in Azure backend/worker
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

## Current Milestone
**Phase 1 Complete:** Repository structure, frontend shell (Hallmark design), backend scaffolding, database schema, provider adapter, core services.

### Completed Features
- [x] Frontend: Landing page with Hallmark design (editorial theme)
- [x] Frontend: Auth pages structure (login/signup)
- [x] Backend: FastAPI app with health endpoint
- [x] Backend: Configuration, logging, security (JWT)
- [x] Backend: Database connection (Supabase + asyncpg)
- [x] Backend: Provider adapter (Adaption + fallback)
- [x] Backend: Core schemas (documents, subjects, planner, assistant, change_radar, panic_mode, jobs, profile)
- [x] Backend: Services (document, planner, risk, assistant, change_radar, panic_mode, paper_analysis)
- [x] Backend: API routes for all features
- [x] Database: Complete migration with RLS policies
- [x] Dockerfile for backend
- [x] GitHub Actions workflow for Azure deployment
- [x] Environment configuration

---

## Known Bugs / Limitations
- Vector search not yet implemented (pgvector index created but embeddings not generated)
- PDF text extraction worker not yet wired to processing job queue
- AI extraction review flow not fully connected end-to-end
- Hinglish detection is keyword-based, not model-based
- PYQ Heatmap UI not built in frontend
- Frontend only has landing page; dashboard/auth pages need implementation
- Worker service not yet implemented as separate entry point

---

## Next Tasks (Phase 2+)
1. **Phase 2-4 (Foundation):** Deploy hello-world backend to Azure, verify CORS, Supabase auth integration
2. **Phase 5 (Document Ingestion):** Wire upload → storage → job queue → worker → text extraction → chunks
3. **Phase 6 (AI Extraction):** Connect Adaption provider, build extraction review UI
4. **Phase 7 (Grounded Assistant):** Implement RAG with pgvector, citation verification, Hinglish support
5. **Phase 8 (Planner):** Events CRUD, deterministic plan generation, replan function
6. **Phase 9 (Risk Engine):** Dashboard risk cards, deterministic calculations
7. **Phase 10 (Change Radar):** Notice parsing, matching, diff generation, approval flow
8. **Phase 11 (Panic Mode + PYQ):** Triage algorithm, past paper upload, heatmap
9. **Phase 12-14 (Ship):** Tests, hardening, deployment, demo

---

## Commands
```bash
# Frontend
cd frontend && npm install && npm run dev

# Backend
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload

# Database
# Run supabase/migrations/001_initial_schema.sql in Supabase SQL Editor

# Tests
cd backend && pytest tests/ -v
cd frontend && npx playwright test

# Lint/Typecheck
cd backend && ruff check . && mypy app/
cd frontend && npm run lint
```

---

## Deployment
- **Frontend:** Vercel (auto-deploy from main branch)
- **Backend:** Render via GitHub push
- **Worker:** Second Render service (same code, different startup command)
- **Database:** Supabase (managed PostgreSQL)
- **Secrets:** Azure App Settings / Vercel Environment Variables

### Required Secrets
- `AZURE_WEBAPP_PUBLISH_PROFILE` (GitHub Actions)
- All `.env` variables in Azure App Settings and Vercel