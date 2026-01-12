"""
Django management command to perform deep dive investigations using LangChain.
Breaks down a query into sub-topics, performs RAG queries, and compiles an in-depth article.
"""

import os
import sys
import json
import re
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings
from news.services import execute_rag_rerank
from news.models import Story
from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate

class Command(BaseCommand):
    help = 'Performs a deep dive investigation: breaks query into sub-topics, performs RAG queries, and compiles an in-depth article'

    def add_arguments(self, parser):
        parser.add_argument(
            '--query',
            type=str,
            required=True,
            help='The main investigation query (e.g., "What is the status of tourism?")',
        )
        parser.add_argument(
            '--model',
            type=str,
            default='llama3.2',
            help='Ollama model to use for LLM operations (default: llama3.2)',
        )
        parser.add_argument(
            '--top-k',
            type=int,
            default=5,
            help='Number of top chunks to retrieve per sub-topic (default: 5)',
        )

    def handle(self, *args, **options):
        query = options.get('query', '').strip()
        model_name = options.get('model', 'llama3.2')
        top_k = options.get('top_k', 5)
        
        if not query:
            self.stdout.write(self.style.ERROR('Query is required. Use --query "your question"'))
            return
        
        try:
            # Initialize LLM once for reuse across all operations
            self.stdout.write('Initializing LLM...')
            llm = ChatOllama(
                model=model_name,
                temperature=0,
                num_predict=900
            )
            self.stdout.write(self.style.SUCCESS('✓ LLM initialized'))
            self.stdout.write('')
            
            # Step 1: Break down query into sub-topics using LangChain
            self.stdout.write(self.style.SUCCESS('Step 1: Breaking down query into sub-topics...'))
            sub_topics = self._break_into_subtopics(query, llm)
            
            # # Step 2: Perform RAG queries for each sub-topic
            self.stdout.write(self.style.SUCCESS('Step 2: Performing RAG queries for each sub-topic...'))
            sub_topic_results = []
            
            for idx, sub_topic in enumerate(sub_topics, 1):
                self.stdout.write(f'\n--- Processing sub-topic {idx}/{len(sub_topics)}: {sub_topic} ---')
                
                try:
                    # Use execute_rag_rerank for better relevance
                    rag_result = execute_rag_rerank(
                        question=sub_topic,
                        collection='news',
                        persist_directory=None,
                        embedding_model=None,
                        generation_model=None,
                        ollama_host='http://172.28.112.1:11434',
                        top_k=top_k,
                        max_context_length=4000
                    )

                    if rag_result.get('success'):
                        sub_topic_results.append({
                            'sub_topic': sub_topic,
                            'answer': rag_result.get('answer', ''),
                            'sources': rag_result.get('sources', []),
                            'chunks': rag_result.get('chunks', []),
                            'stats': rag_result.get('stats', {})
                        })
                        self.stdout.write(self.style.SUCCESS(f'  ✓ Retrieved {len(rag_result.get("chunks", []))} chunks'))
                    else:
                        error = rag_result.get('error', 'Unknown error')
                        self.stdout.write(self.style.WARNING(f'  ✗ RAG query failed: {error}'))
                        sub_topic_results.append({
                            'sub_topic': sub_topic,
                            'answer': f'[No data found for this sub-topic: {error}]',
                            'sources': [],
                            'chunks': [],
                            'stats': {}
                        })
                        
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'  ✗ Error processing sub-topic: {e}'))
                    sub_topic_results.append({
                        'sub_topic': sub_topic,
                        'answer': f'[Error processing this sub-topic: {str(e)}]',
                        'sources': [],
                        'chunks': [],
                        'stats': {}
                    })
            

            print("sub_topic_results:", sub_topic_results)

            # Step 3: Compile in-depth article using LangChain
            self.stdout.write('\n' + self.style.SUCCESS('Step 3: Compiling in-depth article...'))
            # sub_topic_results = [
            #     {
            #         'sub_topic': 'What are the current tourism statistics and visitor numbers in Mauritius?',
            #         'answer': 'According to the provided information, there are two sets of tourist arrival statistics:\n\n1. Since January 2023: Over 800,000 tourists have visited Mauritius, with 63.7% coming from European markets (507,086 visitors).\n2. Early November 2025: Nearly 66,804 visitors arrived in the first two weeks, representing a 6.3% increase compared to the same period in 2024.\n\nNote that there are no current statistics available beyond these specific periods.'
            #     },
            #     {
            #         'sub_topic': 'What is the state of sustainable tourism practices in Mauritius?',
            #         'answer': 'Mauritius faces challenges in becoming a "green destination" due to lack of discipline and funding. However, it is aiming to achieve a balance between environmental protection and economic activity. The Mauritius Tourism Authority (MTA) is also involved in promoting sustainable tourism practices on the island.'
            #     }
            # ]
            article = self._compile_article(query, sub_topic_results, llm)
            
            # Step 4: Display and save results
            self.stdout.write('\n' + '='*80)
            self.stdout.write(self.style.SUCCESS('DEEP DIVE INVESTIGATION REPORT'))
            self.stdout.write('='*80)
            self.stdout.write(f'\nMain Query: {query}\n')
            self.stdout.write('-'*80)
            self.stdout.write(article)
            self.stdout.write('-'*80)
            
            # Summary
            self.stdout.write('\n' + '='*80)
            self.stdout.write(self.style.SUCCESS('Summary:'))
            self.stdout.write(f'  Sub-topics identified: {len(sub_topics)}')
            self.stdout.write(f'  Sub-topics processed: {len(sub_topic_results)}')
            self.stdout.write(f'  Successful RAG queries: {sum(1 for r in sub_topic_results if r.get("chunks"))}')
            self.stdout.write(f'  Total sources found: {sum(len(r.get("sources", [])) for r in sub_topic_results)}')

            # Reasoning
            self.stdout.write('\n' + '='*80)
            self.stdout.write(self.style.SUCCESS('Reasoning:'))
            for result in sub_topic_results:
                sub_topic = result.get('sub_topic', '[Unknown Sub-topic]')
                sources = result.get('sources', [])
                self.stdout.write(f'\nSub-topic: {sub_topic}')
                if sources:
                    self.stdout.write('  Sources:')
                    for i, src in enumerate(sources, 1):
                        title = src.get('title', 'Unknown')
                        story_id = src.get('story_id')
                        url = 'N/A'
                        
                        # Get URL from Story model
                        if story_id:
                            try:
                                story = Story.objects.get(id=story_id)
                                if story.website_single:
                                    url = story.website_single.url
                                elif story.website:
                                    url = story.website.url
                            except Story.DoesNotExist:
                                url = 'Story not found'
                        
                        self.stdout.write(f'    {i}. {title}')
                        self.stdout.write(f'       URL: {url}')
                else:
                    self.stdout.write('  Sources: None')
            self.stdout.write('\n' + '='*80)
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error during investigation: {e}'))

    def normalize_answer(text: str) -> str:
        text = re.sub(r'According to Chunk \d+[:,]?', '', text, flags=re.I)
        text = re.sub(r'The context does not provide.*?\.', '', text, flags=re.I)
        text = re.sub(r'\n{2,}', '\n', text)
        return text.strip()

    def _break_into_subtopics(self, query, llm):
        """Use LangChain to break down the main query into sub-topics."""
        try:
            
            # Create LangChain prompt template
            prompt_template = PromptTemplate(
                input_variables=["query"],
                template="""You are an expert researcher analyzing a complex question.

Main Query: {query}

Break down this query into 5-7 specific sub-topics that need to be investigated to provide a comprehensive answer. Each sub-topic should be:
- Specific and focused
- Answerable through research
- Relevant to the main query
- Mutually exclusive (no overlap)

Output ONLY a JSON array of sub-topic strings, nothing else. Format:
["sub-topic 1", "sub-topic 2", "sub-topic 3", ...]

Example:
Input: "What is the status of tourism in Mauritius?"
Output: [
"What are the current tourism statistics and visitor numbers in Mauritius?", 
"What is the tourism infrastructure and facilities in Mauritius?", 
"What are the government policies and initiatives for tourism in Mauritius?", 
"What are the challenges facing the tourism industry in Mauritius?", 
"What are the future prospects and trends in tourism in Mauritius?"
]

Sub-topics:"""
            )
            
            # Create LangChain chain
            chain = prompt_template | llm
            
            # Execute chain using LangChain
            result = chain.invoke({"query": query})
            
            # Extract content from LangChain response
            # Result can be AIMessage object with .content attribute, or dict, or string
            if hasattr(result, 'content'):
                # AIMessage object - extract content directly
                result_text = result.content
            elif isinstance(result, dict):
                # Dict response - try common keys
                result_text = result.get('content', result.get('text', str(result)))
            else:
                # String or other - convert to string
                result_text = str(result)
            
            result_text = result_text.strip()
            
            # Remove markdown code blocks if present
            if result_text.startswith('```'):
                lines = result_text.split('\n')
                result_text = '\n'.join(lines[1:-1]) if len(lines) > 2 else result_text
            
            # Try to parse as JSON
            try:
                sub_topics = json.loads(result_text)
                if isinstance(sub_topics, list) and all(isinstance(t, str) for t in sub_topics):
                    return sub_topics
            except json.JSONDecodeError:
                # If JSON parsing fails, try to extract list items
                
                # Try to find JSON array pattern
                json_match = re.search(r'\[.*?\]', result_text, re.DOTALL)
                if json_match:
                    try:
                        sub_topics = json.loads(json_match.group())
                        if isinstance(sub_topics, list):
                            return sub_topics
                    except:
                        pass
                
                # Fallback: extract lines that look like list items
                lines = [line.strip() for line in result_text.split('\n') if line.strip()]
                sub_topics = []
                for line in lines:
                    # Remove numbering and bullets
                    line = re.sub(r'^[\d\-•\*]\s*', '', line)
                    # Remove quotes
                    line = line.strip('"\'')
                    if line and len(line) > 10:  # Filter out very short lines
                        sub_topics.append(line)
                
                if sub_topics:
                    return sub_topics[:7]  # Limit to 7 sub-topics
            
            # If all parsing fails, return a default breakdown
            return [f"{query} - aspect {i+1}" for i in range(3)]
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error breaking down query: {e}'))
            # Return default breakdown
            return [f"{query} - aspect {i+1}" for i in range(3)]

    def _compile_article(self, main_query, sub_topic_results, llm):
        """Use LangChain to compile all sub-topic results into a comprehensive article."""
        try:
            # Prepare context from all sub-topic results
            context_parts = []
            for result in sub_topic_results:
                context_parts.append(f"### {result['sub_topic']}\n{result['answer']}\n")
            
            context = "\n".join(context_parts)
            
            # Create LangChain prompt template
            prompt_template = PromptTemplate(
                input_variables=["main_query", "context"],
                template="""You are an expert journalist writing an in-depth investigative article.

Main Investigation Query: {main_query}

You have gathered research on the following sub-topics:

{context}

Write a comprehensive, well-structured investigative article that:
1. Provides a clear introduction addressing the main query
2. Synthesizes information from all sub-topics into a coherent narrative
3. Uses smooth transitions between sections
4. Maintains journalistic objectivity and accuracy
5. Includes key findings and insights
6. Provides a thoughtful conclusion

The article should be:
- Well-organized with clear sections
- Factual and based on the provided research
- Engaging and informative
- Approximately 1000-2000 words
- Written in a professional journalistic style

Article:"""
            )
            
            chain = prompt_template | llm
            article_result = chain.invoke({
                "main_query": main_query,
                "context": context
            })

            print("article_result:", article_result)
            
            # Extract content from LangChain response
            # Result can be AIMessage object with .content attribute, or dict, or string
            if hasattr(article_result, 'content'):
                # AIMessage object - extract content directly
                article = article_result.content
            elif isinstance(article_result, dict):
                # Dict response - try common keys
                article = article_result.get('content', article_result.get('text', str(article_result)))
            else:
                # String or other - convert to string
                article = str(article_result)
            
            return article.strip()
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error compiling article: {e}'))
            # Fallback: simple compilation
            article_parts = [f"# Investigation: {main_query}\n\n"]
            for result in sub_topic_results:
                article_parts.append(f"## {result['sub_topic']}\n\n{result['answer']}\n\n")
            return "\n".join(article_parts)

