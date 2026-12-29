"""protégé API."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import auth
import concepts
import courses
import feedback
import planner
import challenges
import pasttests
import professor
import starters
import studytools
import plans
import classroom
import materials
import sessions
from db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="protégé API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(courses.router)
app.include_router(materials.router)
app.include_router(concepts.router)
app.include_router(sessions.router)
app.include_router(feedback.router)
app.include_router(planner.router)
app.include_router(challenges.router)
app.include_router(plans.router)
app.include_router(classroom.router)
app.include_router(professor.router)
app.include_router(pasttests.router)
app.include_router(starters.router)
app.include_router(studytools.router)


@app.get("/api/health")
def health():
    return {"ok": True, "ai_provider": os.environ.get("AI_PROVIDER", "mock")}
