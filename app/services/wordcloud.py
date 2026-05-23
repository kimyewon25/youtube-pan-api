from __future__ import annotations

import base64
import io
import random
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.models.schemas import WordFrequency
from app.utils.tokenizer import tokenize_comments

_font_path: str | None = None

COLORS = (
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
)


def _get_font_path() -> str | None:
    global _font_path
    if _font_path is not None:
        return _font_path or None

    candidates = [
        Path(__file__).resolve().parent.parent / "assets" / "fonts" / "NotoSansKR-Regular.otf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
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


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_path = _get_font_path()
    if font_path:
        return ImageFont.truetype(font_path, size)
    return ImageFont.load_default()


def build_wordcloud(comments: list[str]) -> tuple[str, list[WordFrequency]]:
    tokens = tokenize_comments(comments)

    if not tokens:
        raise ValueError("워드클라우드를 생성할 수 있는 유효한 단어가 없습니다.")

    counter = Counter(tokens)
    ranked = counter.most_common(50)
    top_words = [
        WordFrequency(word=word, count=count)
        for word, count in ranked[:30]
    ]

    image_base64 = _render_wordcloud(ranked)
    return image_base64, top_words


def _render_wordcloud(ranked: list[tuple[str, int]]) -> str:
    width, height = 800, 400
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    if not ranked:
        return _encode_image(image)

    max_count = ranked[0][1]
    min_count = ranked[-1][1]
    placed: list[tuple[int, int, int, int]] = []
    random.seed(42)

    for word, count in ranked:
        size = _font_size(count, max_count, min_count)
        font = _load_font(size)
        bbox = draw.textbbox((0, 0), word, font=font)
        word_w = bbox[2] - bbox[0]
        word_h = bbox[3] - bbox[1]

        x, y = _find_position(word_w, word_h, width, height, placed)
        if x is None:
            continue

        color = random.choice(COLORS)
        draw.text((x, y), word, font=font, fill=color)
        placed.append((x, y, x + word_w, y + word_h))

    return _encode_image(image)


def _font_size(count: int, max_count: int, min_count: int) -> int:
    if max_count == min_count:
        return 28
    ratio = (count - min_count) / (max_count - min_count)
    return int(14 + ratio * 34)


def _find_position(
    word_w: int,
    word_h: int,
    width: int,
    height: int,
    placed: list[tuple[int, int, int, int]],
) -> tuple[int | None, int | None]:
    padding = 4
    for _ in range(80):
        x = random.randint(padding, max(padding, width - word_w - padding))
        y = random.randint(padding, max(padding, height - word_h - padding))
        box = (x, y, x + word_w, y + word_h)
        if not any(_overlaps(box, other) for other in placed):
            return x, y
    return None, None


def _overlaps(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def _encode_image(image: Image.Image) -> str:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")
