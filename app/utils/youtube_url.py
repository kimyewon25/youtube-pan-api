import re
from urllib.parse import parse_qs, urlparse


def extract_video_id(url_or_id: str) -> str:
    url_or_id = url_or_id.strip()

    if re.fullmatch(r"[\w-]{11}", url_or_id):
        return url_or_id

    parsed = urlparse(url_or_id)

    if parsed.hostname in ("youtu.be", "www.youtu.be"):
        video_id = parsed.path.lstrip("/").split("/")[0]
        if video_id:
            return video_id

    if parsed.hostname in ("youtube.com", "www.youtube.com", "m.youtube.com"):
        if parsed.path == "/watch":
            query = parse_qs(parsed.query)
            if "v" in query:
                return query["v"][0]

        match = re.match(r"^/(embed|v|shorts)/([\w-]{11})", parsed.path)
        if match:
            return match.group(2)

    raise ValueError("유효하지 않은 YouTube URL 또는 video ID입니다.")
