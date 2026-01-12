"""
Django management command for RAG (Retrieval-Augmented Generation) query system.
Allows interactive question-answering using the vectorized news database.
"""

from pathlib import Path
from django.core.management.base import BaseCommand
from news.services import execute_rag
import chromadb


class Command(BaseCommand):
    help = 'Interactive RAG query system for news articles using ChromaDB and Ollama'

    def add_arguments(self, parser):
        parser.add_argument(
            '--category',
            type=str,
            default='news',
            help='Category filter for stories (default: news)',
        )
        parser.add_argument(
            '--collection',
            type=str,
            default='news',
            help='ChromaDB collection name (default: news)',
        )
        parser.add_argument(
            '--persist-directory',
            type=str,
            default=None,
            help='Directory where ChromaDB data is stored (default: ./chromadb)',
        )
        parser.add_argument(
            '--embedding-model',
            type=str,
            default=None,
            help='Ollama model to use for embeddings (default: auto-detect)',
        )
        parser.add_argument(
            '--generation-model',
            type=str,
            default=None,
            help='Ollama model to use for answer generation (default: auto-detect)',
        )
        parser.add_argument(
            '--host',
            type=str,
            default='http://172.28.112.1:11434',
            help='Ollama host URL (default: http://172.28.112.1:11434)',
        )
        parser.add_argument(
            '--top-k',
            type=int,
            default=5,
            help='Number of top chunks to retrieve (default: 5)',
        )
        parser.add_argument(
            '--max-context-length',
            type=int,
            default=4000,
            help='Maximum context length for generation (default: 4000)',
        )
        parser.add_argument(
            '--max-distance',
            type=float,
            default=None,
            help='Maximum distance threshold (lower = more strict). If not set, uses relative threshold based on top results.',
        )

    def handle(self, *args, **options):
        category = options.get('category', 'news')
        collection_name = options.get('collection', 'news')
        persist_directory = options.get('persist_directory')
        embedding_model_name = options.get('embedding_model')
        generation_model_name = options.get('generation_model')
        ollama_host = options.get('host', 'http://172.28.112.1:11434')
        top_k = options.get('top_k', 5)
        max_context_length = options.get('max_context_length', 4000)
        max_distance = options.get('max_distance')
        
        # # Set default persist directory if not provided
        # if persist_directory is None:
        #     persist_directory = str(Path(__file__).parent.parent.parent.parent / 'chromadb')
        
        # self.stdout.write(self.style.SUCCESS('=' * 60))
        # self.stdout.write(self.style.SUCCESS('RAG Query System'))
        # self.stdout.write(self.style.SUCCESS('=' * 60))
        # self.stdout.write(f'Category: {category}')
        # self.stdout.write(f'Collection: {collection_name}')
        # self.stdout.write(f'ChromaDB directory: {persist_directory}')
        # self.stdout.write(f'Top-K retrieval: {top_k}')
        # self.stdout.write('')
        
        # # Test connection by running a simple query (this will validate models and ChromaDB)
        # self.stdout.write('Testing system connection...')
        # test_result = execute_rag(
        #     question="test",
        #     collection=collection_name,
        #     persist_directory=persist_directory,
        #     embedding_model=embedding_model_name,
        #     generation_model=generation_model_name,
        #     ollama_host=ollama_host,
        #     top_k=1,
        #     max_context_length=100,
        #     max_distance=max_distance
        # )
        
        # if not test_result['success']:
        #     self.stdout.write(self.style.ERROR(f'System initialization failed: {test_result.get("error", "Unknown error")}'))
        #     return
        
        # Get collection count for stats
        try:
            client = chromadb.PersistentClient(path=persist_directory)
            collection = client.get_collection(name=collection_name)
            collection_count = collection.count()
        except:
            collection_count = 0
        
        self.stdout.write(self.style.SUCCESS('✅ System ready!'))
        self.stdout.write('')
        self.stdout.write('Enter your questions (type "exit" or "quit" to end, "help" for commands):')
        self.stdout.write('-' * 60)
        
        # Interactive loop
        while True:
            try:
                # Get user question
                question = input('\n> ').strip()
                
                if not question:
                    continue
                
                # Handle commands
                if question.lower() in ['exit', 'quit', 'q']:
                    self.stdout.write('\nGoodbye!')
                    break
                
                if question.lower() == 'help':
                    self.stdout.write('\nCommands:')
                    self.stdout.write('  exit/quit/q - Exit the RAG system')
                    self.stdout.write('  help - Show this help message')
                    self.stdout.write('  stats - Show database statistics')
                    self.stdout.write('\nOr ask any question about the news articles!')
                    continue
                
                if question.lower() == 'stats':
                    self.stdout.write(f'\nDatabase Statistics:')
                    self.stdout.write(f'  Collection: {collection_name}')
                    self.stdout.write(f'  Total documents: {collection_count}')
                    self.stdout.write(f'  Category filter: {category}')
                    continue
                
                # Process question
                self.stdout.write('\n🔍 Searching for relevant information...')
                self.stdout.write('🤖 Generating answer...')
                
                # Execute RAG query using the service function
                result = execute_rag(
                    question=question,
                    collection=collection_name,
                    persist_directory=persist_directory,
                    embedding_model=embedding_model_name,
                    generation_model=generation_model_name,
                    ollama_host=ollama_host,
                    top_k=top_k,
                    max_context_length=max_context_length,
                    max_distance=max_distance
                    )

                if not result['success']:
                    self.stdout.write(self.style.ERROR(f'Error: {result.get("error", "Unknown error")}'))
                    if 'traceback' in result:
                        self.stdout.write(result['traceback'])
                        continue
                    
                # Display statistics
                stats = result.get('stats', {})
                if stats:
                    self.stdout.write(
                        f'📚 Found {stats.get("num_chunks", 0)} relevant chunk(s) '
                        f'(distances: min={stats.get("min_distance", 0):.1f}, '
                        f'avg={stats.get("avg_distance", 0):.1f}, '
                        f'max={stats.get("max_distance", 0):.1f})'
                    )
                
                # Display answer
                self.stdout.write('\n' + '=' * 60)
                self.stdout.write(self.style.SUCCESS('Answer:'))
                self.stdout.write('=' * 60)
                self.stdout.write(result['answer'])
                self.stdout.write('=' * 60)
                
                # Show sources
                sources = result.get('sources', [])
                if sources:
                    self.stdout.write('\n📄 Sources:')
                    for source in sources:
                        chunk_info = source.get('chunk_info', '')
                        self.stdout.write(
                            f'  - {source.get("title", "Unknown")}{chunk_info} '
                            f'(Story ID: {source.get("story_id", "Unknown")})'
                        )
                
            except KeyboardInterrupt:
                self.stdout.write('\n\nGoodbye!')
                break
            except EOFError:
                self.stdout.write('\n\nGoodbye!')
                break
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Unexpected error: {e}'))
                continue

