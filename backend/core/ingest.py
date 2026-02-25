"""
PDF Ingestion Engine for DSA Notes
Handles PDF processing, chunking with C++ code preservation, and vector storage
"""

import os
import re
from typing import List, Dict, Any
import PyPDF2
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import pinecone
from pinecone import Pinecone, ServerlessSpec
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DSANotesIngestor:
    def __init__(self, pinecone_api_key: str, pinecone_environment: str, 
                 google_api_key: str, index_name: str):
        self.pinecone_api_key = pinecone_api_key
        self.pinecone_environment = pinecone_environment
        self.google_api_key = google_api_key
        self.index_name = index_name
        
        # Initialize Google embeddings
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",
            google_api_key=google_api_key
        )
        
        # Initialize Pinecone
        self.pc = Pinecone(api_key=pinecone_api_key)
        self._ensure_index_exists()
        
        # Get the index
        self.index = self.pc.Index(index_name)
        
        # Initialize text splitter with DSA-specific settings
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=[
                "\n```cpp\n",  # C++ code block start
                "\n```\n",     # Code block end
                "\n```c++\n",  # Alternative C++ syntax
                "\n\n",        # Double newline
                "\n",          # Single newline
                ".",           # Sentence end
                " ",           # Word boundary
                ""             # Character level
            ],
            keep_separator=True  # Keep separators to maintain code block integrity
        )
    
    def _ensure_index_exists(self) -> None:
        """Check if Pinecone index exists, create if it doesn't"""
        try:
            existing_indexes = [index.name for index in self.pc.list_indexes()]
            
            if self.index_name not in existing_indexes:
                logger.info(f"Creating new Pinecone index: {self.index_name}")
                self.pc.create_index(
                    name=self.index_name,
                    dimension=768,  # Google text-embedding-004 dimension
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud="gcp",
                        region=self.pinecone_environment
                    )
                )
                logger.info("Index created successfully")
            else:
                logger.info(f"Using existing Pinecone index: {self.index_name}")
                
        except Exception as e:
            logger.error(f"Error managing Pinecone index: {e}")
            raise
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF file"""
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text = ""
                
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text()
                    
            logger.info(f"Extracted text from PDF: {len(text)} characters")
            return text
            
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise
    
    def preprocess_dsa_text(self, text: str) -> str:
        """Preprocess text to better handle DSA content"""
        # Normalize code block markers
        text = re.sub(r'```\s*c\+\+', '```cpp', text, flags=re.IGNORECASE)
        text = re.sub(r'```\s*C\+\+', '```cpp', text, flags=re.IGNORECASE)
        
        # Ensure proper spacing around code blocks
        text = re.sub(r'```cpp\n?', '\n```cpp\n', text)
        text = re.sub(r'\n?```\n?', '\n```\n', text)
        
        # Clean up excessive whitespace while preserving code formatting
        lines = text.split('\n')
        cleaned_lines = []
        in_code_block = False
        
        for line in lines:
            if line.strip().startswith('```'):
                in_code_block = not in_code_block
                cleaned_lines.append(line)
            elif in_code_block:
                # Preserve original formatting in code blocks
                cleaned_lines.append(line)
            else:
                # Clean up text outside code blocks
                cleaned_line = ' '.join(line.split())
                if cleaned_line:
                    cleaned_lines.append(cleaned_line)
        
        return '\n'.join(cleaned_lines)
    
    def create_smart_chunks(self, text: str) -> List[Dict[str, Any]]:
        """Create chunks with special handling for C++ code blocks"""
        preprocessed_text = self.preprocess_dsa_text(text)
        
        # First, identify and protect code blocks
        code_blocks = []
        code_pattern = r'```cpp\n(.*?)\n```'
        
        for match in re.finditer(code_pattern, preprocessed_text, re.DOTALL):
            code_blocks.append({
                'start': match.start(),
                'end': match.end(),
                'content': match.group(0)
            })
        
        # Split the text using our custom splitter
        chunks = self.text_splitter.split_text(preprocessed_text)
        
        # Process chunks to add metadata
        processed_chunks = []
        for i, chunk in enumerate(chunks):
            # Check if chunk contains code
            has_cpp_code = '```cpp' in chunk
            
            # Extract any algorithms or data structure names
            ds_patterns = [
                r'\b(array|linked list|stack|queue|tree|graph|heap|hash table|binary search tree|trie)\b',
                r'\b(sorting|searching|dynamic programming|recursion|backtracking|greedy)\b',
                r'\b(BFS|DFS|Dijkstra|Kruskal|Prim|Floyd Warshall)\b'
            ]
            
            topics = []
            for pattern in ds_patterns:
                matches = re.findall(pattern, chunk, re.IGNORECASE)
                topics.extend(matches)
            
            processed_chunks.append({
                'content': chunk,
                'metadata': {
                    'chunk_id': i,
                    'has_code': has_cpp_code,
                    'topics': list(set(topics)),
                    'length': len(chunk)
                }
            })
        
        logger.info(f"Created {len(processed_chunks)} chunks")
        return processed_chunks
    
    def ingest_pdf(self, pdf_path: str, doc_metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Complete PDF ingestion pipeline"""
        try:
            logger.info(f"Starting ingestion of: {pdf_path}")
            
            # Extract text from PDF
            text = self.extract_text_from_pdf(pdf_path)
            
            # Create smart chunks
            chunks = self.create_smart_chunks(text)
            
            # Generate embeddings and store in Pinecone
            vectors_to_upsert = []
            
            for chunk in chunks:
                # Generate embedding
                embedding = self.embeddings.embed_query(chunk['content'])
                
                # Prepare metadata
                metadata = {
                    'content': chunk['content'],
                    'source': os.path.basename(pdf_path),
                    'chunk_id': chunk['metadata']['chunk_id'],
                    'has_code': chunk['metadata']['has_code'],
                    'topics': chunk['metadata']['topics'],
                    'length': chunk['metadata']['length']
                }
                
                # Add custom metadata if provided
                if doc_metadata:
                    metadata.update(doc_metadata)
                
                vectors_to_upsert.append({
                    'id': f"{os.path.basename(pdf_path)}_chunk_{chunk['metadata']['chunk_id']}",
                    'values': embedding,
                    'metadata': metadata
                })
            
            # Batch upsert to Pinecone
            batch_size = 100
            for i in range(0, len(vectors_to_upsert), batch_size):
                batch = vectors_to_upsert[i:i + batch_size]
                self.index.upsert(vectors=batch)
            
            logger.info(f"Successfully ingested {len(chunks)} chunks from {pdf_path}")
            
            return {
                'status': 'success',
                'file': pdf_path,
                'chunks_created': len(chunks),
                'vectors_stored': len(vectors_to_upsert)
            }
            
        except Exception as e:
            logger.error(f"Error during ingestion: {e}")
            return {
                'status': 'error',
                'file': pdf_path,
                'error': str(e)
            }
    
    def query_similar_chunks(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Query for similar chunks from the vector database"""
        try:
            # Generate query embedding
            query_embedding = self.embeddings.embed_query(query)
            
            # Query Pinecone
            results = self.index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True,
                include_values=False
            )
            
            # Process results
            chunks = []
            for match in results['matches']:
                chunks.append({
                    'content': match['metadata']['content'],
                    'score': match['score'],
                    'source': match['metadata']['source'],
                    'has_code': match['metadata'].get('has_code', False),
                    'topics': match['metadata'].get('topics', [])
                })
            
            return chunks
            
        except Exception as e:
            logger.error(f"Error querying chunks: {e}")
            return []