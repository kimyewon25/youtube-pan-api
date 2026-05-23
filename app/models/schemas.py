from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    url: str = Field(..., description="YouTube 영상 URL 또는 video ID")
    max_comments: int | None = Field(None, ge=10, le=1000, description="수집할 최대 댓글 수")


class VideoInfo(BaseModel):
    video_id: str
    title: str
    channel: str
    channel_id: str | None = None
    view_count: int | None = None
    like_count: int | None = None
    comment_count: int | None = None
    duration: int | None = None
    upload_date: str | None = None
    thumbnail_url: str | None = None
    description: str | None = None
    url: str


class SentimentSummary(BaseModel):
    positive: int
    negative: int
    neutral: int
    positive_ratio: float
    negative_ratio: float
    neutral_ratio: float
    average_score: float


class WordFrequency(BaseModel):
    word: str
    count: int


class AnalyzeResponse(BaseModel):
    video: VideoInfo
    total_comments_fetched: int
    wordcloud_base64: str
    wordcloud_mime_type: str = "image/png"
    top_words: list[WordFrequency]
    sentiment: SentimentSummary
    sample_comments: list[dict] = Field(
        default_factory=list,
        description="감정분석 결과가 포함된 샘플 댓글 (최대 10개)",
    )


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "youtube-pan-api"
