"""
Django management command to generate articles using LangGraph workflow.
"""

import json
from django.core.management.base import BaseCommand
from django.utils import timezone
from langchain_ollama import ChatOllama

from journalism.models import Article
from journalism.services import create_article_workflow, ArticleState


class Command(BaseCommand):
    help = 'Generate an article on a given topic using LangGraph workflow'

    def add_arguments(self, parser):
        parser.add_argument(
            '--topic',
            type=str,
            required=True,
            help='The topic for the article (e.g., "Tourism in Mauritius")',
        )
        parser.add_argument(
            '--model',
            type=str,
            default='llama3.2',
            help='Ollama model to use for LLM operations (default: llama3.2)',
        )
        parser.add_argument(
            '--article-id',
            type=int,
            default=None,
            help='Resume an existing article by ID',
        )

    def handle(self, *args, **options):
        topic = options.get('topic', '').strip()
        model_name = options.get('model', 'llama3.2')
        article_id = options.get('article_id')
        
        if not topic and not article_id:
            self.stdout.write(self.style.ERROR('Topic is required. Use --topic "your topic"'))
            return
        
        try:
            # Initialize LLM with extended timeout for long operations
            self.stdout.write('Initializing LLM...')
            llm = ChatOllama(
                model=model_name,
                temperature=0,
                num_predict=2000,
            )
            self.stdout.write(self.style.SUCCESS('✓ LLM initialized'))
            self.stdout.write('')
            
            # Get or create article
            if article_id:
                try:
                    article = Article.objects.get(id=article_id)
                    self.stdout.write(self.style.SUCCESS(f'Resuming article ID {article_id}: {article.topic}'))
                    # Reconstruct state from article
                    initial_state = self._reconstruct_state(article)
                except Article.DoesNotExist:
                    self.stdout.write(self.style.ERROR(f'Article ID {article_id} not found'))
                    return
            else:
                # Create new article
                article = Article.objects.create(
                    initial_prompt=topic,
                    topic=topic,
                    status='pending'
                )
                self.stdout.write(self.style.SUCCESS(f'Created article ID {article.id}: {topic}'))
                initial_state = {
                    'topic': topic,
                    'initial_prompt': topic,
                    'research_questions': [],
                    'temporal_evaluation': {},
                    'bbc_search_queries': [],
                    'bbc_articles': [],
                    'research_results_current': {},
                    'research_results_1yr': {},
                    'research_results_1_2yr': {},
                    'outline': {},
                    'compiled_sections': {},
                    'fact_check_results': {},
                    'verified_sections': [],
                    'final_article': None,
                    'sources': [],
                    'current_step': '',
                    'iteration_count': 0,
                    'errors': []
                }
            
            # Create workflow
            self.stdout.write('Creating LangGraph workflow...')
            workflow = create_article_workflow(llm)
            self.stdout.write(self.style.SUCCESS('✓ Workflow created'))
            self.stdout.write('')
            
            # Run workflow
            self.stdout.write(self.style.SUCCESS('='*80))
            self.stdout.write(self.style.SUCCESS('Starting Article Generation Workflow'))
            self.stdout.write(self.style.SUCCESS('='*80))
            self.stdout.write('')
            
            # Update article status
            article.status = 'researching'
            article.current_step = 'starting'
            article.save()
            
            try:
                # Execute workflow
                final_state = workflow.invoke(initial_state)
                
                # Save results to article
                self._save_state_to_article(article, final_state)
                
                # Display results
                self.stdout.write('')
                self.stdout.write(self.style.SUCCESS('='*80))
                self.stdout.write(self.style.SUCCESS('Article Generation Complete!'))
                self.stdout.write(self.style.SUCCESS('='*80))
                self.stdout.write(f'\nArticle ID: {article.id}')
                self.stdout.write(f'Topic: {article.topic}')
                self.stdout.write(f'Status: {article.status}')
                self.stdout.write(f'Progress: {article.get_progress_percentage()}%')
                
                if article.final_article:
                    self.stdout.write('\n' + '-'*80)
                    self.stdout.write('FINAL ARTICLE:')
                    self.stdout.write('-'*80)
                    self.stdout.write(article.final_article)
                    self.stdout.write('-'*80)
                
                # Summary
                self.stdout.write('\n' + '='*80)
                self.stdout.write(self.style.SUCCESS('Summary:'))
                self.stdout.write(f'  Research questions: {len(article.research_questions)}')
                self.stdout.write(f'  BBC articles found: {len(article.bbc_articles)}')
                self.stdout.write(f'  Sections compiled: {len(article.sections)}')
                self.stdout.write(f'  Sections verified: {len(article.verified_sections)}')
                
                # Parse errors from JSON string
                errors = []
                if article.error:
                    try:
                        errors = json.loads(article.error)
                        if not isinstance(errors, list):
                            errors = [article.error]
                    except (json.JSONDecodeError, TypeError):
                        errors = [article.error] if article.error else []
                
                self.stdout.write(f'  Errors: {len(errors)}')
                
                if errors:
                    self.stdout.write('\n' + self.style.WARNING('Errors encountered:'))
                    for error in errors:
                        self.stdout.write(f'  - {error}')
                
            except Exception as e:
                article.status = 'failed'
                article.error = str(e)
                article.save()
                self.stdout.write(self.style.ERROR(f'Workflow failed: {e}'))
                import traceback
                self.stdout.write(traceback.format_exc())
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
    
    def _reconstruct_state(self, article: Article) -> ArticleState:
        """Reconstruct LangGraph state from Article model."""
        return {
            'topic': article.topic,
            'initial_prompt': article.initial_prompt,
            'research_questions': article.research_questions or [],
            'temporal_evaluation': article.temporal_evaluation or {},
            'bbc_search_queries': [],
            'bbc_articles': article.bbc_articles or [],
            'research_results_current': article.research_results_current or {},
            'research_results_1yr': article.research_results_1yr or {},
            'research_results_1_2yr': article.research_results_1_2yr or {},
            'outline': article.outline or {},
            'compiled_sections': article.sections or {},
            'fact_check_results': article.fact_check_results or {},
            'verified_sections': article.verified_sections or [],
            'final_article': article.final_article,
            'sources': article.sources or [],
            'current_step': article.current_step or '',
            'iteration_count': article.iteration_count,
            'errors': self._parse_errors(article.error)
        }
    
    def _parse_errors(self, error_field):
        """Parse errors from Article.error field (JSON string or plain string)."""
        if not error_field:
            return []
        try:
            errors = json.loads(error_field)
            if isinstance(errors, list):
                return errors
            else:
                return [str(errors)]
        except (json.JSONDecodeError, TypeError):
            # If not JSON, treat as plain string
            return [error_field] if error_field else []
    
    def _save_state_to_article(self, article: Article, state: ArticleState):
        """Save LangGraph state to Article model."""
        article.topic = state.get('topic', article.topic)
        article.initial_prompt = state.get('initial_prompt', article.initial_prompt)
        article.research_questions = state.get('research_questions', [])
        article.temporal_evaluation = state.get('temporal_evaluation', {})
        article.bbc_articles = state.get('bbc_articles', [])
        article.research_results_current = state.get('research_results_current', {})
        article.research_results_1yr = state.get('research_results_1yr', {})
        article.research_results_1_2yr = state.get('research_results_1_2yr', {})
        article.outline = state.get('outline', {})
        article.sections = state.get('compiled_sections', {})
        article.fact_check_results = state.get('fact_check_results', {})
        article.verified_sections = state.get('verified_sections', [])
        article.final_article = state.get('final_article')
        article.sources = state.get('sources', [])
        article.current_step = state.get('current_step', '')
        article.iteration_count = state.get('iteration_count', 0)
        
        errors = state.get('errors', [])
        if errors:
            article.error = json.dumps(errors)
        
        # Update status
        if state.get('final_article'):
            article.status = 'completed'
        elif state.get('fact_check_results'):
            article.status = 'fact_checking'
        elif state.get('compiled_sections'):
            article.status = 'writing'
        else:
            article.status = 'researching'
        
        article.save()

