# 📰 News Module

A comprehensive news processing and analysis system featuring RAG (Retrieval-Augmented Generation), vector embeddings, sentiment analysis, and intelligent content summarization using state-of-the-art LLM technologies.

## 🎯 Overview

The News module transforms raw crawled content into structured, searchable, and analyzable news data. It provides advanced NLP capabilities including semantic search, content summarization, sentiment analysis, and multi-vector database support.

## ✨ Key Features

### 🔍 RAG (Retrieval-Augmented Generation)
- **Semantic search**: Vector-based similarity search using embeddings
- **Multi-database support**: ChromaDB and Pinecone integration
- **Reranking**: LLM-based relevance scoring for improved results
- **Context-aware answers**: Generated responses based on retrieved content

### 📊 Vector Embeddings
- **Multiple embedding models**: Support for various embedding strategies
- **Chunk-based storage**: Efficient content chunking and indexing
- **Metadata preservation**: Rich metadata including story IDs, dates, authors
- **Distance-based filtering**: Intelligent relevance thresholding

### 📝 Content Processing
- **HTML extraction**: BeautifulSoup-based content extraction
- **Multi-source support**: Handles defimedia, lexpress, lemauricien, 5plus
- **Date parsing**: Intelligent date extraction with timezone awareness
- **Author extraction**: Schema.org and meta tag parsing

### 🧠 AI-Powered Analysis
- **Summarization**: LLM-based article summarization
- **Sentiment analysis**: Emotion and sentiment scoring
- **Language detection**: Automatic language identification
- **Content translation**: English version generation

## 🗄️ Data Models

### `StoryCategory`
- Categorization system for news stories
- Slug-based URL generation
- Hierarchical organization

### `Story`
- Core news article model
- Links to crawled content (WebsiteSingle)
- Processing status flags (summarized, vectorized, error)
- Metadata: title, content, date_published, author

### `StoryProcessed`
- Enhanced story processing results
- Summary and summary length
- Sentiment analysis results
- English translation
- Region classification

## 🛠️ Management Commands

### Content Extraction
```bash
# Extract story content from HTML
python manage.py 1_get_stories_content
```

### Analysis
```bash
# Summarize stories using LLM
python manage.py 3_summarize_stories

# Sentiment analysis with Llama
python manage.py 2_1_analyze_sentiment_llama

# Traditional sentiment analysis
python manage.py 2_2_analyze_sentiment
```

### Vectorization
```bash
# Vectorize stories (ChromaDB)
python manage.py 4_1_vectorize_stories

# Vectorize story content
python manage.py 4_2_vectorize_content_stories

# Vectorize to Pinecone
python manage.py 4_3_vectorize_stories_pinecone
```

### RAG Queries
```bash
# Execute RAG query
python manage.py 5_rag_query
```

## 🔧 Core Services

### `StoryExtractorService`
Intelligent HTML parsing with method-specific extractors:
- **Method-specific parsers**: Custom extraction logic per news source
- **Robust fallbacks**: Multiple extraction strategies per field
- **Date normalization**: Handles French month names, multiple formats
- **Timezone awareness**: Proper datetime handling

### RAG Functions

#### `execute_rag()`
Standard RAG implementation:
- ChromaDB vector search
- Distance-based filtering
- Context window management
- Answer generation with citations

#### `execute_rag_rerank()`
Enhanced RAG with reranking:
- Initial vector retrieval
- LLM-based relevance scoring
- Top-K reranking
- Improved answer quality

#### `execute_rag_pinecone()`
Cloud-based vector search:
- Pinecone integration
- Scalable vector storage
- Production-ready deployment

## 🎨 API Endpoints

### RAG Query API
```python
POST /news/rag_query/
{
    "question": "What is the status of tourism?",
    "top_k": 5,
    "max_context_length": 4000
}
```

### RAG Query with Reranking
```python
POST /news/rag_query_rerank/
{
    "question": "What are the latest developments?",
    "top_k": 5
}
```

## 💡 Technical Highlights

### Vector Database Integration
- **ChromaDB**: Local vector storage with persistence
- **Pinecone**: Cloud-based scalable vector database
- **Embedding models**: mxbai-embed-large (1024 dimensions)
- **Metadata filtering**: Rich queryable metadata

### LLM Integration
- **Ollama**: Local LLM inference
- **Model auto-detection**: Automatic model selection
- **Context management**: Smart context window handling
- **Temperature control**: Configurable generation parameters

### Performance Optimizations
- **Batch processing**: Efficient bulk operations
- **Parallel execution**: Concurrent story processing
- **Caching**: Reduced redundant computations
- **Incremental updates**: Only process new/changed content

## 📊 Data Flow

```
Crawled HTML → Story Extraction → Content Processing → 
Summarization → Vectorization → RAG Queries → Answers
```

## 🔗 Integration Points

- **Crawl Module**: Receives HTML content from WebsiteSingle
- **Investigation Module**: Provides RAG capabilities for deep dives
- **Journalism Module**: Supplies research data for article generation

## 🎓 Skills Demonstrated

- **RAG Architecture**: Advanced retrieval-augmented generation
- **Vector Databases**: ChromaDB and Pinecone expertise
- **NLP Processing**: Summarization, sentiment analysis, translation
- **LLM Integration**: Ollama, LangChain, prompt engineering
- **API Design**: RESTful endpoints with proper error handling
- **Database Optimization**: Efficient queries and indexing
- **BeautifulSoup**: Advanced HTML parsing
- **Parallel Processing**: Concurrent operations for performance

## 📈 Use Cases

- **Semantic Search**: Find relevant articles by meaning, not keywords
- **Question Answering**: Get answers from news corpus
- **Trend Analysis**: Analyze sentiment and topics over time
- **Content Discovery**: Discover related articles
- **Research Support**: Power investigation and journalism workflows

