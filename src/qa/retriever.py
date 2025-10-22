"""Hybrid retrieval with FAISS + BM25 fusion"""
import numpy as np
from typing import List, Dict
from underthesea import word_tokenize
import logging

logger = logging.getLogger(__name__)

class HybridRetriever:
    def __init__(self, indexer, config: Dict):
        self.indexer = indexer
        self.config = config
        
    def retrieve(self, query: str, top_k: int = None) -> List[Dict]:
        """Hybrid retrieval using RRF (Reciprocal Rank Fusion)"""
        if top_k is None:
            top_k = self.config['top_k_retrieval']
        
        alpha = self.config['hybrid_alpha']
        
        # Dense retrieval with FAISS
        query_embedding = self.indexer.embedding_model.encode([query])
        query_embedding = query_embedding.astype('float32')
        import faiss
        faiss.normalize_L2(query_embedding)
        
        dense_scores, dense_indices = self.indexer.faiss_index.search(
            query_embedding, 
            top_k * 2  # Retrieve more for fusion
        )
        
        # Sparse retrieval with BM25
        tokenized_query = word_tokenize(query, format="text").split()
        bm25_scores = self.indexer.bm25.get_scores(tokenized_query)
        sparse_indices = np.argsort(bm25_scores)[::-1][:top_k * 2]
        
        # Reciprocal Rank Fusion
        rrf_scores = {}
        k = 60  # RRF constant
        
        # Add dense scores
        for rank, idx in enumerate(dense_indices[0]):
            rrf_scores[idx] = rrf_scores.get(idx, 0) + alpha / (k + rank + 1)
        
        # Add sparse scores
        for rank, idx in enumerate(sparse_indices):
            rrf_scores[idx] = rrf_scores.get(idx, 0) + (1 - alpha) / (k + rank + 1)
        
        # Sort by RRF score
        sorted_indices = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
        
        # Return chunks with scores
        results = []
        for idx, score in sorted_indices:
            chunk = self.indexer.chunks[int(idx)]
            results.append({
                'text': chunk['text'],
                'doc_id': chunk['doc_id'],
                'score': float(score),
                'metadata': chunk.get('metadata', {})
            })
        
        return results

if __name__ == "__main__":
    from src.utils.config import EMBEDDING_MODEL, RETRIEVAL_CONFIG, INDEX_DIR
    from src.qa.indexer import HybridIndexer
    
    # Load index
    indexer = HybridIndexer(EMBEDDING_MODEL, RETRIEVAL_CONFIG)
    indexer.load_index(INDEX_DIR)
    
    # Test retrieval
    retriever = HybridRetriever(indexer, RETRIEVAL_CONFIG)
    results = retriever.retrieve("Linh kiện nào có chức năng hạn chế dòng điện?")
    
    for i, r in enumerate(results[:3], 1):
        print(f"\n{i}. Score: {r['score']:.4f} | Doc: {r['doc_id']}")
        print(f"   {r['text'][:200]}...")
