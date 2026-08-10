# AI Resume & Job Match Assistant

> An AI-powered backend for resume parsing, skill extraction, semantic job search, and explainable resume-to-job matching.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688.svg)](https://fastapi.tiangolo.com/)
[![FAISS](https://img.shields.io/badge/FAISS-Vector%20Search-orange.svg)](https://github.com/facebookresearch/faiss)
[![Sentence Transformers](https://img.shields.io/badge/Sentence--Transformers-Embeddings-yellow.svg)](https://www.sbert.net/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)

## Overview

**AI Resume & Job Match Assistant** matches a candidate's resume with relevant job opportunities using semantic search and skill-gap analysis.

Instead of relying only on exact keywords, the system uses **Sentence Transformers + FAISS** to retrieve jobs by semantic similarity. A matching service then compares resume skills with job requirements and produces an explainable match report with improvement suggestions.

The project is intentionally modular and lightweight so that the complete AI pipeline remains easy to understand and explain in a technical interview.

## How It Works

```text
Resume
  │
  ▼
Resume Parser
  │
  ▼
Text + Skills
  │
  ▼
Sentence Transformer
  │
  ▼
Resume Embedding
  │
  ▼
FAISS Semantic Search
  │
  ▼
Relevant Jobs
  │
  ▼
Skill Matching
  │
  ├── Matched Skills
  ├── Missing Skills
  └── Match Score
  │
  ▼
AI / Rule-Based Suggestions
```

## Features

- **Resume parsing** — PDF, DOCX, and TXT
- **Skill extraction** — converts resume text into canonical skills
- **Semantic job search** — embedding-based retrieval rather than exact keyword matching
- **FAISS vector search** — efficient nearest-neighbor retrieval
- **Resume-to-job matching** — score, matched skills, and missing skills
- **AI improvement suggestions** — optional OpenAI-compatible LLM
- **Rule-based fallback** — matching remains usable without an LLM API key
- **FastAPI backend** — REST API with automatic Swagger documentation
- **SQLite persistence** — simple local database for job records
- **Docker support** — reproducible containerized setup
- **Minimal web UI** — search and matching demonstration

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI |
| Validation | Pydantic |
| Database | SQLite |
| ORM | SQLAlchemy |
| Resume Parsing | PDF / DOCX / TXT |
| Embeddings | Sentence Transformers |
| Vector Search | FAISS |
| LLM | OpenAI-compatible API |
| Configuration | Environment variables |
| Containerization | Docker / Docker Compose |

## Architecture

```text
app/
├── main.py
├── config.py
├── db.py
├── models.py
├── schemas.py
│
├── services/
│   ├── parser.py
│   ├── skills.py
│   ├── embeddings.py
│   ├── search.py
│   ├── matcher.py
│   └── llm.py
│
└── static/
    └── index.html

scripts/
└── seed.py

data/
└── jobs.csv
```

### Service Responsibilities

| Module | Responsibility |
|---|---|
| `parser.py` | Convert resume files into plain text |
| `skills.py` | Extract and normalize skills |
| `embeddings.py` | Generate text embeddings |
| `search.py` | Build, load, and query the FAISS index |
| `matcher.py` | Calculate skill gaps and match scores |
| `llm.py` | Generate improvement suggestions with fallback |
| `models.py` | SQLAlchemy database models |
| `schemas.py` | Pydantic API schemas |
| `main.py` | FastAPI routes and application wiring |
| `scripts/seed.py` | Seed jobs and build the vector index |

## Design Principles

### Separation of Concerns

The HTTP layer remains thin while business logic is implemented in dedicated services.

```text
API
 │
 ├── Parser
 ├── Skills
 ├── Search
 ├── Matcher
 └── LLM
```

### Dependency Injection

FastAPI dependencies and injectable components keep services loosely coupled and make components easier to replace or test.

### Graceful Degradation

LLM suggestions are optional:

```text
OPENAI_API_KEY available
        │
        ▼
   LLM suggestions

OPENAI_API_KEY missing
        │
        ▼
 Rule-based suggestions
```

The core matching functionality does not depend on an external LLM.

## Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Saqibbhat321/AI_Resume_Match.git
cd AI_Resume_Match
```

### 2. Create a Virtual Environment

#### Windows

```powershell
python -m venv venv
venv\Scripts\activate
```

#### Linux / macOS

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

For AI-generated suggestions, add:

```env
OPENAI_API_KEY=your_api_key_here
```

> Never commit `.env` or API keys to GitHub.

## Run the Project

### 1. Seed the Database and FAISS Index

```bash
python -m scripts.seed
```

This creates the local database and vector index:

```text
app.db
data/jobs.index
```

### 2. Start the API

```bash
uvicorn app.main:app --reload
```

The API runs at:

```text
http://localhost:8000
```

## Web UI

Open:

```text
http://localhost:8000/ui
```

The demo UI supports:

- Resume skill extraction
- Semantic job search
- Resume-to-job matching
- Match reports

## API Documentation

Swagger UI:

```text
http://localhost:8000/docs
```

ReDoc:

```text
http://localhost:8000/redoc
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/jobs` | List jobs |
| `POST` | `/resume/skills` | Extract skills from resume text |
| `POST` | `/resume/skills/upload` | Extract skills from an uploaded file |
| `POST` | `/search` | Semantic job search |
| `POST` | `/match` | Generate a resume-to-job match report |

## Semantic Search Example

```bash
curl -X POST http://localhost:8000/search   -H "Content-Type: application/json"   -d '{"query":"machine learning with PyTorch","top_k":3}'
```

The query is converted into an embedding and compared against job embeddings stored in FAISS.

## Match Report

The `/match` endpoint combines the resume and selected job:

```text
Resume
  +
Job Description
  │
  ▼
Skill Analysis
  │
  ├── Match Score
  ├── Matched Skills
  ├── Missing Skills
  └── Improvement Suggestions
```

Example response:

```json
{
  "match_score": 86,
  "matched_skills": [
    "Python",
    "FastAPI",
    "Machine Learning"
  ],
  "missing_skills": [
    "AWS",
    "Kubernetes"
  ],
  "suggestions": [
    "Highlight production ML projects.",
    "Add relevant cloud deployment experience.",
    "Demonstrate containerized model serving."
  ],
  "suggestions_source": "llm"
}
```

Without an API key, the response uses:

```json
{
  "suggestions_source": "rule-based"
}
```

## Why Semantic Search?

Keyword matching can miss relevant jobs when different terminology is used.

For example:

```text
Resume:
"Building REST APIs with FastAPI"

Job:
"Develop backend services using Python web frameworks"
```

A keyword search may find limited overlap.

Embedding-based search represents both texts as vectors, allowing the system to retrieve jobs based on semantic meaning.

FAISS then performs efficient nearest-neighbor search over those vectors.

## Why SQLite + FAISS?

The two components solve different problems:

```text
SQLite / SQLAlchemy
        │
        ▼
Structured job metadata

FAISS
        │
        ▼
Semantic vector retrieval
```

SQLite is the source of truth for job records, while FAISS is responsible for similarity search.

## Why an LLM Fallback?

External LLM services can be unavailable because of missing credentials, API limits, network problems, or cost.

The rule-based fallback allows `/match` to continue returning useful suggestions without making the complete application dependent on an external model.

## Docker

### Docker Compose

```bash
docker compose up --build
```

### Plain Docker

```bash
docker build -t ai-resume-match .
docker run -p 8000:8000 ai-resume-match
```

Then open:

```text
http://localhost:8000
```

## Data Flow

### Resume Pipeline

```text
PDF / DOCX / TXT
       │
       ▼
Document Parser
       │
       ▼
Plain Text
       │
       ▼
Skill Extractor
       │
       ▼
Canonical Skills
```

### Search Pipeline

```text
User Query
    │
    ▼
Sentence Transformer
    │
    ▼
Query Embedding
    │
    ▼
FAISS
    │
    ▼
Top-K Similar Jobs
```

### Matching Pipeline

```text
Resume Skills ─────┐
                   ▼
                Matcher
                   ▲
Job Requirements ─┘
                   │
                   ▼
             Match Report
                   │
          ┌────────┼────────┐
          ▼        ▼        ▼
       Score    Matched   Missing
                  Skills    Skills
                   │
                   ▼
              Suggestions
```

## Interview Talking Points

### Why FastAPI?

FastAPI provides typed request validation through Pydantic, automatic OpenAPI documentation, dependency injection, and a lightweight API layer.

### Why Sentence Transformers?

Sentence Transformers generate dense semantic representations of text, making them suitable for comparing resumes and job descriptions beyond exact keyword overlap.

### Why FAISS?

FAISS is designed for efficient similarity search over high-dimensional vectors and fits the project's local semantic retrieval requirement.

### Why SQLite?

SQLite keeps the project lightweight and removes the need for a separate database server while still providing persistent relational storage.

### Why Separate FAISS and SQLAlchemy?

They have different responsibilities:

```text
SQLAlchemy → structured data
FAISS      → vector similarity
```

This separation keeps retrieval logic independent from database persistence.

## Project Structure

```text
AI_Resume_Match/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── db.py
│   ├── models.py
│   ├── schemas.py
│   │
│   ├── services/
│   │   ├── parser.py
│   │   ├── skills.py
│   │   ├── embeddings.py
│   │   ├── search.py
│   │   ├── matcher.py
│   │   └── llm.py
│   │
│   └── static/
│       └── index.html
│
├── data/
│   └── jobs.csv
│
├── scripts/
│   └── seed.py
│
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Security

Do not commit secrets or local runtime files.

Recommended `.gitignore` entries:

```text
.env
*.db
__pycache__/
.venv/
venv/
data/*.index
```

If an API key is accidentally committed, revoke it immediately and generate a new one.

## Future Improvements

- Hybrid keyword + semantic retrieval
- Cross-encoder reranking
- PostgreSQL + pgvector
- Improved resume section extraction
- Automated job ingestion
- Authentication and user-specific resumes
- Retrieval evaluation metrics
- Automated API tests
- Structured logging and observability
- Background job ingestion

## Scope

This project demonstrates an end-to-end AI engineering pipeline:

```text
Resume
  ↓
Document Processing
  ↓
Skill Extraction
  ↓
Text Embeddings
  ↓
FAISS Retrieval
  ↓
Job Matching
  ↓
Skill Gap Analysis
  ↓
AI / Rule-Based Suggestions
```

It is designed as an **AI engineering project and technical demonstration**, rather than a production recruitment platform.

## Author

**Saqib Bhat**

- GitHub: https://github.com/Saqibbhat321
- Repository: https://github.com/Saqibbhat321/AI_Resume_Match
