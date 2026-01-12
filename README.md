# 📰 DataWatch

An intelligent news intelligence and AI-powered journalism platform built with Django, featuring advanced web scraping, RAG (Retrieval-Augmented Generation), vector embeddings, and automated article generation using LangGraph.

## 🎯 Overview

DataWatch is a comprehensive system that crawls news websites, processes content with AI, performs semantic search, and generates fact-checked investigative articles. It combines web scraping, NLP, vector databases, and LLM orchestration to create an end-to-end journalism automation platform.

## 🏗️ Architecture

The project is organized into four core modules:

### 📥 [Crawl Module](./crawl/README.md)
Web scraping and crawling system with support for multiple crawling methods (Playwright, Chrome), pattern-based URL extraction, and pagination handling.

### 📰 [News Module](./news/README.md)
News processing pipeline featuring RAG, vector embeddings (ChromaDB/Pinecone), sentiment analysis, summarization, and semantic search capabilities.

### 🔍 [Investigation Module](./investigation/README.md)
Deep dive investigation system using LangChain to break down complex queries, perform RAG research, and compile comprehensive reports.

### ✍️ [Journalism Module](./journalism/README.md)
AI-powered article generation with LangGraph orchestrating a 10-step workflow including BBC research, temporal analysis, fact-checking, and automated compilation.

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- MySQL database
- Ollama (for LLM inference)
- Redis (for Celery, optional)

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd datawatch

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver
```

### Setup Ollama

```bash
# Install Ollama (if not already installed)
# Visit: https://ollama.ai

# Pull required models
ollama pull llama3.2
ollama pull mxbai-embed-large
```

## 💻 Usage Examples

### Generate an Article
```bash
python manage.py write_article --topic "Tourism in Mauritius"
```

### Perform Deep Dive Investigation
```bash
python manage.py deep_dive_rerank --query "What is the status of tourism?"
```

### Execute RAG Query
```bash
python manage.py 5_rag_query
```

## 🛠️ Key Technologies

- **Framework**: Django 5.2.8
- **LLM/ML**: LangChain, LangGraph, Ollama, Transformers
- **Vector DBs**: ChromaDB, Pinecone
- **Web Scraping**: Playwright, Selenium, BeautifulSoup
- **Task Queue**: Celery + Redis
- **Search**: Elasticsearch
- **Database**: MySQL

## ✨ Key Features

- 🔄 **Multi-method Web Scraping**: Playwright and Chrome-based crawling
- 🔍 **Semantic Search**: Vector-based similarity search with RAG
- 🧠 **AI-Powered Analysis**: Summarization, sentiment analysis, translation
- 📊 **Temporal Analysis**: Research across multiple time periods
- ✅ **Fact-Checking**: LLM-based verification system
- 📝 **Automated Journalism**: End-to-end article generation
- 🔗 **Source Attribution**: Complete URL and citation tracking
- 📈 **Scalable Architecture**: Supports high-volume processing

## 📚 Module Documentation

- [Crawl Module](./crawl/README.md) - Web scraping and crawling
- [News Module](./news/README.md) - RAG, vectorization, and NLP
- [Investigation Module](./investigation/README.md) - Deep dive research
- [Journalism Module](./journalism/README.md) - AI article generation

## 🎓 Skills Demonstrated

- **AI/ML**: LangGraph, LangChain, RAG, Vector Embeddings
- **Web Scraping**: Playwright, Selenium, BeautifulSoup
- **Database Design**: Django ORM, Complex relationships
- **API Design**: RESTful endpoints, Error handling
- **Workflow Orchestration**: Stateful workflows, Error recovery
- **Vector Databases**: ChromaDB, Pinecone integration
- **LLM Integration**: Ollama, Prompt engineering
- **Parallel Processing**: Concurrent operations
- **State Management**: Complex workflow state tracking

## 📊 Data Flow

```
Websites → Crawl → News Processing → Vectorization → RAG Queries → Article Generation
```

## 🔧 Configuration

Key settings in `datawatch/settings.py`:
- Database configuration (MySQL)
- Ollama host URL
- ChromaDB persistence directory
- Pinecone API keys (optional)
- Elasticsearch configuration (optional)

## 📝 License

MIT License

## 👤 Author

Mushood Badulla

---

**Note**: This project requires Ollama to be running for LLM operations. Ensure Ollama is installed and the service is accessible at the configured host.

