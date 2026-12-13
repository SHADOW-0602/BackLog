# Backlog — AI Academic Copilot

> **Your college changes the plan. Backlog replans it.**

Backlog keeps a student's semester accurate when syllabi, notices and exam dates change. It turns scattered documents into one living, trustworthy plan — and re-derives that plan the moment the college changes something.

**Live:** [backlog-tawny.vercel.app](https://backlog-tawny.vercel.app) · API: [backlog-api-hb1l.onrender.com](https://backlog-api-hb1l.onrender.com/docs)

---

## Demo

[![Backlog demo video](demo/preview/video/03-adaption.png)](demo/Backlog-Demo.webm)

<video controls width="100%" poster="demo/preview/video/03-adaption.png">
  <source src="demo/Backlog-Demo.webm" type="video/webm">
  Your browser does not support the video tag.
</video>

A 1:44 product film showing Backlog in action: syllabus upload → Adaption AI extraction → Change Radar notice → plan replan. Captured from the live deployment.

---

## The problem

Every planner treats documents as static and plans as one-time. A student uploads a syllabus in week 1; in week 4 the college issues a notice that moves the mid-sem; by week 5 their plan is fiction and they are one missed change away from a *backlog* — the Indian-college term for a failed subject you have to clear later.

Backlog treats the semester as **living**: documents are evidence, and every later document is re-checked against the plan it produced.

---

## Features

| | Feature | What it does |
|---|---|---|
| ★ | **Change Radar** | Paste or upload a notice. Backlog parses it, matches each change against the student's existing events, shows a before/after diff with the conflicts it creates, and replans — but only after the student approves. Nothing is ever auto-applied. |
| ★ | **Panic Mode** | Exam in 3 days? Enter hours left and confidence per topic. Deterministic triage returns **must-do / if-time / skip**, each with the reason, and never exceeds the stated hours. |
| ★ | **PYQ Heatmap** | Upload past-year papers. Questions are parsed with their marks and mapped to syllabus topics, giving frequency and marks weightage that feeds Panic Mode and the planner. |
| | **Grounded Q&A** | Ask in English, Hindi or Hinglish about English notes. Answers cite the exact page, and every citation resolves to a chunk that was actually retrieved. **Measured: English 5/5, Hinglish 5/5, Hindi 2/5** — Hinglish-first, Devanagari best-effort ([results](EVALUATION.md)). |
| | **Living Planner** | A weekly plan built from real availability. Replanning preserves completed work. |
| | **Human confirmation** | AI extraction is saved as *unconfirmed*. Only records the student approves become the plan. |

### Honesty rules the product holds itself to
- Change Radar never auto-applies a change; the student approves every one.
- Panic Mode scoring is deterministic code — the model only phrases the result.
- PYQ Heatmap reports "frequency in the N papers you uploaded", never a prediction.
- When the answer isn't in the documents, the assistant says so rather than inventing one.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│  Vercel  ·  Next.js 14 App Router · TypeScript · Tailwind          │
│  landing · auth · dashboard · subjects · documents · planner         │
│  assistant · change-radar · panic-mode · papers · settings           │
└───────────────────────────┬──────────────────────────────────────────┘
                            │ bearer JWT (Supabase Auth)
                            │ REST + FormData
┌───────────────────────────▼──────────────────────────────────────────┐
│  Render  ·  FastAPI (Python 3.12) · /api/v1                         │
│                                                                       │
│   providers/          services/              core/                   │
│   ┌──────────────┐    ┌──────────────────┐   ┌───────────────────┐  │
│   │ AcademicAI   │───▶│ document_service │   │ security  (JWKS)  │  │
│   │ Provider     │    │ planner_service  │   │ security  (JWT)   │  │
│   │  Protocol    │    │ risk_service     │   │ supabase_rest     │  │
│   ├──────────────┤    │ assistant_service│   └───────────────────┘  │
│   │ Adaption AI  │    │ change_radar     │                          │
│   │ (primary)    │    │ panic_mode       │                          │
│   │ NVIDIA NIM   │    │ paper_analysis   │                          │
│   │ (adapter)    │    │                  │                          │
│   └──────────────┘    └──────────────────┘                          │
│                              │                                       │
│   worker/processor.py ◀──────┤  asyncpg (PgBouncer txn pool)         │
│   drain on upload + POST /jobs/process                                │
└──────────────────────────────┬───────────────────────────────────────┘
                               │
┌──────────────────────────────▼───────────────────────────────────────┐
│  Supabase  ·  PostgreSQL 17 + pgvector                                │
│                                                                       │
│   auth.users ──▶ profiles        subjects ──▶ topics                 │
│       │              │                │                              │
│       │         documents        academic_events        study_tasks  │
│       │         document_chunks   change_proposals      ai_convos    │
│       │         processing_jobs   change_log            paper_topics│
│                                                                       │
│   RLS on all 13 student-owned tables · 49 policies · private Storage  │
└───────────────────────────────────────────────────────────────────────┘
```

**Two deployables, one modular monolith.** The frontend never holds a provider or service-role key; the AI provider sits behind a single protocol so it can be swapped without touching business logic.

### Three decisions worth calling out

**1. Authorization is verified twice — in the database and the route.**
Every student-owned table carries RLS, so a bug in a route cannot leak another student's rows. The API verifies the JWT on every request and scopes every query by `user_id` as well. Proven live: a second user sees 0 of the first user's records.

**2. Supabase now signs tokens with ES256, not HS256.**
Projects on the new key system publish a JWKS endpoint and rotate signing keys; the old shared secret no longer verifies a token. `core/security.py` reads the token's `alg`: ES256 fetches the signing key from JWKS, HS256 falls back to the legacy secret, and an unreachable JWKS fails **closed** rather than letting a token through.

**3. The queue drains without a dedicated worker process.**
Render's free tier has no always-on background process. Uploading enqueues a job and drains it in a `BackgroundTask`; an external cron (or the student's own dashboard load) calls `POST /api/v1/jobs/process` to catch anything left. Both paths run the same `worker/processor.py`, so there is one implementation, not two.

---

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | Next.js 14, TypeScript, Tailwind, shadcn/ui | App Router for colocated routing; typed API client |
| Backend | Python 3.12, FastAPI, Pydantic | Async, typed request/response contracts |
| Data | Supabase — PostgreSQL 17, Auth, private Storage | RLS at the database is the cheapest authorization guarantee |
| Vector search | pgvector | Index exists; keyword retrieval drives Q&A today |
| AI | Adaption AI (Responses API) | Verified working, structured JSON output |
| Provider | Protocol + adapter (NVIDIA retained) | Swap providers without touching business logic |
| PDF | PyMuPDF | Fast text + page-boundary extraction |
| Testing | pytest (69), ruff | Fast, offline, deterministic |
| Deploy | Vercel · Render · GitHub Actions | Git-push deploys, no servers to run |

---

## Repository layout

```
├── src/                          # Next.js frontend
│   ├── app/
│   │   ├── auth/                 # login · signup
│   │   ├── dashboard/            # subjects, upcoming work
│   │   ├── subjects/             # subjects + topics + units
│   │   ├── documents/            # upload + extraction review
│   │   ├── planner/              # weekly plan + replan
│   │   ├── assistant/            # grounded Q&A
│   │   ├── change-radar/         # notice → diff → approve
│   │   ├── panic-mode/           # exam triage
│   │   ├── papers/               # PYQ heatmap
│   │   └── settings/
│   ├── lib/
│   │   ├── supabase.ts           # browser auth client
│   │   └── api.ts                # typed API client
│   └── components/ui/
├── backend/
│   ├── app/
│   │   ├── api/routes/           # one router per feature
│   │   ├── core/                 # config · JWT · database · supabase_rest · logging
│   │   ├── schemas/              # Pydantic request/response contracts
│   │   ├── services/             # business logic (no HTTP)
│   │   ├── providers/            # AI protocol + NVIDIA/Adaption adapters
│   │   └── worker/               # processor + standalone runner
│   ├── tests/                    # 69 offline tests
│   └── Dockerfile
├── supabase/migrations/          # 001 schema · 002 RLS hardening
├── .github/workflows/            # backend CI · deploy
└── render.yaml                   # Blueprint for the backend
```

---

## Getting started

### Prerequisites
Node.js 20+ · Python 3.12+ · a Supabase project · an Adaption API key (or NVIDIA)

### 1. Database
```bash
# In the Supabase SQL editor, run in order:
#   supabase/migrations/001_initial_schema.sql
#   supabase/migrations/002_rls_policy_hardening.sql
```
Or, with the CLI:
```bash
supabase link --project-ref <your-ref>
supabase db push --remote --yes
```
The migrations create all 13 tables, enable RLS, and set the private `documents` bucket.

### 2. Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env                           # then fill in your values
uvicorn app.main:app --reload
```
Docs land at [localhost:8000/docs](http://localhost:8000/docs).

### 3. Frontend
```bash
npm install
cp .env.example .env.local                        # then fill in your values
npm run dev
```

### 4. Tests
```bash
cd backend && pytest tests/ -v    # 69 tests, offline, ~0.5s
ruff check .
```

---

## Environment variables

Secrets are declared in `render.yaml` as `sync: false` so they live in the Render dashboard, never in git.

### Backend
| Variable | Description |
|---|---|
| `SUPABASE_URL` | Project URL |
| `SUPABASE_ANON_KEY` | `sb_publishable_…` — public key |
| `SUPABASE_SERVICE_ROLE_KEY` | `sb_secret_…` — backend only, never the browser |
| `SUPABASE_JWT_SECRET` | Legacy HS256 secret (superseded by JWKS for new projects) |
| `DATABASE_URL` | PgBouncer endpoint, port 6543, `?pgbouncer=true` |
| `ADAPTION_API_KEY` | `pt_live_…` — Adaption API key |
| `NVIDIA_API_KEY` | `nvapi-…` — optional second provider |
| `NVIDIA_MODEL` | `nvidia/nemotron-3.5-lightning-30b-a3b` — only if using NVIDIA |
| `CORS_ORIGINS_STR` | Comma-separated allowed origins |
| `CORS_ORIGIN_REGEX` | Covers Vercel preview deployments |

### Frontend (`NEXT_PUBLIC_` — visible to the browser)
| Variable | Description |
|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Public key only |
| `NEXT_PUBLIC_API_BASE_URL` | Render backend + `/api/v1` |

> **Note on keys:** Supabase's new `sb_publishable_` / `sb_secret_` keys are opaque tokens, not JWTs. `supabase-py` rejects them at construction, so `core/supabase_rest.py` is a thin async client that sends the key in the `apikey` header — which is what the new format actually requires. If you are on an older project with JWT-style keys, either works.

---

## API

All routes under `/api/v1`, all JWT-protected except signup/login. Interactive docs at `/docs`.

```
auth         POST /auth/signup · login · logout · GET/PATCH /auth/me
subjects     CRUD /subjects · topics · units
documents    POST /documents/upload · GET /documents · POST /{id}/review
             GET /{id}/extraction · POST /{id}/process
planner      CRUD /planner/events · tasks · POST /planner/generate · replan
             GET /planner/risk
assistant    POST /assistant/ask · GET /assistant/conversations[/{id}]
change-radar POST /change-radar/parse · /proposals[/{id}[/diff|/approve|/reject]]
             GET /change-radar/log
panic-mode   POST /panic-mode/triage · GET /panic-mode/topics/{subject}
papers       POST /papers/{doc}/analyse · GET /papers/heatmap|weights/{subject}
jobs         POST /jobs/process · GET /jobs · /jobs/status
provider     GET /provider/status · POST /provider/test
```

---

## Testing

69 tests, all offline — no database, no network. The AI calls are stubbed, so the suite is deterministic and runs in about half a second.

| Suite | Count | What it pins down |
|---|---|---|
| `test_security.py` | 7 | HS256 path, ES256 failing closed with no JWKS, expired/invalid/wrong-audience tokens |
| `test_planner.py` | 23 | Capacity vs workload, deadline urgency bounds, no-overlap invariant, a day never exceeding its stated hours, conflict detection |
| `test_panic_mode.py` | 20 | Three buckets, must-do never exceeding availability, revision reserve, every topic once with a reason, paper question/marks parsing |
| `test_change_radar.py` | 19 | Subject and title similarity, match thresholds, date proximity |

**Bugs these caught:** an empty subject hint matching every event (Python treats `""` as a substring of anything); identical exam titles scoring zero because both are all stopwords; the planner crashing on a topic with `NULL` estimated hours.

`backend/tests/e2e_live.py` is a separate manual smoke script that runs the whole user journey against the deployed stack. It is excluded from CI via `pytest.ini`.

```bash
cd backend && pytest tests/ -v
```

---

## Deployment

### Frontend — Vercel
Connected to the repo; pushes to `main` deploy to [backlog-tawny.vercel.app](https://backlog-tawny.vercel.app). The three `NEXT_PUBLIC_` variables are set in project settings.

### Backend — Render
`render.yaml` is a Blueprint. On push it rebuilds the Docker image and rolls out. Secrets are set in the dashboard only.

```bash
# trigger a deploy manually
git push origin main
```

### Database — Supabase
Migrations are in `supabase/migrations/`. Apply with `supabase db push --remote --yes`. Production RLS and storage policies are included in the migration files.

### CI — GitHub Actions
`backend-ci.yml` runs on every push: `ruff check`, `pytest tests/`, and an import check that all 60 routes still resolve.

---

## Verification

The full journey has been run against the live deployment, fresh account to finish:

```
auth       signup 201 · login 200 · me 200 (JWKS verification)
ingest     upload 201 → 12 topics · 3 events · page numbers on every topic
confirm    human approval persists units and topics
planner    17 sessions generated · zero overlaps
           replan keeps 1 completed session, regenerates the rest
risk       deterministic reason codes + recommended action
assistant  answers with citations that resolve to real retrieved chunks
panic      3 buckets · must-do 10.0h within a 12.0h budget · reasons on every topic
PYQ        1 paper → 5 topics mapped · weights feed Panic Mode
radar      notice parsed · event matched (1/1) · diff shown · approved
           → event moved 2026-12-22 → 2026-12-29 · logged
result     41 passed, 0 failed
```

Cross-user isolation was verified: a second authenticated user sees **0** of the first user's subjects, documents, tasks and conversations.

---

## Known limitations

Stated honestly, per the plan's rule against claiming untested work:

- **Q&A retrieval is keyword-based.** The pgvector index exists but embeddings are not yet generated, so retrieval uses `ILIKE` over meaningful words. Vector search is the next improvement.
- **Devanagari Hindi Q&A over English notes is 2/5, not solved.** Hinglish scores 5/5 because romanised keywords overlap with the English document; Devanagari fails on definitional questions ("What is a stack?") because retrieval cannot match "स्टैक" to the "Stacks" chunk. Measured and published in [`EVALUATION.md`](EVALUATION.md) — the fix is a bilingual synonym map or a multilingual embedding model, not a model swap.
- **PDFs must be text-based.** Scanned PDFs and image notices are out of scope; they fail with a clear status rather than silently returning nothing.
- **The free Render instance sleeps** after inactivity, so the first request after a pause takes a few seconds. An external cron hitting `/jobs/process` keeps it warm and the queue moving.
- **Adaption's endpoint is currently unreachable** (TLS handshake fails from Render), so NVIDIA NIM is the active provider in production. The adapter is retained and the switch is one line in `providers/factory.py`.
- **No WhatsApp, calendar or native app** — deliberately post-MVP, and named as such rather than shipped half-done.
- Two Supabase advisor warnings remain and are both settings, not code: pgvector lives in the `public` schema (moving it means rebuilding the embedding column), and leaked-password protection is a dashboard toggle.
- The legacy Supabase JWT keys that were used before the `sb_secret_` migration are in git history. Rotate them in the dashboard.

---

## License

MIT — see `LICENSE`.

---

**Stay backlog-free.** 🎓