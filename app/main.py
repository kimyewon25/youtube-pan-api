from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models.schemas import HealthResponse
from app.routers import analyze

app = FastAPI(
    title="YouTube Pan API",
    description="YouTube 영상 정보, 댓글 워드클라우드, 감정분석 API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analyze.router)


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check() -> HealthResponse:
    return HealthResponse()


@app.get("/", tags=["health"])
async def root() -> dict:
    return {
        "service": "youtube-pan-api",
        "docs": "/docs",
        "health": "/health",
        "analyze": "/api/analyze",
    }
