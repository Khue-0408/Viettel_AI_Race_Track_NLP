#!/bin/bash
# Task 1: PDF Extraction Pipeline

echo "=========================================="
echo "TASK 1: PDF TO MARKDOWN EXTRACTION"
echo "=========================================="

# Setup environment
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Run extraction
python3 -c "
from pathlib import Path
from src.extraction.marker_extractor import MarkerExtractor
from src.utils.config import MARKER_CONFIG, TRAINING_PDF_DIR, TEST_PDF_DIR, EXTRACTED_DIR

print('\n[1/2] Extracting Training PDFs...')
extractor = MarkerExtractor(MARKER_CONFIG)
train_results = extractor.batch_extract(TRAINING_PDF_DIR, EXTRACTED_DIR)

print('\n[2/2] Extracting Test PDFs...')
test_results = extractor.batch_extract(TEST_PDF_DIR, EXTRACTED_DIR)

print('\n✓ Extraction complete!')
print(f'Total documents extracted: {len(train_results) + len(test_results)}')
"

# Build index for QA
echo ""
echo "=========================================="
echo "Building index for QA..."
echo "=========================================="

python3 -c "
from src.qa.indexer import HybridIndexer
from src.utils.config import EMBEDDING_MODEL, RETRIEVAL_CONFIG, EXTRACTED_DIR, INDEX_DIR

indexer = HybridIndexer(EMBEDDING_MODEL, RETRIEVAL_CONFIG)
indexer.build_index(EXTRACTED_DIR)
indexer.save_index(INDEX_DIR)

print('\n✓ Index built successfully!')
"

echo ""
echo "=========================================="
echo "✓ TASK 1 COMPLETED"
echo "=========================================="
