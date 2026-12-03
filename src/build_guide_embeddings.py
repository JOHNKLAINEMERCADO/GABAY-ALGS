import json
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DATA_PATH = Path("data/ph_programs_corpus.json")
OUT_PATH = Path("models/program_embeddings.npy")

def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        programs = json.load(f)

    texts = [
        f"{p['name']}. {p['search_text']} {p['summary']['en']} {p['summary']['tl']}"
        for p in programs
    ]

    model = SentenceTransformer(MODEL_NAME)
    embeddings = model.encode(texts, normalize_embeddings=True)
    np.save(OUT_PATH, embeddings)
    print(f"Saved {embeddings.shape} embeddings to {OUT_PATH}")

if __name__ == "__main__":
    main()