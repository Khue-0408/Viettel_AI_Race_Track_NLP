"""Hybrid indexing with FAISS + BM25"""
import json
import pickle
from pathlib import Path
from typing import List, Dict
import logging

import numpy as np
import faiss
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
from underthesea import word_tokenize

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HybridIndexer:
    def __init__(self, embedding_model_name: str, config: Dict):
        self.config = config
        self.embedding_model = SentenceTransformer(embedding_model_name)
        self.chunks = []
        self.chunk_metadata = []
        self.bm25 = None
        self.faiss_index = None
        
    def chunk_document(self, text: str, doc_id: str, metadata: Dict) -> List[Dict]:
        """Chunk document with overlap"""
        chunk_size = self.config['chunk_size']
        overlap = self.config['chunk_overlap']
        
        # Simple sentence-based chunking
        sentences = text.split('\n')
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            sentence_length = len(sentence.split())
            
            if current_length + sentence_length > chunk_size and current_chunk:
                chunk_text = ' '.join(current_chunk)
                chunks.append({
                    'text': chunk_text,
                    'doc_id': doc_id,
                    'metadata': metadata
                })
                # Keep overlap
                overlap_sentences = current_chunk[-3:] if len(current_chunk) > 3 else current_chunk
                current_chunk = overlap_sentences
                current_length = sum(len(s.split()) for s in current_chunk)
            
            current_chunk.append(sentence)
            current_length += sentence_length
        
        # Add last chunk
        if current_chunk:
            chunks.append({
                'text': ' '.join(current_chunk),
                'doc_id': doc_id,
                'metadata': metadata
            })
        
        return chunks
    
    def build_index(self, extracted_dir: Path):
        """Build hybrid index from extracted documents"""
        logger.info("Building hybrid index...")
        
        # Load all markdown files
        md_files = list(extracted_dir.glob("*/main.md"))
        logger.info(f"Found {len(md_files)} documents")
        
        all_chunks = []
        for md_file in md_files:
            doc_id = md_file.parent.name
            with open(md_file, 'r', encoding='utf-8') as f:
                text = f.read()
            
            chunks = self.chunk_document(
                text, 
                doc_id, 
                {'source': str(md_file)}
            )
            all_chunks.extend(chunks)
        
        self.chunks = all_chunks
        self.chunk_metadata = [c['metadata'] for c in all_chunks]
        logger.info(f"Created {len(all_chunks)} chunks")
        
        # Build FAISS index
        logger.info("Building FAISS dense index...")
        texts = [c['text'] for c in all_chunks]
        embeddings = self.embedding_model.encode(
            texts,
            show_progress_bar=True,
            batch_size=32
        )
        
        # Normalize embeddings for cosine similarity
        faiss.normalize_L2(embeddings)
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        self.faiss_index = faiss.IndexFlatIP(dimension)  # Inner product for cosine
        self.faiss_index.add(embeddings.astype('float32'))
        
        # Build BM25 index
        logger.info("Building BM25 sparse index...")
        tokenized_corpus = [word_tokenize(text, format="text").split() for text in texts]
        self.bm25 = BM25Okapi(tokenized_corpus)
        
        logger.info("✓ Indexing complete!")
        
    def save_index(self, index_dir: Path):
        """Save index to disk"""
        index_dir.mkdir(parents=True, exist_ok=True)
        
        # Save FAISS
        faiss.write_index(self.faiss_index, str(index_dir / "faiss.index"))
        
        # Save BM25
        with open(index_dir / "bm25.pkl", 'wb') as f:
            pickle.dump(self.bm25, f)
        
        # Save chunks
        with open(index_dir / "chunks.json", 'w', encoding='utf-8') as f:
            json.dump(self.chunks, f, ensure_ascii=False, indent=2)
        
        logger.info(f"✓ Index saved to {index_dir}")
    
    def load_index(self, index_dir: Path):
        """Load index from disk"""
        logger.info(f"Loading index from {index_dir}...")
        
        # Load FAISS
        self.faiss_index = faiss.read_index(str(index_dir / "faiss.index"))
        
        # Load BM25
        with open(index_dir / "bm25.pkl", 'rb') as f:
            self.bm25 = pickle.load(f)
        
        # Load chunks
        with open(index_dir / "chunks.json", 'r', encoding='utf-8') as f:
            self.chunks = json.load(f)
        
        logger.info(f"✓ Loaded {len(self.chunks)} chunks")

if __name__ == "__main__":
    from src.utils.config import EMBEDDING_MODEL, RETRIEVAL_CONFIG, EXTRACTED_DIR, INDEX_DIR
    
    indexer = HybridIndexer(EMBEDDING_MODEL, RETRIEVAL_CONFIG)
    indexer.build_index(EXTRACTED_DIR)
    indexer.save_index(INDEX_DIR)
