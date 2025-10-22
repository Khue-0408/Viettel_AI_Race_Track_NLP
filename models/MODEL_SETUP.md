# 📦 HƯỚNG DẪN SETUP MODELS

## 🎯 Tổng quan Models cần thiết

Tất cả models sẽ được tải **TỰ ĐỘNG** từ HuggingFace khi chạy lần đầu. Bạn **KHÔNG CẦN** download thủ công.

### **Danh sách Models:**

| Model | Size | Tác dụng | HuggingFace ID |
|-------|------|----------|----------------|
| **Marker** | ~2GB | PDF extraction | Tự động tải khi dùng marker-pdf |
| **Multilingual-E5-Large** | ~2.2GB | Embedding (retrieval) | `intfloat/multilingual-e5-large` |
| **BGE-Reranker-V2-M3** | ~2.1GB | Reranking | `BAAI/bge-reranker-v2-m3` |
| **Qwen2.5-3B-Instruct** | ~6GB (4-bit) | LLM reasoning | `Qwen/Qwen2.5-3B-Instruct` |

**Tổng dung lượng:** ~12-15GB

---

## 🚀 CÁCH 1: Tải tự động (KHUYẾN NGHỊ)

Models sẽ tự động download khi bạn chạy pipeline lần đầu:

```bash
# Khi chạy extraction
./run_extract.sh
# → Marker models tự động tải

# Khi build index
# → multilingual-e5-large tự động tải

# Khi chạy QA
./run_choose_answer.sh
# → bge-reranker và qwen2.5 tự động tải
```

**Cache location:** Models sẽ được lưu tại:
- macOS/Linux: `~/.cache/huggingface/hub/`
- Windows: `C:\Users\<username>\.cache\huggingface\hub\`

---

## 🔧 CÁCH 2: Pre-download Models (Tùy chọn)

Nếu bạn muốn tải trước để tiết kiệm thời gian:

```python
# Tạo file download_models.py
from transformers import AutoTokenizer, AutoModelForCausalLM
from sentence_transformers import SentenceTransformer
from FlagEmbedding import FlagReranker

print("Downloading Embedding model...")
embedding_model = SentenceTransformer("intfloat/multilingual-e5-large")

print("Downloading Reranker model...")
reranker = FlagReranker("BAAI/bge-reranker-v2-m3")

print("Downloading LLM model...")
tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-3B-Instruct")
model = AutoModelForCausalLM.from_pretrained(
    "Qwen/Qwen2.5-3B-Instruct",
    torch_dtype="auto",
    device_map="cpu"  # Chỉ download, không load lên GPU
)

print("✓ All models downloaded!")
```

Chạy script:
```bash
python download_models.py
```

---

## 📊 Kiểm tra Models đã tải

```bash
# Xem cache HuggingFace
ls -lh ~/.cache/huggingface/hub/

# Hoặc dùng Python
python -c "
import os
from pathlib import Path

cache_dir = Path.home() / '.cache' / 'huggingface' / 'hub'
if cache_dir.exists():
    models = list(cache_dir.glob('models--*'))
    print(f'Found {len(models)} models:')
    for m in models:
        size = sum(f.stat().st_size for f in m.rglob('*') if f.is_file())
        print(f'  - {m.name}: {size / 1e9:.2f} GB')
else:
    print('No models cached yet')
"
```

---

## 🔄 Thay đổi Models (Alternatives)

Nếu cần dùng model khác, chỉnh sửa `src/utils/config.py`:

### **Alternative Embedding Models:**
```python
# Option 1: BGE-M3 (multilingual, lighter)
EMBEDDING_MODEL = "BAAI/bge-m3"  # ~2.2GB

# Option 2: BGE-Large-EN (English only, faster)
EMBEDDING_MODEL = "BAAI/bge-large-en-v1.5"  # ~1.3GB

# Option 3: E5-Small (lighter, faster)
EMBEDDING_MODEL = "intfloat/multilingual-e5-small"  # ~470MB
```

### **Alternative Reranker Models:**
```python
# Option 1: BGE-Reranker-Base (lighter)
RERANKER_MODEL = "BAAI/bge-reranker-base"  # ~278MB

# Option 2: BGE-Reranker-Large (more accurate)
RERANKER_MODEL = "BAAI/bge-reranker-large"  # ~1.1GB
```

### **Alternative LLM Models:**
```python
# Option 1: Phi-3-Mini (Microsoft, 3.8B)
LLM_MODEL = "microsoft/Phi-3-mini-4k-instruct"  # ~7.6GB

# Option 2: Gemma-2-2B (Google, 2B - nhẹ hơn)
LLM_MODEL = "google/gemma-2-2b-it"  # ~5GB

# Option 3: Qwen2-1.5B (nhẹ nhất, 1.5B)
LLM_MODEL = "Qwen/Qwen2-1.5B-Instruct"  # ~3GB
```

---

## 🐛 Troubleshooting

### **Lỗi: "Connection timeout" khi download**
```bash
# Set proxy nếu cần
export HF_ENDPOINT="https://hf-mirror.com"

# Hoặc dùng mirror
export HF_HUB_OFFLINE=1  # Chỉ dùng cache local
```

### **Lỗi: "Out of disk space"**
```bash
# Xóa cache cũ
rm -rf ~/.cache/huggingface/hub/*

# Hoặc chỉ xóa model cụ thể
huggingface-cli delete-cache
```

### **Lỗi: "CUDA out of memory"**
```python
# Giảm batch size trong config.py
RETRIEVAL_CONFIG = {
    "chunk_size": 256,  # Giảm từ 512
}

# Hoặc dùng CPU
DEVICE = "cpu"
```

### **Lỗi: "Model not found"**
```bash
# Login HuggingFace (một số model yêu cầu)
huggingface-cli login

# Nhập token từ: https://huggingface.co/settings/tokens
```

---

## 💾 Quản lý Storage

### **Ước tính dung lượng:**
```
Models:           ~15GB
Dataset PDFs:     ~2GB
Extracted data:   ~500MB
Index (FAISS):    ~1GB
----------------------------
TOTAL:            ~18-20GB
```

### **Giải phóng dung lượng sau khi xong:**
```bash
# Xóa models không dùng
rm -rf ~/.cache/huggingface/hub/models--BAAI--bge-reranker-base

# Xóa extracted PDFs (giữ lại index)
rm -rf data/extracted/*/images/

# Nén kết quả
tar -czf results.tar.gz answer.md data/extracted/
```

---

## 🎓 Best Practices

1. **Lần đầu chạy:** Để internet tốc độ cao và không giới hạn dung lượng
2. **Offline mode:** Sau khi tải xong, có thể chạy offline
3. **Backup cache:** Copy folder `~/.cache/huggingface/` để tái sử dụng
4. **Multi-GPU:** Models tự động phân bổ với `device_map="auto"`
5. **RAM tiết kiệm:** Dùng quantization (đã bật mặc định)

---

## ✅ Checklist

- [ ] Cài đặt dependencies: `pip install -r requirements.txt`
- [ ] Chạy `./run_extract.sh` lần đầu (download Marker + Embedding)
- [ ] Chạy `./run_choose_answer.sh` lần đầu (download Reranker + LLM)
- [ ] Kiểm tra models đã tải: `ls ~/.cache/huggingface/hub/`
- [ ] Test inference: Chạy các file `__main__` trong từng module

**Good luck! 🚀**
