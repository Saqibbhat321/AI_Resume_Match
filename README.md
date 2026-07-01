# AI Resume & Job Match Assistant

A focused, interview-ready AI backend. Upload a resume, extract skills, run
**semantic** job search (embeddings + FAISS), and get a per-job **match report**
with AI-generated improvement suggestions. Built to be small enough that every
line is explainable, while still demonstrating real AI engineering.

## What it does

1. **Parse a resume** (PDF / DOCX / TXT) into plain text.
2. **Extract skills** from the text.
3. **Store jobs** in a database.
4. **Semantic search** — find the most relevant jobs for a query by meaning, not
   just keywords, using sentence embeddings + FAISS vector similarity.
5. **Match report** — for a chosen job: matched skills, missing skills, a match
   score, and 3–5 AI suggestions to improve fit (with a rule-based fallback so it
   works even without an API key).

## Tech stack

FastAPI · SQLAlchemy + SQLite · Sentence Transformers · FAISS · OpenAI-compatible
LLM (optional) · Docker.

## Architecture

```
app/
  main.py            FastAPI app + endpoints (thin layer over services)
  config.py          settings (env-driven, sensible defaults)
  db.py              SQLAlchemy engine, session, get_db dependency
  models.py          Job ORM model
  schemas.py         Pydantic request/response models
  services/
    parser.py        resume file -> text
    skills.py        text -> canonical skills
    embeddings.py    text -> vectors (Sentence Transformers; injectable)
    search.py        FAISS index build / load / search
    matcher.py       skill gap + match score
    llm.py           OpenAI suggestions, with rule-based fallback
  static/index.html  minimal demo UI served at /ui
scripts/seed.py      load data/jobs.csv into the DB and build the FAISS index
data/jobs.csv        sample jobs
```

**Design principles used:** service layer (HTTP stays thin), dependency
injection (FastAPI `Depends`, injectable embedder), separation of concerns
(search knows vectors, not the database), and graceful degradation (LLM falls
back instead of failing).

## Setup

```bash
python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # optional; everything has defaults
```

## Run it

```bash
# 1) Load sample jobs + build the FAISS index (creates app.db and data/jobs.index)
python -m scripts.seed

# 2) Start the API
uvicorn app.main:app --reload
```

Then open:

- <http://localhost:8000/ui> — minimal demo UI (search, skills, match report)
- <http://localhost:8000/docs> — interactive Swagger API docs

### Enabling AI suggestions (optional)

Paste your OpenAI key into `.env`:

```
OPENAI_API_KEY=sk-your-key-here
```

Without a key, `/match` still returns suggestions via the rule-based fallback and
reports `"suggestions_source": "rule-based"`. With a key, it returns
`"suggestions_source": "llm"`.

## API

| Method | Path                    | Purpose                                   |
|--------|-------------------------|-------------------------------------------|
| GET    | `/health`               | Liveness check                            |
| GET    | `/jobs`                 | List all jobs                             |
| POST   | `/resume/skills`        | Extract skills from resume text           |
| POST   | `/resume/skills/upload` | Extract skills from an uploaded file      |
| POST   | `/search`               | Semantic job search (`query`, `top_k`)    |
| POST   | `/match`                | Match report for `resume_text` + `job_id` |

Example:

```bash
curl -X POST localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "machine learning with pytorch", "top_k": 3}'
```

## Docker

One command (builds, seeds, and serves on port 8000):

```bash
docker compose up --build
```

Or with plain Docker:

```bash
docker build -t ai-resume-match .
docker run -p 8000:8000 ai-resume-match
```

## Interview prep — be ready to explain these

- **Why embeddings + FAISS instead of keyword search?** Embeddings map text to
  vectors so that similar *meanings* sit close together; FAISS finds nearest
  vectors fast. So "ML with pytorch" can match a job titled "Deep Learning
  Engineer" even with no shared keywords.
- **What is the embedding model doing?** `all-MiniLM-L6-v2` turns a sentence into
  a 384-dim vector capturing its meaning. I encode each job once and store the
  vectors in the index.
- **How does the match score work?** It's the percentage of a job's required
  skills found in the resume (`matched / required * 100`).
- **Why a service layer + dependency injection?** Routes stay thin; business
  logic lives in services, and I can swap the database URL from SQLite to
  Postgres without touching that logic.
- **Why does the LLM feature have a fallback?** External APIs can be missing or
  fail; the endpoint should still return something useful and never 500. The
  response says which path produced the suggestions.
- **How would you scale this?** Swap SQLite for Postgres (one URL change),
  persist the FAISS index (already done), and move embedding/indexing to a
  background job for large catalogs.
```
