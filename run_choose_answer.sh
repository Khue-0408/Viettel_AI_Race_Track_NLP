#!/bin/bash
# Task 2: Question Answering Pipeline

echo "=========================================="
echo "TASK 2: QUESTION ANSWERING"
echo "=========================================="

export PYTHONPATH="${PYTHONPATH}:$(pwd)"

python3 << 'PYTHON_SCRIPT'
import pandas as pd
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from FlagEmbedding import FlagReranker
from pathlib import Path
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from src.qa.indexer import HybridIndexer
from src.qa.retriever import HybridRetriever
from src.utils.config import *

# Load models
logger.info("Loading models...")

# Load indexer and retriever
indexer = HybridIndexer(EMBEDDING_MODEL, RETRIEVAL_CONFIG)
indexer.load_index(INDEX_DIR)
retriever = HybridRetriever(indexer, RETRIEVAL_CONFIG)

# Load reranker
reranker = FlagReranker(RERANKER_MODEL, use_fp16=True)

# Load LLM with quantization
quantization_config = BitsAndBytesConfig(
    load_in_4bit=USE_QUANTIZATION,
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
) if USE_QUANTIZATION else None

tokenizer = AutoTokenizer.from_pretrained(LLM_MODEL)
model = AutoModelForCausalLM.from_pretrained(
    LLM_MODEL,
    quantization_config=quantization_config,
    device_map="auto",
    torch_dtype=torch.float16,
    trust_remote_code=True
)

logger.info("✓ Models loaded!")

# Load questions
df = pd.read_csv(QUESTION_CSV)
logger.info(f"Loaded {len(df)} questions")

def rerank_chunks(query, chunks, top_k):
    """Rerank retrieved chunks"""
    pairs = [[query, chunk['text']] for chunk in chunks]
    scores = reranker.compute_score(pairs)
    
    # Sort by reranker scores
    ranked = sorted(zip(chunks, scores), key=lambda x: x[1], reverse=True)
    return [chunk for chunk, _ in ranked[:top_k]]

def answer_question(question, choices):
    """Answer a single question"""
    # Retrieve
    retrieved = retriever.retrieve(question, top_k=RETRIEVAL_CONFIG['top_k_retrieval'])
    
    # Rerank
    reranked = rerank_chunks(question, retrieved, RETRIEVAL_CONFIG['top_k_rerank'])
    
    # Prepare context
    context = "\n\n".join([f"[{i+1}] {chunk['text']}" for i, chunk in enumerate(reranked)])
    
    # Prepare prompt
    prompt = QA_PROMPT_TEMPLATE.format(
        context=context,
        question=question,
        choice_a=choices['A'],
        choice_b=choices['B'],
        choice_c=choices['C'],
        choice_d=choices['D']
    )
    
    # Generate answer
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    outputs = model.generate(
        **inputs,
        max_new_tokens=LLM_CONFIG['max_new_tokens'],
        temperature=LLM_CONFIG['temperature'],
        top_p=LLM_CONFIG['top_p'],
        do_sample=LLM_CONFIG['do_sample'],
        repetition_penalty=LLM_CONFIG['repetition_penalty'],
    )
    
    response = tokenizer.decode(outputs[0], skip_special_tokens=True)
    
    # Extract answer from response
    return parse_answer(response)

def parse_answer(response):
    """Parse LLM response to extract answer"""
    # Look for "Số đáp án đúng: X"
    num_match = re.search(r'Số đáp án đúng:\s*(\d)', response)
    # Look for "Các đáp án đúng: A, B, C, D"
    answers_match = re.search(r'Các đáp án đúng:\s*([A-D,\s]+)', response)
    
    if num_match and answers_match:
        num_correct = int(num_match.group(1))
        answer_str = answers_match.group(1).strip()
        answers = [a.strip() for a in answer_str.replace(',', ' ').split() if a.strip() in ['A', 'B', 'C', 'D']]
        return num_correct, answers[:num_correct]
    
    # Fallback: look for any mentioned letters
    letters = re.findall(r'\b([A-D])\b', response)
    if letters:
        unique_letters = list(dict.fromkeys(letters))[:2]  # Conservative: max 2
        return len(unique_letters), unique_letters
    
    # Default fallback
    return 1, ['A']

# Process all questions
results = []
for idx, row in df.iterrows():
    logger.info(f"Processing question {idx+1}/{len(df)}")
    
    choices = {
        'A': row['A'],
        'B': row['B'],
        'C': row['C'],
        'D': row['D']
    }
    
    num_correct, answers = answer_question(row['Question'], choices)
    results.append({
        'num_correct': num_correct,
        'answers': ', '.join(answers)
    })

# Save results
output_lines = []
for r in results:
    output_lines.append(f"{r['num_correct']}\n{r['answers']}")

output_path = Path('answer.md')
with open(output_path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(output_lines))

logger.info(f"✓ Answers saved to {output_path}")
logger.info(f"Total questions answered: {len(results)}")

PYTHON_SCRIPT

echo ""
echo "=========================================="
echo "✓ TASK 2 COMPLETED"
echo "Answer saved to answer.md"
echo "=========================================="
