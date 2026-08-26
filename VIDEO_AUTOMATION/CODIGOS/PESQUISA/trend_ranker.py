from __future__ import annotations

import re
import unicodedata
from typing import Any


def normalize_topic(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        ch for ch in value
        if not unicodedata.combining(ch)
    )
    value = re.sub(
        r"[^a-zA-Z0-9\s]",
        " ",
        value.lower(),
    )
    return " ".join(value.split())


def rank_topics(
    google_topics: list[dict[str, Any]],
    tiktok_topics: list[dict[str, Any]] | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    tiktok_topics = tiktok_topics or []

    merged: dict[str, dict[str, Any]] = {}

    for position, item in enumerate(
        google_topics,
        start=1,
    ):
        original = str(
            item.get("topic", "")
        ).strip()

        key = normalize_topic(original)

        if not key:
            continue

        # Quanto melhor a posição no Google Trends,
        # maior o score.
        google_score = max(
            1.0,
            11.0 - position,
        )

        current = merged.setdefault(
            key,
            {
                "topic": original,
                "google_score": 0.0,
                "tiktok_score": 0.0,
                "sources": [],
            },
        )

        current["google_score"] = max(
            current["google_score"],
            google_score,
        )

        if "google_trends" not in current["sources"]:
            current["sources"].append(
                "google_trends"
            )

    for position, item in enumerate(
        tiktok_topics,
        start=1,
    ):
        original = str(
            item.get("topic", "")
        ).strip()

        key = normalize_topic(original)

        if not key:
            continue

        tiktok_score = max(
            2.0,
            22.0 - (position * 2),
        )

        current = merged.setdefault(
            key,
            {
                "topic": original,
                "google_score": 0.0,
                "tiktok_score": 0.0,
                "sources": [],
            },
        )

        current["tiktok_score"] = max(
            current["tiktok_score"],
            tiktok_score,
        )

        if "tiktok_trends" not in current["sources"]:
            current["sources"].append(
                "tiktok_trends"
            )

    ranked = []

    for item in merged.values():
        cross_source_bonus = (
            5.0
            if len(item["sources"]) == 2
            else 0.0
        )

        item["cross_source_bonus"] = (
            cross_source_bonus
        )

        item["score"] = (
            item["google_score"]
            + item["tiktok_score"]
            + cross_source_bonus
        )

        ranked.append(item)

    ranked.sort(
        key=lambda item: (
            -item["score"],
            item["topic"],
        )
    )

    return ranked[:limit]
