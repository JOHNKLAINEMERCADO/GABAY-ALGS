from __future__ import annotations

from pathlib import Path
import pdfplumber

HOSPITAL_KEYWORDS = ("HOSPITAL", "MEDICAL", "CENTER", "MEMORIAL", "SANITARIUM")
ADDRESS_KEYWORDS = ("ROAD", "RD.", "ST.", "STREET", "BRGY", "BARANGAY", "AVE", "HIGHWAY")
MALASAKIT_PROGRAMS = [
    ("Malasakit Center", "One-Stop Medical Financial Assistance"),
    ("DOH MAIFIP", "Medical Assistance to Indigent Patients"),
    ("DSWD AICS", "Assistance to Individuals in Crisis Situation"),
    ("PCSO MAP", "Medical Access Program"),
]


def _is_hospital_name(cell: str) -> bool:
    upper = cell.upper()
    return (
        len(cell) > 5
        and any(k in upper for k in HOSPITAL_KEYWORDS)
        and not any(a in upper for a in ADDRESS_KEYWORDS)
    )


def parse_malasakit(
    pdf_path: Path,
    region_filter: str | None = "BATANGAS",
) -> list[dict]:
    """Parse PCSO/DOH Malasakit Centers PDF into standardized records."""
    if not pdf_path.exists():
        print(f"[SKIP] Malasakit PDF not found: {pdf_path}")
        return []

    records = []
    seen_hospitals = set()
    region_upper = region_filter.upper() if region_filter else None
    last_hospital = None

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables() or []:
                for row in table:
                    cells = [str(c).replace("\n", " ").strip() for c in row if c]
                    if not cells:
                        continue

                    # Track the most recent hospital name across split rows
                    for c in cells:
                        if _is_hospital_name(c):
                            last_hospital = c
                            break

                    row_text = " | ".join(cells)
                    if region_upper and region_upper not in row_text.upper():
                        continue

                    if not last_hospital or last_hospital in seen_hospitals:
                        continue

                    seen_hospitals.add(last_hospital)
                    for program_tag, service_tag in MALASAKIT_PROGRAMS:
                        records.append({
                            "raw_name": last_hospital,
                            "program_tag": program_tag,
                            "service_tag": service_tag,
                            "hospital_level": None,
                            "source_file": pdf_path.name,
                        })

    print(f"[Malasakit] {pdf_path.name}: extracted {len(seen_hospitals)} hospitals")
    return records