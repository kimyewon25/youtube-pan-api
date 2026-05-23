from __future__ import annotations

import base64
import io
import re
from collections import Counter
from pathlib import Path

from kiwipiepy import Kiwi
from wordcloud import WordCloud

from app.models.schemas import WordFrequency
from app.utils.korean_lexicon import KOREAN_STOPWORDS

_kiwi: Kiwi | None = None
_font_path: str | None = None


def _get_kiwi() -> Kiwi:
    global _kiwi
    if _kiwi is None:
        _kiwi = Kiwi()
    return _kiwi


def _get_font_path() -> str | None:
    global _font_path
    if _font_path is not None:
        return _font_path or None

    candidates = [
        Path(__file__).resolve().parent.parent / "assets" / "fonts" / "NotoSansKR-Regular.otf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    ]
    for path in candidates:
        path_obj = Path(path) if isinstance(path, str) else path
        if path_obj.exists():
            _font_path = str(path_obj)
            return _font_path

    _font_path = ""
    return None


def tokenize_comments(comments: list[str]) -> list[str]:
    kiwi = _get_kiwi()
    tokens: list[str] = []

    for comment in comments:
        cleaned = re.sub(r"https?://\S+", "", comment)
        cleaned = re.sub(r"@[\w.-]+", "", cleaned)
        cleaned = re.sub(r"#\S+", "", cleaned)

        for token in kiwi.tokenize(cleaned):
            if token.tag.startswith("N") or token.tag.startswith("V") or token.tag.startswith("MA"):
                word = token.form.lower()
                if len(word) >= 2 and word not in KOREAN_STOPWORDS:
                    tokens.append(word)
            elif re.fullmatch(r"[a-zA-Z]{3,}", token.form):
                word = token.form.lower()
                if word not in KOREAN_STOPWORDS:
                    tokens.append(word)

    return tokens


def build_wordcloud(comments: list[str]) -> tuple[str, list[WordFrequency]]:
    tokens = tokenize_comments(comments)

    if not tokens:
        raise ValueError("워드클라우드를 생성할 수 있는 유효한 단어가 없습니다.")

    counter = Counter(tokens)
    top_words = [
        WordFrequency(word=word, count=count)
        for word, count in counter.most_common(30)
    ]

    font_path = _get_font_path()
    wc_kwargs: dict = {
        "width": 800,
        "height": 400,
        "background_color": "white",
        "max_words": 100,
        "colormap": "viridis",
        "collocations": False,
    }
    if font_path:
        wc_kwargs["font_path"] = font_path

    wordcloud = WordCloud(**wc_kwargs)
    wordcloud.generate(" ".join(tokens))

    buffer = io.BytesIO()
    wordcloud.to_image().save(buffer, format="PNG")
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.read()).decode("utf-8")

    return image_base64, top_words
