from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from google_trends import fetch_google_trends, save_snapshot
from topic_filter import filter_topics
from trend_ranker import rank_topics


BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = BASE_DIR / "DADOS" / "PESQUISA"

ENABLE_TIKTOK_TRENDS = (
    os.getenv(
        "ENABLE_TIKTOK_TRENDS",
        "false",
    ).lower()
    == "true"
)


def run_daily_research(
    limit: int = 10,
) -> list[dict[str, Any]]:

    google = fetch_google_trends(25)

    save_snapshot(google)

    tiktok: list[dict[str, Any]] = []

    if ENABLE_TIKTOK_TRENDS:
        from tiktok_trends import (
            fetch_tiktok_trends,
        )

        tiktok = fetch_tiktok_trends(25)

    ranked = rank_topics(
        google,
        tiktok,
        limit=25,
    )

    top_topics = filter_topics(
        ranked,
        limit=limit,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = OUTPUT_DIR / "top_topics_latest.json"

    payload = {
        "generated_at": (
            datetime.now()
            .astimezone()
            .isoformat()
        ),
        "timezone": "America/Sao_Paulo",
        "sources": {
            "google_trends": True,
            "tiktok_trends": ENABLE_TIKTOK_TRENDS,
        },
        "topics": top_topics,
    }

    output.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return top_topics


if __name__ == "__main__":
    topics = run_daily_research(10)

    print(
        "=============================================="
    )
    print(
        "       VIDEO AUTOMATION - TOP 10"
    )
    print(
        "=============================================="
    )

    for index, item in enumerate(
        topics,
        start=1,
    ):
        print(
            f"{index:02d}. "
            f"{item['topic']} | "
            f"score={item['final_score']:.1f} | "
            f"categoria={item['category']}"
        )
