from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
import torch
import time
import json
from typing import Dict, List, Optional

class LLMInterface:
    def __init__(self, model_name="gpt2", device=None):
        """
        Initialize LLM interface with specified model
        """
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model_name = model_name
        
        print(f"Loading LLM: {model_name}")
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForCausalLM.from_pretrained(model_name).to(self.device)
        self.model.eval()
        
        self.generation_config = {
            'max_length': 100,
            'num_return_sequences': 1,
            'temperature': 0.7,
            'top_p': 0.9,
            'do_sample': True,
            'pad_token_id': self.tokenizer.eos_token_id
        }
    
    def generate_text(self, prompt: str, **kwargs) -> str:
        """
        Generate text using the LLM
        """
        start_time = time.time()
        
        # Update generation config with kwargs
        config = self.generation_config.copy()
        config.update(kwargs)
        
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_length=config['max_length'],
                temperature=config['temperature'],
                top_p=config['top_p'],
                do_sample=config['do_sample'],
                pad_token_id=config['pad_token_id']
            )
        
        generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        generation_time = time.time() - start_time
        
        return {
            'generated_text': generated_text,
            'generation_time': generation_time,
            'token_count': len(self.tokenizer.tokenize(generated_text)),
            'config_used': config
        }
    
    def get_model_info(self) -> Dict:
        """
        Get information about the loaded model
        """
        return {
            'model_name': self.model_name,
            'device': str(self.device),
            'num_parameters': sum(p.numel() for p in self.model.parameters()),
            'max_position_embeddings': self.model.config.max_position_embeddings if hasattr(self.model.config, 'max_position_embeddings') else None
        }

class LLMComparison:
    def __init__(self, models=None):
        if models is None:
            models = [
                "gpt2",  # Small GPT-2
                "facebook/opt-125m",  # Small OPT model
                "EleutherAI/gpt-neo-125M"  # Small GPT-Neo
            ]
        
        self.models = {}
        for model_name in models:
            try:
                self.models[model_name] = LLMInterface(model_name)
                print(f"Successfully loaded {model_name}")
            except Exception as e:
                print(f"Failed to load {model_name}: {e}")
    
    def compare_models(self, prompt: str, **kwargs) -> Dict:
        """
        Compare multiple LLMs on the same prompt
        """
        results = {}
        
        for model_name, model_interface in self.models.items():
            print(f"Generating with {model_name}...")
            result = model_interface.generate_text(prompt, **kwargs)
            results[model_name] = result
        
        return results
    
    def benchmark_performance(self, prompts: List[str], num_runs=3) -> Dict:
        """
        Benchmark performance across different models
        """
        benchmark_results = {}
        
        for model_name, model_interface in self.models.items():
            model_results = {
                'avg_generation_time': 0,
                'avg_token_count': 0,
                'total_tokens': 0,
                'total_time': 0
            }
            
            for prompt in prompts:
                for _ in range(num_runs):
                    result = model_interface.generate_text(prompt)
                    model_results['total_time'] += result['generation_time']
                    model_results['total_tokens'] += result['token_count']
            
            total_generations = len(prompts) * num_runs
            model_results['avg_generation_time'] = model_results['total_time'] / total_generations
            model_results['avg_token_count'] = model_results['total_tokens'] / total_generations
            
            benchmark_results[model_name] = model_results
        
        return benchmark_results