from __future__ import annotations

import re

from app.utils.korean_lexicon import KOREAN_STOPWORDS


def tokenize_comments(comments: list[str]) -> list[str]:
    tokens: list[str] = []

    for comment in comments:
        cleaned = re.sub(r"https?://\S+", "", comment)
        cleaned = re.sub(r"@[\w.-]+", "", cleaned)
        cleaned = re.sub(r"#\S+", "", cleaned)

        for word in re.findall(r"[a-zA-Z]{3,}", cleaned):
            word = word.lower()
            if word not in KOREAN_STOPWORDS:
                tokens.append(word)

        for word in re.findall(r"[가-힣]{2,}", cleaned):
            if word not in KOREAN_STOPWORDS:
                tokens.append(word)

    return tokens
