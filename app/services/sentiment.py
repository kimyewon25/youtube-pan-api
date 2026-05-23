from __future__ import annotations

import re

from app.models.schemas import SentimentSummary
from app.utils.korean_lexicon import (
    NEGATIVE_EMOJIS,
    NEGATIVE_WORDS,
    POSITIVE_EMOJIS,
    POSITIVE_WORDS,
)


def analyze_sentiment(comments: list[str]) -> tuple[SentimentSummary, list[dict]]:
    results: list[dict] = []
    positive_count = 0
    negative_count = 0
    neutral_count = 0
    total_score = 0.0

    for comment in comments:
        label, score = _classify_comment(comment)
        results.append({"text": comment, "sentiment": label, "score": round(score, 3)})

        if label == "positive":
            positive_count += 1
        elif label == "negative":
            negative_count += 1
        else:
            neutral_count += 1

        total_score += score

    total = len(comments) or 1
    summary = SentimentSummary(
        positive=positive_count,
        negative=negative_count,
        neutral=neutral_count,
        positive_ratio=round(positive_count / total, 3),
        negative_ratio=round(negative_count / total, 3),
        neutral_ratio=round(neutral_count / total, 3),
        average_score=round(total_score / total, 3),
    )

    sample = _pick_sample_comments(results)
    return summary, sample


def _classify_comment(text: str) -> tuple[str, float]:
    positive_hits = 0.0
    negative_hits = 0.0

    lower_text = text.lower()

    for emoji in POSITIVE_EMOJIS:
        if emoji in text:
            positive_hits += 1.5

    for emoji in NEGATIVE_EMOJIS:
        if emoji in text:
            negative_hits += 1.5

    for word in POSITIVE_WORDS:
        if word in lower_text or word in text:
            positive_hits += 1.0

    for word in NEGATIVE_WORDS:
        if word in lower_text or word in text:
            negative_hits += 1.0

    if re.search(r"(안\s*좋|별로\s*안|못\s*봤|아닌\s*것\s*같)", text):
        negative_hits += 1.0

    if re.search(r"(안\s*싫|안\s*나쁘|별로\s*안\s*나쁘)", text):
        positive_hits += 0.5

    total_hits = positive_hits + negative_hits
    if total_hits == 0:
        return "neutral", 0.0

    score = (positive_hits - negative_hits) / total_hits

    if score > 0.15:
        return "positive", score
    if score < -0.15:
        return "negative", score
    return "neutral", score


def _pick_sample_comments(results: list[dict]) -> list[dict]:
    samples: list[dict] = []
    seen_labels: set[str] = set()

    for label in ("positive", "negative", "neutral"):
        for item in results:
            if item["sentiment"] == label and label not in seen_labels:
                samples.append(item)
                seen_labels.add(label)
                break

    for item in results:
        if len(samples) >= 10:
            break
        if item not in samples:
            samples.append(item)

    return samples[:10]
