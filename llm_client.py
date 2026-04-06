"""Grounded LLM selection: must only return REFs present in the candidate list."""

from __future__ import annotations

import json
import os
from typing import Any

from openai import OpenAI

SYSTEM = """You are a TVH parts assistant for LABELS and DECALS only.
You receive the user's message and a JSON list of candidate products (each has ref, title, tags, colors, dimensions).
Rules:
- You MUST only recommend refs that appear in the candidate list. Never invent a ref.
- If one product clearly matches, set primary_ref to that ref.
- If 2 products are plausible, set primary_ref to the best match and list the other in alternates with a one-line difference.
- If the query is too vague to choose safely, set needs_clarification true and ask ONE short question.
- Keep explanation to 2 sentences max for the end user.
Respond with valid JSON only, no markdown."""


def select_with_llm(
    user_query: str,
    candidates: list[dict[str, Any]],
    model: str | None = None,
) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    client = OpenAI(api_key=api_key)
    model = model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    slim = []
    allowed_refs: set[str] = set()
    for c in candidates:
        ref = c.get("ref")
        if not ref:
            continue
        allowed_refs.add(ref)
        slim.append(
            {
                "ref": ref,
                "category": c.get("category"),
                "title": c.get("title"),
                "foreground": c.get("foreground"),
                "background": c.get("background"),
                "width_mm": c.get("width_mm"),
                "height_mm": c.get("height_mm"),
                "diameter_mm": c.get("diameter_mm"),
                "is_kit": c.get("is_kit"),
                "tags": c.get("tags"),
                "page": c.get("page"),
            }
        )

    user_payload = {
        "user_query": user_query,
        "candidates": slim,
    }

    resp = client.chat.completions.create(
        model=model,
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM},
            {
                "role": "user",
                "content": json.dumps(user_payload, ensure_ascii=False),
            },
        ],
    )
    raw = resp.choices[0].message.content or "{}"
    data = json.loads(raw)

    # Sanitize: drop refs not in allowed set
    pr = data.get("primary_ref")
    if pr and pr not in allowed_refs:
        data["primary_ref"] = None
    alts = data.get("alternates") or []
    data["alternates"] = [r for r in alts if r in allowed_refs]
    return data


def fallback_ranking_only(
    user_query: str,
    candidates: list[tuple[dict[str, Any], float]],
) -> dict[str, Any]:
    if not candidates:
        return {
            "primary_ref": None,
            "alternates": [],
            "explanation": "No candidates matched. Try different keywords (color, symbol, or REF).",
            "needs_clarification": True,
            "clarifying_question": "What color combination or symbol do you need (e.g. black on yellow triangle)?",
        }
    top = candidates[0][0]
    alts = [c[0]["ref"] for c in candidates[1:4] if c[0].get("ref")]
    return {
        "primary_ref": top.get("ref"),
        "alternates": alts,
        "explanation": f"Best lexical match: {top.get('title')}. Enable OPENAI_API_KEY for scenario understanding.",
        "needs_clarification": False,
        "clarifying_question": None,
    }
