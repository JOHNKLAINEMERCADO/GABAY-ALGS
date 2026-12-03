import pandas as pd
from pathlib import Path

RAW_PATH = Path("data/raw/philippines_healthsites.csv")
OUT_PATH = Path("data/clean_ph_facilities.csv")

# Set to True to keep only Batangas City / nearby Batangas facilities for the app
FILTER_BATANGAS = True

# Approximate bounding box for Batangas City & immediate surroundings
BATANGAS_BOUNDS = {
    "lat_min": 13.60,
    "lat_max": 13.90,
    "lon_min": 120.95,
    "lon_max": 121.20,
}

def main():
    df = pd.read_csv(RAW_PATH, low_memory=False)

    # 1. Select and rename your exact columns (Note: X = longitude, Y = latitude)
    col_map = {
        "#loc +name": "name",
        "#loc+amenity": "amenity",
        "Y": "lat",
        "X": "lon",
    }

    missing = [c for c in col_map if c not in df.columns]
    if missing:
        raise ValueError(f"Missing expected columns in CSV: {missing}\nFound: {list(df.columns)}")

    clean_df = df[list(col_map.keys())].rename(columns=col_map).copy()

    # 2. Convert coordinates to numeric (automatically drops any leftover HXL tag rows)
    clean_df["lat"] = pd.to_numeric(clean_df["lat"], errors="coerce")
    clean_df["lon"] = pd.to_numeric(clean_df["lon"], errors="coerce")
    clean_df = clean_df.dropna(subset=["lat", "lon"])

    # 3. Filter out invalid coordinates outside the Philippines
    clean_df = clean_df[
        clean_df["lat"].between(4.5, 21.5) & clean_df["lon"].between(116.0, 127.0)
    ]

    # 4. Clean text fields
    clean_df["name"] = clean_df["name"].astype(str).str.strip()
    clean_df["amenity"] = clean_df["amenity"].astype(str).str.strip().str.lower()

    # Drop rows with missing/placeholder names
    clean_df = clean_df[~clean_df["name"].isin(["", "nan", "None", "null"])]
    clean_df["amenity"] = clean_df["amenity"].replace({"nan": "unknown", "": "unknown"})

    # 5. Optional: Filter to Batangas City area
    if FILTER_BATANGAS:
        clean_df = clean_df[
            clean_df["lat"].between(BATANGAS_BOUNDS["lat_min"], BATANGAS_BOUNDS["lat_max"])
            & clean_df["lon"].between(BATANGAS_BOUNDS["lon_min"], BATANGAS_BOUNDS["lon_max"])
        ]
        clean_df["address"] = "Batangas City, Batangas"
    else:
        clean_df["address"] = "Philippines"

    # 6. Remove exact duplicates and save
    clean_df = clean_df.drop_duplicates(subset=["name", "lat", "lon"]).reset_index(drop=True)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(OUT_PATH, index=False)

    print(f"Cleaned {len(clean_df)} facilities -> {OUT_PATH}")
    print("\nAmenity breakdown:")
    print(clean_df["amenity"].value_counts().head(10))

if __name__ == "__main__":
    main()