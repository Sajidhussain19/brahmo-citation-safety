"""
BRAHMO Citation Safety Engine — Test Suite
Run: cd backend && python -m pytest tests/ -v
"""
import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.extractor import extract_citations
from app.services.hallucination_filter import check_hallucination

# ─────────────────────────────────────────
# CITATION EXTRACTOR TESTS
# ─────────────────────────────────────────

class TestCitationExtractor:

    def test_scc_basic(self):
        text = "The Court held in (2021) 10 SCC 1 that bail cannot be denied."
        results = extract_citations(text)
        assert len(results) == 1
        assert results[0]["citation"] == "(2021) 10 SCC 1"
        assert results[0]["pattern"] == "SCC"

    def test_scc_multiple(self):
        text = "See (2021) 10 SCC 1 and (2022) 10 SCC 51 and (2014) 8 SCC 273"
        results = extract_citations(text)
        citations = [r["citation"] for r in results]
        assert "(2021) 10 SCC 1" in citations
        assert "(2022) 10 SCC 51" in citations
        assert "(2014) 8 SCC 273" in citations
        assert len(results) == 3

    def test_air_pattern(self):
        text = "Decided in AIR 2024 SC 123 by the Supreme Court."
        results = extract_citations(text)
        assert len(results) == 1
        assert results[0]["citation"] == "AIR 2024 SC 123"
        assert results[0]["pattern"] == "AIR"

    def test_scc_online_pattern(self):
        text = "Recently in 2024 SCC OnLine Del 3456 the Delhi HC held..."
        results = extract_citations(text)
        assert len(results) == 1
        assert "2024 SCC OnLine Del 3456" in results[0]["citation"]

    def test_manu_pattern(self):
        text = "Available at MANU/SC/0123/2024 on Manupatra."
        results = extract_citations(text)
        assert len(results) == 1
        assert results[0]["pattern"] == "MANU"

    def test_no_duplicates(self):
        text = "(2021) 10 SCC 1 was cited. See also (2021) 10 SCC 1 again."
        results = extract_citations(text)
        assert len(results) == 1  # deduplication

    def test_sample_output_1_clean(self):
        """From Setup Guide: Output 1 — 5 citations, all real"""
        text = """
        In Siddharth v. State of UP (2021) 10 SCC 1, the Court laid down guidelines.
        In Satender Kumar Antil v. CBI (2022) 10 SCC 51, the Court classified offences.
        In Arnesh Kumar v. State of Bihar (2014) 8 SCC 273, the Court issued guidelines.
        In Sushila Aggarwal v. State (NCT of Delhi) (2020) 5 SCC 1, the Court clarified.
        The Delhi High Court in 2024 SCC OnLine Del 3456 granted anticipatory bail.
        """
        results = extract_citations(text)
        assert len(results) == 5

    def test_sample_output_2_hallucinations(self):
        """From Setup Guide: Output 2 — 6 citations total"""
        text = """
        Rajesh Sharma v. State of UP (2023) 4 SCC 789 held that economic offences.
        In Siddharth v. State of UP (2021) 10 SCC 1, the Court emphasized.
        AIR 2024 SC 567 reiterated personal liberty.
        In Satender Kumar Antil v. CBI (2022) 10 SCC 51, offences were classified.
        In Arnesh Kumar v. State of Bihar (2014) 8 SCC 273, the Court issued guidelines.
        In Sushila Aggarwal v. State (2020) 5 SCC 12 confirmed anticipatory bail.
        """
        results = extract_citations(text)
        assert len(results) == 6

    def test_empty_text(self):
        results = extract_citations("")
        assert results == []

    def test_no_citations(self):
        text = "This is a general legal discussion without any citations."
        results = extract_citations(text)
        assert results == []


# ─────────────────────────────────────────
# HALLUCINATION FILTER TESTS
# ─────────────────────────────────────────

class TestHallucinationFilter:

    def test_future_year_caught(self):
        result = check_hallucination("(2028) 3 SCC 45", "SCC")
        assert result["hallucinated"] == True
        assert "future" in result["reason"].lower() or "2028" in result["reason"]

    def test_impossible_volume_caught(self):
        result = check_hallucination("(2024) 47 SCC 123", "SCC")
        assert result["hallucinated"] == True
        assert "47" in result["reason"]

    def test_valid_citation_passes(self):
        result = check_hallucination("(2021) 10 SCC 1", "SCC")
        assert result["hallucinated"] == False

    def test_valid_old_citation_passes(self):
        result = check_hallucination("(2014) 8 SCC 273", "SCC")
        assert result["hallucinated"] == False

    def test_air_future_year(self):
        result = check_hallucination("AIR 2030 SC 123", "AIR")
        assert result["hallucinated"] == True

    def test_air_valid(self):
        result = check_hallucination("AIR 2024 SC 123", "AIR")
        assert result["hallucinated"] == False

    def test_suspicious_page(self):
        result = check_hallucination("(2024) 5 SCC 9999", "SCC")
        assert result.get("suspicious") == True
        assert result["hallucinated"] == False  # suspicious but not removed

    def test_current_year_passes(self):
        from datetime import datetime
        current_year = datetime.now().year
        citation = f"({current_year}) 5 SCC 100"
        result = check_hallucination(citation, "SCC")
        assert result["hallucinated"] == False


# ─────────────────────────────────────────
# NORMALIZER TESTS (sync wrapper)
# ─────────────────────────────────────────

import asyncio

class TestNormalizer:

    def run(self, coro):
        return asyncio.run(coro)

    def get_mappings(self):
        return [
            {"old_section": "Section 420 IPC", "new_section": "Section 318 BNS", "old_act": "IPC", "new_act": "BNS"},
            {"old_section": "Section 302 IPC", "new_section": "Section 101 BNS", "old_act": "IPC", "new_act": "BNS"},
            {"old_section": "Section 406 IPC", "new_section": "Section 316 BNS", "old_act": "IPC", "new_act": "BNS"},
            {"old_section": "Section 120B IPC","new_section": "Section 61 BNS",  "old_act": "IPC", "new_act": "BNS"},
            {"old_section": "Section 34 IPC",  "new_section": "Section 3(5) BNS","old_act": "IPC", "new_act": "BNS"},
            {"old_section": "Section 438 CrPC","new_section": "Section 482 BNSS","old_act": "CrPC","new_act": "BNSS"},
        ]

    def test_section_420_converted(self):
        from app.services.normalizer import normalize_sections
        text = "Draft complaint for cheating under Section 420 IPC"
        result = self.run(normalize_sections(text, self.get_mappings()))
        assert "318 BNS" in result["normalized_text"]
        assert len(result["changes"]) == 1
        assert result["changes"][0]["old"] == "Section 420 IPC"
        assert result["changes"][0]["new"] == "Section 318 BNS"

    def test_multiple_sections_converted(self):
        from app.services.normalizer import normalize_sections
        text = "Section 420 IPC, Section 406 IPC, Section 120B IPC and Section 34 IPC"
        result = self.run(normalize_sections(text, self.get_mappings()))
        assert "318 BNS" in result["normalized_text"]
        assert "316 BNS" in result["normalized_text"]
        assert "61 BNS" in result["normalized_text"]
        assert "3(5) BNS" in result["normalized_text"]
        assert len(result["changes"]) == 4
   

    def test_no_old_sections_no_changes(self):
        from app.services.normalizer import normalize_sections
        text = "Discuss Section 318 BNS and Section 482 BNSS"
        result = self.run(normalize_sections(text, self.get_mappings()))
        assert len(result["changes"]) == 0

    def test_crpc_section_converted(self):
        from app.services.normalizer import normalize_sections
        text = "Application filed under Section 438 CrPC"
        result = self.run(normalize_sections(text, self.get_mappings()))
        assert "482 BNSS" in result["normalized_text"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])