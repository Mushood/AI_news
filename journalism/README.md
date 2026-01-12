# ✍️ Journalism Module

An advanced AI-powered article generation system built with **LangGraph** that orchestrates a sophisticated 10-step workflow for creating comprehensive investigative articles. Combines external research (BBC News), temporal analysis, RAG-powered deep research, fact-checking, and intelligent compilation.

## 🎯 Overview

The Journalism module represents a state-of-the-art approach to automated journalism, using LangGraph to orchestrate complex multi-step workflows. It performs comprehensive research across multiple time periods, validates facts, and compiles professional-grade articles with full source attribution.

## ✨ Key Features

### 🔄 LangGraph Workflow Orchestration
- **Stateful workflows**: Maintains context across 10 distinct steps
- **Conditional logic**: Intelligent decision-making at each stage
- **Error recovery**: Robust retry mechanisms and fallbacks
- **Progress tracking**: Real-time workflow state monitoring

### 🔍 Multi-Source Research
- **BBC News integration**: External source research via Google search
- **Temporal analysis**: Research across current, 1-year, and 1-2 year periods
- **RAG-powered deep dives**: Semantic search across news corpus
- **Source aggregation**: Automatic collection of all URLs used

### ✅ Fact-Checking System
- **LLM-based verification**: Validates facts against sources
- **Confidence scoring**: Quantitative fact-checking metrics
- **Section filtering**: Removes unverified content
- **Cross-reference validation**: Multiple source verification

### 📝 Intelligent Article Generation
- **Topic decomposition**: Breaks topics into research questions
- **Section-by-section writing**: Structured content generation
- **Coherent compilation**: Smooth narrative flow
- **Professional formatting**: Journalistic style output

## 🏗️ Architecture

### 10-Step Workflow

1. **Topic Breakdown** → Decompose topic into research questions + temporal evaluation
2. **BBC Research** → Search and extract 2 BBC News articles
3. **Deep Research (Current)** → RAG queries on current articles
4. **Deep Research (1yr)** → RAG queries on 1-year-old articles
5. **Deep Research (1-2yr)** → RAG queries on 1-2-year-old articles
6. **Section Compilation** → Write sections based on research
7. **Fact Checking** → Verify each section against sources
8. **Section Elimination** → Remove unverified sections
9. **Source Collection** → Aggregate all URLs used
10. **Final Compilation** → Compile verified sections into article

### State Management

```python
class ArticleState(TypedDict):
    topic: str
    research_questions: List[str]
    bbc_articles: List[Dict]
    research_results_current: Dict
    research_results_1yr: Dict
    research_results_1_2yr: Dict
    outline: Dict
    compiled_sections: Dict
    fact_check_results: Dict
    verified_sections: List[str]
    final_article: str
    sources: List[Dict]
```

## 🛠️ Management Commands

### Generate Article
```bash
python manage.py write_article \
    --topic "Tourism in Mauritius" \
    --model llama3.2
```

### Resume Article
```bash
python manage.py write_article \
    --article-id 5 \
    --model llama3.2
```

## 🗄️ Data Models

### `Article`
Comprehensive article generation state:
- **Input**: Initial prompt, topic
- **Research**: Questions, BBC articles, RAG results (3 time periods)
- **Writing**: Outline, compiled sections
- **Fact-checking**: Verification results, verified sections
- **Output**: Final article, sources list
- **Metadata**: Status, progress, errors, iterations

## 🔧 Core Tools

### 1. BBC News Research Tool
```python
bbc_news_research(query: str, num_results: int = 2)
```
- Google search integration
- BBC News filtering
- Content extraction with BeautifulSoup
- Date and title parsing

### 2. Deep Dive Research Tool
```python
deep_dive_research(question: str, date_range: Optional[Tuple], top_k: int)
```
- RAG query execution
- Date-based filtering
- Source URL extraction
- Story metadata retrieval

### 3. Fact Checker Tool
```python
fact_check_section(section_content: str, sources: List, bbc_articles: List, llm)
```
- LLM-based verification
- Confidence scoring (0.0-1.0)
- Issue identification
- Cross-reference validation

### 4. Writer Tool
```python
write_section(section_name: str, research_data: Dict, outline: Dict, llm)
```
- Research synthesis
- Temporal data integration
- Section generation
- Context-aware writing

## 💡 Technical Highlights

### LangGraph Integration
- **StateGraph**: Complex workflow orchestration
- **Node definitions**: Modular, testable components
- **Edge management**: Conditional and sequential flows
- **State persistence**: Resumable workflows

### Error Handling & Resilience
- **Retry logic**: 3-attempt retry with exponential backoff
- **Timeout management**: Extended timeouts for long operations
- **Fallback strategies**: Graceful degradation
- **Error logging**: Comprehensive error tracking

### Source Management
- **Automatic collection**: Aggregates all URLs used
- **Deduplication**: Prevents duplicate sources
- **Metadata enrichment**: Title, date, source type
- **URL validation**: Ensures accessible links

### Fact-Checking Intelligence
- **Confidence thresholds**: Configurable verification levels
- **Multi-source validation**: Cross-reference checking
- **Section filtering**: Removes low-confidence content
- **Fallback handling**: Uses all sections if none pass

## 📊 Workflow Visualization

```
Topic → Research Questions
  ↓
BBC News Search → 2 Articles
  ↓
RAG Research (Current) → Answers + Sources
  ↓
RAG Research (1yr) → Historical Context
  ↓
RAG Research (1-2yr) → Trend Analysis
  ↓
Section Writing → Structured Content
  ↓
Fact Checking → Verification
  ↓
Section Filtering → Verified Content
  ↓
Source Collection → All URLs
  ↓
Final Compilation → Complete Article
```

## 🎨 Admin Interface

Comprehensive Django admin with:
- **Progress tracking**: Visual progress indicators
- **Source display**: Clickable URLs with metadata
- **Research visualization**: JSON field formatting
- **Error inspection**: Detailed error logs
- **Status monitoring**: Real-time workflow state

## 🔗 Integration

- **News Module**: RAG services for research
- **Crawl Module**: Story URL retrieval
- **Investigation Module**: Deep dive capabilities
- **LangGraph**: Workflow orchestration
- **LangChain**: LLM interactions

## 🎓 Skills Demonstrated

- **LangGraph**: Advanced workflow orchestration
- **State Management**: Complex stateful workflows
- **Multi-step AI Pipelines**: Coordinated LLM operations
- **Temporal Analysis**: Time-based research strategies
- **Fact-Checking Systems**: AI-powered verification
- **Source Attribution**: Complete citation management
- **Error Recovery**: Robust retry and fallback mechanisms
- **Database Design**: Complex JSON field management
- **API Design**: Clean command-line interfaces
- **BeautifulSoup**: Advanced web scraping
- **Google Search Integration**: External API usage

## 🚀 Use Cases

- **Investigative Journalism**: Comprehensive topic research
- **Trend Analysis**: Multi-period comparative analysis
- **Research Reports**: Structured, cited articles
- **Content Generation**: AI-assisted writing
- **Fact-Checked Content**: Verified article creation

## 📈 Performance Features

- **Parallel Research**: Concurrent RAG queries
- **Efficient State Management**: Minimal database overhead
- **Smart Caching**: Reduced redundant operations
- **Resumable Workflows**: Continue from any point
- **Progress Tracking**: Real-time status updates

## 🎯 Unique Selling Points

1. **Complete Automation**: End-to-end article generation
2. **Source Transparency**: Full URL attribution
3. **Temporal Intelligence**: Multi-period analysis
4. **Fact Verification**: Built-in fact-checking
5. **Professional Quality**: Journalistic standards
6. **Resumable Workflows**: Never lose progress
7. **Extensible Design**: Easy to add new tools/steps

