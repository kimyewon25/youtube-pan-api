from __future__ import annotations

import logging
import re
from typing import Any

import yt_dlp
from youtube_comment_downloader import YoutubeCommentDownloader

from app.config import settings
from app.models.schemas import VideoInfo

logger = logging.getLogger(__name__)


def fetch_video_info(video_id: str) -> VideoInfo:
    if settings.youtube_api_key:
        try:
            return _fetch_video_info_api(video_id)
        except Exception as exc:
            logger.warning("YouTube Data API 실패, yt-dlp로 대체: %s", exc)

    return _fetch_video_info_ytdlp(video_id)


def fetch_comments(video_id: str, max_comments: int) -> list[str]:
    if settings.youtube_api_key:
        try:
            return _fetch_comments_api(video_id, max_comments)
        except Exception as exc:
            logger.warning("YouTube Data API 댓글 수집 실패, scraper로 대체: %s", exc)

    return _fetch_comments_scraper(video_id, max_comments)


def _fetch_comments_scraper(video_id: str, max_comments: int) -> list[str]:
    url = f"https://www.youtube.com/watch?v={video_id}"
    comments: list[str] = []

    try:
        downloader = YoutubeCommentDownloader()
        for comment in downloader.get_comments_from_url(url, sort_by=0):
            text = (comment.get("text") or "").strip()
            if text:
                comments.append(text)
            if len(comments) >= max_comments:
                break
    except Exception as exc:
        logger.error("댓글 수집 실패: %s", exc)
        raise ValueError(f"댓글을 수집할 수 없습니다: {exc}") from exc

    if not comments:
        raise ValueError("수집된 댓글이 없습니다. 댓글이 비활성화되었거나 접근할 수 없습니다.")

    return comments


def _fetch_comments_api(video_id: str, max_comments: int) -> list[str]:
    try:
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise ValueError("google-api-python-client 패키지가 필요합니다.") from exc

    youtube = build("youtube", "v3", developerKey=settings.youtube_api_key)
    comments: list[str] = []
    next_page_token: str | None = None

    while len(comments) < max_comments:
        response = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=min(100, max_comments - len(comments)),
            order="relevance",
            pageToken=next_page_token,
            textFormat="plainText",
        ).execute()

        for item in response.get("items", []):
            text = (
                item.get("snippet", {})
                .get("topLevelComment", {})
                .get("snippet", {})
                .get("textDisplay", "")
                .strip()
            )
            if text:
                comments.append(text)

        next_page_token = response.get("nextPageToken")
        if not next_page_token:
            break

    if not comments:
        raise ValueError("수집된 댓글이 없습니다. 댓글이 비활성화되었거나 접근할 수 없습니다.")

    return comments[:max_comments]


def _fetch_video_info_api(video_id: str) -> VideoInfo:
    try:
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise ValueError("google-api-python-client 패키지가 필요합니다.") from exc

    youtube = build("youtube", "v3", developerKey=settings.youtube_api_key)
    response = youtube.videos().list(
        part="snippet,statistics,contentDetails",
        id=video_id,
    ).execute()

    items = response.get("items", [])
    if not items:
        raise ValueError("영상을 찾을 수 없습니다.")

    item = items[0]
    snippet = item.get("snippet", {})
    statistics = item.get("statistics", {})
    content_details = item.get("contentDetails", {})

    duration_seconds = _parse_iso8601_duration(content_details.get("duration"))

    return VideoInfo(
        video_id=video_id,
        title=snippet.get("title", ""),
        channel=snippet.get("channelTitle", ""),
        channel_id=snippet.get("channelId"),
        view_count=_safe_int(statistics.get("viewCount")),
        like_count=_safe_int(statistics.get("likeCount")),
        comment_count=_safe_int(statistics.get("commentCount")),
        duration=duration_seconds,
        upload_date=snippet.get("publishedAt"),
        thumbnail_url=_pick_thumbnail(snippet.get("thumbnails", {})),
        description=snippet.get("description"),
        url=f"https://www.youtube.com/watch?v={video_id}",
    )


def _fetch_video_info_ytdlp(video_id: str) -> VideoInfo:
    url = f"https://www.youtube.com/watch?v={video_id}"
    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": False,
        "ignore_no_formats_error": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    if not info:
        raise ValueError("영상 정보를 가져올 수 없습니다.")

    return VideoInfo(
        video_id=video_id,
        title=info.get("title") or "",
        channel=info.get("channel") or info.get("uploader") or "",
        channel_id=info.get("channel_id"),
        view_count=info.get("view_count"),
        like_count=info.get("like_count"),
        comment_count=info.get("comment_count"),
        duration=info.get("duration"),
        upload_date=info.get("upload_date"),
        thumbnail_url=info.get("thumbnail"),
        description=info.get("description"),
        url=f"https://www.youtube.com/watch?v={video_id}",
    )


def _safe_int(value: str | int | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _pick_thumbnail(thumbnails: dict[str, Any]) -> str | None:
    for key in ("maxres", "standard", "high", "medium", "default"):
        if key in thumbnails:
            return thumbnails[key].get("url")
    return None


def _parse_iso8601_duration(duration: str | None) -> int | None:
    if not duration:
        return None

    match = re.fullmatch(
        r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",
        duration,
    )
    if not match:
        return None

    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds
