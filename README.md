# ISDIC Community Intelligence Platform

```
backend/    FastAPI + ChromaDB (RAG) + any OpenAI-compatible LLM (default: gpt-oss-20b on Groq; local: qwen2.5:3b on Ollama)
frontend/   React (Vite) – member portal + admin console at /#/admin
```

## One-time setup (from `backend/`, Python 3.11)

```
pip install -r requirements-dev.txt     # runtime + Sentence-Transformers + pytest
copy .env.example .env                    # then set the LLM settings and ADMIN_TOKEN
python -m scripts.scrape                  # crawl isdic.in -> data/raw/pages.jsonl
python -m scripts.build_kb                # embed pages into ChromaDB (no LLM, about a minute)
python -m scripts.generate_demo_data      # fictional members + events (fixed seed: identical records on every run)
```

Everything is saved in `backend/data/`, so these steps are **not** repeated on later days.

## Every day

1. Put your Groq key in `.env` (`LLM_API_KEY`), or switch to the Ollama block and run `ollama serve`.
2. Backend: `uvicorn app.main:app --reload` (from `backend/`).
3. Frontend: `npm run dev` (from `frontend/`), then open http://localhost:5173.

Optional: `python -m scripts.check_llm` checks the LLM.
Re-run `scrape` + `build_kb` only when isdic.in content changes.

## Tests and evaluation (project report, Chapters 6 and 7)

All commands run from `backend/`. Every test and experiment works on a **fresh temporary copy** of `data/`
(vector store + SQLite logs), so the live app's data is never touched. Results go to `backend/data/eval/`.

| What | Command | Report |
|---|---|---|
| 16 functional tests TC01–TC16 (+ metric and date/reproducibility unit tests); offline fake LLM, real retrieval | `python -m pytest -v` | Table 6.1 |
| Same tests against the hosted LLM from `.env`, as described in the report | `LIVE_LLM=1 python -m pytest -v` | Section 6.1 |
| Automated RAG evaluation: hit rate, answered rate, faithfulness, relevance, RAGAS context precision / recall, generation time | `python -m scripts.evaluate` | Tables 6.3, 7.1, 7.2 |
| Ablation study: θd ∈ {0.50, 0.65, 0.80} with k = 4, and k = 6 | `python -m scripts.evaluate --sweep` | Table 7.3 |
| Plain vs metadata-filtered retrieval on 10 multi-constraint questions | `python -m scripts.compare_retrieval` | Table 7.4 |
| Second judge (e.g. local qwen2.5:3b) | `python -m scripts.evaluate --judge-model qwen2.5:3b --tag judge2` | Section 6.2 |
| Judge–human agreement (Cohen's κ, Spearman's ρ) | fill `data/eval/labels_<tag>.csv`, then `python -m scripts.human_validation data/eval/labels_<tag>.csv [--judge2 data/eval/results_judge2.json]` | Sections 6.2, 7.6 |

Response times for the two LLMs (Table 6.3): run `scripts.evaluate` once with the hosted model and once with Ollama
(switch `LLM_BASE_URL` / `LLM_MODEL` in `.env`); each report includes the mean answer-generation time.

Question sets are generated once with a fixed seed and saved (`questions.json`, `multi_constraint_questions.json`);
edit them by hand to curate, or pass `--regen` to rebuild.

## Report alignment notes

- **Retrieval** (Eq. 4.1): cosine distance ≤ θd = 0.65, k = 4 for chat; member/event questions that name a domain,
  chapter, level or date go through the metadata filter with k = 6.
- **Search filters** (FR4): type, domain, chapter, level and **date**. Dates are read from phrases such as
  "upcoming", "this month", "next week", "in March" or "past events", or set with the From/To fields.
- **LLM layer** (Table 5.1): 3.5 s throttle, 4 retries with backoff from 5 s, strict JSON mode with one
  self-correction re-prompt (providers that reject JSON mode fall back automatically), 6 turns of memory.
- **Reproducibility** (Sections 6.2, 7.6): `generate_demo_data` produces identical records for a given seed on any
  day; only event dates move with the generation day (`--today YYYY-MM-DD` pins them too).
- Equation, table and section numbers in code comments follow the project report.

## Deployment (Vercel)

Live: frontend https://isdic-community.vercel.app, API https://isdic-api.vercel.app (`/api/health`, docs at `/docs`).

Two Vercel projects, deployed with the Vercel CLI from each folder:

| Folder | Project | Notes |
|---|---|---|
| `frontend/` | `isdic-community` | Vite static build; env `VITE_API_URL` = the API URL |
| `backend/` | `isdic-api` | FastAPI via `index.py`; env `LLM_API_KEY`, `ADMIN_TOKEN`, `CORS_ORIGINS` (frontend URL) |

```
cd backend  && vercel deploy --prod      # needs data/ (build_kb + generate_demo_data) and models/ locally
cd frontend && vercel deploy --prod
```

- The backend installs `requirements.txt` only (no PyTorch). Embeddings use the same all-MiniLM-L6-v2 model in
  ONNX form (identical vectors), bundled from `backend/models/` so nothing is downloaded on a cold start. Copy it once
  from `~/.cache/chroma/onnx_models/all-MiniLM-L6-v2/onnx` after running the app locally with `EMBED_BACKEND=onnx`.
- `data/` and `models/` are gitignored but uploaded by the CLI (see `backend/.vercelignore`), so deploy from a machine
  that has built the knowledge base; Git-triggered builds would not have them.
- On Vercel the knowledge base is copied to `/tmp` at start-up. Chat logs and admin answers last only as long as the
  function instance; use a hosted database for permanent storage.
- Secrets live only in Vercel environment variables and the gitignored `backend/.env`.
