"""
Django management command to vectorize Story content using ChromaDB and Ollama.
"""

import os
from pathlib import Path
from django.core.management.base import BaseCommand
from news.models import Story
import chromadb
import ollama


class Command(BaseCommand):
    help = 'Vectorizes Story content field and stores them in ChromaDB database'
    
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
            default=None,
            help='Ollama model to use for embeddings (default: auto-detect first available)',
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
            default='news_content',
            help='ChromaDB collection name (default: news)',
        )
        parser.add_argument(
            '--persist-directory',
            type=str,
            default=None,
            help='Directory to persist ChromaDB data (default: ./chromadb)',
        )
        parser.add_argument(
            '--chunk-size',
            type=int,
            default=1000,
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

    def handle(self, *args, **options):
        limit = options.get('limit', 100)
        model_name = options.get('model')
        ollama_host = options.get('host', 'http://172.28.112.1:11434')
        collection_name = options.get('collection', 'news_content')
        persist_directory = options.get('persist_directory')
        chunk_size = options.get('chunk_size', 1000)
        chunk_overlap = options.get('chunk_overlap', 200)
        no_chunking = options.get('no_chunking', False)
        
        # Configure Ollama to connect to specified host
        os.environ['OLLAMA_HOST'] = ollama_host
        
        # Set default persist directory if not provided
        if persist_directory is None:
            persist_directory = str(Path(__file__).parent.parent.parent.parent / 'chromadb')
        
        self.stdout.write(self.style.SUCCESS('Starting story content vectorization...'))
        self.stdout.write(f'Ollama host: {ollama_host}')
        self.stdout.write(f'Collection: {collection_name}')
        self.stdout.write(f'Persist directory: {persist_directory}')
        self.stdout.write('Using: story content field')
        if not no_chunking:
            self.stdout.write(f'Chunking: enabled (size: {chunk_size}, overlap: {chunk_overlap})')
        else:
            self.stdout.write('Chunking: disabled')
        
        # Get Story objects that need vectorization
        # Filter by website category == 'news' and vectorized == False
        stories = Story.objects.filter(
            website__category='news',
            vectorized=False
        ).select_related('website', 'website_single', 'category').order_by('id')[:limit]
        
        if not stories.exists():
            self.stdout.write(self.style.WARNING('No Story objects found that need vectorization.'))
            return
        
        total_count = stories.count()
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
                
                # Use the same model detection logic as test_ollama_connection.py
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
        
        # Process each story
        for story in stories:
            self.stdout.write(f'Processing Story ID {story.id}: {story.title[:50]}...')
            
            try:
                # Use story content directly
                text_to_vectorize = story.content
                
                if not text_to_vectorize or not text_to_vectorize.strip():
                    self.stdout.write(self.style.WARNING('  No content available, skipping...'))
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
                    self.stdout.write(f'    Chunk {idx + 1}/{len(chunks)} ({len(chunk)} chars): {preview}')
                
                # Check if any chunks already exist in ChromaDB
                base_document_id = f"story_content_{story.id}"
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
                            # Mark as vectorized since it already exists
                            story.vectorized = True
                            story.error = False
                            story.save()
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
                    
                    # Print chunk being processed
                    chunk_preview = chunk_text[:150].replace('\n', ' ')
                    if len(chunk_text) > 150:
                        chunk_preview += '...'
                    self.stdout.write(f'    Vectorizing chunk {chunk_idx + 1}/{len(chunks)}: {chunk_preview}')
                    
                    # Generate embedding using Ollama
                    try:
                        response = ollama.embeddings(
                            model=model_name,
                            prompt=chunk_text[:8000]  # Limit text length for Ollama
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
                        'title': story.title[:500],  # Include title in metadata
                        'website': story.website.url[:500] if story.website else None,
                        'date_published': str(story.date_published) if story.date_published else None,
                        'author': story.author[:200] if story.author else None,
                        'category': story.category.name if story.category else None,
                        'content_type': 'story_content',  # Mark as content, not summary
                    }
                    
                    # Add chunk-specific metadata
                    if not no_chunking:
                        metadata['chunk_index'] = chunk_idx
                        metadata['total_chunks'] = len(chunks)
                        metadata['chunk_size'] = len(chunk_text)
                    
                    # Remove None values from metadata
                    metadata = {k: v for k, v in metadata.items() if v is not None}
                    
                    chunk_embeddings.append(embedding)
                    chunk_documents.append(chunk_text[:10000])  # Limit document size
                    chunk_metadatas.append(metadata)
                    chunk_ids.append(chunk_id)
                    chunks_processed += 1
                
                if not chunk_embeddings:
                    self.stdout.write(self.style.WARNING('  No new chunks to process, skipping...'))
                    # If all chunks already exist, mark as vectorized
                    if existing_chunk_ids and len(existing_chunk_ids) == len(chunks):
                        story.vectorized = True
                        story.error = False
                        story.save()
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
                    # Mark as error
                    story.vectorized = False
                    story.error = True
                    story.save()
                    error_count += 1
                    continue
                
                # Mark story as successfully vectorized
                story.vectorized = True
                story.error = False
                story.save()
                
                total_chunks_created += chunks_processed
                self.stdout.write(self.style.SUCCESS(
                    f'  Successfully vectorized {chunks_processed} chunk{"s" if chunks_processed != 1 else ""} '
                    f'(embedding dim: {len(chunk_embeddings[0]) if chunk_embeddings else 0})'
                ))
                success_count += 1
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  Error processing Story ID {story.id}: {e}'))
                # Mark as error
                story.vectorized = False
                story.error = True
                story.save()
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
        self.stdout.write(f'  Total stories: {total_count}')
        if not no_chunking:
            self.stdout.write(f'  Total chunks created: {total_chunks_created}')
        
        # Show collection stats
        try:
            collection_count = collection.count()
            self.stdout.write(f'\nChromaDB collection "{collection_name}" now contains {collection_count} documents.')
        except:
            pass

