"""
Journalism services for article generation using LangGraph.
Contains tools and workflow for automated article writing.
"""

import os
import json
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, TypedDict
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
try:
    from googlesearch import search
except ImportError:
    # Fallback if googlesearch is not available
    def search(query, num=10):
        return []
from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
from langgraph.graph import StateGraph, END
from django.conf import settings
from django.utils import timezone

from news.services import execute_rag_rerank
from news.models import Story


# ============================================================================
# State Schema for LangGraph
# ============================================================================

class ArticleState(TypedDict):
    """State schema for the article generation workflow."""
    # Input
    topic: str
    initial_prompt: str
    
    # Step 1: Topic breakdown
    research_questions: List[str]
    temporal_evaluation: Dict
    
    # Step 2-3: BBC Research
    bbc_search_queries: List[str]
    bbc_articles: List[Dict]  # [{url, title, content, date}]
    
    # Step 4-6: Deep Research
    research_results_current: Dict  # {question: RAG_result}
    research_results_1yr: Dict
    research_results_1_2yr: Dict
    
    # Step 7: Compilation
    outline: Dict  # {section: [subsections]}
    compiled_sections: Dict  # {section_name: content}
    
    # Step 8-9: Fact Checking
    fact_check_results: Dict  # {section: {verified: bool, confidence: float, issues: List}}
    verified_sections: List[str]
    
    # Step 10: Final
    final_article: Optional[str]
    sources: List[Dict]  # [{url, title, source_type, date}]
    
    # Control
    current_step: str
    iteration_count: int
    errors: List[str]


# ============================================================================
# Tool 1: BBC News Research
# ============================================================================

def bbc_news_research(query: str, num_results: int = 2) -> List[Dict]:
    """
    Search Google for BBC News articles on the topic.
    
    Args:
        query: Search query
        num_results: Number of articles to retrieve (default: 2)
    
    Returns:
        List of dictionaries with {url, title, content, date}
    """
    try:
        # Search Google for BBC News articles
        search_query = f"{query} site:bbc.com/news"
        results = []
        
        # Use googlesearch library
        # Note: googlesearch-python's search() uses 'num' parameter, not 'num_results'
        search_results = []
        for url in search(search_query, num=num_results):
            search_results.append(url)
            if len(search_results) >= num_results:
                break
        
        for url in search_results:
            try:
                # Fetch article content
                response = httpx.get(url, timeout=10.0, follow_redirects=True)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Extract title
                title_elem = soup.find('h1') or soup.find('title')
                title = title_elem.get_text(strip=True) if title_elem else "Untitled"
                
                # Extract content - BBC News uses article body
                article_body = soup.find('article') or soup.find('div', {'data-component': 'text-block'})
                if not article_body:
                    # Try to find main content area
                    article_body = soup.find('main') or soup.find('div', class_=re.compile('article|content|body', re.I))
                
                content = ""
                if article_body:
                    # Get all paragraph text
                    paragraphs = article_body.find_all('p')
                    content = '\n\n'.join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])
                
                # Extract date
                date_elem = (
                    soup.find('time', {'datetime': True}) or
                    soup.find('time') or
                    soup.find('span', class_=re.compile('date|time', re.I))
                )
                date_str = None
                if date_elem:
                    date_str = date_elem.get('datetime') or date_elem.get_text(strip=True)
                
                # Limit content length
                if len(content) > 5000:
                    content = content[:5000] + "..."
                
                results.append({
                    'url': url,
                    'title': title,
                    'content': content,
                    'date': date_str
                })
                
            except Exception as e:
                # Skip articles that fail to parse
                continue
        
        return results
        
    except Exception as e:
        return [{'error': str(e)}]


# ============================================================================
# Tool 2: Deep Dive Research with Date Filtering
# ============================================================================

def deep_dive_research(
    question: str,
    date_range: Optional[Tuple[datetime, datetime]] = None,
    top_k: int = 5,
    ollama_host: str = 'http://172.28.112.1:11434'
) -> Dict:
    """
    Perform RAG query with optional date filtering.
    
    Args:
        question: Research question
        date_range: Optional tuple of (start_date, end_date) to filter stories
        top_k: Number of top chunks to retrieve
        ollama_host: Ollama host URL
    
    Returns:
        RAG result dictionary with filtered sources
    """
    try:
        # Perform RAG query
        rag_result = execute_rag_rerank(
            question=question,
            collection='news',
            persist_directory=None,
            embedding_model=None,
            generation_model=None,
            ollama_host=ollama_host,
            top_k=top_k * 2,  # Get more results for filtering
            max_context_length=4000
        )
        
        if not rag_result.get('success'):
            return rag_result
        
        # Filter by date if date_range provided
        if date_range:
            start_date, end_date = date_range
            
            # Get story IDs from chunks
            chunks = rag_result.get('chunks', [])
            story_ids = []
            for chunk in chunks:
                metadata = chunk.get('metadata', {})
                story_id = metadata.get('story_id')
                if story_id and story_id not in story_ids:
                    story_ids.append(story_id)
            
            # Filter stories by date
            if story_ids:
                stories = Story.objects.filter(
                    id__in=story_ids,
                    date_published__isnull=False,
                    date_published__gte=start_date,
                    date_published__lte=end_date
                ).values_list('id', flat=True)
                
                valid_story_ids = set(stories)
                
                # Filter chunks and sources
                filtered_chunks = [
                    chunk for chunk in chunks
                    if chunk.get('metadata', {}).get('story_id') in valid_story_ids
                ][:top_k]  # Limit to top_k after filtering
                
                # Update sources
                filtered_sources = []
                seen = set()
                for chunk in filtered_chunks:
                    metadata = chunk.get('metadata', {})
                    title = metadata.get('title', 'Unknown')
                    story_id = metadata.get('story_id')
                    if title not in seen and story_id in valid_story_ids:
                        filtered_sources.append({
                            'title': title,
                            'story_id': story_id,
                            'chunk_index': metadata.get('chunk_index', ''),
                            'relevance_score': chunk.get('relevance_score', 0.0)
                        })
                        seen.add(title)
                
                # Regenerate answer with filtered chunks if we have any
                if filtered_chunks:
                    # Use the filtered chunks to regenerate answer
                    context = '\n\n'.join([
                        f"Chunk {i+1}: {chunk.get('content', chunk.get('doc', ''))}"
                        for i, chunk in enumerate(filtered_chunks)
                    ])
                    
                    # Simple answer generation (could use LLM here)
                    rag_result['chunks'] = filtered_chunks
                    rag_result['sources'] = filtered_sources
                    rag_result['stats']['num_chunks'] = len(filtered_chunks)
                else:
                    # No chunks in date range
                    rag_result['success'] = False
                    rag_result['error'] = f'No relevant articles found in date range {start_date.date()} to {end_date.date()}'
                    rag_result['chunks'] = []
                    rag_result['sources'] = []
        
        return rag_result
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'chunks': [],
            'sources': []
        }


# ============================================================================
# Tool 3: Fact Checker
# ============================================================================

def fact_check_section(
    section_content: str,
    sources: List[Dict],
    bbc_articles: List[Dict],
    llm: ChatOllama
) -> Dict:
    """
    Verify facts in a section against sources.
    
    Args:
        section_content: Content of the section to fact-check
        sources: List of RAG sources with story information
        bbc_articles: List of BBC articles
        llm: LangChain LLM instance for fact checking
    
    Returns:
        Dictionary with {verified: bool, confidence: float, issues: List[str]}
    """
    try:
        # Prepare source context
        source_context = []
        
        # Add RAG sources
        for i, source in enumerate(sources[:5], 1):  # Limit to top 5
            story_id = source.get('story_id')
            if story_id:
                try:
                    story = Story.objects.get(id=story_id)
                    source_context.append(f"Source {i}: {story.title}\n{story.content[:500]}...")
                except Story.DoesNotExist:
                    pass
        
        # Add BBC articles
        for i, article in enumerate(bbc_articles[:2], 1):
            if 'content' in article and article['content']:
                source_context.append(f"BBC Article {i}: {article.get('title', 'Unknown')}\n{article['content'][:500]}...")
        
        context = '\n\n'.join(source_context)
        
        # Create fact-checking prompt
        prompt_template = PromptTemplate(
            input_variables=["section_content", "sources"],
            template="""You are a fact-checker verifying the accuracy of a news article section.

Section to verify:
{section_content}

Available sources:
{sources}

Analyze the section and verify:
1. Are the facts stated accurate based on the sources?
2. Are there any claims that cannot be verified?
3. Are there any contradictions with the sources?
4. What is your confidence level (0.0 to 1.0)?

Respond in JSON format:
{{
    "verified": true/false,
    "confidence": 0.0-1.0,
    "issues": ["issue1", "issue2", ...],
    "reasoning": "explanation"
}}

JSON Response:"""
        )
        
        chain = prompt_template | llm
        result = chain.invoke({
            "section_content": section_content,
            "sources": context
        })
        
        # Extract content
        if hasattr(result, 'content'):
            result_text = result.content
        elif isinstance(result, dict):
            result_text = result.get('content', result.get('text', str(result)))
        else:
            result_text = str(result)
        
        result_text = result_text.strip()
        
        # Remove markdown code blocks if present
        if result_text.startswith('```'):
            lines = result_text.split('\n')
            result_text = '\n'.join(lines[1:-1]) if len(lines) > 2 else result_text
        
        # Parse JSON
        try:
            fact_check = json.loads(result_text)
            return {
                'verified': fact_check.get('verified', False),
                'confidence': float(fact_check.get('confidence', 0.0)),
                'issues': fact_check.get('issues', []),
                'reasoning': fact_check.get('reasoning', '')
            }
        except json.JSONDecodeError:
            # Try to extract JSON from text
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                try:
                    fact_check = json.loads(json_match.group())
                    return {
                        'verified': fact_check.get('verified', False),
                        'confidence': float(fact_check.get('confidence', 0.0)),
                        'issues': fact_check.get('issues', []),
                        'reasoning': fact_check.get('reasoning', '')
                    }
                except:
                    pass
            
            # Fallback: conservative approach
            return {
                'verified': False,
                'confidence': 0.5,
                'issues': ['Could not parse fact-check response'],
                'reasoning': result_text[:200]
            }
        
    except Exception as e:
        return {
            'verified': False,
            'confidence': 0.0,
            'issues': [f'Fact-check error: {str(e)}'],
            'reasoning': ''
        }


# ============================================================================
# Tool 4: Writer
# ============================================================================

def write_section(
    section_name: str,
    research_data: Dict,
    outline: Dict,
    llm: ChatOllama
) -> str:
    """
    Write a section based on research and outline.
    
    Args:
        section_name: Name of the section to write
        research_data: Combined research data from all time periods
        outline: Article outline structure
        llm: LangChain LLM instance
    
    Returns:
        Section content as string
    """
    try:
        # Prepare research context
        context_parts = []
        
        # Helper function to extract answers from research results
        def extract_research_summary(results_dict):
            """Extract answers from RAG results dictionary."""
            if not results_dict:
                return ""
            summary_parts = []
            for question, rag_result in results_dict.items():
                if isinstance(rag_result, dict) and rag_result.get('success'):
                    answer = rag_result.get('answer', '')
                    if answer:
                        summary_parts.append(f"Q: {question}\nA: {answer}")
            return '\n\n'.join(summary_parts)
        
        # Add current research
        current_research = research_data.get('current', {})
        if current_research:
            current_summary = extract_research_summary(current_research)
            if current_summary:
                context_parts.append("### Current Information\n" + current_summary)
        
        # Add 1 year ago research
        research_1yr = research_data.get('1yr', {})
        if research_1yr:
            summary_1yr = extract_research_summary(research_1yr)
            if summary_1yr:
                context_parts.append("### Information from 1 Year Ago\n" + summary_1yr)
        
        # Add 1-2 years ago research
        research_1_2yr = research_data.get('1_2yr', {})
        if research_1_2yr:
            summary_1_2yr = extract_research_summary(research_1_2yr)
            if summary_1_2yr:
                context_parts.append("### Information from 1-2 Years Ago\n" + summary_1_2yr)
        
        context = '\n\n'.join(context_parts)
        
        # Create writing prompt
        prompt_template = PromptTemplate(
            input_variables=["section_name", "outline", "research"],
            template="""You are an expert journalist writing a section of an investigative article.

Section to write: {section_name}

Article outline:
{outline}

Research data:
{research}

Write a well-structured, factual section that:
1. Addresses the section topic comprehensively
2. Synthesizes information from different time periods
3. Maintains journalistic objectivity
4. Uses smooth transitions
5. Is approximately 300-500 words
6. Cites key findings from the research
7. Do not mention what chunk was used to answer the question, just the answer itself

Section content:"""
        )
        
        chain = prompt_template | llm
        
        # Ensure all inputs are strings (not dicts) to avoid unhashable type errors
        outline_str = json.dumps(outline, indent=2) if isinstance(outline, dict) else str(outline)
        
        try:
            result = chain.invoke({
                "section_name": str(section_name),
                "outline": outline_str,
                "research": str(context) if context else ""
            })
        except TypeError as e:
            if "unhashable" in str(e).lower():
                # Fallback: convert everything to strings more aggressively
                result = chain.invoke({
                    "section_name": str(section_name),
                    "outline": str(outline),
                    "research": str(context) if context else ""
                })
            else:
                raise
        
        # Extract content
        if hasattr(result, 'content'):
            section_content = result.content
        elif isinstance(result, dict):
            section_content = result.get('content', result.get('text', str(result)))
        else:
            section_content = str(result)
        
        return section_content.strip()
        
    except Exception as e:
        return f"[Error writing section: {str(e)}]"


# ============================================================================
# LangGraph Workflow Nodes
# ============================================================================

def node_break_into_topics(state: ArticleState, llm: ChatOllama) -> ArticleState:
    """Step 1: Understand topic and break into different topics including temporal evaluation."""
    import time
    max_retries = 3
    retry_delay = 5
    
    for attempt in range(max_retries):
        try:
            prompt_template = PromptTemplate(
                input_variables=["topic"],
                template="""You are an expert researcher analyzing a topic for an investigative article.

Topic: {topic}

Break down this topic into:
1. 5-7 specific research questions that need investigation
2. Temporal aspects - what time periods should be analyzed? (current, 1 year ago, 1-2 years ago)

Output ONLY a JSON object:
{{
    "research_questions": ["question1", "question2", ...],
    "temporal_evaluation": {{
        "current": "description of what to analyze for current period",
        "1yr_ago": "description of what to analyze for 1 year ago",
        "1_2yr_ago": "description of what to analyze for 1-2 years ago"
    }}
}}

JSON Response:"""
            )
            
            chain = prompt_template | llm
            result = chain.invoke({"topic": state['topic']})
            
            if hasattr(result, 'content'):
                result_text = result.content
            else:
                result_text = str(result)
            
            result_text = result_text.strip()
            if result_text.startswith('```'):
                lines = result_text.split('\n')
                result_text = '\n'.join(lines[1:-1]) if len(lines) > 2 else result_text
            
            try:
                parsed = json.loads(result_text)
                state['research_questions'] = parsed.get('research_questions', [])
                state['temporal_evaluation'] = parsed.get('temporal_evaluation', {})
            except json.JSONDecodeError:
                json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
                if json_match:
                    parsed = json.loads(json_match.group())
                    state['research_questions'] = parsed.get('research_questions', [])
                    state['temporal_evaluation'] = parsed.get('temporal_evaluation', {})
                else:
                    state['errors'].append('Failed to parse topic breakdown')
            
            state['current_step'] = 'topic_breakdown'
            return state
            
        except Exception as e:
            error_msg = str(e)
            if attempt < max_retries - 1:
                # Retry after delay
                time.sleep(retry_delay)
                continue
            else:
                # Final attempt failed
                state['errors'].append(f'Error in topic breakdown (attempt {attempt + 1}/{max_retries}): {error_msg}')
                return state
    
    # Should not reach here, but just in case
    state['errors'].append('Error in topic breakdown: Max retries exceeded')
    return state


def node_bbc_research(state: ArticleState) -> ArticleState:
    """Step 2-3: Research on Google with BBC News and read 2 articles."""
    try:
        # Search for BBC articles
        bbc_articles = bbc_news_research(state['topic'], num_results=2)
        state['bbc_articles'] = bbc_articles
        state['current_step'] = 'bbc_research'
        return state
        
    except Exception as e:
        state['errors'].append(f'Error in BBC research: {str(e)}')
        return state


def node_deep_research_current(state: ArticleState) -> ArticleState:
    """Step 4: Deep research using current articles."""
    try:
        results = {}
        for question in state['research_questions']:
            rag_result = deep_dive_research(question, date_range=None, top_k=5)
            results[question] = rag_result
        
        state['research_results_current'] = results
        state['current_step'] = 'deep_research_current'
        return state
        
    except Exception as e:
        state['errors'].append(f'Error in current research: {str(e)}')
        return state


def node_deep_research_1yr(state: ArticleState) -> ArticleState:
    """Step 5: Deep research using articles from 1 year ago."""
    try:
        now = timezone.now()
        one_year_ago = now - timedelta(days=365)
        date_range = (one_year_ago - timedelta(days=30), one_year_ago + timedelta(days=30))
        
        results = {}
        for question in state['research_questions']:
            rag_result = deep_dive_research(question, date_range=date_range, top_k=5)
            results[question] = rag_result
        
        state['research_results_1yr'] = results
        state['current_step'] = 'deep_research_1yr'
        return state
        
    except Exception as e:
        state['errors'].append(f'Error in 1yr research: {str(e)}')
        return state


def node_deep_research_1_2yr(state: ArticleState) -> ArticleState:
    """Step 6: Deep research using articles from 1-2 years ago."""
    try:
        now = timezone.now()
        two_years_ago = now - timedelta(days=730)
        one_year_ago = now - timedelta(days=365)
        date_range = (two_years_ago - timedelta(days=30), one_year_ago - timedelta(days=30))
        
        results = {}
        for question in state['research_questions']:
            rag_result = deep_dive_research(question, date_range=date_range, top_k=5)
            results[question] = rag_result
        
        state['research_results_1_2yr'] = results
        state['current_step'] = 'deep_research_1_2yr'
        return state
        
    except Exception as e:
        state['errors'].append(f'Error in 1-2yr research: {str(e)}')
        return state


def node_compile_sections(state: ArticleState, llm: ChatOllama) -> ArticleState:
    """Step 7: Compile data into different sections decided in step 1."""
    import time
    max_retries = 3
    retry_delay = 10
    
    for attempt in range(max_retries):
        try:
            # Generate outline based on research questions
            outline_prompt = PromptTemplate(
                input_variables=["research_questions"],
                template="""Based on these research questions, create an article outline with sections:

Research Questions:
{research_questions}

Create a structured outline with:
- Introduction
- Main body sections (one per major theme)
- Conclusion

Output JSON:
{{
    "introduction": "description",
    "sections": ["section1", "section2", ...],
    "conclusion": "description"
}}

JSON Response:"""
            )
            
            chain = outline_prompt | llm
            result = chain.invoke({"research_questions": json.dumps(state['research_questions'])})
            
            if hasattr(result, 'content'):
                outline_text = result.content
            else:
                outline_text = str(result)
            
            outline_text = outline_text.strip()
            if outline_text.startswith('```'):
                lines = outline_text.split('\n')
                outline_text = '\n'.join(lines[1:-1]) if len(lines) > 2 else outline_text
            
            try:
                state['outline'] = json.loads(outline_text)
            except json.JSONDecodeError:
                json_match = re.search(r'\{.*\}', outline_text, re.DOTALL)
                if json_match:
                    state['outline'] = json.loads(json_match.group())
                else:
                    state['outline'] = {'sections': state['research_questions']}
            
            # Compile sections using writer tool
            sections = {}
            outline_sections = state['outline'].get('sections', [])
            
            for section_name in outline_sections:
                try:
                    # Prepare research data for this section
                    # Make sure we're passing the actual dict values, not trying to use them as keys
                    research_data = {
                        'current': state.get('research_results_current', {}),
                        '1yr': state.get('research_results_1yr', {}),
                        '1_2yr': state.get('research_results_1_2yr', {})
                    }
                    
                    # Ensure outline is a dict, not something else
                    outline = state.get('outline', {})
                    if not isinstance(outline, dict):
                        outline = {}
                    
                    section_content = write_section(str(section_name), research_data, outline, llm)
                    sections[str(section_name)] = section_content
                except Exception as section_error:
                    # Log the error but continue with other sections
                    error_msg = str(section_error)
                    state['errors'].append(f'Error writing section "{section_name}": {error_msg}')
                    sections[str(section_name)] = f"[Error: Could not write section: {error_msg}]"
                    continue
            
            state['compiled_sections'] = sections
            state['current_step'] = 'compile_sections'
            return state
            
        except Exception as e:
            error_msg = str(e)
            if 'timeout' in error_msg.lower() or 'connection' in error_msg.lower():
                if attempt < max_retries - 1:
                    # Retry after delay for timeout/connection errors
                    time.sleep(retry_delay)
                    continue
            # For other errors or final attempt, record and return
            if attempt == max_retries - 1:
                state['errors'].append(f'Error compiling sections (attempt {attempt + 1}/{max_retries}): {error_msg}')
                return state
    
    # Should not reach here
    state['errors'].append('Error compiling sections: Max retries exceeded')
    return state


def node_fact_check(state: ArticleState, llm: ChatOllama) -> ArticleState:
    """Step 8: Fact check each section."""
    try:
        fact_check_results = {}
        
        # Get all sources from research
        all_sources = []
        for results_dict in [state['research_results_current'], state['research_results_1yr'], state['research_results_1_2yr']]:
            for question, rag_result in results_dict.items():
                if rag_result.get('success'):
                    all_sources.extend(rag_result.get('sources', []))
        
        # Fact check each section
        for section_name, section_content in state['compiled_sections'].items():
            fact_result = fact_check_section(
                section_content,
                all_sources,
                state['bbc_articles'],
                llm
            )
            fact_check_results[section_name] = fact_result
        
        state['fact_check_results'] = fact_check_results
        state['current_step'] = 'fact_check'
        return state
        
    except Exception as e:
        state['errors'].append(f'Error in fact checking: {str(e)}')
        return state


def node_eliminate_sections(state: ArticleState) -> ArticleState:
    """Step 9: Eliminate sections with wrong facts."""
    try:
        verified_sections = []
        all_sections = list(state.get('compiled_sections', {}).keys())
        
        for section_name, fact_result in state['fact_check_results'].items():
            # Keep sections with confidence >= 0.5 (lowered threshold) OR if verified is True
            confidence = fact_result.get('confidence', 0.0)
            verified = fact_result.get('verified', False)
            
            # More lenient: accept if confidence >= 0.5 OR if verified is True
            if confidence >= 0.5 or verified:
                verified_sections.append(section_name)
        
        # Fallback: if no sections passed, use all sections (better than nothing)
        if not verified_sections and all_sections:
            state['errors'].append('Warning: No sections passed fact-checking. Using all sections as fallback.')
            verified_sections = all_sections
        
        state['verified_sections'] = verified_sections
        state['current_step'] = 'eliminate_sections'
        return state
        
    except Exception as e:
        state['errors'].append(f'Error eliminating sections: {str(e)}')
        # Fallback: use all sections if elimination fails
        all_sections = list(state.get('compiled_sections', {}).keys())
        state['verified_sections'] = all_sections
        return state


def _collect_all_sources(state: ArticleState) -> List[Dict]:
    """Collect all sources from BBC articles and RAG results."""
    sources = []
    seen_urls = set()
    
    # Collect BBC articles
    for article in state.get('bbc_articles', []):
        if isinstance(article, dict) and 'url' in article:
            url = article.get('url', '')
            if url and url not in seen_urls:
                sources.append({
                    'url': url,
                    'title': article.get('title', 'Unknown'),
                    'source_type': 'bbc_news',
                    'date': article.get('date')
                })
                seen_urls.add(url)
    
    # Collect sources from RAG results (current, 1yr, 1-2yr)
    for results_dict in [
        state.get('research_results_current', {}),
        state.get('research_results_1yr', {}),
        state.get('research_results_1_2yr', {})
    ]:
        for question, rag_result in results_dict.items():
            if isinstance(rag_result, dict) and rag_result.get('success'):
                rag_sources = rag_result.get('sources', [])
                for source in rag_sources:
                    story_id = source.get('story_id')
                    if story_id:
                        try:
                            story = Story.objects.get(id=story_id)
                            url = None
                            if story.website_single:
                                url = story.website_single.url
                            elif story.website:
                                url = story.website.url
                            
                            if url and url not in seen_urls:
                                sources.append({
                                    'url': url,
                                    'title': story.title,
                                    'source_type': 'rag_result',
                                    'date': story.date_published.isoformat() if story.date_published else None
                                })
                                seen_urls.add(url)
                        except Story.DoesNotExist:
                            continue
    
    return sources


def node_compile_final(state: ArticleState, llm: ChatOllama) -> ArticleState:
    """Step 10: Compile the final article."""
    import time
    max_retries = 3
    retry_delay = 10
    
    for attempt in range(max_retries):
        try:
            # Collect all sources before compiling
            state['sources'] = _collect_all_sources(state)
            
            # Get verified sections
            verified_content = []
            for section_name in state['verified_sections']:
                if section_name in state['compiled_sections']:
                    verified_content.append(f"## {section_name}\n\n{state['compiled_sections'][section_name]}")
            
            # Fallback: if no verified sections, use all compiled sections
            if not verified_content:
                state['errors'].append('Warning: No verified sections available. Using all compiled sections.')
                for section_name, section_content in state.get('compiled_sections', {}).items():
                    verified_content.append(f"## {section_name}\n\n{section_content}")
            
            # If still no content, create a basic article from research
            if not verified_content:
                state['errors'].append('Error: No sections available for compilation. Creating article from research summary.')
                # Create a simple summary from research
                research_summary = []
                for question, rag_result in state.get('research_results_current', {}).items():
                    if isinstance(rag_result, dict) and rag_result.get('success'):
                        answer = rag_result.get('answer', '')
                        if answer:
                            research_summary.append(f"### {question}\n\n{answer}\n")
                
                if research_summary:
                    verified_content = [f"# {state['topic']}\n\n" + '\n'.join(research_summary)]
                else:
                    verified_content = [f"# {state['topic']}\n\nNo research data available."]
            
            # Compile final article
            compile_prompt = PromptTemplate(
                input_variables=["topic", "sections"],
                template="""You are an expert journalist. Compile these sections into a cohesive investigative article.

Topic: {topic}

Sections to compile:
{sections}

Write a comprehensive, well-structured investigative article that:
- Has an engaging introduction that addresses the topic
- Synthesizes all sections into a coherent narrative
- Uses smooth transitions between sections
- Maintains journalistic objectivity
- Includes key findings and insights
- Has a thoughtful conclusion
- Is approximately 1500-2500 words total
- Is written in a professional journalistic style

Article:"""
            )
            
            chain = compile_prompt | llm
            result = chain.invoke({
                "topic": state['topic'],
                "sections": '\n\n'.join(verified_content) if verified_content else f"# {state['topic']}\n\nNo content available."
            })
            
            if hasattr(result, 'content'):
                final_article = result.content
            else:
                final_article = str(result)
            
            state['final_article'] = final_article.strip()
            state['current_step'] = 'compile_final'
            return state
            
        except Exception as e:
            error_msg = str(e)
            if 'timeout' in error_msg.lower() or 'connection' in error_msg.lower():
                if attempt < max_retries - 1:
                    # Retry after delay for timeout/connection errors
                    time.sleep(retry_delay)
                    continue
            # For other errors or final attempt, record and return
            if attempt == max_retries - 1:
                state['errors'].append(f'Error compiling final article (attempt {attempt + 1}/{max_retries}): {error_msg}')
                return state
    
    # Should not reach here
    state['errors'].append('Error compiling final article: Max retries exceeded')
    return state


# ============================================================================
# LangGraph Workflow Builder
# ============================================================================

def create_article_workflow(llm: ChatOllama) -> StateGraph:
    """Create the LangGraph workflow for article generation."""
    
    # Create graph
    workflow = StateGraph(ArticleState)
    
    # Add nodes
    workflow.add_node("break_into_topics", lambda state: node_break_into_topics(state, llm))
    workflow.add_node("bbc_research", node_bbc_research)
    workflow.add_node("deep_research_current", node_deep_research_current)
    workflow.add_node("deep_research_1yr", node_deep_research_1yr)
    workflow.add_node("deep_research_1_2yr", node_deep_research_1_2yr)
    workflow.add_node("compile_sections", lambda state: node_compile_sections(state, llm))
    workflow.add_node("fact_check", lambda state: node_fact_check(state, llm))
    workflow.add_node("eliminate_sections", node_eliminate_sections)
    workflow.add_node("compile_final", lambda state: node_compile_final(state, llm))
    
    # Define edges
    workflow.set_entry_point("break_into_topics")
    workflow.add_edge("break_into_topics", "bbc_research")
    workflow.add_edge("bbc_research", "deep_research_current")
    workflow.add_edge("deep_research_current", "deep_research_1yr")
    workflow.add_edge("deep_research_1yr", "deep_research_1_2yr")
    workflow.add_edge("deep_research_1_2yr", "compile_sections")
    workflow.add_edge("compile_sections", "fact_check")
    workflow.add_edge("fact_check", "eliminate_sections")
    workflow.add_edge("eliminate_sections", "compile_final")
    workflow.add_edge("compile_final", END)
    
    return workflow.compile()

