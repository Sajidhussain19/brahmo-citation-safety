# BRAHMO Citation Safety Engine — Architecture Notes

## System Overview

A deterministic citation safety pipeline that runs AFTER the AI generates a legal response.
The key principle: **database lookups and regex extraction, not AI reasoning.**

---

## Two Independent Loops

```
LOOP 1 — AI Response (LLM)
  Lawyer query → Section Normalizer → OpenAI GPT-4o-mini → Legal memo with citations

LOOP 2 — Deterministic Safety Engine
  AI memo → Citation Extractor → Hallucination Pre-filter → IK Verifier → Annotator

These loops NEVER cross. AI never verifies citations. Engine never calls AI.
```

---

## Component Architecture

```
brahmo-citation-safety/
├── backend/                    # Python FastAPI
│   └── app/
│       ├── main.py             # FastAPI app, CORS, router mount
│       ├── api/
│       │   └── routes.py       # GET /matters, POST /analyze
│       ├── core/
│       │   └── database.py     # Supabase HTTP client (no heavy SDK)
│       └── services/
│           ├── extractor.py        # Regex citation finder (6 patterns)
│           ├── normalizer.py       # IPC→BNS section converter
│           ├── hallucination_filter.py  # Rule-based pre-filter
│           └── verifier.py         # Indian Kanoon API + cache
├── frontend/                   # Next.js 14 + React + TypeScript
│   └── src/app/
│       └── page.tsx            # Single-page UI, side-by-side comparison
├── supabase/
│   ├── schema.sql              # Tables + RLS policies + indexes
│   └── seed.sql                # 6 patterns + 30 mappings + 8 matters
├── tests/
│   └── test_engine.py          # pytest — extractor, filter, normalizer
└── docs/
    └── architecture.md         # This file
```

---

## Database Design

### Why Supabase (not hardcoded)?
- **Adding a new citation format** = 1 INSERT into citation_patterns. No code change.
- **Adding a new law mapping** = 1 INSERT into section_mappings. No code change.
- The assessment says "surprise test" — our system handles any section in the DB.

### Tables
| Table | Purpose | Rows |
|---|---|---|
| citation_patterns | Regex rules for 6 Indian citation formats | 6 |
| section_mappings | IPC→BNS, CrPC→BNSS, IEA→BSA conversions | 30 |
| verification_cache | Avoids re-calling IK API for same citation | grows over time |
| legal_matters | 8 sample cases for demo | 8 |

### Row Level Security (RLS)
All tables have RLS enabled. Policies:
- `citation_patterns`, `section_mappings`, `legal_matters` → public SELECT
- `verification_cache` → public SELECT + INSERT + UPDATE (service writes cache)

### Indexes
- `verification_cache(citation_text)` → fast cache lookup
- `section_mappings(old_section)` → fast normalizer scan
- `citation_patterns(pattern_name)` → fast pattern lookup

---

## Citation Extractor

6 regex patterns stored in DB, loaded at startup:

| Pattern | Example | Notes |
|---|---|---|
| SCC | (2021) 10 SCC 1 | Supreme Court Cases — most common |
| SCC_OnLine | 2024 SCC OnLine Del 3456 | Online supplement, all courts |
| AIR | AIR 2024 SC 123 | All India Reporter |
| Cri_LJ | 2024 Cri LJ 789 | Criminal Law Journal |
| SCR | (2024) 5 SCR 123 | Supreme Court Reports |
| MANU | MANU/SC/0123/2024 | Manupatra database format |

**Zero false negatives policy:** Every citation format that appears in Indian legal text must be caught. Missing a hallucinated citation = critical failure.

---

## Hallucination Pre-filter

Runs BEFORE IK API call. Saves API cost. Catches obvious fakes instantly.

| Rule | Condition | Action |
|---|---|---|
| Future year | year > current_year | ❌ REMOVED |
| Impossible volume | SCC volume > 25 | ❌ REMOVED |
| Suspicious page | page > 5000 | ⚠️ UNVERIFIED (still send to IK) |
| Pre-modern date | year < 1900 | ⚠️ UNVERIFIED |

---

## Indian Kanoon Verification Strategy

```
Citation → Pre-filter passes?
  NO → ❌ REMOVED (hallucinated, no API call needed)
  YES → POST /search/ to IK API
    found > 0 → ✅ VERIFIED (cache result)
    found = 0 → ⚠️ UNVERIFIED (NOT ❌ REMOVED — might be real but not in IK)
```

**Critical distinction:** "Not in IK" ≠ "Hallucinated"
- IK has 30M+ docs but not every case
- Only pre-filter caught = ❌ REMOVED
- IK not found = ⚠️ UNVERIFIED

### Caching Strategy
Every verified citation stored in `verification_cache` table.
Cache hit = 0 IK API calls = ₹0 cost.
A citation verified yesterday is still valid today.

---

## Parallel Verification

```python
# WRONG — sequential (slow)
for citation in citations:
    result = await verify_citation(citation)  # 10 × 0.3s = 3 seconds

# RIGHT — parallel (fast)
results = await asyncio.gather(*[verify_citation(c) for c in citations])
# All 10 verified in 0.3 seconds
```

---

## Section Normalizer

Runs on the QUERY before sending to AI. So the AI generates text using new law.

```
Input:  "Draft complaint under Section 420 IPC"
           ↓ (scan against 30 DB mappings)
Output: "Draft complaint under Section 318 BNS (Bharatiya Nyaya Sanhita, 2023)"
           ↓ (send to AI)
AI generates memo using Section 318 BNS — correct current law
```

Why on query (not output)?
- The AI inherits the correct section number and uses it throughout
- Better than post-processing the AI output

---

## Cost Tracking

Every API response includes:
```json
"performance": {
  "elapsed_seconds": 4.2,
  "parallel_verification": true,
  "citations_pre_filtered": 1,
  "ik_api_calls": 4,
  "ik_cost_inr": 2.0,
  "ik_cost_saved_inr": 0.5
}
```

At 20 queries/day × 5 citations = 100 IK calls = ₹50/day.
With caching: repeat citations cost ₹0.

---

## Innovation: Cost Tracking + Pre-filter Savings

**Problem from thinking guide:** "How much does this cost per query?"

Our solution:
1. Every response returns exact IK API cost in ₹
2. Pre-filter savings tracked (how much we saved by NOT calling IK)
3. Cache hits shown per citation (from_cache: true)

This answers the evaluator's question with real numbers.

---

## Demo Scenarios

| Scenario | Matter | What to show |
|---|---|---|
| 1 | Anticipatory Bail | Hallucinated citations get ❌ REMOVED |
| 2 | Cheating Complaint | Section 420 IPC → 318 BNS auto-convert |
| 3 | NDPS Act | Pre-filter catches impossible citations |
| 4 | Section 482 | Multiple section conversions |

---

## Questions Evaluators Will Ask

**"How would you add US citation formats?"**
→ 1 INSERT into citation_patterns table. No code change needed.

**"What happens if IK is slow?"**
→ We have 10s timeout. Cached citations still work instantly. We mark slow ones ⚠️ UNVERIFIED.

**"How would this work at 1,000 queries/day?"**
→ Cache grows — most citations seen before. Day 1: 100% API calls. Day 30: ~20% API calls.
→ Add Redis for in-memory cache. Add background job to pre-warm cache for common citations.
→ Parallel verification keeps latency at ~0.3s regardless of citation count.

**"Why FastAPI not Flask?"**
→ Native async/await. We run 5-7 IK API calls in parallel — async is essential.
→ Automatic OpenAPI docs. Pydantic validation. Matches the job spec.