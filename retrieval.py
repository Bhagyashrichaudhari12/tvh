"""Keyword-style retrieval over the labels/decals catalog."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_STOP = frozenset(
    "a an the and or for to of in on at by is are was were be been being "
    "i we you they it this that these those need want get new my our your "
    "with from as if into about over after before".split()
)


def _normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _tokens(text: str) -> set[str]:
    return {t for t in _normalize(text).split() if len(t) > 1 and t not in _STOP}


def _product_blob(p: dict[str, Any]) -> str:
    parts = [
        p.get("ref", ""),
        p.get("title", ""),
        p.get("description", ""),
        p.get("category", "") or "",
        p.get("foreground", "") or "",
        p.get("background", "") or "",
        " ".join(p.get("tags") or []),
        "kit" if p.get("is_kit") else "single",
    ]
    return " ".join(parts)


def load_catalog(path: Path | None = None) -> list[dict[str, Any]]:
    base = path or Path(__file__).resolve().parent / "catalog.json"
    with open(base, encoding="utf-8") as f:
        return json.load(f)


def score_product(query: str, product: dict[str, Any]) -> float:
    q = _tokens(query)
    if not q:
        return 0.0
    blob = _tokens(_product_blob(product))
    overlap = len(q & blob)
    # Bonus: exact ref match
    ref = (product.get("ref") or "").lower()
    bonus = 3.0 if ref and ref in _normalize(query).replace(" ", "") else 0.0
    # Coverage: how much of the query terms hit the product
    coverage = overlap / max(len(q), 1)
    return overlap + 2.0 * coverage + bonus


def retrieve_candidates(
    query: str,
    catalog: list[dict[str, Any]],
    top_k: int = 12,
) -> list[tuple[dict[str, Any], float]]:
    scored: list[tuple[dict[str, Any], float]] = []
    for p in catalog:
        s = score_product(query, p)
        if s > 0:
            scored.append((p, s))
    scored.sort(key=lambda x: -x[1])
    if not scored:
        # Fallback: return top_k by weak substring so LLM or UI still has options
        for p in catalog:
            scored.append((p, score_product(query + " label decal warning kit", p)))
        scored.sort(key=lambda x: -x[1])
    return scored[:top_k]
