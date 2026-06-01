from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.core.database import fetch_all
from app.services.extractor import extract_citations
from app.services.normalizer import normalize_sections
from app.services.hallucination_filter import check_hallucination
from app.services.verifier import verify_citation
import asyncio
import os
import time
from openai import AsyncOpenAI

router = APIRouter()

class QueryRequest(BaseModel):
    matter_id: int = Field(..., gt=0)
    query: str = Field(..., min_length=5, max_length=2000)

@router.get("/matters")
async def get_matters():
    try:
        return await fetch_all("legal_matters")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health():
    return {"status": "ok", "service": "BRAHMO Citation Safety Engine"}

@router.post("/analyze")
async def analyze(request: QueryRequest):
    start_time = time.time()
    client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    # ── Step 1: Load mappings from DB (not hardcoded!)
    mappings = await fetch_all("section_mappings")

    # ── Step 2: Normalize old law sections → new (IPC→BNS etc.)
    normalized = await normalize_sections(request.query, mappings)
    normalized_query = normalized["normalized_text"]

    # ── Step 3: Generate BOTH responses in parallel (saves time)
    system_prompt = """You are a senior Indian legal AI assistant. 
Generate a detailed legal memorandum with 4-6 case citations in proper Indian format.
Use formats like: (2021) 10 SCC 1, AIR 2024 SC 123, 2024 SCC OnLine Del 456.
Be specific with citation details. Write professionally."""

    generic_task = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": request.query}  # original query
        ],
        max_tokens=900
    )
    brahmo_task = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": normalized_query}  # normalized query
        ],
        max_tokens=900
    )

    # Run both AI calls in parallel
    generic_response, brahmo_response = await asyncio.gather(generic_task, brahmo_task)
    generic_text = generic_response.choices[0].message.content
    ai_text = brahmo_response.choices[0].message.content

    # ── Step 4: Extract citations from BRAHMO response
    citations_raw = extract_citations(ai_text)

    # ── Step 5: Parallel verification (not sequential!)
    # This is the key performance improvement — all citations verified simultaneously
    async def process_citation(c: dict) -> dict:
        hal = check_hallucination(c["citation"], c["pattern"])
        if hal.get("hallucinated"):
            return {
                "citation": c["citation"],
                "pattern": c["pattern"],
                "status": "REMOVED",
                "reason": f"Pre-filter: {hal['reason']}",
                "pre_filtered": True,
                "ik_cost": 0.0
            }
        # Not pre-filtered → send to IK API
        result = await verify_citation(c["citation"])
        ik_cost = 0.0 if result.get("from_cache") else 0.5  # ₹0.5 per IK search
        if result["status"] == "VERIFIED":
            return {**result, "pattern": c["pattern"], "status": "VERIFIED", "ik_cost": ik_cost, "pre_filtered": False}
        elif result["status"] == "NOT_FOUND":
            # NOT in IK but pre-filter didn't catch it → UNVERIFIED (might be real)
            return {**result, "pattern": c["pattern"], "status": "UNVERIFIED", "ik_cost": ik_cost, "pre_filtered": False}
        else:
            return {**result, "pattern": c["pattern"], "status": "UNVERIFIED", "ik_cost": ik_cost, "pre_filtered": False}

    # All citations verified in PARALLEL
    results = await asyncio.gather(*[process_citation(c) for c in citations_raw])
    results = list(results)

    # ── Step 6: Annotate the text
    annotated_text = ai_text
    for r in results:
        citation = r["citation"]
        if r["status"] == "VERIFIED":
            annotated_text = annotated_text.replace(citation, f"{citation} ✅")
        elif r["status"] == "REMOVED":
            annotated_text = annotated_text.replace(citation, f"~~{citation}~~ ❌")
        else:
            annotated_text = annotated_text.replace(citation, f"{citation} ⚠️")

    # ── Step 7: Cost tracking
    total_ik_cost = sum(r.get("ik_cost", 0) for r in results)
    pre_filtered_count = sum(1 for r in results if r.get("pre_filtered"))
    api_saved = pre_filtered_count * 0.5  # money saved by pre-filter

    # ── Summary
    verified = len([r for r in results if r["status"] == "VERIFIED"])
    removed = len([r for r in results if r["status"] == "REMOVED"])
    unverified = len([r for r in results if r["status"] == "UNVERIFIED"])
    elapsed = round(time.time() - start_time, 2)

    return {
        "generic_text": generic_text,
        "annotated_text": annotated_text,
        "section_changes": normalized["changes"],
        "citations": results,
        "summary": {
            "total": len(results),
            "verified": verified,
            "removed": removed,
            "unverified": unverified
        },
        "performance": {
            "elapsed_seconds": elapsed,
            "parallel_verification": True,
            "citations_pre_filtered": pre_filtered_count,
            "ik_api_calls": len(results) - pre_filtered_count,
            "ik_cost_inr": round(total_ik_cost, 2),
            "ik_cost_saved_inr": round(api_saved, 2)
        }
    }