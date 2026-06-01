import os
import httpx
from app.core.database import fetch_cached_citation, save_citation_cache

IK_API_KEY = os.getenv("INDIAN_KANOON_API_KEY")
IK_BASE_URL = "https://api.indiankanoon.org"

def parse_found(found_value) -> int:
    if found_value is None:
        return 0
    if isinstance(found_value, int):
        return found_value
    if isinstance(found_value, str):
        if "of" in found_value:
            try:
                return int(found_value.split("of")[-1].strip())
            except:
                return 0
        try:
            return int(found_value.strip())
        except:
            return 0
    return 0

def extract_doc_id(doc: dict) -> str:
    # IK API uses different field names — try all possibilities
    for field in ["tid", "docid", "id", "doc_id"]:
        if field in doc:
            return str(doc[field])
    return "unknown"

def extract_case_name(doc: dict) -> str:
    for field in ["title", "headline", "docsource", "name"]:
        if field in doc and doc[field]:
            return str(doc[field])
    return ""

async def verify_citation(citation: str) -> dict:
    # Check cache first
    cached = await fetch_cached_citation(citation)
    if cached:
        return {
            "citation": citation,
            "status": cached["status"],
            "case_name": cached["case_name"],
            "ik_doc_id": cached["ik_doc_id"],
            "from_cache": True
        }

    if not IK_API_KEY:
        return {"citation": citation, "status": "UNVERIFIED", "reason": "No IK API key"}

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            res = await client.post(
                f"{IK_BASE_URL}/search/",
                data={"formInput": citation},
                headers={"Authorization": f"Token {IK_API_KEY}"}
            )
            data = res.json()

            # Debug — shows exact keys IK returns
            if data.get("docs"):
                print(f"DEBUG IK doc keys: {list(data['docs'][0].keys())}")
            else:
                print(f"DEBUG IK no docs for: {citation}")

            found = parse_found(data.get("found", 0))

            if found > 0 and data.get("docs"):
                doc = data["docs"][0]
                doc_id = extract_doc_id(doc)
                case_name = extract_case_name(doc)
                await save_citation_cache(citation, "VERIFIED", doc_id, case_name)
                return {
                    "citation": citation,
                    "status": "VERIFIED",
                    "case_name": case_name,
                    "ik_doc_id": doc_id,
                    "from_cache": False
                }
            else:
                await save_citation_cache(citation, "NOT_FOUND")
                return {
                    "citation": citation,
                    "status": "NOT_FOUND",
                    "from_cache": False
                }

    except Exception as e:
        print(f"DEBUG ERROR for {citation}: {str(e)}")
        return {"citation": citation, "status": "UNVERIFIED", "reason": str(e)}