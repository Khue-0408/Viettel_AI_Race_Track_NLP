"""Configuration settings for the pipeline"""
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent.parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
EXTRACTED_DIR = DATA_DIR / "extracted"
INDEX_DIR = DATA_DIR / "index"

# Input paths
TRAINING_PDF_DIR = BASE_DIR / "Dataset" / "Training_data" / "input"
TEST_PDF_DIR = BASE_DIR / "Dataset" / "Public_test_data" / "public_test_data"
QUESTION_CSV = TEST_PDF_DIR / "question.csv"

# Create directories
for dir_path in [EXTRACTED_DIR, INDEX_DIR, MODELS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# ===== EXTRACTION CONFIG =====
MARKER_CONFIG = {
    "max_pages": None,  # Process all pages
    "languages": ["vi", "en"],  # Vietnamese and English
    "batch_multiplier": 2,
    "extract_images": True,
}

# ===== QA CONFIG =====
# Model selections (all <4B params)
EMBEDDING_MODEL = "intfloat/multilingual-e5-large"  # 560M
RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"  # 568M
LLM_MODEL = "Qwen/Qwen2.5-3B-Instruct"  # 3B

# Retrieval parameters
RETRIEVAL_CONFIG = {
    "top_k_retrieval": 20,  # Initial retrieval
    "top_k_rerank": 5,  # After reranking
    "chunk_size": 512,
    "chunk_overlap": 100,
    "hybrid_alpha": 0.5,  # Balance between dense and sparse (0=BM25, 1=dense)
}

# LLM parameters
LLM_CONFIG = {
    "temperature": 0.1,  # Low for consistency
    "max_new_tokens": 512,
    "top_p": 0.9,
    "do_sample": True,
    "repetition_penalty": 1.1,
}

# Prompt template
QA_PROMPT_TEMPLATE = """Bạn là chuyên gia phân tích tài liệu kỹ thuật. Nhiệm vụ của bạn là trả lời câu hỏi trắc nghiệm dựa trên ngữ cảnh được cung cấp.

**LƯU Ý QUAN TRỌNG**: Câu hỏi có thể có NHIỀU hơn 1 đáp án đúng. Hãy chọn TẤT CẢ các đáp án chính xác.

### Ngữ cảnh:
{context}

### Câu hỏi:
{question}

### Các lựa chọn:
A. {choice_a}
B. {choice_b}
C. {choice_c}
D. {choice_d}

### Hướng dẫn:
1. Đọc kỹ ngữ cảnh và phân tích từng lựa chọn
2. Xác định tất cả các đáp án hoàn toàn chính xác theo ngữ cảnh
3. Nếu không chắc chắn, ưu tiên chọn ít đáp án hơn

### Trả lời theo định dạng:
Phân tích:
- A: [Đúng/Sai vì...]
- B: [Đúng/Sai vì...]
- C: [Đúng/Sai vì...]
- D: [Đúng/Sai vì...]

Kết luận:
Số đáp án đúng: [1-4]
Các đáp án đúng: [A, B, C, D - cách nhau bởi dấu phẩy]
"""

# Device configuration
DEVICE = "cuda" if os.environ.get("CUDA_VISIBLE_DEVICES") else "cpu"
USE_QUANTIZATION = True  # Use 4-bit quantization for LLM
