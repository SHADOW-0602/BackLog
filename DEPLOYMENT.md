# Backlog — Deployment Guide

## Current Status

✅ **Completed:**
- Supabase project created: `sxnbjmuoasohaymkafoj` (ap-southeast-2)
- Database migrations applied (13 tables with RLS)
- Backend code complete with all API routes
- Frontend code complete with all pages
- Adaption AI integration configured
- GitHub Actions workflow for Azure deployment

⚠️ **Pending:**
- Azure deployment (subscription region restrictions)
- Local Docker for Supabase local development
- Database password configuration for local asyncpg connections

---

## Environment Variables

### Backend (`.env` in `backend/`)

```env
# Production environment
APP_NAME=Backlog API
ENVIRONMENT=production
DEBUG=false

# Supabase
SUPABASE_URL=https://sxnbjmuoasohaymkafoj.supabase.co
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InN4bmJqbXVvYXNvaGF5bWthZm9qIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY5OTYzOTcsImV4cCI6MjExMjU3MjM5N30.uUaP1HavBONGL1LMaJ3WlLa6M--4UuI7-yJBQht5X4E
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InN4bmJqbXVvYXNvaGF5bWthZm9qIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5Njk5NjM5NywiZXhwIjoyMTEyNTcyMzk3fQ.cBWtYWVNYa-vr_gxelKWiC04rGhFym90IPQUr7C9V8E
SUPABASE_JWT_SECRET=2637e55d-c7e3-4fdf-80f4-e48c43cb6bce
DATABASE_URL=postgresql://postgres.sxnbjmuoasohaymkafoj:GigaChad%401234%23@aws-1-ap-southeast-2.pooler.supabase.com:6543/postgres?pgbouncer=true

# Adaption AI (Primary)
ADAPTION_API_KEY=pt_live_ebb6e5c7e544554a494e3bed781a63b424080dc7
ADAPTION_BASE_URL=https://api.adaption.ai
ADAPTION_MODEL=adaption-1

# NVIDIA AI (Backup)
NVIDIA_API_KEY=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
NVIDIA_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b

# CORS
CORS_ORIGINS_STR=http://localhost:3000,https://your-vercel-app.vercel.app

# Worker
WORKER_POLL_INTERVAL=5
WORKER_MAX_RETRIES=3
```

### Frontend (`.env.local` in root)

```env
NEXT_PUBLIC_SUPABASE_URL=https://sxnbjmuoasohaymkafoj.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InN4bmJqbXVvYXNvaGF5bWthZm9qIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY5OTYzOTcsImV4cCI6MjExMjU3MjM5N30.uUaP1HavBONGL1LMaJ3WlLa6M--4UuI7-yJBQht5X4E
NEXT_PUBLIC_API_BASE_URL=https://your-azure-app.azurewebsites.net/api/v1
```

---

## Local Development

### Option 1: Supabase Local Stack (Recommended)

1. Start Docker Desktop
2. Run:
   ```bash
   cd C:\Apps\Contributions\BackLog
   .\supabase.exe start
   ```

3. This starts:
   - Postgres on `localhost:54322`
   - Supabase Studio on `http://localhost:54323`
   - All services locally

4. Update `backend/.env` for local:
   ```env
   DATABASE_URL=postgresql://postgres:postgres@localhost:54322/postgres
   SUPABASE_URL=http://localhost:54321
   SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InN1cGJhc2UtdGVzdC1yZWYiLCJyb2xlIjoiYW5vbiIsImlhdCI6MTcwMDAwMDAwMCwiZXhwIjoxODU3NzcyMDAwfQ.lLcqvQbgrqG4XqW5p5sJ5L5q5Q5Q5Q5Q5Q5Q5Q5Q5Q5Q
   SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InN1cGJhc2UtdGVzdC1yZWYiLCJyb2xlIjoic2VydmljZV9yb2xlIiwiaWF0IjoxNzAwMDAwMDAwLCJleHAiOjE4NTc3NzIwMDB9.lLcqvQbgrqG4XqW5p5sJ5L5q5Q5Q5Q5Q5Q5Q5Q5Q5Q5Q
   ```

### Option 2: Remote Supabase (Current)

The backend is configured to use the remote Supabase project. However, direct database connections from local machine may fail due to network restrictions. Use the connection pooler (port 6543) with `?pgbouncer=true`.

---

## Production Deployment

### Frontend → Vercel

1. Push to GitHub
2. Import project in Vercel
3. Add environment variables:
   - `NEXT_PUBLIC_SUPABASE_URL`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - `NEXT_PUBLIC_API_BASE_URL` (your Azure backend URL)
4. Deploy

### Backend → Azure App Service

**Prerequisites:**
- Azure subscription with region permissions (Azure for Students may have restrictions)
- Resource group created

**Steps:**

1. Create App Service Plan (Linux, B1 or higher):
   ```bash
   az group create --name backlog-rg --location "East US"
   az appservice plan create --name backlog-plan --resource-group backlog-rg --sku B1 --is-linux --location "East US"
   ```

2. Create Web App:
   ```bash
   az webapp create --name backlog-api --resource-group backlog-rg --plan backlog-plan --runtime "PYTHON:3.12"
   ```

3. Configure App Settings (in Azure Portal or CLI):
   ```bash
   az webapp config appsettings set --name backlog-api --resource-group backlog-rg --settings \
     SUPABASE_URL="https://sxnbjmuoasohaymkafoj.supabase.co" \
     SUPABASE_ANON_KEY="<anon_key>" \
     SUPABASE_SERVICE_ROLE_KEY="<service_role_key>" \
     SUPABASE_JWT_SECRET="2637e55d-c7e3-4fdf-80f4-e48c43cb6bce" \
     DATABASE_URL="postgresql://postgres:GigaChad@1234%23@db.sxnbjmuoasohaymkafoj.supabase.co:6543/postgres?pgbouncer=true" \
     ADAPTION_API_KEY="pt_live_ebb6e5c7e544554a494e3bed781a63b424080dc7" \
     ADAPTION_BASE_URL="https://api.adaption.ai" \
     ADAPTION_MODEL="adaption-1" \
      NVIDIA_API_KEY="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" \
      NVIDIA_MODEL="nvidia/nemotron-3.5-lightning-30b-a3b" \
     CORS_ORIGINS_STR="https://your-vercel-app.vercel.app" \
     WORKER_POLL_INTERVAL="5" \
     WORKER_MAX_RETRIES="3"
   ```

4. Enable HTTPS Only and set startup command:
   ```bash
   az webapp config set --name backlog-api --resource-group backlog-rg --https-only true --startup-file "uvicorn app.main:app --host 0.0.0.0 --port 8000"
   ```

5. Deploy via GitHub Actions (already configured in `.github/workflows/backend-deploy.yml`):
   - Add `AZURE_WEBAPP_PUBLISH_PROFILE` secret to GitHub repository
   - Push to main branch

### Worker (Background Jobs)

Create a second App Service instance for the worker:
```bash
az webapp create --name backlog-worker --resource-group backlog-rg --plan backlog-plan --runtime "PYTHON:3.12"
az webapp config appsettings set --name backlog-worker --resource-group backlog-rg --settings \
  SUPABASE_URL="..." \
  SUPABASE_SERVICE_ROLE_KEY="..." \
  DATABASE_URL="..." \
  ADAPTION_API_KEY="pt_live_ebb6e5c7e544554a494e3bed781a63b424080dc7" \
  WORKER_POLL_INTERVAL="5" \
  WORKER_MAX_RETRIES="3"
az webapp config set --name backlog-worker --resource-group backlog-rg --startup-file "python -m app.worker.runner"
```

---

## Supabase Dashboard Configuration

1. **Authentication:**
   - Enable Email provider
   - Set Site URL: `https://your-vercel-app.vercel.app`
   - Add Redirect URLs: `https://your-vercel-app.vercel.app/auth/callback`

2. **Storage:**
   - Bucket `documents` created by migration (private)
   - RLS policies applied

3. **Database:**
   - Migrations applied via `supabase db push --remote`
   - RLS enabled on all tables
   - pgvector extension enabled

4. **API Settings:**
   - JWT Secret: `2637e55d-c7e3-4fdf-80f4-e48c43cb6bce`
   - Enable Realtime if needed

---

## API Endpoints

All endpoints under `/api/v1`:

| Feature | Endpoints |
|---------|-----------|
| Auth | `POST /auth/signup`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`, `PATCH /auth/me` |
| Documents | `POST /documents/upload`, `GET /documents`, `GET /documents/{id}`, `POST /documents/{id}/review`, `GET /documents/{id}/extraction` |
| Subjects | `POST /subjects`, `GET /subjects`, `GET /subjects/{id}`, `PATCH /subjects/{id}`, `DELETE /subjects/{id}`, `POST /subjects/{id}/topics`, `GET /subjects/{id}/topics`, `GET /subjects/{id}/units` |
| Planner | `POST /planner/events`, `GET /planner/events`, `POST /planner/tasks`, `GET /planner/tasks`, `POST /planner/generate`, `POST /planner/replan`, `GET /planner/risk` |
| Assistant | `POST /assistant/ask`, `GET /assistant/conversations`, `GET /assistant/conversations/{id}` |
| Change Radar | `POST /change-radar/parse`, `GET /change-radar/proposals`, `GET /change-radar/proposals/{id}/diff`, `POST /change-radar/proposals/{id}/approve`, `POST /change-radar/proposals/{id}/reject` |
| Panic Mode | `POST /panic-mode/triage`, `GET /panic-mode/topics/{subject_id}` |
| Papers | `POST /papers/upload`, `GET /papers/heatmap/{subject_id}`, `GET /papers/weights/{subject_id}` |

---

## Testing

```bash
# Frontend
npm run dev          # Start dev server
npm run build        # Production build
npm run lint         # Lint check

# Backend
cd backend
python test_db.py    # Test DB connection
uvicorn app.main:app --reload  # Start dev server
pytest tests/ -v     # Run tests
ruff check .         # Lint
mypy app/            # Type check
```

---

## Troubleshooting

### Database Connection Fails Locally
- Use Supabase local stack (`supabase start`)
- Or use connection pooler with `?pgbouncer=true`
- Ensure IP is allowlisted in Supabase dashboard

### Azure Deployment Fails
- Check subscription region permissions
- Use allowed regions (East US, West US 2, etc. for Azure for Students)
- Verify `AZURE_WEBAPP_PUBLISH_PROFILE` secret in GitHub

### Supabase Auth Issues
- Check Site URL and Redirect URLs in Auth settings
- Verify RLS policies on tables
- Check JWT secret matches between Supabase and backend

### CORS Errors
- Ensure `CORS_ORIGINS_STR` includes your Vercel domain
- Check Azure App Service CORS settings

---

## Next Steps

1. Start Docker Desktop and run `supabase start` for local development
2. Test frontend locally with `npm run dev`
3. Test backend locally with `uvicorn app.main:app --reload`
4. Deploy frontend to Vercel
4. Request Azure region access or use alternative hosting (Railway, Render, Fly.io)
5. Configure production environment variables
6. Run end-to-end tests
