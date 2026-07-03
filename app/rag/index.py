import os
import glob
import faiss
import pickle
from pathlib import Path
from config.settings import settings
from app.llm.client import client

def build_index():
    knowledge_dir = settings.knowledge_dir
    files = glob.glob(os.path.join(knowledge_dir, "*.md"))
    
    chunks = []
    for fpath in files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
            # Simple paragraph chunking
            paragraphs = content.split("\n\n")
            for p in paragraphs:
                p = p.strip()
                if p:
                    chunks.append(p)
                    
    if not chunks:
        print("No knowledge chunks found.")
        return
        
    print(f"Embedding {len(chunks)} chunks...")

    if not os.path.exists("model"):
        os.makedirs("model")

    if not os.path.exists("database"):
        os.makedirs("database")
    
    if client is None:
        print("Mock mode: No OpenAI client. Creating dummy index.")
        dim = 1536
        index = faiss.IndexFlatL2(dim)
        with open("model/rag_chunks.pkl", "wb") as f:
            pickle.dump(chunks, f)
        faiss.write_index(index, settings.faiss_index_path)
        return
        
    response = client.embeddings.create(
        input=chunks,
        model=settings.embedding_model
    )
    
    embeddings = [d.embedding for d in response.data]
    
    import numpy as np
    embed_np = np.array(embeddings).astype('float32')
    
    dim = embed_np.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embed_np)
    
    faiss.write_index(index, settings.faiss_index_path)
    with open("model/rag_chunks.pkl", "wb") as f:
        pickle.dump(chunks, f)
        
    print(f"Successfully indexed {len(chunks)} chunks.")

if __name__ == "__main__":
    build_index()
