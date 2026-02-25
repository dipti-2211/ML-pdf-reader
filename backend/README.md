# 🧠 Ajay's DSA Notes Intelligence System

A complete Personal Document Intelligence system built specifically for Data Structures and Algorithms notes. Chat with your DSA notes using advanced RAG (Retrieval-Augmented Generation) powered by Google Gemini and Pinecone.

## 🚀 Features

- **Smart PDF Ingestion**: Specially designed to preserve C++ code blocks during chunking
- **DSA-Aware Processing**: Recognizes algorithms, data structures, and programming patterns
- **Intelligent Chat**: Chat with your notes using Google Gemini with context-aware responses
- **Code-Preserving Chunking**: Maintains integrity of C++ code examples and algorithms
- **FastAPI Backend**: RESTful API with automatic documentation
- **Vector Search**: Powered by Pinecone for semantic similarity search

## 🛠️ Tech Stack

- **Backend**: FastAPI
- **RAG Framework**: LangChain (LCEL approach)
- **LLM**: Google Gemini (GenerativeAI)
- **Vector Database**: Pinecone
- **Embeddings**: Google text-embedding-004
- **PDF Processing**: PyPDF2

## 🏗️ Project Structure

```
backend/
├── requirements.txt          # Python dependencies
├── .env.template            # Environment variables template
├── main.py                  # FastAPI application
├── core/
│   ├── __init__.py
│   ├── ingest.py           # PDF ingestion and chunking logic
│   └── engine.py           # RAG engine and chat functionality
└── README.md               # This file
```

## 📋 Setup Instructions

### 1. Prerequisites

- Python 3.8+
- Google AI Studio API Key
- Pinecone Account and API Key

### 2. Get API Keys

**Google Gemini API Key:**

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Copy the key

**Pinecone API Key:**

1. Sign up at [Pinecone](https://www.pinecone.io/)
2. Create a new project
3. Get your API key from the dashboard
4. Note your environment (e.g., `gcp-starter`, `us-west1-gcp`)

### 3. Installation

```bash
# Navigate to backend directory
cd backend

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.template .env
```

### 4. Configure Environment

Edit the `.env` file with your API keys:

```env
# Google Gemini API Key
GOOGLE_API_KEY=your_actual_google_api_key_here

# Pinecone Configuration
PINECONE_API_KEY=your_actual_pinecone_api_key_here
PINECONE_ENVIRONMENT=your_pinecone_environment_here
PINECONE_INDEX_NAME=ajay-dsa-notes

# Server Configuration
HOST=0.0.0.0
PORT=8000
```

### 5. Run the Application

```bash
# Start the server
python main.py
```

The server will start at `http://localhost:8000`

## 📖 API Usage

### Health Check

```bash
curl http://localhost:8000/health
```

### Upload DSA Notes PDF

```bash
curl -X POST "http://localhost:8000/upload" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@your_dsa_notes.pdf"
```

### Chat with Your Notes

```bash
curl -X POST "http://localhost:8000/chat" \
     -H "accept: application/json" \
     -H "Content-Type: application/json" \
     -d '{
       "question": "Explain binary search algorithm",
       "top_k": 5
     }'
```

### Interactive API Documentation

Once the server is running, visit:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## 🧩 Key Features Explained

### DSA-Specific Chunking

The system includes special logic to handle DSA notes:

- **Code Block Preservation**: Uses triple backticks as primary separators
- **Algorithm Recognition**: Identifies common DSA patterns and algorithms
- **Topic Extraction**: Automatically tags chunks with relevant DSA topics
- **C++ Code Formatting**: Maintains proper syntax highlighting

### Smart Retrieval

- **Enhanced Queries**: Automatically expands queries with DSA-related terms
- **Semantic Search**: Uses Google's text-embedding-004 for context-aware retrieval
- **Relevance Scoring**: Returns most relevant chunks with confidence scores
- **Topic Filtering**: Retrieves content based on DSA topics and patterns

### Intelligent Responses

The system prompt is designed specifically for DSA mentoring:

- **Context-Aware**: Uses your notes as the primary knowledge source
- **Code Examples**: Provides properly formatted C++ code with syntax highlighting
- **Complexity Analysis**: Includes time/space complexity discussions
- **External Knowledge**: Clearly distinguishes between notes content and general knowledge

## 🔧 Customization

### Modifying Chunk Settings

Edit `core/ingest.py` to adjust chunking parameters:

```python
self.text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,          # Adjust chunk size
    chunk_overlap=200,        # Adjust overlap
    separators=[...],         # Modify separators
)
```

### Customizing System Prompt

Edit `core/engine.py` to modify the DSA mentor personality:

```python
self.system_prompt = """Your custom prompt here..."""
```

### Adding New Features

The modular architecture makes it easy to add new features:

- **New Endpoints**: Add to `main.py`
- **Processing Logic**: Extend `core/ingest.py`
- **Chat Features**: Enhance `core/engine.py`

## 🐛 Troubleshooting

### Common Issues

1. **Missing API Keys**: Ensure all required environment variables are set
2. **Pinecone Index Issues**: The system automatically creates indexes, but check your Pinecone dashboard
3. **PDF Processing Errors**: Ensure PDFs are text-based (not scanned images)
4. **Memory Issues**: Large PDFs might require adjusting chunk sizes

### Debug Mode

Set logging level to DEBUG in the code:

```python
logging.basicConfig(level=logging.DEBUG)
```

### Testing the System

1. **Upload a test PDF**: Start with a small DSA notes PDF
2. **Ask basic questions**: "What topics are covered in my notes?"
3. **Test code queries**: "Show me binary search implementation"
4. **Check retrieval**: Look at the metadata in responses

## 🚀 Production Deployment

For production deployment:

1. **Security**: Configure CORS properly in `main.py`
2. **Environment**: Use production-grade WSGI server (gunicorn)
3. **Monitoring**: Add logging and monitoring
4. **Rate Limiting**: Implement API rate limiting
5. **Authentication**: Add user authentication if needed

## 📝 Example Queries

Here are some example questions you can ask your DSA notes:

- "Explain the binary search algorithm"
- "What's the time complexity of merge sort?"
- "Show me how to implement a binary tree traversal"
- "What are the different types of graph algorithms in my notes?"
- "Can you explain dynamic programming with examples?"
- "What's the difference between BFS and DFS?"

## 🤝 Contributing

This is a personal project template, but feel free to:

1. Fork and customize for your needs
2. Add new features or improvements
3. Share your enhancements

## 📄 License

This project is created as a learning tool and template. Use it freely for your personal projects.

---

**Happy Learning! 🎓**

_Built with ❤️ for mastering Data Structures and Algorithms_
