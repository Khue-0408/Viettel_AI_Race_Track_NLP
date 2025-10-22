# 🚀 HƯỚNG DẪN TRIỂN KHAI - VIETTEL AI RACE

## 📋 Tổng quan Pipeline đã xây dựng

### **Kiến trúc tổng thể:**
```
PDF Documents
    ↓
[TASK 1] Marker Extraction → Markdown + Images
    ↓
    Indexing (FAISS + BM25)
    ↓
[TASK 2] RAG Pipeline:
    Questions → Retrieval → Reranking → LLM → Answers
```

## 🛠️ BƯỚC 1: CÀI ĐẶT MÔI TRƯỜNG

### 1.1. Cài đặt dependencies

```bash
cd /Users/minhnguyen/Desktop/Viettel_Race_AI

# Tạo virtual environment (khuyến nghị)
python3 -m venv venv
source venv/bin/activate  # macOS/Linux

# Cài đặt packages
pip install -r requirements.txt
```

### 1.2. Download models (tự động khi chạy lần đầu)

Models sẽ được tải tự động khi chạy pipeline:
- **Marker models**: Tải tự động từ HuggingFace
- **Embedding model**: intfloat/multilingual-e5-large (~2.2GB)
- **Reranker**: BAAI/bge-reranker-v2-m3 (~2.1GB)
- **LLM**: Qwen/Qwen2.5-3B-Instruct (~6GB với quantization)

**Tổng dung lượng**: ~15-20GB

### 1.3. Kiểm tra cấu trúc thư mục

```bash
Viettel_Race_AI/
├── Dataset/
│   ├── Training_data/input/  # 200+ PDFs
│   └── Public_test_data/
│       └── public_test_data/ # 47 PDFs + question.csv
├── src/
│   ├── extraction/
│   │   └── marker_extractor.py
│   ├── qa/
│   │   ├── indexer.py
│   │   └── retriever.py
│   └── utils/
│       └── config.py
├── run_extract.sh          # ✅ Script Task 1
├── run_choose_answer.sh    # ✅ Script Task 2
└── requirements.txt
```

## 🎯 BƯỚC 2: CHẠY TASK 1 - PDF EXTRACTION

### 2.1. Chạy extraction pipeline

```bash
# Cấp quyền thực thi (chỉ cần lần đầu)
chmod +x run_extract.sh

# Chạy extraction
./run_extract.sh
```

**Quá trình này sẽ:**
1. ✅ Extract tất cả PDFs trong `Training_data/input/` (~200 files)
2. ✅ Extract tất cả PDFs trong `Public_test_data/` (~47 files)
3. ✅ Tạo cấu trúc output:
   ```
   data/extracted/
   ├── Public001/
   │   ├── main.md      # Markdown content
   │   └── images/      # Extracted images
   ├── Public002/
   │   └── ...
   ```
4. ✅ Build index (FAISS + BM25) cho QA pipeline

**Thời gian ước tính**: 
- Với GPU: ~1-2 giờ cho 250 PDFs
- Với CPU: ~3-5 giờ

### 2.2. Kiểm tra kết quả extraction

```bash
# Xem số lượng documents đã extract
ls data/extracted/ | wc -l

# Xem sample output
head -50 data/extracted/Public001/main.md

# Kiểm tra index
ls data/index/
# Sẽ thấy: faiss.index, bm25.pkl, chunks.json
```

## 🎯 BƯỚC 3: CHẠY TASK 2 - QUESTION ANSWERING

### 3.1. Chạy QA pipeline

```bash
chmod +x run_choose_answer.sh
./run_choose_answer.sh
```

**Quá trình này sẽ:**
1. ✅ Load index từ Task 1
2. ✅ Load models (Embedding, Reranker, LLM)
3. ✅ Đọc questions từ `question.csv`
4. ✅ Với mỗi câu hỏi:
   - Retrieval: Tìm top-20 chunks liên quan (Hybrid: FAISS + BM25)
   - Reranking: Chọn top-5 chunks tốt nhất
   - LLM reasoning: Qwen 2.5-3B phân tích và trả lời
5. ✅ Lưu kết quả vào `answer.md`

**Thời gian ước tính**:
- Với GPU (8GB VRAM): ~5-10 phút cho 90 câu hỏi
- Với CPU: ~30-60 phút

### 3.2. Kiểm tra output

```bash
# Xem answer.md
cat answer.md

# Format output:
# <số đáp án đúng>
# <các đáp án: A, B, C, D>
# ... (lặp lại cho mỗi câu hỏi)
```

## ⚙️ BƯỚC 4: TINH CHỈNH VÀ TỐI ƯU

### 4.1. Điều chỉnh config

Chỉnh sửa `src/utils/config.py`:

```python
# Tăng độ chính xác retrieval
RETRIEVAL_CONFIG = {
    "top_k_retrieval": 30,  # Thử 30 thay vì 20
    "top_k_rerank": 7,      # Thử 7 thay vì 5
    "hybrid_alpha": 0.6,    # Tăng weight cho dense retrieval
}

# Điều chỉnh LLM
LLM_CONFIG = {
    "temperature": 0.05,    # Giảm xuống 0.05 để conservative hơn
    "top_p": 0.85,
}
```

### 4.2. Test trên sample nhỏ

```python
# Test extraction 1 PDF
python3 -c "
from pathlib import Path
from src.extraction.marker_extractor import MarkerExtractor
from src.utils.config import MARKER_CONFIG, TEST_PDF_DIR, EXTRACTED_DIR

extractor = MarkerExtractor(MARKER_CONFIG)
pdf_path = list(TEST_PDF_DIR.glob('*.pdf'))[0]
result = extractor.extract_pdf(pdf_path, EXTRACTED_DIR)
print(result)
"

# Test retrieval
python3 -c "
from src.qa.indexer import HybridIndexer
from src.qa.retriever import HybridRetriever
from src.utils.config import *

indexer = HybridIndexer(EMBEDDING_MODEL, RETRIEVAL_CONFIG)
indexer.load_index(INDEX_DIR)
retriever = HybridRetriever(indexer, RETRIEVAL_CONFIG)

results = retriever.retrieve('Linh kiện nào hạn chế dòng điện?')
for i, r in enumerate(results[:3], 1):
    print(f'{i}. {r[\"doc_id\"]}: {r[\"text\"][:100]}...')
"
```

## 🐛 TROUBLESHOOTING

### Lỗi thường gặp:

**1. Out of Memory (OOM)**
```bash
# Solution: Giảm batch size hoặc sử dụng quantization
# Đã có sẵn trong config: USE_QUANTIZATION = True
```

**2. Marker extraction lỗi**
```bash
# Check log để xem PDF nào lỗi
# Có thể skip PDF lỗi bằng cách thêm try-except
```

**3. LLM không parse được answer**
```bash
# Xem raw response để debug
# Điều chỉnh parse_answer() trong run_choose_answer.sh
```

**4. FAISS index corrupted**
```bash
# Rebuild index
rm -rf data/index/*
python3 -c "
from src.qa.indexer import HybridIndexer
from src.utils.config import *
indexer = HybridIndexer(EMBEDDING_MODEL, RETRIEVAL_CONFIG)
indexer.build_index(EXTRACTED_DIR)
indexer.save_index(INDEX_DIR)
"
```

## 📊 ĐÁNH GIÁ PERFORMANCE

### Dự đoán điểm số:

| Component | Expected Score | Notes |
|-----------|---------------|-------|
| **Extraction** | 85-90% | Marker SOTA cho PDF phức tạp |
| **QA Accuracy** | 75-85% | Phụ thuộc vào chất lượng retrieval |
| **Final Score** | **80-87%** | Weighted average (0.5 × E + 0.5 × QA) |

### Cải thiện điểm số:

**1. Extraction (85% → 90%+)**
- Post-process HTML tables để chuẩn hóa
- Validate LaTeX formulas
- Clean watermarks tốt hơn

**2. QA (75% → 85%+)**
- Ensemble nhiều retrieval configs
- Prompt engineering: test 5-10 variants
- Self-consistency: chạy 3 lần và vote
- Fine-tune reranker nếu có thời gian

## 💡 TIPS & BEST PRACTICES

### 1. **Chạy trên GPU nếu có thể**
```bash
# Check CUDA
nvidia-smi

# Set GPU trong code (đã có sẵn trong config)
export CUDA_VISIBLE_DEVICES=0
```

### 2. **Monitor resource usage**
```bash
# Theo dõi RAM/GPU
watch -n 1 nvidia-smi  # GPU
htop                    # RAM/CPU
```

### 3. **Incremental processing**
- Extraction: Process theo batch, save progress
- QA: Save intermediate results để recovery nếu crash

### 4. **Version control**
```bash
git add .
git commit -m "Pipeline implementation with Marker + RAG"
```

## 🎓 KẾT LUẬN

Pipeline này đã implement:

✅ **Task 1**: Marker extraction → High-quality Markdown
✅ **Task 2**: RAG với Hybrid Retrieval + Reranking + Qwen LLM
✅ **Optimization**: 4-bit quantization, efficient indexing
✅ **Scalability**: Handle 250+ PDFs, 90+ questions

**Next steps:**
1. Chạy pipeline đầy đủ
2. Analyze errors trên test set
3. Iterate & optimize
4. Submit results

Good luck! 🚀
