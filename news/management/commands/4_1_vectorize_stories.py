"""
Django management command to vectorize StoryProcessed articles using ChromaDB and Ollama.
"""

import os
import re
import unicodedata
from pathlib import Path
from django.core.management.base import BaseCommand
from news.models import StoryProcessed
import chromadb
import ollama


class Command(BaseCommand):
    help = 'Vectorizes StoryProcessed articles and stores them in ChromaDB database named "news"'
    
    def normalize_text(self, text):
        """
        Normalize text before embedding.
        
        Args:
            text: The text to normalize
            
        Returns:
            Normalized text string
        """
        if not text:
            return text
        
        # Normalize unicode characters (e.g., convert accented characters to their base form)
        text = unicodedata.normalize('NFKD', text)
    
        # Lowercase
        text = text.lower()
        
        # Remove extra whitespace (multiple spaces, tabs, newlines)
        text = re.sub(r'\s+', ' ', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def chunk_text(self, text, chunk_size, overlap):
        """
        Split text into chunks with overlap.
        
        Args:
            text: The text to chunk
            chunk_size: Size of each chunk in characters
            overlap: Overlap between chunks in characters
            
        Returns:
            List of text chunks
        """
        if not text or len(text) <= chunk_size:
            return [text] if text else []
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            
            # Move start position forward by chunk_size - overlap
            start += chunk_size - overlap
            
            # If we've reached the end, break
            if end >= len(text):
                break
        
        return chunks

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=10000,
            help='Limit the number of stories to process (default: 10000)',
        )
        parser.add_argument(
            '--model',
            type=str,
            default='mxbai-embed-large',
            help='Ollama model to use for embeddings (default: mxbai-embed-large)',
        )
        parser.add_argument(
            '--host',
            type=str,
            default='http://172.28.112.1:11434',
            help='Ollama host URL (default: http://172.28.112.1:11434)',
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
            help='Directory to persist ChromaDB data (default: ./chromadb)',
        )
        parser.add_argument(
            '--use-summary',
            action='store_true',
            help='Use summary field for vectorization instead of story content',
        )
        parser.add_argument(
            '--chunk-size',
            type=int,
            default=500,
            help='Size of each chunk in characters (default: 1000)',
        )
        parser.add_argument(
            '--chunk-overlap',
            type=int,
            default=200,
            help='Overlap between chunks in characters (default: 200)',
        )
        parser.add_argument(
            '--no-chunking',
            action='store_true',
            help='Disable chunking and process articles as single documents',
        )

    def _get_next_story_processed(self):
        """Get next StoryProcessed to process - fetches one at a time to avoid conflicts."""
        story_processed = StoryProcessed.objects.filter(
            story__website__category='news',
            vectorized=False,
            error=False
        ).select_related('story', 'story__website').order_by('id').first()
        
        return story_processed

    def handle(self, *args, **options):
        limit = options.get('limit', 10000)
        model_name = options.get('model')
        ollama_host = options.get('host', 'http://172.28.112.1:11434')
        collection_name = options.get('collection', 'news')
        persist_directory = options.get('persist_directory')
        use_summary = options.get('use_summary', False)
        chunk_size = options.get('chunk_size', 1000)
        chunk_overlap = options.get('chunk_overlap', 200)
        no_chunking = options.get('no_chunking', False)
        
        # Configure Ollama to connect to specified host
        os.environ['OLLAMA_HOST'] = ollama_host
        
        # Set default persist directory if not provided
        if persist_directory is None:
            persist_directory = str(Path(__file__).parent.parent.parent.parent / 'chromadb')
        
        self.stdout.write(self.style.SUCCESS('Starting story vectorization...'))
        self.stdout.write(f'Ollama host: {ollama_host}')
        self.stdout.write(f'Collection: {collection_name}')
        self.stdout.write(f'Persist directory: {persist_directory}')
        self.stdout.write(f'Using: {"summary" if use_summary else "story content"}')
        if not no_chunking:
            self.stdout.write(f'Chunking: enabled (size: {chunk_size}, overlap: {chunk_overlap})')
        else:
            self.stdout.write('Chunking: disabled')
        
        # Get count of StoryProcessed objects that need to be processed (before processing starts)
        count = StoryProcessed.objects.filter(
            story__website__category='news',
            vectorized=False,
            error=False
        ).count()
        
        if count == 0:
            self.stdout.write(self.style.WARNING('No StoryProcessed objects found that need vectorization.'))
            return
        
        self.stdout.write(f'Found {count} story{"ies" if count != 1 else ""} to process.\n')
        
        # Get or detect Ollama model
        if not model_name:
            self.stdout.write('Detecting available Ollama models...')
            try:
                models = ollama.list()
                available_models = models['models']
                
                if not available_models:
                    self.stdout.write(self.style.ERROR('No Ollama models found. Please pull a model first.'))
                    return
                
                # Prefer mxbai-embed-large if available, otherwise use first available
                model_name = None
                for model in available_models:
                    if not isinstance(model, dict):
                        try:
                            if hasattr(model, 'dict'):
                                model = model.dict()
                            elif hasattr(model, '__dict__'):
                                model = model.__dict__
                            else:
                                model = dict(model) if hasattr(model, 'keys') else model
                        except:
                            continue
                    
                    if isinstance(model, dict):
                        name = model.get('name') or model.get('model')
                    else:
                        name = getattr(model, 'name', getattr(model, 'model', None))
                    
                    if name == 'mxbai-embed-large':
                        model_name = name
                        break
                
                # If mxbai-embed-large not found, use first available
                if not model_name:
                    first_model = available_models[0]
                    if not isinstance(first_model, dict):
                        try:
                            if hasattr(first_model, 'dict'):
                                first_model = first_model.dict()
                            elif hasattr(first_model, '__dict__'):
                                first_model = first_model.__dict__
                            else:
                                first_model = dict(first_model) if hasattr(first_model, 'keys') else first_model
                        except:
                            pass
                    
                    if isinstance(first_model, dict):
                        model_name = first_model.get('name') or first_model.get('model')
                    else:
                        model_name = getattr(first_model, 'name', getattr(first_model, 'model', None))
                
                if not model_name or model_name == 'Unknown':
                    self.stdout.write(self.style.ERROR('Could not detect model name from available models.'))
                    return
                
                self.stdout.write(f'Using model: {model_name}')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Failed to list Ollama models: {e}'))
                return
        else:
            self.stdout.write(f'Using specified model: {model_name}')
        
        # Test Ollama connection
        self.stdout.write('Testing Ollama connection...')
        try:
            # Test with a simple embedding
            test_response = ollama.embeddings(model=model_name, prompt="test")
            if 'embedding' not in test_response:
                self.stdout.write(self.style.ERROR('Model does not support embeddings or returned invalid response.'))
                return
            self.stdout.write(self.style.SUCCESS(f'Ollama connection successful! Embedding dimension: {len(test_response["embedding"])}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to connect to Ollama or generate test embedding: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
            return
        
        # Initialize ChromaDB client
        self.stdout.write('Initializing ChromaDB client...')
        try:
            # Create persist directory if it doesn't exist
            os.makedirs(persist_directory, exist_ok=True)
            
            client = chromadb.PersistentClient(path=persist_directory)
            
            # Get or create collection
            try:
                collection = client.get_collection(name=collection_name)
                self.stdout.write(f'Using existing collection: {collection_name}')
            except:
                collection = client.create_collection(
                    name=collection_name,
                    metadata={"description": "News articles vector database"}
                )
                self.stdout.write(f'Created new collection: {collection_name}')
            
            self.stdout.write(self.style.SUCCESS('ChromaDB initialized successfully!'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to initialize ChromaDB: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
            return
        
        success_count = 0
        error_count = 0
        skipped_count = 0
        total_chunks_created = 0
        counter = 0
        max_iterations = min(count, limit)  # Process up to limit entries
        
        # Process each story
        while counter < max_iterations:
            counter += 1
            self.stdout.write(f'\n--- Iteration {counter} ---')
            
            # Get next StoryProcessed one at a time
            story_processed = self._get_next_story_processed()
            
            if not story_processed:
                self.stdout.write(self.style.WARNING(f'No StoryProcessed objects to process for iteration {counter}.'))
                break
            story = story_processed.story
            self.stdout.write(f'Processing StoryProcessed ID {story_processed.id}: {story.title[:50]}...')
            
            try:
                # Determine text to vectorize
                if story_processed.summary:
                    text_to_vectorize = story_processed.summary
                elif not story_processed.summary:
                    self.stdout.write(self.style.WARNING('  No summary available, skipping...'))
                    skipped_count += 1
                    continue
                
                if not text_to_vectorize or not text_to_vectorize.strip():
                    self.stdout.write(self.style.WARNING('  No text content available, skipping...'))
                    skipped_count += 1
                    continue
                
                # Chunk the text if chunking is enabled
                if no_chunking:
                    chunks = [text_to_vectorize]
                else:
                    chunks = self.chunk_text(text_to_vectorize, chunk_size, chunk_overlap)
                
                if not chunks:
                    self.stdout.write(self.style.WARNING('  No chunks created, skipping...'))
                    skipped_count += 1
                    continue
                
                self.stdout.write(f'  Created {len(chunks)} chunk{"s" if len(chunks) != 1 else ""}')

                print(chunks)
                
                # Print chunks preview
                for idx, chunk in enumerate(chunks):
                    preview = chunk[:200].replace('\n', ' ')
                    if len(chunk) > 200:
                        preview += '...'
                    # self.stdout.write(f'    Chunk {idx + 1}/{len(chunks)} ({len(chunk)} chars): {preview}')
                
                # Check if any chunks already exist in ChromaDB
                base_document_id = f"story_{story_processed.id}"
                existing_chunk_ids = []
                if not no_chunking:
                    # Check for existing chunks
                    for chunk_idx in range(len(chunks)):
                        chunk_id = f"{base_document_id}_chunk_{chunk_idx}"
                        try:
                            existing = collection.get(ids=[chunk_id])
                            if existing['ids']:
                                existing_chunk_ids.append(chunk_idx)
                        except:
                            pass
                else:
                    # Check for single document
                    try:
                        existing = collection.get(ids=[base_document_id])
                        if existing['ids']:
                            self.stdout.write(self.style.WARNING('  Document already exists in ChromaDB, skipping...'))
                            story_processed.vectorized = True
                            story_processed.save()
                            skipped_count += 1
                            continue
                    except:
                        pass
                
                # Process each chunk
                chunk_embeddings = []
                chunk_documents = []
                chunk_metadatas = []
                chunk_ids = []
                chunks_processed = 0
                
                for chunk_idx, chunk_text in enumerate(chunks):
                    # Skip if this chunk already exists
                    if chunk_idx in existing_chunk_ids:
                        self.stdout.write(f'    Chunk {chunk_idx + 1} already exists, skipping...')
                        continue
                    
                    chunk_id = f"{base_document_id}_chunk_{chunk_idx}" if not no_chunking else base_document_id
                    
                    # Normalize text before embedding
                    normalized_chunk = self.normalize_text(chunk_text)
                    
                    if not normalized_chunk or not normalized_chunk.strip():
                        self.stdout.write(self.style.WARNING(f'    Chunk {chunk_idx + 1} is empty after normalization, skipping...'))
                        continue
                    
                    # Print chunk being processed
                    chunk_preview = normalized_chunk[:150].replace('\n', ' ')
                    if len(normalized_chunk) > 150:
                        chunk_preview += '...'
                    self.stdout.write(f'    Vectorizing chunk {chunk_idx + 1}/{len(chunks)}: {chunk_preview}')
                    
                    # Generate embedding using Ollama
                    try:
                        response = ollama.embeddings(
                            model=model_name,
                            prompt=normalized_chunk[:8000]  # Limit text length for Ollama
                        )
                        embedding = response.get('embedding', [])
                        if not embedding:
                            raise ValueError('No embedding returned from Ollama')
                    except Exception as e:
                        self.stdout.write(self.style.ERROR(f'  Failed to generate embedding for chunk {chunk_idx}: {e}'))
                        continue
                    
                    # Prepare metadata
                    metadata = {
                        'story_id': story.id,
                        'story_processed_id': story_processed.id,
                        'title': story.title[:500],  # Limit metadata size
                        'website': story.website.url[:500],
                        'date_published': str(story.date_published) if story.date_published else None,
                        'author': story.author[:200] if story.author else None,
                        'has_summary': bool(story_processed.summary),
                        'summary_length': story_processed.summary_length if story_processed.summary_length else None,
                    }
                    
                    # Add chunk-specific metadata
                    if not no_chunking:
                        metadata['chunk_index'] = chunk_idx
                        metadata['total_chunks'] = len(chunks)
                        metadata['chunk_size'] = len(normalized_chunk)
                    
                    # Remove None values from metadata
                    metadata = {k: v for k, v in metadata.items() if v is not None}
                    
                    chunk_embeddings.append(embedding)
                    # Store normalized text in ChromaDB
                    chunk_documents.append(normalized_chunk[:10000])  # Limit document size
                    chunk_metadatas.append(metadata)
                    chunk_ids.append(chunk_id)
                    chunks_processed += 1
                
                if not chunk_embeddings:
                    self.stdout.write(self.style.WARNING('  No new chunks to process, skipping...'))
                    if existing_chunk_ids:
                        # All chunks already exist, mark as vectorized
                        story_processed.vectorized = True
                        story_processed.save()
                    skipped_count += 1
                    continue
                
                # Add all chunks to ChromaDB in batch
                try:
                    collection.add(
                        ids=chunk_ids,
                        embeddings=chunk_embeddings,
                        documents=chunk_documents,
                        metadatas=chunk_metadatas
                    )
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'  Failed to add chunks to ChromaDB: {e}'))
                    story_processed.error = True
                    story_processed.save()
                    error_count += 1
                    continue
                
                # Mark as vectorized
                story_processed.vectorized = True
                story_processed.error = False
                story_processed.save()
                
                total_chunks_created += chunks_processed
                self.stdout.write(self.style.SUCCESS(
                    f'  Successfully vectorized {chunks_processed} chunk{"s" if chunks_processed != 1 else ""} '
                    f'(embedding dim: {len(chunk_embeddings[0]) if chunk_embeddings else 0})'
                ))
                success_count += 1
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  Error processing StoryProcessed ID {story_processed.id}: {e}'))
                
                # Mark as error
                story_processed.error = True
                story_processed.save()
                
                error_count += 1
                import traceback
                self.stdout.write(traceback.format_exc())
                continue
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('Summary:'))
        self.stdout.write(f'  Successfully processed: {success_count}')
        self.stdout.write(f'  Errors: {error_count}')
        self.stdout.write(f'  Skipped: {skipped_count}')
        self.stdout.write(f'  Total processed: {counter}')
        if not no_chunking:
            self.stdout.write(f'  Total chunks created: {total_chunks_created}')
        
        # Show collection stats
        try:
            collection_count = collection.count()
            self.stdout.write(f'\nChromaDB collection "{collection_name}" now contains {collection_count} documents.')
        except:
            pass

