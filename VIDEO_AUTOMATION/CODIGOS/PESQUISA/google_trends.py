from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = BASE_DIR / "DADOS" / "PESQUISA"
TRENDS_URL = "https://trends.google.com/trending/rss?geo=BR"


def fetch_google_trends(limit: int = 20) -> list[dict[str, Any]]:
    request = Request(
        TRENDS_URL,
        headers={"User-Agent": "VIDEO_AUTOMATION/1.0"},
    )
    with urlopen(request, timeout=20) as response:  # noqa: S310
        content = response.read()

    root = ET.fromstring(content)
    items: list[dict[str, Any]] = []
    namespace = "https://trends.google.com/trending/trendingSearches"

    for item in root.findall("./channel/item")[:limit]:
        topic = (item.findtext("title") or "").strip()
        traffic = (item.findtext(f"{{{namespace}}}approx_traffic") or "").strip()
        published_at = (item.findtext("pubDate") or "").strip()
        if topic:
            items.append({
                "source": "google_trends",
                "topic": topic,
                "traffic": traffic,
                "published_at": published_at,
                "collected_at": datetime.now(timezone.utc).isoformat(),
            })
    return items


def save_snapshot(items: list[dict[str, Any]]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / "google_trends_latest.json"
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
