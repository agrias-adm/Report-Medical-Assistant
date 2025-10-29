import chromadb
from chromadb.utils import embedding_functions

# Create ChromaDB client (this just connects, doesn't insert data)
client = chromadb.PersistentClient(path="./chroma")

# Use the same embedding model as during creation
embedding_model = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="sentence-transformers/all-mpnet-base-v2"
)

# Get the existing collection (don't create, just get)
collection = client.get_collection(
    name="dataphrama",
    embedding_function=embedding_model
)

def results_to_string(results):
    result_string = "### Memory recall results:\n"
    result_string += "\n".join([f"- {entry['document']} - ID: `{entry['id']}`" for entry in results])
    print(result_string, "\n")
    return result_string

def process_results(results):
    return [
        {
            "id": results["ids"][0][i], 
            "document": results["documents"][0][i] 
        }
        for i in range(len(results["ids"][0]))
    ]

def recall_memories(query, num_results=5):
    print(f"recall: {query}")
    if num_results is None:
        num_results = 5

    results = collection.query(
        query_texts=[query], 
        n_results=num_results
    )
    processed_results = process_results(results)
    return results_to_string(processed_results)