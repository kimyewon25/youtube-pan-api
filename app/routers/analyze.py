import asyncio

from fastapi import APIRouter, HTTPException, Query

from app.config import settings
from app.models.schemas import AnalyzeRequest, AnalyzeResponse
from app.services.sentiment import analyze_sentiment
from app.services.wordcloud import build_wordcloud
from app.services.youtube import fetch_comments, fetch_video_info
from app.utils.youtube_url import extract_video_id

router = APIRouter(prefix="/api", tags=["analyze"])


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_video_post(body: AnalyzeRequest) -> AnalyzeResponse:
    return await _analyze(body.url, body.max_comments)


@router.get("/analyze", response_model=AnalyzeResponse)
async def analyze_video_get(
    url: str = Query(..., description="YouTube 영상 URL"),
    max_comments: int | None = Query(None, ge=10, le=1000),
) -> AnalyzeResponse:
    return await _analyze(url, max_comments)


async def _analyze(url: str, max_comments: int | None) -> AnalyzeResponse:
    try:
        video_id = extract_video_id(url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    limit = max_comments or settings.max_comments

    try:
        video, comments, wordcloud_base64, top_words, sentiment, sample_comments = await asyncio.to_thread(
            _run_analysis,
            video_id,
            limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"분석 중 오류가 발생했습니다: {exc}") from exc

    return AnalyzeResponse(
        video=video,
        total_comments_fetched=len(comments),
        wordcloud_base64=wordcloud_base64,
        top_words=top_words,
        sentiment=sentiment,
        sample_comments=sample_comments,
    )


def _run_analysis(video_id: str, limit: int):
    video = fetch_video_info(video_id)
    comments = fetch_comments(video_id, limit)
    wordcloud_base64, top_words = build_wordcloud(comments)
    sentiment, sample_comments = analyze_sentiment(comments)
    return video, comments, wordcloud_base64, top_words, sentiment, sample_comments
