import json
import os
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import pickle

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data/bangalore_localities.json")
INDEX_DIR = os.path.join(BASE_DIR, "faiss_index")
INDEX_PATH = os.path.join(INDEX_DIR, "index.faiss")
DOCS_PATH = os.path.join(INDEX_DIR, "docs.pkl")

def ingest_data():
    print("Loading data...")
    if not os.path.exists(DATA_PATH):
        print(f"Error: {DATA_PATH} not found.")
        return

    with open(DATA_PATH, "r") as f:
        data = json.load(f)

    # Prepare chunks
    chunks = []
    for locality in data:
        name = locality["locality"]
        for key, value in locality.items():
            if key == "locality":
                continue
            chunk_text = f"Locality: {name}\nTopic: {key.replace('_', ' ').title()}\nDetails: {value}"
            chunks.append(chunk_text)

    print(f"Created {len(chunks)} chunks. Loading SentenceTransformer model...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    print("Encoding chunks...")
    embeddings = model.encode(chunks)
    
    print("Building FAISS index...")
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(np.array(embeddings).astype('float32'))
    
    os.makedirs(INDEX_DIR, exist_ok=True)
    faiss.write_index(index, INDEX_PATH)
    
    with open(DOCS_PATH, "wb") as f:
        pickle.dump(chunks, f)
        
    print(f"Successfully saved FAISS index and documents to {INDEX_DIR}/")

if __name__ == "__main__":
    ingest_data()
