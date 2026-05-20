import pandas as pd
import json
import faiss
import pickle
import numpy as np
from sentence_transformers import SentenceTransformer
import os

print("Loading data...")
df = pd.read_excel('/Users/dxrshn/Downloads/agentpools2.xlsx')

print("Loading AI model...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# Load existing FAISS index and docs
index_path = 'faiss_index/index.faiss'
docs_path = 'faiss_index/docs.pkl'

print("Loading existing FAISS database...")
index = faiss.read_index(index_path)
with open(docs_path, 'rb') as f:
    chunks = pickle.load(f)

print(f"Current database has {len(chunks)} entries. Ingesting {len(df)} new properties...")

new_texts = []
new_embeddings = []

for _, row in df.iterrows():
    # Build a rich, searchable string for the AI
    text = (
        f"INVENTORY AVAILABLE: Project '{row['Project Name']}' by {row['Developer']}. "
        f"Located in {row['Location']}, {row['Region']}. "
        f"Type: {row['Project Type']}. Price: {row['Price per sqft']} per sqft. "
        f"Status: {row['Project Status']}, RERA: {row['RERA Status']}. "
        f"Amenities include: {row['Key Amenities']}. "
        f"Nearby developments: {row['Nearby Developments']}. "
        f"Ideal for: {row['Ideal For']}. "
        f"Payment Plans: {row['Payment Plans']}."
    )
    new_texts.append(text)
    chunks.append(text)
    
    # Generate embedding
    emb = model.encode([text])
    new_embeddings.append(emb[0])

# Convert embeddings to numpy array
embeddings_array = np.array(new_embeddings).astype('float32')

# Add to FAISS index
index.add(embeddings_array)

# Save back to disk
print("Saving updated database...")
faiss.write_index(index, index_path)
with open(docs_path, 'wb') as f:
    pickle.dump(chunks, f)

print("✅ Real Estate Inventory successfully injected into the AI's Brain!")
