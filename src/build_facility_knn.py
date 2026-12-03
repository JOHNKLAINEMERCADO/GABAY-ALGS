import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.neighbors import NearestNeighbors

DATA_PATH = Path("data/clean_ph_facilities.csv")
OUT_PATH = Path("models/facility_knn.joblib")

def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA_PATH).dropna(subset=["lat", "lon"]).reset_index(drop=True)

    # Convert degrees to radians for Haversine distance
    coords_rad = np.radians(df[["lat", "lon"]].to_numpy())

    knn = NearestNeighbors(metric="haversine", algorithm="ball_tree")
    knn.fit(coords_rad)

    joblib.dump({"model": knn, "data": df}, OUT_PATH)
    print(f"Fitted Haversine KNN on {len(df)} facilities -> {OUT_PATH}")

if __name__ == "__main__":
    main()