from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any


AMBIGUOUS_TERMS = {
    "quinze dias",
    "ontem",
    "amanhã",
    "hoje",
}

SIMILARITY_THRESHOLD = 0.88


def normalize_text(value: str) -> str:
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


def clean_topic(value: str) -> str:
    return " ".join(value.strip().split())


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(
        None,
        normalize_text(a),
        normalize_text(b),
    ).ratio()


def looks_ambiguous(topic: str) -> bool:
    normalized = normalize_text(topic)

    if normalized in {
        normalize_text(item)
        for item in AMBIGUOUS_TERMS
    }:
        return True

    words = normalized.split()

    if len(words) == 1 and len(words[0]) < 4:
        return True

    return False


def estimate_category(topic: str) -> str:
    value = normalize_text(topic)

    categories = {
        "tecnologia": [
            "samsung",
            "iphone",
            "apple",
            "android",
            "google",
            "inteligencia artificial",
            "tech",
            "galaxy",
            "chatgpt",
            "febraban",
        ],
        "games": [
            "gta",
            "playstation",
            "xbox",
            "nintendo",
            "game",
            "gaming",
            "rockstar",
            "steam",
        ],
        "esportes": [
            "necaxa",
            "barranquilla",
            "futebol",
            "football",
            "flamengo",
            "palmeiras",
            "corinthians",
            "real madrid",
            "barcelona",
            "once caldas",
        ],
        "entretenimento": [
            "anitta",
            "anita",
            "kevin feige",
            "netflix",
            "filme",
            "serie",
            "celebridade",
        ],
        "economia": [
            "banco",
            "economia",
            "dolar",
            "bolsa",
            "financas",
        ],
    }

    for category, keywords in categories.items():
        if any(keyword in value for keyword in keywords):
            return category

    return "geral"


def evaluate_topic(
    item: dict[str, Any],
) -> dict[str, Any] | None:

    topic = clean_topic(
        str(item.get("topic", ""))
    )

    if not topic:
        return None

    if looks_ambiguous(topic):
        return None

    result = dict(item)

    result["topic"] = topic
    result["category"] = estimate_category(topic)

    word_count = len(
        normalize_text(topic).split()
    )

    result["eligibility_bonus"] = (
        1.0
        if word_count >= 2
        else 0.0
    )

    result["final_score"] = (
        float(result.get("score", 0.0))
        + result["eligibility_bonus"]
    )

    result["eligible"] = True

    return result


def deduplicate_similar_topics(
    topics: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    selected: list[dict[str, Any]] = []

    ordered = sorted(
        topics,
        key=lambda item: (
            -float(
                item.get(
                    "final_score",
                    item.get("score", 0.0),
                )
            ),
            item["topic"].lower(),
        ),
    )

    for candidate in ordered:

        duplicate = False

        for existing in selected:
            score = similarity(
                candidate["topic"],
                existing["topic"],
            )

            if score >= SIMILARITY_THRESHOLD:
                duplicate = True

                candidate_sources = set(
                    candidate.get(
                        "sources",
                        [],
                    )
                )

                existing_sources = set(
                    existing.get(
                        "sources",
                        [],
                    )
                )

                combined_sources = sorted(
                    candidate_sources
                    | existing_sources
                )

                existing["sources"] = (
                    combined_sources
                )

                existing["similar_to"] = (
                    candidate["topic"]
                )

                break

        if not duplicate:
            selected.append(candidate)

    return selected


def filter_topics(
    topics: list[dict[str, Any]],
    limit: int = 10,
) -> list[dict[str, Any]]:

    eligible: list[dict[str, Any]] = []

    for item in topics:
        result = evaluate_topic(item)

        if result is not None:
            eligible.append(result)

    eligible = deduplicate_similar_topics(
        eligible
    )

    eligible.sort(
        key=lambda item: (
            -float(
                item.get(
                    "final_score",
                    0.0,
                )
            ),
            item["topic"].lower(),
        )
    )

    return eligible[:limit]
