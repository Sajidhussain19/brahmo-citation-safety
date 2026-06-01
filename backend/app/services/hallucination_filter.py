import re
from datetime import datetime

CURRENT_YEAR = datetime.now().year

def check_hallucination(citation: str, pattern_name: str) -> dict:

    if pattern_name == "SCC":
        match = re.search(r'\((\d{4})\)\s+(\d{1,2})\s+SCC\s+(\d{1,5})', citation)
        if match:
            year = int(match.group(1))    # ← convert to int
            volume = int(match.group(2))  # ← convert to int
            page = int(match.group(3))    # ← convert to int

            if year > CURRENT_YEAR:
                return {"hallucinated": True, "reason": f"Future year {year}"}
            if volume > 25:
                return {"hallucinated": True, "reason": f"Impossible SCC volume {volume}"}
            if page > 5000:
                return {"hallucinated": False, "suspicious": True, "reason": f"Suspicious page {page}"}
            if year < 1950:
                return {"hallucinated": False, "suspicious": True, "reason": f"Pre-modern year {year}"}

    if pattern_name == "AIR":
        match = re.search(r'AIR\s+(\d{4})', citation)
        if match:
            year = int(match.group(1))
            if year > CURRENT_YEAR:
                return {"hallucinated": True, "reason": f"Future year {year}"}

    if pattern_name == "SCR":
        match = re.search(r'\((\d{4})\)', citation)
        if match:
            year = int(match.group(1))
            if year > CURRENT_YEAR:
                return {"hallucinated": True, "reason": f"Future year {year}"}

    return {"hallucinated": False, "suspicious": False, "reason": None}