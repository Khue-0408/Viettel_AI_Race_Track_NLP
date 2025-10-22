"""Answer generation and parsing module"""
import re
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)

class AnswerGenerator:
    """Generate and parse answers from LLM responses"""
    
    def __init__(self):
        pass
    
    def parse_response(self, response: str) -> Tuple[int, List[str]]:
        """
        Parse LLM response to extract answer
        
        Args:
            response: Raw LLM response
            
        Returns:
            Tuple of (num_correct, list_of_answers)
        """
        # Strategy 1: Look for explicit format
        num_match = re.search(r'Số đáp án đúng:\s*(\d)', response, re.IGNORECASE)
        answers_match = re.search(r'Các đáp án đúng:\s*([A-D,\s]+)', response, re.IGNORECASE)
        
        if num_match and answers_match:
            num_correct = int(num_match.group(1))
            answer_str = answers_match.group(1).strip()
            # Extract only A, B, C, D
            answers = [a.strip() for a in re.findall(r'[A-D]', answer_str)]
            # Deduplicate while preserving order
            answers = list(dict.fromkeys(answers))
            return num_correct, answers[:num_correct]
        
        # Strategy 2: Look for "Kết luận" section
        conclusion_match = re.search(
            r'Kết luận:.*?Số đáp án đúng:\s*(\d).*?Các đáp án đúng:\s*([A-D,\s]+)',
            response,
            re.DOTALL | re.IGNORECASE
        )
        
        if conclusion_match:
            num_correct = int(conclusion_match.group(1))
            answer_str = conclusion_match.group(2).strip()
            answers = [a.strip() for a in re.findall(r'[A-D]', answer_str)]
            answers = list(dict.fromkeys(answers))
            return num_correct, answers[:num_correct]
        
        # Strategy 3: Count "Đúng" mentions in analysis
        correct_pattern = r'([A-D]):\s*(?:Đúng|ĐÚNG|đúng)'
        correct_answers = re.findall(correct_pattern, response)
        
        if correct_answers:
            correct_answers = list(dict.fromkeys(correct_answers))
            return len(correct_answers), correct_answers
        
        # Strategy 4: Fallback - look for any mentioned letters
        letters = re.findall(r'\b([A-D])\b', response)
        if letters:
            unique_letters = list(dict.fromkeys(letters))[:2]  # Conservative: max 2
            return len(unique_letters), unique_letters
        
        # Default fallback
        logger.warning(f"Could not parse response, defaulting to A")
        return 1, ['A']
    
    def format_answer(self, num_correct: int, answers: List[str]) -> str:
        """
        Format answer for submission
        
        Args:
            num_correct: Number of correct answers
            answers: List of answer letters
            
        Returns:
            Formatted answer string
        """
        # Ensure answers are sorted
        sorted_answers = sorted(answers)
        answer_str = ', '.join(sorted_answers)
        
        return f"{num_correct}\n{answer_str}"
    
    def validate_answer(self, num_correct: int, answers: List[str]) -> Tuple[int, List[str]]:
        """
        Validate and fix common issues
        
        Args:
            num_correct: Claimed number of correct answers
            answers: List of answers
            
        Returns:
            Validated (num_correct, answers)
        """
        # Remove duplicates
        answers = list(dict.fromkeys(answers))
        
        # Ensure only A, B, C, D
        answers = [a for a in answers if a in ['A', 'B', 'C', 'D']]
        
        # Fix mismatch between num_correct and actual count
        actual_count = len(answers)
        
        if actual_count != num_correct:
            logger.warning(
                f"Mismatch: claimed {num_correct} but found {actual_count} answers. "
                f"Using actual count."
            )
            num_correct = actual_count
        
        # Ensure at least 1 answer
        if num_correct == 0 or not answers:
            logger.warning("No answers found, defaulting to A")
            num_correct = 1
            answers = ['A']
        
        # Cap at 4 (max possible)
        if num_correct > 4:
            num_correct = 4
            answers = answers[:4]
        
        return num_correct, answers


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    generator = AnswerGenerator()
    
    # Test cases
    test_responses = [
        """
        Phân tích:
        - A: Đúng vì điện trở hạn chế dòng điện
        - B: Sai vì tụ điện lưu trữ năng lượng
        - C: Sai vì transistor khuếch đại
        - D: Sai vì diode chỉnh lưu
        
        Kết luận:
        Số đáp án đúng: 1
        Các đáp án đúng: A
        """,
        """
        Cả A và B đều đúng.
        Số đáp án đúng: 2
        Các đáp án đúng: A, B
        """,
        """
        Theo tài liệu, đáp án A là chính xác.
        """
    ]
    
    for i, response in enumerate(test_responses, 1):
        num, answers = generator.parse_response(response)
        formatted = generator.format_answer(num, answers)
        print(f"\nTest {i}:")
        print(f"Parsed: {num} answers - {answers}")
        print(f"Formatted:\n{formatted}")
