"""
TVH Labels & Decals findability demo (Streamlit).
"""

from __future__ import annotations

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

from llm_client import fallback_ranking_only, select_with_llm
from retrieval import load_catalog, retrieve_candidates

FLIPBOOK_BASE = os.environ.get(
    "TVH_FLIPBOOK_URL",
    "https://s3.amazonaws.com/online.fliphtml5.com/ayas/qdyf/index.html",
)


def resolved_catalog_page(product: dict) -> int:
    """Page number for #p= in the flipbook URL.

    Demo JSON uses illustrative page numbers that may not match the live book.
    Set TVH_FORCE_CATALOG_PAGE (e.g. 3) to always open a section you verified.
    """
    forced = os.environ.get("TVH_FORCE_CATALOG_PAGE")
    if forced is not None and str(forced).strip() != "":
        try:
            return int(forced)
        except ValueError:
            pass
    return int(product.get("page") or 3)


def flipbook_link(page: int) -> str:
    base = FLIPBOOK_BASE.strip()
    if base.endswith(".html"):
        root = base.split("#")[0]
        return f"{root}#p={page}"
    return f"{base.rstrip('/')}/index.html#p={page}"


def find_product_by_ref(catalog: list, ref: str):
    for p in catalog:
        if p.get("ref") == ref:
            return p
    return None


def main():
    st.set_page_config(page_title="TVH Labels & Decals — Findability", layout="wide")
    st.title("Labels & decals findability")
    st.caption("Describe what you need or the scenario. Results are grounded in the demo catalog.")

    catalog = load_catalog(Path(__file__).resolve().parent / "catalog.json")

    with st.sidebar:
        st.subheader("Settings")
        use_llm = st.toggle("Use LLM (grounded)", value=bool(os.environ.get("OPENAI_API_KEY")))
        if use_llm and not os.environ.get("OPENAI_API_KEY"):
            key = st.text_input("OpenAI API key", type="password")
            if key:
                os.environ["OPENAI_API_KEY"] = key
        st.markdown(f"Flipbook: [open catalog]({FLIPBOOK_BASE})")
        st.caption(
            "Catalog **page** links come from `catalog.json` (demo placeholders). "
            "Set **TVH_FORCE_CATALOG_PAGE** in `.env` to a page you checked (e.g. `3`). "
            "In the flipbook, use **Ctrl+F** and paste the **REF** if the spread does not match."
        )

    with st.form("search_form"):
        q = st.text_area(
            "Your request",
            placeholder='e.g. "Black on orange EX stickers" or "We refurbished the dash and need round control icons"',
            height=100,
        )
        go = st.form_submit_button("Find", type="primary")

    if not go:
        st.info("Enter a description or scenario, then click **Find**.")
        return

    if not q.strip():
        st.warning("Please enter a query.")
        return

    candidates_scored = retrieve_candidates(q.strip(), catalog, top_k=12)
    candidates = [c[0] for c in candidates_scored]

    with st.expander("Retrieval candidates (debug)", expanded=False):
        for p, s in candidates_scored:
            st.write(f"**{p['ref']}** score={s:.2f} — {p['title']}")

    result = None
    if use_llm and os.environ.get("OPENAI_API_KEY"):
        try:
            result = select_with_llm(q.strip(), candidates)
        except Exception as e:
            st.error(f"LLM error: {e}")
            result = fallback_ranking_only(q.strip(), candidates_scored)
    else:
        result = fallback_ranking_only(q.strip(), candidates_scored)

    if result.get("needs_clarification") and result.get("clarifying_question"):
        st.warning(result["clarifying_question"])

    expl = result.get("explanation")
    if expl:
        st.success(expl)

    refs_to_show: list[str] = []
    pr = result.get("primary_ref")
    if pr:
        refs_to_show.append(pr)
    for r in result.get("alternates") or []:
        if r not in refs_to_show:
            refs_to_show.append(r)

    if not refs_to_show:
        st.error("No recommendation. Try more specific colors, symbols, or a REF.")
        return

    st.info(
        "**Catalog data:** REFs below are taken from the **TVH Labels & Decals** book (sample spreads: "
        "**KIT** printed p.20, **DASHBOARD - ARROWS** printed p.21). FlipHTML5 `#p=` may differ from "
        "printed page numbers — use **TVH_FORCE_CATALOG_PAGE** in `.env` or **Ctrl+F** the REF in the viewer."
    )

    for ref in refs_to_show[:5]:
        p = find_product_by_ref(catalog, ref)
        if not p:
            continue
        page = resolved_catalog_page(p)
        with st.container():
            st.subheader(p.get("ref"))
            c1, c2 = st.columns([2, 1])
            with c1:
                cat = p.get("category")
                if cat:
                    st.caption(f"Category: **{cat}**")
                st.markdown(f"**{p.get('title')}**")
                fg, bg = p.get("foreground"), p.get("background")
                st.write(f"Foreground: **{fg}** · Background: **{bg or '—'}**")
                dims = []
                if p.get("width_mm"):
                    dims.append(f"W {p['width_mm']} mm")
                if p.get("height_mm"):
                    dims.append(f"H {p['height_mm']} mm")
                if p.get("diameter_mm"):
                    dims.append(f"Ø {p['diameter_mm']} mm")
                st.write(" · ".join(dims) if dims else "Dimensions: —")
                st.write(f"Kit: **{'yes' if p.get('is_kit') else 'no'}**")
                st.caption(p.get("description", ""))
            with c2:
                st.link_button("Open catalog (this page index)", flipbook_link(page), use_container_width=True)
                st.caption(f"Indexed page **#{page}** in demo data — verify in the live book.")
                st.code(ref, language=None)

    st.divider()
    st.caption("Demo scope: subset of articles in `catalog.json`. Production would index the full PIM + flipbook pages.")


if __name__ == "__main__":
    main()
