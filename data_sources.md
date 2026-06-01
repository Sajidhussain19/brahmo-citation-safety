# Data Sources

## Citation Patterns
- **Source:** Manual research based on Indian Law Reports style guide
- **Reference:** Supreme Court Rules 2013, High Court Rules
- **Covers:** SCC, SCC OnLine, AIR, Cri LJ, SCR, MANU formats
- **Stored in:** Supabase `citation_patterns` table (6 rows)

## Section Mappings (IPC→BNS, CrPC→BNSS, IEA→BSA)
- **Source:** Ministry of Law & Justice, Government of India
- **Reference:** https://legalaffairs.gov.in
- **Gazette Notification:** The Bharatiya Nyaya Sanhita, 2023 (Act 45 of 2023)
- **Effective date:** July 1, 2024
- **Covers:** 30 mappings — IPC→BNS (21), CrPC→BNSS (8), IEA→BSA (1)
- **Stored in:** Supabase `section_mappings` table (30 rows)

## Case Verification
- **Source:** Indian Kanoon API (https://api.indiankanoon.org)
- **Coverage:** 30M+ Indian court documents — Supreme Court, High Courts, Tribunals
- **Method:** POST /search/ with citation as formInput
- **Cost:** ~₹0.5 per search call

## Legal Matters (Sample Cases)
- **Source:** Manually curated representative Indian legal matters
- **Covers:** Criminal (4), Corporate (2), Property (1), Family (1)
- **Stored in:** Supabase `legal_matters` table (8 rows)

## Verification Cache
- **Source:** Generated at runtime from IK API responses
- **Purpose:** Avoids repeat API calls for same citation
- **Stored in:** Supabase `verification_cache` table (grows over time)