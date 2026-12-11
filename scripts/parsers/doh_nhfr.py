from __future__ import annotations
import re
from pathlib import Path
import pandas as pd

LEVEL_PATTERN = re.compile(
    r"\b(LEVEL\s*[123]|INFIRMARY|PRIMARY\s*CARE)\b", re.IGNORECASE
)


def _find_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    lower_map = {c.lower().strip(): c for c in df.columns}
    for cand in candidates:
        for col_lower, col_orig in lower_map.items():
            if cand in col_lower:
                return col_orig
    return None


def parse_doh_nhfr(
    file_path: Path,
    region_filter: str = "BATANGAS",
) -> list[dict]:
    """Parse DOH NHFR CSV/Excel export into standardized records."""
    if not file_path.exists():
        print(f"[SKIP] DOH NHFR file not found: {file_path}")
        return []

    if file_path.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(file_path)
    else:
        df = pd.read_csv(file_path, low_memory=False)

    # Filter rows mentioning the target province/city anywhere in the row
    mask = df.astype(str).apply(
        lambda row: region_filter.upper() in " ".join(row).upper(), axis=1
    )
    filtered = df[mask]

    name_col = _find_column(filtered, ["facility name", "health facility", "name"])
    cap_col = _find_column(filtered, ["service capability", "hospital level", "type"])

    if not name_col:
        print(f"[WARN] Could not detect facility name column in {file_path.name}")
        return []

    records = []
    for _, row in filtered.iterrows():
        raw_name = str(row[name_col]).strip()
        if not raw_name or raw_name.lower() == "nan":
            continue

        capability = str(row[cap_col]).strip() if cap_col and pd.notna(row[cap_col]) else ""
        level_match = LEVEL_PATTERN.search(capability)
        hospital_level = level_match.group(1).title() if level_match else None

        records.append({
            "raw_name": raw_name,
            "program_tag": "DOH Licensed",
            "service_tag": capability if capability else "Licensed Health Facility",
            "hospital_level": hospital_level,
            "source_file": file_path.name,
        })

    print(f"[DOH NHFR] {file_path.name}: extracted {len(records)} rows")
    return records