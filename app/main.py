import json
import joblib
import numpy as np
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sentence_transformers import SentenceTransformer

from app.schemas import (
    AskRequest, AskResponse, ProgramMatch,
    FacilityRequest, FacilityResponse, FacilityItem,
)

EARTH_RADIUS_KM = 6371.0088
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

state = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load Ask GABAY assets
    with open(Path("data/ph_programs_corpus.json"), "r", encoding="utf-8") as f:
        state["programs"] = json.load(f)
    state["embeddings"] = np.load("models/program_embeddings.npy")
    state["sbert"] = SentenceTransformer(MODEL_NAME)

    # Load Facility KNN assets
    knn_bundle = joblib.load("models/facility_knn.joblib")
    state["knn"] = knn_bundle["model"]
    state["facilities_df"] = knn_bundle["data"]
    yield
    state.clear()

app = FastAPI(title="GABAY AI Engine", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten to specific domains in production
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/v1/guide/ask", response_model=AskResponse)
def ask_gabay(req: AskRequest):
    programs = state["programs"]
    embeddings = state["embeddings"]

    # Stage 1: Respect Flutter's deterministic if/else filter if provided
    if req.eligible_program_ids is not None:
        valid_indices = [
            i for i, p in enumerate(programs) if p["id"] in req.eligible_program_ids
        ]
    else:
        valid_indices = list(range(len(programs)))

    if not valid_indices:
        fallback = (
            "No programs match your current eligibility profile. Please visit Batangas City CSWDO or the Malasakit Center for a direct assessment."
            if req.lang == "en"
            else "Walang programang tugma sa iyong kasalukuyang kwalipikasyon. Maaari kang bumisita sa Batangas City CSWDO o Malasakit Center para sa direktang assessment."
        )
        return AskResponse(reply=fallback, matches=[])

    # Stage 2: Semantic Ranking only on eligible programs
    query_vec = state["sbert"].encode([req.query], normalize_embeddings=True)[0]
    subset_embeddings = embeddings[valid_indices]
    scores = np.dot(subset_embeddings, query_vec)

    ranked_pos = np.argsort(scores)[::-1][: req.top_k]
    top_indices = [valid_indices[pos] for pos in ranked_pos]
    top_scores = [float(scores[pos]) for pos in ranked_pos]

    if top_scores[0] < 0.35:
        fallback = (
            "I couldn't find a matching program for that question. Try asking about hospital bills, medicines, or PhilHealth."
            if req.lang == "en"
            else "Paumanhin, wala akong nahanap na tugmang programa. Subukang magtanong tungkol sa bayarin sa ospital, gamot, o PhilHealth."
        )
        return AskResponse(reply=fallback, matches=[])

    matches = [
        ProgramMatch(
            id=programs[idx]["id"],
            name=programs[idx]["name"],
            score=round(score, 4),
            summary=programs[idx]["summary"][req.lang],
            required_documents=programs[idx]["required_documents"][req.lang],
            office_name=programs[idx]["office_name"],
            has_facility_list=programs[idx].get("has_facility_list", False),
            facility_program_tag=programs[idx].get("facility_program_tag"),
        )
        for idx, score in zip(top_indices, top_scores)
    ]

    best = matches[0]
    reply = (
        f"Based on your situation, the closest match is {best.name}. You can apply at {best.office_name}."
        if req.lang == "en"
        else f"Batay sa iyong sitwasyon, pinakaangkop ang {best.name}. Maaari kang pumunta sa {best.office_name}."
    )
    return AskResponse(reply=reply, matches=matches)
    
@app.post("/api/v1/facilities/nearest", response_model=FacilityResponse)
def find_nearest_facilities(req: FacilityRequest):
    df = state["facilities_df"]
    query_rad = np.radians([[req.lat, req.lon]])

    # Query extra neighbors in case we filter by amenity_type
    fetch_k = min(len(df), req.top_k * 5 if req.amenity_type else req.top_k)
    distances_rad, indices = state["knn"].kneighbors(query_rad, n_neighbors=fetch_k)

    results = []
    for dist_r, idx in zip(distances_rad[0], indices[0]):
        row = df.iloc[idx]
        if req.amenity_type and str(row.get("amenity", "")).lower() != req.amenity_type.lower():
            continue
        results.append(
            FacilityItem(
                name=str(row.get("name", "Unnamed Facility")),
                amenity=str(row.get("amenity", "unknown")),
                distance_km=round(float(dist_r * EARTH_RADIUS_KM), 2),
                lat=float(row["lat"]),
                lon=float(row["lon"]),
                address=str(row.get("address", "Batangas City")),
            )
        )
        if len(results) == req.top_k:
            break

    return FacilityResponse(facilities=results)