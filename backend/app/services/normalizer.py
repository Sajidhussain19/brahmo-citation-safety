import re

# Maps act codes to full names for display
ACT_FULL_NAMES = {
    "BNS": "Bharatiya Nyaya Sanhita, 2023",
    "BNSS": "Bharatiya Nagarik Suraksha Sanhita, 2023",
    "BSA": "Bharatiya Sakshya Adhiniyam, 2023",
}

async def normalize_sections(text: str, mappings: list) -> dict:
    normalized_text = text
    changes = []

    for mapping in mappings:
        old = mapping["old_section"]   # e.g. "Section 420 IPC"
        new = mapping["new_section"]   # e.g. "Section 318 BNS"
        old_act = mapping["old_act"]
        new_act = mapping["new_act"]

        parts = old.split()
        if len(parts) < 3:
            continue

        section_num = re.escape(parts[1])
        act_code = parts[-1]  # IPC / CrPC / IEA

        # Flexible pattern — matches "Section 420 IPC" and "Section 420 of the IPC" etc.
        pattern = rf'Section\s+{section_num}\s+(?:of\s+the\s+)?{act_code}'

        if re.search(pattern, normalized_text, re.IGNORECASE):
            # Get full act name for display
            new_act_code = new.split()[-1]  # BNS / BNSS / BSA
            full_act_name = ACT_FULL_NAMES.get(new_act_code, new_act)

            # Replace with very explicit new section reference
            replacement = f"{new} ({full_act_name})"
            normalized_text = re.sub(
                pattern,
                replacement,
                normalized_text,
                flags=re.IGNORECASE
            )
            changes.append({
                "old": old,
                "new": new,
                "old_act": old_act,
                "new_act": full_act_name
            })

    return {
        "normalized_text": normalized_text,
        "changes": changes
    }