"""
LLM Generation pipeline for RAG Agent.
Implements prompt templating and context injection for answer generation.
"""

import os
from typing import Optional, Dict, Any, List
import logging

import requests

from utils import logger as base_logger

logger = base_logger


class LLMConfig:
    """Configuration for LLM."""
    
    def __init__(self, api_provider: str = "ollama", model: str = "mistral",
                 temperature: float = 0.7, max_tokens: int = 500, top_p: float = 0.9):
        """
        Initialize LLM config.
        
        Args:
            api_provider: API provider (ollama, anthropic, openai, groq, etc.)
            model: Model name
            temperature: Generation temperature
            max_tokens: Maximum tokens to generate
            top_p: Top-p sampling parameter
        """
        self.api_provider = api_provider
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.top_p = top_p


class PromptTemplate:
    """Prompt template for RAG."""
    
    DEFAULT_TEMPLATE = """You are a helpful AI assistant. Use the provided context to answer the question accurately.
If the answer is not in the context, say "I don't have enough information to answer this question based on the provided documents."

Context:
{context}

Question: {question}

Please provide a clear and concise answer, citing the sources where relevant."""
    
    def __init__(self, template: Optional[str] = None):
        """
        Initialize prompt template.
        
        Args:
            template: Custom template or None for default
        """
        self.template = template or self.DEFAULT_TEMPLATE
    
    def format(self, context: str, question: str) -> str:
        """
        Format prompt with context and question.
        
        Args:
            context: Retrieved context
            question: User question
            
        Returns:
            Formatted prompt
        """
        return self.template.format(context=context, question=question)


class Generator:
    """LLM-based answer generator."""
    
    def __init__(self, config: Optional[LLMConfig] = None, 
                 prompt_template: Optional[PromptTemplate] = None):
        """
        Initialize generator.
        
        Args:
            config: LLM configuration
            prompt_template: Prompt template
        """
        self.config = config or LLMConfig()
        self.prompt_template = prompt_template or PromptTemplate()
        
        logger.info(f"Initialized Generator with {self.config.api_provider}/{self.config.model}")
    
    def generate_with_context(self, question: str, context: str) -> str:
        """
        Generate answer with context.
        
        Args:
            question: User question
            context: Retrieved context
            
        Returns:
            Generated answer
        """
        # Format prompt
        prompt = self.prompt_template.format(context=context, question=question)
        
        logger.info(f"Generating answer for question: {question[:100]}...")
        
        try:
            if self.config.api_provider.lower() == "ollama":
                return self._generate_ollama(prompt)
            elif self.config.api_provider.lower() == "groq":
                return self._generate_groq(prompt)
            elif self.config.api_provider.lower() == "anthropic":
                return self._generate_anthropic(prompt)
            elif self.config.api_provider.lower() == "openai":
                return self._generate_openai(prompt)
            else:
                logger.warning(f"Unknown API provider: {self.config.api_provider}")
                return self._generate_ollama(prompt)  # Fallback to Ollama
        except Exception as e:
            logger.error(f"Error generating answer: {str(e)}")
            raise
    
    def _generate_ollama(self, prompt: str) -> str:
        """
        Generate using Ollama local model.
        
        Args:
            prompt: Formatted prompt
            
        Returns:
            Generated text
        """
        logger.info(f"Using Ollama model: {self.config.model}")
        
        url = "http://localhost:11434/api/generate"
        
        payload = {
            "model": self.config.model,
            "prompt": prompt,
            "temperature": self.config.temperature,
            "top_p": self.config.top_p,
            "stream": False
        }
        
        try:
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            
            result = response.json()
            answer = result.get("response", "").strip()
            
            logger.info("Generated answer using Ollama")
            return answer
        except requests.exceptions.ConnectionError:
            logger.error("Could not connect to Ollama. Make sure it's running at http://localhost:11434")
            raise
    
    def _generate_groq(self, prompt: str) -> str:
        """
        Generate using Groq API.
        
        Args:
            prompt: Formatted prompt
            
        Returns:
            Generated text
        """
        logger.info(f"Using Groq model: {self.config.model}")
        
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY environment variable not set")
        
        from groq import Groq
        
        client = Groq(api_key=api_key)
        
        message = client.messages.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        answer = message.content[0].text.strip()
        logger.info("Generated answer using Groq")
        return answer
    
    def _generate_anthropic(self, prompt: str) -> str:
        """
        Generate using Anthropic Claude API.
        
        Args:
            prompt: Formatted prompt
            
        Returns:
            Generated text
        """
        logger.info(f"Using Anthropic model: {self.config.model}")
        
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")
        
        import anthropic
        
        client = anthropic.Anthropic(api_key=api_key)
        
        message = client.messages.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        answer = message.content[0].text.strip()
        logger.info("Generated answer using Anthropic")
        return answer
    
    def _generate_openai(self, prompt: str) -> str:
        """
        Generate using OpenAI API.
        
        Args:
            prompt: Formatted prompt
            
        Returns:
            Generated text
        """
        logger.info(f"Using OpenAI model: {self.config.model}")
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        
        from openai import OpenAI
        
        client = OpenAI(api_key=api_key)
        
        response = client.chat.completions.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            top_p=self.config.top_p,
            messages=[
                {"role": "system", "content": "You are a helpful AI assistant."},
                {"role": "user", "content": prompt}
            ]
        )
        
        answer = response.choices[0].message.content.strip()
        logger.info("Generated answer using OpenAI")
        return answer


class GenerationPipeline:
    """Main generation pipeline."""
    
    def __init__(self, config: Optional[LLMConfig] = None,
                 prompt_template: Optional[PromptTemplate] = None):
        """
        Initialize generation pipeline.
        
        Args:
            config: LLM configuration
            prompt_template: Prompt template
        """
        self.generator = Generator(config, prompt_template)
        logger.info("Initialized GenerationPipeline")
    
    def generate(self, question: str, context: str) -> Dict[str, Any]:
        """
        Generate answer with context.
        
        Args:
            question: User question
            context: Retrieved context
            
        Returns:
            Generation result with answer and metadata
        """
        try:
            answer = self.generator.generate_with_context(question, context)
            
            result = {
                "question": question,
                "answer": answer,
                "model": self.generator.config.model,
                "provider": self.generator.config.api_provider,
                "status": "success"
            }
            
            logger.info("Generation pipeline complete")
            return result
        except Exception as e:
            logger.error(f"Generation failed: {str(e)}")
            return {
                "question": question,
                "answer": f"Error generating answer: {str(e)}",
                "model": self.generator.config.model,
                "provider": self.generator.config.api_provider,
                "status": "error"
            }
    
    def extract_citations(self, answer: str, context: str) -> List[Dict[str, Any]]:
        """
        Extract citations from answer based on context.
        
        Args:
            answer: Generated answer
            context: Retrieved context
            
        Returns:
            List of citations
        """
        citations = []
        
        # Simple citation extraction: look for source patterns in answer
        import re
        
        # Pattern: [Source: filename]
        pattern = r'\[Source: ([^\]]+)\]'
        matches = re.findall(pattern, answer)
        
        for match in matches:
            citations.append({
                "source": match,
                "type": "direct"
            })
        
        logger.info(f"Extracted {len(citations)} citations from answer")
        return citations


# Custom prompt templates
class RAGPromptTemplates:
    """Collection of RAG prompt templates."""
    
    @staticmethod
    def factual_qa() -> PromptTemplate:
        """Factual Q&A template."""
        template = """You are a factual Q&A assistant. Based on the provided documents, answer the following question accurately and concisely.

Context:
{context}

Question: {question}

Answer based only on the provided context. If the answer is not found, respond with "The provided documents do not contain information about this topic."
"""
        return PromptTemplate(template)
    
    @staticmethod
    def summary() -> PromptTemplate:
        """Summary template."""
        template = """You are a document summarizer. Summarize the provided context in a concise manner.

Context:
{context}

Question: {question}

Provide a clear summary highlighting the key points."""
        return PromptTemplate(template)
    
    @staticmethod
    def analysis() -> PromptTemplate:
        """Analysis template."""
        template = """You are an expert analyst. Analyze the provided context to answer the following question with depth and insight.

Context:
{context}

Question: {question}

Provide a thorough analysis citing specific information from the context."""
        return PromptTemplate(template)


# Example usage
if __name__ == "__main__":
    # Example context
    context = """[Source: sample.txt (Score: 0.95)]
RAG systems combine retrieval and generation capabilities. They first retrieve relevant documents from a knowledge base, 
then use those documents as context for generating accurate answers. This approach improves accuracy and reliability.
---"""
    
    # Example question
    question = "What is a RAG system?"
    
    # Create pipeline
    config = LLMConfig(api_provider="ollama", model="mistral", temperature=0.7, max_tokens=500)
    pipeline = GenerationPipeline(config)
    
    # Generate answer
    result = pipeline.generate(question, context)
    
    print(f"Question: {result['question']}")
    print(f"Answer: {result['answer']}")
    print(f"Status: {result['status']}")
