"""Reranker module using BGE models"""
from typing import List, Dict, Tuple
import logging
from FlagEmbedding import FlagReranker

logger = logging.getLogger(__name__)

class Reranker:
    """Rerank retrieved documents using cross-encoder"""
    
    def __init__(self, model_name: str, use_fp16: bool = True):
        logger.info(f"Loading reranker: {model_name}")
        self.reranker = FlagReranker(model_name, use_fp16=use_fp16)
        logger.info("✓ Reranker loaded")
    
    def rerank(
        self, 
        query: str, 
        documents: List[Dict],
        top_k: int = 5
    ) -> List[Dict]:
        """
        Rerank documents based on query relevance
        
        Args:
            query: Search query
            documents: List of dicts with 'text' field
            top_k: Number of top documents to return
            
        Returns:
            Reranked documents with scores
        """
        if not documents:
            return []
        
        # Prepare pairs for reranker
        pairs = [[query, doc['text']] for doc in documents]
        
        # Compute reranking scores
        scores = self.reranker.compute_score(pairs, normalize=True)
        
        # Handle single document case
        if not isinstance(scores, list):
            scores = [scores]
        
        # Combine documents with scores
        scored_docs = []
        for doc, score in zip(documents, scores):
            doc_copy = doc.copy()
            doc_copy['rerank_score'] = float(score)
            scored_docs.append(doc_copy)
        
        # Sort by rerank score
        sorted_docs = sorted(
            scored_docs, 
            key=lambda x: x['rerank_score'], 
            reverse=True
        )
        
        return sorted_docs[:top_k]


if __name__ == "__main__":
    from src.utils.config import RERANKER_MODEL
    
    # Test reranker
    reranker = Reranker(RERANKER_MODEL)
    
    query = "Linh kiện nào hạn chế dòng điện?"
    docs = [
        {'text': 'Điện trở là linh kiện hạn chế dòng điện trong mạch', 'score': 0.8},
        {'text': 'Tụ điện lưu trữ năng lượng điện trường', 'score': 0.6},
        {'text': 'Transistor khuếch đại tín hiệu điện', 'score': 0.5},
    ]
    
    reranked = reranker.rerank(query, docs, top_k=2)
    
    for i, doc in enumerate(reranked, 1):
        print(f"{i}. Score: {doc['rerank_score']:.4f}")
        print(f"   {doc['text'][:80]}...\n")
