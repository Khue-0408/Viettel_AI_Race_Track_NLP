"""LLM Reasoning module using Qwen/Phi/Gemma"""
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class LLMReasoner:
    """LLM for reasoning and answering questions"""
    
    def __init__(self, model_name: str, use_quantization: bool = True, device: str = "auto"):
        self.model_name = model_name
        self.device = device
        
        logger.info(f"Loading LLM: {model_name}")
        
        # Setup quantization config
        self.quantization_config = None
        if use_quantization:
            self.quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
            )
            logger.info("✓ Using 4-bit quantization")
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=True
        )
        
        # Load model
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name,
            quantization_config=self.quantization_config,
            device_map=device,
            torch_dtype=torch.float16,
            trust_remote_code=True
        )
        
        logger.info("✓ LLM loaded successfully")
    
    def generate(
        self,
        prompt: str,
        max_new_tokens: int = 512,
        temperature: float = 0.1,
        top_p: float = 0.9,
        do_sample: bool = True,
        repetition_penalty: float = 1.1,
    ) -> str:
        """
        Generate text from prompt
        
        Args:
            prompt: Input prompt
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Nucleus sampling parameter
            do_sample: Whether to use sampling
            repetition_penalty: Penalty for repetition
            
        Returns:
            Generated text
        """
        # Tokenize input
        inputs = self.tokenizer(prompt, return_tensors="pt")
        
        # Move to device if not using device_map
        if self.device != "auto":
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
        
        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_p=top_p,
                do_sample=do_sample,
                repetition_penalty=repetition_penalty,
                pad_token_id=self.tokenizer.eos_token_id,
            )
        
        # Decode output
        generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Extract only the generated part (remove prompt)
        if generated_text.startswith(prompt):
            generated_text = generated_text[len(prompt):].strip()
        
        return generated_text
    
    def answer_question(
        self,
        prompt_template: str,
        context: str,
        question: str,
        choices: Dict[str, str],
        **generation_kwargs
    ) -> str:
        """
        Answer a multiple choice question
        
        Args:
            prompt_template: Template with placeholders
            context: Retrieved context
            question: Question text
            choices: Dict of choices {A: ..., B: ..., C: ..., D: ...}
            **generation_kwargs: Additional generation parameters
            
        Returns:
            Model's response
        """
        # Format prompt
        prompt = prompt_template.format(
            context=context,
            question=question,
            choice_a=choices.get('A', ''),
            choice_b=choices.get('B', ''),
            choice_c=choices.get('C', ''),
            choice_d=choices.get('D', ''),
        )
        
        # Generate answer
        response = self.generate(prompt, **generation_kwargs)
        
        return response


if __name__ == "__main__":
    from src.utils.config import LLM_MODEL, LLM_CONFIG, QA_PROMPT_TEMPLATE
    
    # Test LLM
    llm = LLMReasoner(LLM_MODEL, use_quantization=True)
    
    context = """
    Điện trở là linh kiện điện tử cơ bản có chức năng hạn chế dòng điện chạy qua mạch.
    Giá trị điện trở được đo bằng đơn vị Ohm (Ω).
    """
    
    question = "Linh kiện nào có chức năng hạn chế dòng điện?"
    choices = {
        'A': 'Điện trở',
        'B': 'Tụ điện',
        'C': 'Transistor',
        'D': 'Diode'
    }
    
    response = llm.answer_question(
        QA_PROMPT_TEMPLATE,
        context,
        question,
        choices,
        **LLM_CONFIG
    )
    
    print("Response:")
    print(response)
