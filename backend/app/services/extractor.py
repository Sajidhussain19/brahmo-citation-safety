import re

# These patterns are loaded from DB at startup
# Hardcoded here as fallback with same values
CITATION_PATTERNS = [
    ("SCC",       r'\((\d{4})\)\s+(\d{1,2})\s+SCC\s+(\d{1,5})'),
    ("SCC_OnLine",r'(\d{4})\s+SCC\s+OnLine\s+(SC|Del|Bom|Cal|Mad|All|Kar|Ker|Pat|Raj|MP|AP|Guj)\s+(\d{1,6})'),
    ("AIR",       r'AIR\s+(\d{4})\s+(SC|Del|Bom|Cal|Mad|All|Kar|Ker|Pat|Raj|MP|AP|Guj|NOC)\s+(\d{1,5})'),
    ("Cri_LJ",    r'[\(]?(\d{4})[\)]?\s+Cri\s+LJ\s+(\d{1,5})'),
    ("SCR",       r'\((\d{4})\)\s+(\d{1,2})\s+SCR\s+(\d{1,5})'),
    ("MANU",      r'MANU/(SC|DE|MH|KA|KE|WB|TN|AP|GJ|RJ|MP|UP)/\d{4}/\d{4,6}'),
]

def extract_citations(text: str) -> list:
    found = []
    seen = set()
    for pattern_name, pattern in CITATION_PATTERNS:
        for match in re.finditer(pattern, text):
            citation_text = match.group(0)
            if citation_text not in seen:
                seen.add(citation_text)
                found.append({
                    "citation": citation_text,
                    "pattern": pattern_name,
                    "start": match.start(),
                    "end": match.end()
                })
    return found