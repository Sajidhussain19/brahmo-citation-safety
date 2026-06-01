import os
import httpx

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY")

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json"
}

async def fetch_all(table: str):
    url = f"{SUPABASE_URL}/rest/v1/{table}?select=*"
    async with httpx.AsyncClient() as client:
        res = await client.get(url, headers=HEADERS)
        return res.json()

async def fetch_cached_citation(citation_text: str):
    url = f"{SUPABASE_URL}/rest/v1/verification_cache?citation_text=eq.{citation_text}&select=*"
    async with httpx.AsyncClient() as client:
        res = await client.get(url, headers=HEADERS)
        data = res.json()
        return data[0] if data else None

async def save_citation_cache(citation_text: str, status: str, ik_doc_id: str = None, case_name: str = None):
    url = f"{SUPABASE_URL}/rest/v1/verification_cache"
    payload = {
        "citation_text": citation_text,
        "status": status,
        "ik_doc_id": ik_doc_id,
        "case_name": case_name
    }
    upsert_headers = {**HEADERS, "Prefer": "resolution=merge-duplicates"}
    async with httpx.AsyncClient() as client:
        await client.post(url, json=payload, headers=upsert_headers)