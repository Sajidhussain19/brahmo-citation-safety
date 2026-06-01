# BRAHMO Citation Safety Engine

> Deterministic citation verification pipeline for Indian legal AI.
> Runs AFTER the AI generates a response — database lookups and regex, not AI reasoning.

---

## The Problem

In June 2023, NY attorneys cited 6 fabricated cases in federal court. Every case was invented by ChatGPT. They were sanctioned $5,000 each. In India, the entire criminal code was replaced on July 1, 2024 — AI still defaults to old IPC sections. **BRAHMO prevents both problems.**

---

## What It Does

```
Lawyer query → Section Normalizer (IPC→BNS) → AI generates memo
                                                      ↓
                                          Citation Extractor (regex)
                                                      ↓
                                          Hallucination Pre-filter
                                                      ↓
                                          Indian Kanoon API Verifier
                                                      ↓
                              Lawyer sees: ✅ VERIFIED / ❌ REMOVED / ⚠️ UNVERIFIED
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.14, FastAPI, async/await |
| Frontend | Next.js 14, React, TypeScript, Tailwind CSS |
| Database | Supabase (PostgreSQL) with RLS |
| AI | OpenAI GPT-4o-mini |
| Verification | Indian Kanoon API |
| Containerization | Docker Compose |

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Supabase account (free)
- OpenAI API key
- Indian Kanoon API key

### 1. Clone & Setup Environment

```bash
git clone https://github.com/YOUR_USERNAME/brahmo-citation-safety
cd brahmo-citation-safety
cp .env.example .env
# Fill in your API keys in .env
```

### 2. Database Setup

Go to Supabase SQL Editor and run:
```sql
-- Run in order:
-- 1. supabase/schema.sql   (creates tables + RLS + indexes)
-- 2. supabase/seed.sql     (loads 30 mappings + 6 patterns + 8 matters)
```

### 3. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
# → http://localhost:8000
# → http://localhost:8000/docs (API documentation)
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
# → http://localhost:3001
```

### 5. Docker (alternative)

```bash
docker-compose up --build
# Backend: http://localhost:8000
# Frontend: http://localhost:3000
```

---

## Running Tests

```bash
cd backend
pip install pytest
python -m pytest tests/ -v
```

Tests cover:
- Citation extractor (all 6 regex patterns)
- Hallucination pre-filter (future year, impossible volume, suspicious page)
- Section normalizer (IPC→BNS, CrPC→BNSS conversions)

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Health check |
| GET | `/api/health` | Service status |
| GET | `/api/matters` | All 8 legal matters |
| POST | `/api/analyze` | Run full citation analysis |

### POST /api/analyze

Request:
```json
{
  "matter_id": 1,
  "query": "Key SC precedents on anticipatory bail in economic offences"
}
```

Response:
```json
{
  "generic_text": "...",
  "annotated_text": "...",
  "section_changes": [{"old": "Section 420 IPC", "new": "Section 318 BNS", ...}],
  "citations": [
    {"citation": "(2021) 10 SCC 1", "status": "VERIFIED", "case_name": "..."},
    {"citation": "(2028) 3 SCC 45", "status": "REMOVED", "reason": "Future year 2028"}
  ],
  "summary": {"total": 5, "verified": 3, "removed": 1, "unverified": 1},
  "performance": {
    "elapsed_seconds": 4.2,
    "parallel_verification": true,
    "ik_cost_inr": 2.0,
    "ik_cost_saved_inr": 0.5
  }
}
```

---

## Environment Variables

```env
# .env
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_ANON_KEY=eyJxxxxx
OPENAI_API_KEY=sk-xxxxx
INDIAN_KANOON_API_KEY=xxxxx
```

---

## Architecture

See `docs/architecture.md` for full architecture notes including:
- Two-loop design (AI loop vs deterministic safety loop)
- Database schema decisions
- Parallel verification strategy
- Cost tracking implementation
- Demo Q&A preparation

---

## Data Sources

See `data_sources.md` for full data provenance.

---

*BRAHMO — Patent Pending USPTO #74841377 · Astroum AI · Hyderabad*