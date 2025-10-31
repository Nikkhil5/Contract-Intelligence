# vector_store.py
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import uuid

model = SentenceTransformer('all-MiniLM-L6-v2')
client = chromadb.Client(Settings(
    persist_directory=".chroma_store"
))

def create_collection(doc_id):
    return client.get_or_create_collection(name=doc_id)

def chunk_contract(text, chunk_size=500):
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_size):
        chunk_text = " ".join(words[i:i+chunk_size])
        start_char = len(" ".join(words[:i]))
        end_char = start_char + len(chunk_text)
        chunks.append({"text": chunk_text, "start_char": start_char, "end_char": end_char})
    return chunks

def ingest_contract(doc_id, text):
    collection = create_collection(doc_id)
    chunks = chunk_contract(text)
    ids = [str(uuid.uuid4()) for _ in chunks]
    texts = [c["text"] for c in chunks]
    embs = model.encode(texts).tolist()
    collection.add(documents=texts, ids=ids, embeddings=embs, metadatas=[{"start_char": c["start_char"], "end_char": c["end_char"]} for c in chunks])
    return [{"chunk_id": ids[i], "text": texts[i], "range": (chunks[i]["start_char"], chunks[i]["end_char"])} for i in range(len(chunks))]

def search_chunks(doc_id, question, top_k=3):
    collection = create_collection(doc_id)
    q_emb = model.encode([question]).tolist()[0]
    results = collection.query(query_embeddings=[q_emb], n_results=top_k, include=["documents", "metadatas"])
    output = []
    for text, meta in zip(results["documents"][0], results["metadatas"][0]):
        chunk_id = meta.get("chunk_id", "")
        output.append({"chunk_id": chunk_id, "text": text, "start_char": meta["start_char"], "end_char": meta["end_char"]})
    return output