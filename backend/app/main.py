import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse

from backend.app.config import settings
from backend.app.db.session import engine, Base, SessionLocal
from backend.app.services.db_service import DBService
from backend.app.services.scheduler_service import start_scheduler, shutdown_scheduler
from backend.app.api.routes import router as api_router

# Initialize tables
Base.metadata.create_all(bind=engine)

# Seed default users and tasks
db = SessionLocal()
try:
    DBService.seed_default_users(db)
    DBService.seed_default_tasks(db)
finally:
    db.close()

app = FastAPI(title="Multi-Agent AI Task Management System")

# Configure CORS for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register endpoints under /api
app.include_router(api_router, prefix="/api")

# Serve dashboard compiled static files
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dashboard", "dist"))
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="static")
else:
    @app.get("/")
    def read_root():
        return {"status": "success", "message": "Backend running. Dashboard dist folder not found."}

@app.on_event("startup")
def startup_event():
    start_scheduler()

@app.on_event("shutdown")
def shutdown_event():
    shutdown_scheduler()
