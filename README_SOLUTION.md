# 🏆 VIETTEL AI RACE - SOLUTION PIPELINE

## 📊 Tổng quan giải pháp

### Điểm = 0.5 × Score_extraction + 0.5 × Score_QA

## 🎯 NHIỆM VỤ 1: PDF TO MARKDOWN (50%)

### **Công cụ chính: MARKER**
- **Lý do chọn**: SOTA cho PDF phức tạp, xử lý tốt bảng/công thức/ảnh
- **Ưu điểm**: 
  - Tự động detect layout phức tạp (multi-column, watermark)
  - Chuyển bảng → HTML với rowspan/colspan
  - Công thức → LaTeX
  - Extract ảnh với placeholder

### **Pipeline Extraction:**

```
Input PDF → Marker → Post-processing → Output Structure
                          ↓
                   1. Chuẩn hóa bảng HTML
                   2. Refine LaTeX formulas  
                   3. Optimize image extraction
                   4. Format headings/bullets
```

### **Cải tiến từ baseline:**
1. **Fine-tune Marker settings** cho PDF kỹ thuật Việt Nam
2. **Post-processing** với rules:
   - Chuẩn hóa bảng HTML structure
   - Validate LaTeX syntax
   - Clean watermarks/headers/footers
3. **OCR fallback**: Sử dụng PaddleOCR cho phần scan kém chất lượng

## 🎯 NHIỆM VỤ 2: QA - RETRIEVAL + REASONING (50%)

### **Kiến trúc RAG (Retrieval-Augmented Generation)**

```
Question → Retrieval → Rerank → LLM Reasoning → Answer Selection
              ↓           ↓            ↓
          BM25 +    BGE-reranker   Qwen2.5-3B
          Dense      (<1B)         Instruct
          (e5-v2)
```

### **Models đề xuất (tuân thủ <4B):**

#### 1. **Retrieval (Hybrid)**:
- **Dense**: `intfloat/multilingual-e5-large` (560M) - multilingual tốt
- **Sparse**: BM25 với Vietnamese tokenizer
- **Fusion**: Reciprocal Rank Fusion (RRF)

#### 2. **Reranking**:
- **BAAI/bge-reranker-v2-m3** (568M) - multilingual, SOTA
- Hoặc **bge-reranker-base** (278M) nếu cần nhẹ hơn

#### 3. **LLM Reasoning**:
- **Qwen2.5-3B-Instruct** (3B) - SOTA cho size này
- **Alternatives**: 
  - Phi-3-mini-4k-instruct (3.8B)
  - Gemma-2-2B-it (2B) nếu cần nhẹ hơn

### **Kỹ thuật nâng cao:**

#### A. **Chunking Strategy**
- Chunk theo semantic units (sections/tables/figures)
- Overlap 100 tokens giữa các chunks
- Metadata: section title, page number, document ID

#### B. **Indexing**
- **Vector DB**: FAISS (local, nhanh)
- **Full-text**: Elasticsearch/Whoosh cho BM25
- **Hybrid search** với weighted combination

#### C. **Query Enhancement**
- Query expansion với synonyms
- Translate technical terms (Việt ↔ Anh)
- Multi-query generation cho câu hỏi phức tạp

#### D. **LLM Prompting**
```
Bạn là chuyên gia trả lời câu hỏi kỹ thuật.

Ngữ cảnh: {retrieved_chunks}

Câu hỏi: {question}
Lựa chọn:
A. {choice_a}
B. {choice_b}  
C. {choice_c}
D. {choice_d}

Hướng dẫn:
1. Phân tích từng lựa chọn dựa trên ngữ cảnh
2. CÓ THỂ có NHIỀU đáp án đúng
3. Chỉ chọn những đáp án hoàn toàn chính xác

Trả lời theo format:
Số đáp án đúng: <number>
Các đáp án đúng: <letters separated by comma>
Lý do: <explanation>
```

#### E. **Answer Validation**
- Ensemble với nhiều retrieval configs
- Confidence scoring
- Cross-validation với multiple LLM calls

## 📁 Cấu trúc thư mục

```
Viettel_Race_AI/
├── src/
│   ├── extraction/
│   │   ├── marker_extractor.py      # Marker wrapper
│   │   ├── post_processor.py        # Clean & format
│   │   └── ocr_fallback.py          # PaddleOCR backup
│   ├── qa/
│   │   ├── retriever.py             # Hybrid retrieval
│   │   ├── reranker.py              # BGE reranker
│   │   ├── llm_reasoner.py          # Qwen inference
│   │   ├── indexer.py               # FAISS + BM25
│   │   └── answer_generator.py      # Final answer
│   └── utils/
│       ├── config.py
│       └── evaluation.py
├── models/                           # Downloaded models
├── data/
│   ├── extracted/                    # Markdown outputs
│   └── index/                        # Vector + BM25 index
├── run_extract.sh                    # Task 1
├── run_choose_answer.sh              # Task 2
└── requirements.txt
```

## 🔧 Cấu hình tối ưu

### **Hardware Requirements:**
- RAM: 16GB+ (để load models)
- GPU: 8GB VRAM (RTX 3070+) hoặc CPU (chậm hơn)
- Storage: 50GB (models + data)

### **Inference Speed:**
- Extraction: ~30-60s/PDF (marker)
- QA: ~2-5s/question (with GPU)

## 📈 Chiến lược tối ưu điểm

### **Extraction (đạt >85%):**
1. Fine-tune marker configs cho PDF Việt Nam
2. Post-processing rules cho từng loại lỗi phổ biến
3. Validate output với READoc metrics
4. Manual inspection + iteration

### **QA (đạt >80%):**
1. Optimize retrieval: test k=[5,10,20], rerank top-5
2. Prompt engineering: test 5-10 prompt variants
3. Ensemble: majority voting với 3 runs
4. Error analysis: focus on multi-answer questions

## 🧪 Testing & Validation

```bash
# Test extraction trên 10 PDFs
python src/test_extraction.py --sample 10

# Test QA với known answers
python src/test_qa.py --eval-mode

# Full pipeline
bash run_extract.sh
bash run_choose_answer.sh
```

## 📊 Expected Performance

| Metric | Target | Method |
|--------|--------|--------|
| Extraction Score | 85%+ | Marker + post-processing |
| QA Accuracy | 80%+ | RAG with Qwen2.5-3B |
| **Final Score** | **82%+** | Weighted average |

## 🎓 Key Insights

1. **Marker >> Other tools** cho PDF phức tạp
2. **Hybrid retrieval** quan trọng hơn LLM size
3. **Reranking** boost 10-15% accuracy
4. **Prompt engineering** = free performance gain
5. **Vietnamese support** critical → choose multilingual models

