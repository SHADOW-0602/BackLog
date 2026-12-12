# Backlog — AI Academic Copilot

> **Your college changes the plan. Backlog replans it.**

Backlog is an AI academic copilot that keeps a student's semester accurate when syllabi, notices and exam dates change. Built for Indian college students.

## Features

- **Change Radar** — Paste a notice ("mid-sem moved to Friday"), see a before/after diff, approve, and your plan replans automatically
- **Panic Mode** — Exam in 4 days? Enter hours left and confidence per topic. Get a deterministic triage plan: must-do, if-time, skip
- **PYQ Heatmap** — Upload past papers, map questions to syllabus topics, see frequency and marks weightage
- **Hinglish/Hindi Q&A** — Ask in Hindi or Hinglish about your English notes, get answers with page citations
- **Grounded Assistant** — Every answer cites the exact page in your uploaded documents
- **Living Planner** — Weekly study plan that respects your availability and replans when things change

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14, TypeScript, Tailwind CSS, shadcn/ui |
| Backend | Python 3.12, FastAPI, Pydantic |
| Database | Supabase (PostgreSQL + pgvector) |
| Auth | Supabase Auth (JWT) |
| Storage | Supabase Storage (private) |
| AI | Adaption API |
| PDF | PyMuPDF |
| Deploy | Vercel (FE), Render (BE) |

## Project Structure

```
backlog/
├── frontend/                 # Next.js app (this directory)
│   ├── src/
│   │   ├── app/             # App Router pages
│   │   │   ├── auth/        # Login, signup
│   │   │   ├── dashboard/   # Main dashboard
│   │   │   ├── documents/   # Document upload
│   │   │   ├── subjects/    # Subject management
│   │   │   ├── planner/     # Weekly planner
│   │   │   ├── assistant/   # Q&A assistant
│   │   │   ├── change-radar/# Change Radar
│   │   │   ├── panic-mode/  # Panic Mode
│   │   │   ├── papers/      # PYQ Heatmap
│   │   │   └── settings/    # User settings
│   │   ├── lib/             # Supabase client, API client
│   │   └── components/      # UI components
│   └── package.json
├── backend/                  # FastAPI app
│   ├── app/
│   │   ├── api/             # Route handlers
│   │   ├── core/            # Config, security, database
│   │   ├── schemas/         # Pydantic models
│   │   ├── services/        # Business logic
│   │   ├── providers/       # AI provider adapters
│   │   └── worker/          # Background job worker
│   ├── requirements.txt
│   └── Dockerfile
├── supabase/
│   └── migrations/          # SQL migrations with RLS
├── .github/workflows/       # CI/CD
├── PROJECT_CONTEXT.md       # Project documentation
└── .env.example             # Environment template
```

## Getting Started

### Prerequisites
- Node.js 20+
- Python 3.12+
- Supabase account
- Azure account (for backend deployment)
- Vercel account (for frontend deployment)
- Adaption API key (or fallback provider)

### Frontend Setup

```bash
# Install dependencies
npm install

# Copy environment variables
cp .env.example .env.local

# Fill in your values in .env.local
# NEXT_PUBLIC_SUPABASE_URL=
# NEXT_PUBLIC_SUPABASE_ANON_KEY=
# NEXT_PUBLIC_API_BASE_URL=

# Run development server
npm run dev
```

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp ../.env.example .env

# Fill in your values in .env

# Run development server
uvicorn app.main:app --reload
```

### Database Setup

1. Create a new Supabase project
2. Run the migration in `supabase/migrations/001_initial_schema.sql` in the Supabase SQL Editor
3. Create a storage bucket named `documents` (private)
4. Configure RLS policies (included in migration)
5. Add your Supabase URL and keys to `.env`

### Environment Variables

| Variable | Description |
|----------|-------------|
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Supabase anon key |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key (backend only) |
| `SUPABASE_JWT_SECRET` | JWT secret for token verification |
| `DATABASE_URL` | PostgreSQL connection string |
| `ADAPTION_API_KEY` | Adaption API key |
| `ADAPTION_BASE_URL` | Adaption API base URL |
| `ADAPTION_MODEL` | Adaption model identifier |
| `NVIDIA_API_KEY` | Backup AI provider key |
| `NVIDIA_MODEL` | Backup AI provider model |
| `CORS_ORIGINS` | Comma-separated allowed origins |

## Deployment

### Frontend (Vercel)
1. Connect your GitHub repository to Vercel
2. Add environment variables in Vercel dashboard
3. Deploy automatically on push to main

### Backend (Azure App Service)
1. Create Azure App Service (Linux, Python 3.12)
2. Configure GitHub Actions deployment (`.github/workflows/backend-deploy.yml`)
3. Add environment variables in Azure App Settings
4. Create second App Service instance for worker

## Development

### Running Tests

```bash
# Backend tests
cd backend && pytest tests/ -v

# Frontend tests
npm run test  # Playwright
```

### Linting & Type Checking

```bash
# Backend
cd backend && ruff check . && mypy app/

# Frontend
npm run lint
```

## Architecture

See `PROJECT_CONTEXT.md` for detailed architecture decisions, API contracts, database schema, and current milestone status.

## License

MIT License - see LICENSE file for details.

---

**Stay backlog-free.** 🎓