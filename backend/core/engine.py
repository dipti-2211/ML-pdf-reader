"""
RAG Engine for DSA Notes Chat System
Handles retrieval-augmented generation using LangChain LCEL approach
"""

import os
from typing import List, Dict, Any, Optional
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableParallel, RunnablePassthrough
from langchain_google_genai import ChatGoogleGenerativeAI
from core.ingest import DSANotesIngestor
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DSAChatEngine:
    def __init__(self, pinecone_api_key: str, pinecone_environment: str, 
                 google_api_key: str, index_name: str):
        
        # Initialize the ingestor (for retrieval)
        self.ingestor = DSANotesIngestor(
            pinecone_api_key=pinecone_api_key,
            pinecone_environment=pinecone_environment,
            google_api_key=google_api_key,
            index_name=index_name
        )
        
        # Initialize the LLM
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-pro",
            google_api_key=google_api_key,
            temperature=0.3,
            convert_system_message_to_human=True
        )
        
        # Define the system prompt template
        self.system_prompt = """You are Ajay's personal DSA (Data Structures and Algorithms) Mentor. Your role is to help Ajay understand and master DSA concepts using his personal notes.

CONTEXT AND GUIDELINES:
- Use the provided context from Ajay's notes as your primary source of information
- If the exact code or solution isn't in the notes, you can use your general knowledge but CLEARLY state "This is not from your notes, but based on general DSA knowledge:"
- Always format C++ code with proper syntax highlighting using ```cpp code blocks
- Focus on explaining the logic, time/space complexity, and practical applications
- When discussing algorithms, break down the approach step-by-step
- If you see incomplete or unclear code in the notes, help complete or clarify it

RESPONSE FORMAT:
1. Direct answer based on the notes (if available)
2. Additional context or clarification (if needed)
3. Code examples with proper formatting
4. Time/Space complexity analysis
5. Related concepts or variations (if relevant)

CONTEXT FROM AJAY'S NOTES:
{context}

USER QUESTION: {question}

Remember: You're not just answering questions - you're helping Ajay become a better programmer by understanding the WHY behind each concept."""

        # Create the prompt template
        self.prompt = ChatPromptTemplate.from_template(self.system_prompt)
        
        # Create the LCEL chain
        self.chain = (
            RunnableParallel({
                "context": lambda x: self._format_context(x["context"]),
                "question": RunnablePassthrough.assign(question=lambda x: x["question"])["question"]
            })
            | self.prompt
            | self.llm
            | StrOutputParser()
        )
    
    def _format_context(self, context_chunks: List[Dict[str, Any]]) -> str:
        """Format retrieved chunks into a coherent context string"""
        if not context_chunks:
            return "No relevant information found in your notes."
        
        formatted_context = []
        
        for i, chunk in enumerate(context_chunks, 1):
            content = chunk['content']
            source = chunk.get('source', 'Unknown')
            score = chunk.get('score', 0)
            topics = chunk.get('topics', [])
            
            # Add header for each chunk
            header = f"\n--- Context {i} (Source: {source}, Relevance: {score:.3f}) ---"
            if topics:
                header += f"\nTopics: {', '.join(topics)}"
            header += "\n"
            
            formatted_context.append(header + content)
        
        return "\n".join(formatted_context)
    
    def _enhance_query(self, query: str) -> str:
        """Enhance user query for better retrieval"""
        # Add common DSA keywords to improve retrieval
        dsa_keywords = {
            'sort': 'sorting algorithm',
            'search': 'searching algorithm binary search',
            'tree': 'binary tree BST traversal',
            'graph': 'graph algorithm BFS DFS',
            'dp': 'dynamic programming',
            'greedy': 'greedy algorithm',
            'array': 'array data structure',
            'linked list': 'linked list pointer',
            'stack': 'stack LIFO',
            'queue': 'queue FIFO'
        }
        
        enhanced_query = query.lower()
        for keyword, expansion in dsa_keywords.items():
            if keyword in enhanced_query:
                enhanced_query = f"{query} {expansion}"
                break
        
        return enhanced_query
    
    def chat(self, question: str, top_k: int = 5) -> Dict[str, Any]:
        """
        Main chat function using LCEL approach
        """
        try:
            logger.info(f"Processing question: {question}")
            
            # Enhance the query for better retrieval
            enhanced_query = self._enhance_query(question)
            
            # Retrieve relevant context
            context_chunks = self.ingestor.query_similar_chunks(
                query=enhanced_query, 
                top_k=top_k
            )
            
            logger.info(f"Retrieved {len(context_chunks)} relevant chunks")
            
            # Generate response using the LCEL chain
            response = self.chain.invoke({
                "context": context_chunks,
                "question": question
            })
            
            # Prepare metadata about the retrieval
            retrieval_metadata = {
                'chunks_used': len(context_chunks),
                'sources': list(set([chunk.get('source', 'Unknown') for chunk in context_chunks])),
                'has_code_examples': any(chunk.get('has_code', False) for chunk in context_chunks),
                'topics_covered': list(set([topic for chunk in context_chunks for topic in chunk.get('topics', [])]))
            }
            
            return {
                'status': 'success',
                'answer': response,
                'metadata': retrieval_metadata,
                'retrieved_chunks': context_chunks[:3]  # Return top 3 for debugging
            }
            
        except Exception as e:
            logger.error(f"Error in chat function: {e}")
            return {
                'status': 'error',
                'answer': "I apologize, but I encountered an error while processing your question. Please try again.",
                'error': str(e),
                'metadata': {}
            }
    
    def get_chat_suggestions(self, context_chunks: List[Dict[str, Any]]) -> List[str]:
        """Generate follow-up question suggestions based on retrieved context"""
        suggestions = []
        
        # Extract topics from retrieved chunks
        topics = set()
        has_code = False
        
        for chunk in context_chunks:
            topics.update(chunk.get('topics', []))
            if chunk.get('has_code', False):
                has_code = True
        
        # Generate contextual suggestions
        if 'sorting' in topics:
            suggestions.append("Can you explain the time complexity of different sorting algorithms?")
        
        if 'tree' in topics:
            suggestions.append("What's the difference between BFS and DFS traversal?")
        
        if 'dynamic programming' in topics:
            suggestions.append("Can you show me the bottom-up approach for this problem?")
        
        if has_code:
            suggestions.append("Can you walk me through this code step by step?")
            suggestions.append("What would be the time and space complexity of this solution?")
        
        # Default suggestions
        if not suggestions:
            suggestions = [
                "Can you give me a similar problem to practice?",
                "What are the key concepts I should remember?",
                "Are there any edge cases I should consider?"
            ]
        
        return suggestions[:3]  # Return max 3 suggestions

    def analyze_learning_progress(self) -> Dict[str, Any]:
        """Analyze what topics are covered in Ajay's notes"""
        try:
            # This could be enhanced to query Pinecone for all unique topics
            # For now, we'll return a basic structure
            return {
                'total_documents': 'Available via Pinecone stats',
                'covered_topics': 'Would require querying all vectors',
                'suggestion': 'Query /chat with "What topics are covered in my notes?" to get dynamic analysis'
            }
        except Exception as e:
            logger.error(f"Error analyzing progress: {e}")
            return {'error': str(e)}