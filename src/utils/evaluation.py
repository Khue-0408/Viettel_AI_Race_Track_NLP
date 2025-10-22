"""Evaluation utilities for scoring extraction and QA"""
import pandas as pd
from pathlib import Path
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class Evaluator:
    """Evaluate extraction and QA performance"""
    
    def __init__(self):
        pass
    
    def halves_score(self, k: int, c: int, w: int) -> float:
        """
        Calculate Halves Method score for single question
        
        Args:
            k: Number of correct answers
            c: Number of correct answers chosen
            w: Number of wrong answers chosen
            
        Returns:
            Score (1.0, 0.5, or 0.0)
        """
        e = (k - c) + w
        
        if e == 0:
            return 1.0
        elif e == 1:
            return 0.5
        else:
            return 0.0
    
    def evaluate_qa(
        self, 
        predictions_file: Path,
        ground_truth_file: Path
    ) -> Dict[str, float]:
        """
        Evaluate QA predictions using Halves Method
        
        Args:
            predictions_file: Path to predictions (answer.md)
            ground_truth_file: Path to ground truth answers
            
        Returns:
            Dict with scores
        """
        # Load predictions
        with open(predictions_file, 'r', encoding='utf-8') as f:
            pred_lines = f.read().strip().split('\n')
        
        # Parse predictions (format: num\nanswers\nnum\nanswers...)
        predictions = []
        for i in range(0, len(pred_lines), 2):
            if i + 1 < len(pred_lines):
                num = int(pred_lines[i])
                answers = pred_lines[i+1].replace(',', '').replace(' ', '')
                answers = list(answers)
                predictions.append({'num': num, 'answers': answers})
        
        # Load ground truth (assuming CSV with columns: k, correct_answers)
        # This is a placeholder - adjust based on actual ground truth format
        df_truth = pd.read_csv(ground_truth_file)
        
        scores = []
        for idx, pred in enumerate(predictions):
            if idx >= len(df_truth):
                break
            
            truth = df_truth.iloc[idx]
            k = int(truth['num_correct'])  # Adjust column name
            true_answers = set(truth['correct_answers'].split(','))  # Adjust format
            
            pred_answers = set(pred['answers'])
            
            c = len(true_answers & pred_answers)  # Correct chosen
            w = len(pred_answers - true_answers)  # Wrong chosen
            
            score = self.halves_score(k, c, w)
            scores.append(score)
        
        avg_score = sum(scores) / len(scores) if scores else 0.0
        
        return {
            'score': avg_score * 100,  # Normalize to 100
            'total_questions': len(scores),
            'perfect_answers': sum(1 for s in scores if s == 1.0),
            'half_answers': sum(1 for s in scores if s == 0.5),
            'zero_answers': sum(1 for s in scores if s == 0.0),
        }
    
    def quick_qa_check(self, predictions_file: Path) -> Dict:
        """Quick sanity check of QA predictions"""
        with open(predictions_file, 'r', encoding='utf-8') as f:
            lines = f.read().strip().split('\n')
        
        num_questions = len(lines) // 2
        
        # Check format
        issues = []
        for i in range(0, len(lines), 2):
            if i + 1 >= len(lines):
                issues.append(f"Line {i}: Missing answer line")
                continue
            
            # Check num is valid
            try:
                num = int(lines[i])
                if num < 1 or num > 4:
                    issues.append(f"Line {i}: Invalid num_correct: {num}")
            except ValueError:
                issues.append(f"Line {i}: Not a number: {lines[i]}")
            
            # Check answers
            answers = lines[i+1].replace(',', '').replace(' ', '')
            for a in answers:
                if a not in ['A', 'B', 'C', 'D']:
                    issues.append(f"Line {i+1}: Invalid answer: {a}")
        
        return {
            'num_questions': num_questions,
            'format_valid': len(issues) == 0,
            'issues': issues
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    evaluator = Evaluator()
    
    # Test Halves Method
    print("Halves Method Examples:")
    print(f"k=2, c=2, w=0 (perfect): {evaluator.halves_score(2, 2, 0)}")
    print(f"k=2, c=1, w=0 (missed 1): {evaluator.halves_score(2, 1, 0)}")
    print(f"k=2, c=2, w=1 (1 extra): {evaluator.halves_score(2, 2, 1)}")
    print(f"k=2, c=1, w=1 (e=2): {evaluator.halves_score(2, 1, 1)}")
    
    # Test quick check
    test_file = Path('answer.md')
    if test_file.exists():
        result = evaluator.quick_qa_check(test_file)
        print(f"\nQuick Check: {result}")
