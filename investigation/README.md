# 🔍 Investigation Module

An AI-powered deep dive investigation system that leverages LangChain and RAG (Retrieval-Augmented Generation) to perform comprehensive research, break down complex queries into sub-topics, and compile in-depth investigative articles.

## 🎯 Overview

The Investigation module provides sophisticated research capabilities by combining LLM reasoning with semantic search. It automatically decomposes complex questions, performs targeted research across time periods, and synthesizes findings into comprehensive reports.

## ✨ Key Features

### 🧩 Query Decomposition
- **Intelligent breakdown**: LLM-powered sub-topic identification
- **Structured analysis**: Systematic approach to complex questions
- **Context-aware**: Understands query intent and scope

### 🔎 Multi-Source Research
- **RAG integration**: Semantic search across news corpus
- **Reranking**: LLM-based relevance scoring
- **Source tracking**: Complete citation and URL tracking
- **Temporal analysis**: Research across different time periods

### 📝 Article Compilation
- **Synthesis**: Combines multiple research findings
- **Coherent narrative**: Smooth transitions and structure
- **Source attribution**: Automatic citation generation
- **Professional formatting**: Journalistic style output

## 🛠️ Management Commands

### Deep Dive Investigation (Reranking)
```bash
python manage.py deep_dive_rerank \
    --query "What is the status of tourism in Mauritius?" \
    --model llama3.2 \
    --top-k 5
```

### Deep Dive Investigation (Relevance)
```bash
python manage.py deep_dive_relevance \
    --query "What are the economic trends?" \
    --model llama3.2 \
    --top-k 5
```

### Testing
```bash
# Test Ollama connection with LangChain
python manage.py test_ollama_langchain --model llama3.2
```

## 🏗️ Architecture

### Workflow Process

1. **Query Analysis**
   - Receives complex investigation query
   - Uses LLM to break into 5-7 specific sub-topics
   - Ensures comprehensive coverage

2. **Research Phase**
   - Performs RAG query for each sub-topic
   - Retrieves relevant chunks from vector database
   - Reranks results for relevance
   - Tracks sources and citations

3. **Synthesis Phase**
   - Compiles research findings
   - Generates comprehensive article
   - Includes source URLs and reasoning

### Key Components

#### Query Breakdown
- **LangChain integration**: Uses PromptTemplate and ChatOllama
- **JSON parsing**: Structured sub-topic extraction
- **Error handling**: Robust parsing with fallbacks

#### RAG Research
- **execute_rag_rerank()**: Enhanced retrieval with reranking
- **Top-K retrieval**: Configurable result count
- **Source extraction**: Automatic URL and citation tracking

#### Article Compilation
- **Context assembly**: Combines all research findings
- **LLM generation**: Coherent article creation
- **Formatting**: Professional journalistic output

## 💡 Technical Highlights

### LangChain Integration
- **PromptTemplate**: Structured prompt engineering
- **ChatOllama**: Local LLM inference
- **LCEL (LangChain Expression Language)**: `prompt | llm` pattern
- **Error handling**: Graceful degradation

### RAG Pipeline
- **Vector search**: Semantic similarity search
- **Reranking**: LLM-based relevance scoring
- **Context management**: Smart chunk selection
- **Source tracking**: Complete citation chain

### Output Features
- **Structured reasoning**: Shows research process
- **Source URLs**: Clickable links to original articles
- **Sub-topic breakdown**: Transparent methodology
- **Statistics**: Research metrics and counts

## 📊 Example Output

```
Main Query: What is the status of tourism in Mauritius?

Sub-topics:
1. Current tourism statistics and visitor numbers
2. Tourism infrastructure and facilities
3. Government policies and initiatives
4. Challenges facing the industry
5. Future prospects and trends

[Comprehensive article with citations]

Sources:
1. Article Title - https://example.com/article
2. Another Article - https://example.com/article2
```

## 🔗 Integration

- **News Module**: Uses RAG services for research
- **Vector Database**: Queries ChromaDB/Pinecone
- **Story Model**: Retrieves source URLs and metadata

## 🎓 Skills Demonstrated

- **LangChain**: Advanced LLM orchestration
- **RAG Architecture**: Retrieval-augmented generation
- **Prompt Engineering**: Structured prompt design
- **Query Decomposition**: Complex problem breakdown
- **Research Automation**: Systematic investigation workflows
- **Source Attribution**: Citation and URL tracking
- **Error Handling**: Robust parsing and fallbacks
- **JSON Processing**: Structured data extraction

## 🚀 Use Cases

- **Investigative Journalism**: Deep dives into complex topics
- **Research Reports**: Comprehensive topic analysis
- **Trend Analysis**: Multi-faceted investigation
- **Policy Research**: Structured research workflows
- **Content Creation**: Research-backed article generation

## 📈 Performance

- **Parallel processing**: Concurrent RAG queries
- **Efficient retrieval**: Optimized vector search
- **Smart reranking**: Relevance-based filtering
- **Context optimization**: Maximum information density

