"""
Django management command to vectorize StoryProcessed articles using Pinecone and Ollama.
"""

import os
import re
import unicodedata
from django.core.management.base import BaseCommand
from news.models import StoryProcessed
from django.conf import settings
import pinecone
import ollama


class Command(BaseCommand):
    help = 'Vectorizes StoryProcessed articles and stores them in Pinecone index named "stories"'
    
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
            default=100,
            help='Limit the number of stories to process (default: 100)',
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
            '--index-name',
            type=str,
            default=None,
            help='Pinecone index name (default: from settings)',
        )
        parser.add_argument(
            '--api-key',
            type=str,
            default=None,
            help='Pinecone API key (default: from settings)',
        )
        parser.add_argument(
            '--chunk-size',
            type=int,
            default=500,
            help='Size of each chunk in characters (default: 500)',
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
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Batch size for upserting vectors (default: 100)',
        )

    def handle(self, *args, **options):
        limit = options.get('limit', 100)
        model_name = options.get('model')
        ollama_host = options.get('host', 'http://172.28.112.1:11434')
        index_name = options.get('index_name') or settings.PINECONE_INDEX_NAME
        api_key = options.get('api_key') or settings.PINECONE_API_KEY
        chunk_size = options.get('chunk_size', 500)
        chunk_overlap = options.get('chunk_overlap', 200)
        no_chunking = options.get('no_chunking', False)
        batch_size = options.get('batch_size', 100)
        
        # Configure Ollama to connect to specified host
        os.environ['OLLAMA_HOST'] = ollama_host
        
        self.stdout.write(self.style.SUCCESS('Starting story vectorization to Pinecone...'))
        self.stdout.write(f'Ollama host: {ollama_host}')
        self.stdout.write(f'Pinecone index: {index_name}')
        self.stdout.write(f'Using: summary field')
        if not no_chunking:
            self.stdout.write(f'Chunking: enabled (size: {chunk_size}, overlap: {chunk_overlap})')
        else:
            self.stdout.write('Chunking: disabled')
        self.stdout.write('')
        
        # Get StoryProcessed objects that need vectorization
        # Filter by website category == 'news' and vectorized == False
        stories_processed = StoryProcessed.objects.filter(
            story__website__category='news',
            vectorized=False,
            error=False
        ).select_related('story', 'story__website').order_by('id')[:limit]
        
        if not stories_processed.exists():
            self.stdout.write(self.style.WARNING('No StoryProcessed objects found that need vectorization.'))
            return
        
        total_count = stories_processed.count()
        self.stdout.write(f'Found {total_count} story{"ies" if total_count != 1 else ""} to process.\n')
        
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
            
            embedding_dim = len(test_response['embedding'])
            self.stdout.write(self.style.SUCCESS(f'Ollama connection successful! Embedding dimension: {embedding_dim}'))
            
            # Verify embedding dimension matches Pinecone index (1024)
            if embedding_dim != 1024:
                self.stdout.write(self.style.WARNING(
                    f'⚠️  Warning: Embedding dimension ({embedding_dim}) does not match Pinecone index dimension (1024). '
                    f'This may cause errors.'
                ))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to connect to Ollama or generate test embedding: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
            return
        
        # Initialize Pinecone
        self.stdout.write('Initializing Pinecone...')
        try:
            # Initialize Pinecone client (v3+ API)
            pc = pinecone.Pinecone(api_key=api_key)
            
            # List indexes to verify connection
            indexes = pc.list_indexes()
            index_names = [idx.name for idx in indexes]
            
            if index_name not in index_names:
                self.stdout.write(self.style.ERROR(
                    f'Index "{index_name}" does not exist in Pinecone. '
                    f'Available indexes: {index_names}'
                    f'\nPlease create it first with dimension 1024 and metric cosine.'
                ))
                return
            
            # Connect to index
            index = pc.Index(index_name)
            
            # Get index stats
            stats = index.describe_index_stats()
            self.stdout.write(self.style.SUCCESS(f'Connected to Pinecone index: {index_name}'))
            self.stdout.write(f'  Total vectors: {stats.get("total_vector_count", 0):,}')
            self.stdout.write('')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to initialize Pinecone: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
            return
        
        success_count = 0
        error_count = 0
        skipped_count = 0
        total_chunks_created = 0
        
        # Process each story
        vectors_to_upsert = []
        
        for story_processed in stories_processed:
            story = story_processed.story
            self.stdout.write(f'Processing StoryProcessed ID {story_processed.id}: {story.title[:50]}...')
            
            try:
                # Determine text to vectorize (use summary)
                if not story_processed.summary:
                    self.stdout.write(self.style.WARNING('  No summary available, skipping...'))
                    skipped_count += 1
                    continue
                
                text_to_vectorize = story_processed.summary
                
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
                
                # Process each chunk
                chunks_processed = 0
                
                for chunk_idx, chunk_text in enumerate(chunks):
                    base_document_id = f"story_{story_processed.id}"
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
                        
                        # Verify dimension
                        if len(embedding) != 1024:
                            self.stdout.write(self.style.WARNING(
                                f'    Warning: Embedding dimension ({len(embedding)}) != 1024. '
                                f'Padding or truncating to 1024.'
                            ))
                            if len(embedding) < 1024:
                                # Pad with zeros
                                embedding = embedding + [0.0] * (1024 - len(embedding))
                            else:
                                # Truncate
                                embedding = embedding[:1024]
                    except Exception as e:
                        self.stdout.write(self.style.ERROR(f'  Failed to generate embedding for chunk {chunk_idx}: {e}'))
                        continue
                    
                    # Prepare metadata (Pinecone metadata must be flat key-value pairs)
                    metadata = {
                        'story_id': story.id,
                        'story_processed_id': story_processed.id,
                        'title': story.title[:500] if story.title else '',
                        'website': story.website.url[:500] if story.website else '',
                        'chunk_text': normalized_chunk[:10000],  # Store text in metadata
                        'has_summary': bool(story_processed.summary),
                    }
                    
                    # Add optional fields
                    if story.date_published:
                        metadata['date_published'] = str(story.date_published)
                    if story.author:
                        metadata['author'] = story.author[:200]
                    if story_processed.summary_length:
                        metadata['summary_length'] = story_processed.summary_length
                    
                    # Add chunk-specific metadata
                    if not no_chunking:
                        metadata['chunk_index'] = chunk_idx
                        metadata['total_chunks'] = len(chunks)
                        metadata['chunk_size'] = len(normalized_chunk)
                    
                    # Prepare vector for Pinecone (id, values, metadata)
                    vectors_to_upsert.append({
                        'id': chunk_id,
                        'values': embedding,
                        'metadata': metadata
                    })
                    
                    chunks_processed += 1
                    
                    # Upsert in batches
                    if len(vectors_to_upsert) >= batch_size:
                        try:
                            index.upsert(vectors=vectors_to_upsert)
                            self.stdout.write(f'  Upserted batch of {len(vectors_to_upsert)} vectors')
                            vectors_to_upsert = []
                        except Exception as e:
                            self.stdout.write(self.style.ERROR(f'  Failed to upsert batch: {e}'))
                            vectors_to_upsert = []
                            error_count += 1
                            continue
                
                if chunks_processed == 0:
                    self.stdout.write(self.style.WARNING('  No chunks processed, skipping...'))
                    skipped_count += 1
                    continue
                
                total_chunks_created += chunks_processed
                self.stdout.write(self.style.SUCCESS(
                    f'  Successfully prepared {chunks_processed} chunk{"s" if chunks_processed != 1 else ""} '
                    f'(embedding dim: {len(embedding) if chunks_processed > 0 else 0})'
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
        
        # Upsert remaining vectors
        if vectors_to_upsert:
            try:
                index.upsert(vectors=vectors_to_upsert)
                self.stdout.write(f'  Upserted final batch of {len(vectors_to_upsert)} vectors')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  Failed to upsert final batch: {e}'))
                error_count += 1
        
        # Mark all successfully processed stories as vectorized
        # Note: We mark them after successful upsert
        for story_processed in stories_processed:
            if not story_processed.error:
                story_processed.vectorized = True
                story_processed.error = False
                story_processed.save()
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('Summary:'))
        self.stdout.write(f'  Successfully processed: {success_count}')
        self.stdout.write(f'  Errors: {error_count}')
        self.stdout.write(f'  Skipped: {skipped_count}')
        self.stdout.write(f'  Total stories: {total_count}')
        if not no_chunking:
            self.stdout.write(f'  Total chunks created: {total_chunks_created}')
        
        # Show index stats
        try:
            stats = index.describe_index_stats()
            self.stdout.write(f'\nPinecone index "{index_name}" now contains {stats.get("total_vector_count", 0):,} vectors.')
        except:
            pass

