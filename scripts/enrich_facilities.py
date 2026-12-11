from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process, utils

from parsers.doh_nhfr import parse_doh_nhfr
from parsers.malasakit import parse_malasakit
from parsers.philhealth import parse_philhealth

# --- CONFIGURATION ---
DATA_DIR = Path("data")
HEALTHSITES_CSV = DATA_DIR / "clean_ph_facilities.csv"
OUTPUT_JSON = DATA_DIR / "batangas_facilities_enriched.json"
OUTPUT_CSV = DATA_DIR / "batangas_facilities_enriched.csv"
UNMATCHED_LOG = DATA_DIR / "unmatched_facilities.csv"

# Use "BATANGAS CITY" if you want to cut down unmatched rows from other municipalities
REGION_FILTER = "BATANGAS"
MATCH_THRESHOLD = 85

LEVEL_RANK = {
    "Primary Care": 1,
    "Infirmary": 2,
    "Level 1": 3,
    "Level 2": 4,
    "Level 3": 5,
}

# (program_tag, service_tag, pdf_path)
PHILHEALTH_SOURCES = [
    ("PhilHealth Inpatient", "Inpatient Confinement", DATA_DIR / "HOSP_093026.pdf"),
    ("PhilHealth YAKAP", "Primary Care / Consultations", DATA_DIR / "YAKAP.pdf"),
    ("PhilHealth GAMOT", "Outpatient Medicines", DATA_DIR / "GAMOT.pdf"),
    ("PhilHealth Outpatient", "Hemodialysis", DATA_DIR / "FDC.pdf"),
    ("PhilHealth Outpatient", "Maternity & Birthing", DATA_DIR / "MCP.pdf"),
    ("PhilHealth Outpatient", "TB-DOTS", DATA_DIR / "TBDOTS.pdf"),
    ("PhilHealth Z-Benefits", "Catastrophic / Z-Benefit Care", DATA_DIR / "20260930_ContractedZBen.pdf"),
]

DOH_NHFR_FILE = DATA_DIR / "doh_nhfr.csv"
MALASAKIT_PDF = DATA_DIR / "PCSO_Malasakit_Centers_asof20221102.pdf"


def normalize_name(text: str) -> str:
    """Standardize facility names for fuzzy matching."""
    if not isinstance(text, str):
        return ""
    s = f" {utils.default_process(text) or ''} "
    replacements = {
        " med ctr ": " medical center ",
        " gen hosp ": " general hospital ",
        " hosp ": " hospital ",
        " batmc ": " batangas medical center ",
        " st ": " saint ",
        " inc ": " ",
        " corp ": " ",
    }
    for old, new in replacements.items():
        s = s.replace(old, new)
    return re.sub(r"\s+", " ", s).strip()


def main():
    if not HEALTHSITES_CSV.exists():
        raise FileNotFoundError(f"Healthsites CSV not found: {HEALTHSITES_CSV}")

    # Stage 1: Collect standardized records from all parsers
    all_records = []
    all_records.extend(parse_philhealth(PHILHEALTH_SOURCES, REGION_FILTER))
    all_records.extend(parse_doh_nhfr(DOH_NHFR_FILE, REGION_FILTER))
    all_records.extend(parse_malasakit(MALASAKIT_PDF, REGION_FILTER))

    print(f"\nTotal standardized records collected: {len(all_records)}")

    # Stage 2: Load Healthsites and run fuzzy matching
    df = pd.read_csv(HEALTHSITES_CSV)
    name_col = "name" if "name" in df.columns else "Name"
    df["_norm_name"] = df[name_col].fillna("").apply(normalize_name)

    df["hospital_level"] = None
    programs_map = {idx: set() for idx in df.index}
    services_map = {idx: set() for idx in df.index}
    unmatched = []

    hs_choices = {idx: norm for idx, norm in df["_norm_name"].items() if norm}

    for rec in all_records:
        norm_target = normalize_name(rec["raw_name"])
        if not norm_target:
            continue

        match = process.extractOne(
            norm_target,
            hs_choices,
            scorer=fuzz.token_sort_ratio,
            score_cutoff=MATCH_THRESHOLD,
        )

        if match:
            _, score, idx = match
            if rec["program_tag"]:
                programs_map[idx].add(rec["program_tag"])
            if rec["service_tag"]:
                services_map[idx].add(rec["service_tag"])

            new_lvl = rec["hospital_level"]
            cur_lvl = df.at[idx, "hospital_level"]
            if new_lvl and (
                pd.isna(cur_lvl)
                or LEVEL_RANK.get(new_lvl, 0) > LEVEL_RANK.get(cur_lvl, 0)
            ):
                df.at[idx, "hospital_level"] = new_lvl
        else:
            unmatched.append({
                "source_file": rec["source_file"],
                "raw_name": rec["raw_name"],
                "program_tag": rec["program_tag"],
                "service_tag": rec["service_tag"],
                "hospital_level": rec["hospital_level"],
            })

    # Attach sorted arrays
    df["supported_programs"] = [sorted(programs_map[idx]) for idx in df.index]
    df["accredited_services"] = [sorted(services_map[idx]) for idx in df.index]
    df = df.drop(columns=["_norm_name"])

    # Export enriched dataset
    df.to_csv(OUTPUT_CSV, index=False)
    df.to_json(OUTPUT_JSON, orient="records", indent=2)
    print(f"Saved enriched facilities -> {OUTPUT_JSON} ({len(df)} rows)")

    if unmatched:
        pd.DataFrame(unmatched).drop_duplicates().to_csv(UNMATCHED_LOG, index=False)
        print(f"Saved {len(unmatched)} unmatched records -> {UNMATCHED_LOG}")


if __name__ == "__main__":
    main()