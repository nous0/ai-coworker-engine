import faiss
import pickle
import os
import numpy as np
from config.settings import settings
from app.llm.client import client

class Retriever:
    def __init__(self):
        self.index_path = settings.faiss_index_path
        self.chunks_path = "model/rag_chunks.pkl"
        self.index = None
        self.chunks = []
        self._load()
        
    def _load(self):
        if os.path.exists(self.index_path) and os.path.exists(self.chunks_path):
            self.index = faiss.read_index(self.index_path)
            with open(self.chunks_path, "rb") as f:
                self.chunks = pickle.load(f)
                
    def search(self, query: str, k: int = 3):
        if not self.index or not self.chunks or client is None:
            return []
            
        res = client.embeddings.create(input=[query], model=settings.embedding_model)
        query_emb = np.array([res.data[0].embedding]).astype('float32')
        
        distances, indices = self.index.search(query_emb, k)
        
        results = []
        for idx in indices[0]:
            if idx >= 0 and idx < len(self.chunks):
                results.append(self.chunks[idx])
        return results
