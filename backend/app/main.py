from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.auth import router as auth_router
from app.api.v1.videos import router as videos_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.clips import router as clips_router

app = FastAPI(
    title="ClipAI Studio API",
    description="AI Automatic Video Clipping Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(videos_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(clips_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "message": "ClipAI Studio API is running"
    }
