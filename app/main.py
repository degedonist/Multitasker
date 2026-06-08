import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.middleware.idempotency import IdempotencyMiddleware
from app.routers import (
    attachments,
    auth,
    categories,
    projects,
    subtasks,
    tasks,
    users,
)

app = FastAPI(
    title="Task Manager API",
    description="Full-featured Task Manager with projects, categories, subtasks, attachments, and role-based access control.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",

)

app.add_middleware(IdempotencyMiddleware)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(categories.router)
app.include_router(tasks.router)
app.include_router(subtasks.router)
app.include_router(attachments.router)

os.makedirs(settings.upload_dir, exist_ok=True)
os.makedirs(os.path.join(settings.upload_dir, "avatars"), exist_ok=True)
os.makedirs(os.path.join(settings.upload_dir, "tasks"), exist_ok=True)

if os.path.exists(settings.upload_dir):
    app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")


@app.get("/health")
async def health():
    return {"status": "ok"}
