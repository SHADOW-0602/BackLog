"""Main API router."""

from fastapi import APIRouter

from app.api.routes import auth, documents, subjects, planner, assistant, change_radar, panic_mode, papers, jobs

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(subjects.router, prefix="/subjects", tags=["subjects"])
api_router.include_router(planner.router, prefix="/planner", tags=["planner"])
api_router.include_router(assistant.router, prefix="/assistant", tags=["assistant"])
api_router.include_router(change_radar.router, prefix="/change-radar", tags=["change-radar"])
api_router.include_router(panic_mode.router, prefix="/panic-mode", tags=["panic-mode"])
api_router.include_router(papers.router, prefix="/papers", tags=["papers"])
api_router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])