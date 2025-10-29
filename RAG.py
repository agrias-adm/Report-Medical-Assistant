import chromadb
import pandas as pd
import os
from tqdm import tqdm  # Optional: for progress bar (pip install tqdm)
from chromadb.utils import embedding_functions


# 1. Load the CSV
df = pd.read_csv("dataphrama2.csv")

# 2. Rename and clean columns
df.columns = df.columns.str.strip()
df = df.rename(columns={
    "CODE EAN 13": "id",
    "designation compléte": "document"
})

# 3. Prepare data
ids = df["id"].astype(str).tolist()
documents = df["document"].astype(str).tolist()
metadata = df.drop(columns=["id", "document"]).to_dict(orient="records")

# 4. Create ChromaDB client
client = chromadb.PersistentClient(path="./chroma")
# collection = client.get_or_create_collection(name="dataphrama2")

embedding_model = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="sentence-transformers/all-mpnet-base-v2"
)
collection = client.get_or_create_collection(
    name="dataphrama",
    embedding_function=embedding_model
)


# 5. Add in batches to track progress
batch_size = 100
total = len(ids)
print(f"📦 Inserting {total} documents in batches of {batch_size}...\n")

for i in tqdm(range(0, total, batch_size)):
    batch_ids = ids[i:i+batch_size]
    batch_docs = documents[i:i+batch_size]
    batch_metas = metadata[i:i+batch_size]

    collection.add(
        ids=batch_ids,
        documents=batch_docs,
        metadatas=batch_metas
    )

print("✅ All dataphrama documents added to ChromaDB.")

