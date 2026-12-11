from __future__ import annotations

import json
from pathlib import Path

CORPUS_PATH = Path("data/ph_programs_corpus.json")

# Explicit mapping for the 21 programs (IDs not listed default to None)
PROGRAM_TAG_BY_ID: dict[int, str] = {
    10: "PhilHealth Z-Benefits",  # Tertiary & Specialty Hospital Care
    13: "PhilHealth Inpatient",   # Point-of-Care (POC) Hospital-Sponsored PhilHealth
    15: "PhilHealth YAKAP",       # PhilHealth YAKAP (Primary Care)
    16: "PhilHealth Inpatient",   # PhilHealth Inpatient Case Rates & NBB
    17: "PhilHealth Outpatient",  # PhilHealth Outpatient Packages
    18: "PhilHealth Z-Benefits",  # PhilHealth Z Benefits
    19: "Malasakit Center",       # DOH MAIFIP & Malasakit Center
    20: "DSWD AICS",              # DSWD AICS & PCSO MAP
}


def main() -> None:
    with CORPUS_PATH.open("r", encoding="utf-8") as f:
        programs = json.load(f)

    for prog in programs:
        tag = PROGRAM_TAG_BY_ID.get(prog["id"])
        prog["facility_program_tag"] = tag
        prog["has_facility_list"] = tag is not None
        print(f"[{prog['id']:>2}] {prog['name']:<55} -> {tag}")

    with CORPUS_PATH.open("w", encoding="utf-8") as f:
        json.dump(programs, f, indent=2, ensure_ascii=False)

    print(f"\nUpdated {len(programs)} programs in {CORPUS_PATH}")


if __name__ == "__main__":
    main()