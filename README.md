# TVH labels & decals — findability demo

Python + Streamlit app: natural-language or scenario queries return **grounded** REFs and a **deep link** to the FlipHTML5 catalog page.

## Setup

```bash
cd tvh_labels_findability
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set `OPENAI_API_KEY` for grounded LLM selection (optional; without it, lexical retrieval only).

## Run

```bash
streamlit run app.py
```

## Files

- `catalog.json` — TVH sample rows from **KIT** (printed p.20) and **DASHBOARD - ARROWS** (printed p.21); includes `category`, REF, colors, dimensions, `page` (printed page for deep link).
- `retrieval.py` — keyword scoring over catalog text.
- `llm_client.py` — OpenAI JSON response; must only choose REFs from candidates.

## Catalog page links (printed vs flipbook)

- `page` is the **printed** catalog page (e.g. 20, 21) matching the PDF spreads you indexed. FlipHTML5 `#p=` is often **offset** from printed numbers (covers, etc.), so use **`TVH_FORCE_CATALOG_PAGE`** or **Ctrl+F** on the REF inside the viewer.
- REFs in the demo JSON match the **sample TVH catalog** screenshots used for this project.
- For interviews: say the product is **findability + grounding**; **page mapping** is a separate ingestion task (PDF page index or publisher metadata).
- To always open a section you verified, set `TVH_FORCE_CATALOG_PAGE=3` (or another page) in `.env`. In the flipbook, **Ctrl+F** the REF if your browser supports search inside the viewer.
