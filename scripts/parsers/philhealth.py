from __future__ import annotations

import re
from pathlib import Path
import pdfplumber

LEVEL_PATTERN = re.compile(
    r"\b(?:LEVEL\s*(III|II|I|[123])|L([123])|INFIRMARY|PRIMARY\s*CARE)\b",
    re.IGNORECASE,
)
ROMAN_TO_NUM = {"I": "1", "II": "2", "III": "3"}

SKIP_EXACT = {
    "BATANGAS",
    "BATANGAS CITY",
    "REGION IV-A",
    "CALABARZON",
    "LEVEL 1",
    "LEVEL 2",
    "LEVEL 3",
    "LEVEL I",
    "LEVEL II",
    "LEVEL III",
    "INFIRMARY",
    "GOVERNMENT",
    "PRIVATE",
}


def _extract_level(text: str) -> str | None:
    match = LEVEL_PATTERN.search(text)
    if not match:
        return None
    raw = match.group(0).upper()
    if "INFIRMARY" in raw:
        return "Infirmary"
    if "PRIMARY" in raw:
        return "Primary Care"
    num = match.group(1) or match.group(2)
    num = ROMAN_TO_NUM.get(num.upper(), num)
    return f"Level {num}"


def parse_philhealth(
    pdf_sources: list[tuple[str, str, Path]],
    region_filter: str | None = "BATANGAS",
) -> list[dict]:
    """Parse PhilHealth accredited/contracted PDFs into standardized records."""
    records = []
    region_upper = region_filter.upper() if region_filter else None

    for program_tag, service_tag, pdf_path in pdf_sources:
        if not pdf_path.exists():
            print(f"[SKIP] PhilHealth PDF not found: {pdf_path}")
            continue

        count = 0
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                for table in page.extract_tables() or []:
                    for row in table:
                        cells = [str(c).replace("\n", " ").strip() for c in row if c]
                        row_text = " | ".join(cells)
                        if region_upper and region_upper not in row_text.upper():
                            continue

                        candidates = [
                            c for c in cells
                            if len(c) > 4
                            and not c.replace("-", "").replace("/", "").isdigit()
                            and c.upper() not in SKIP_EXACT
                            and not LEVEL_PATTERN.fullmatch(c.strip())
                        ]
                        if not candidates:
                            continue

                        records.append({
                            "raw_name": candidates[0],
                            "program_tag": program_tag,
                            "service_tag": service_tag,
                            "hospital_level": _extract_level(row_text),
                            "source_file": pdf_path.name,
                        })
                        count += 1

        print(f"[PhilHealth] {pdf_path.name}: extracted {count} rows")

    return records