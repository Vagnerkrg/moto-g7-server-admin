from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def fetch_tiktok_trends(limit: int = 20) -> list[dict[str, Any]]:
    """Ponto de integração do TikTok Creative Center Trends.

    A coleta automatizada deve ser implementada com um método estável e
    autorizado. Este módulo não faz scraping frágil nem login automático.
    """
    _ = limit
    return []


def normalize_tiktok_item(topic: str) -> dict[str, Any]:
    return {
        "source": "tiktok_trends",
        "topic": topic.strip(),
        "collected_at": datetime.now(timezone.utc).isoformat(),
    }
