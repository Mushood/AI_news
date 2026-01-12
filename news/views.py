from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
import json
import os
from news.models import Story
from news.services import execute_rag, execute_rag_pinecone, execute_rag_rerank


def rag_chat(request):
    """Render the RAG chat interface page."""
    return render(request, 'news/rag_chat.html')

def rag_chat_rerank(request):
    """Render the RAG chat interface page."""
    return render(request, 'news/rag_chat_rerank.html')

@csrf_exempt
@require_http_methods(["POST"])
def rag_query_api(request):
    """API endpoint for RAG queries."""
    try:
        data = json.loads(request.body)
        question = data.get('question', '').strip()
        top_k = data.get('top_k', 5)
        max_context_length = data.get('max_context_length', 4000)
        
        if not question:
            return JsonResponse({'error': 'Question is required'}, status=400)
        
        # Configure Ollama host
        ollama_host = os.environ.get('OLLAMA_HOST', 'http://172.28.112.1:11434')
        
        # Execute RAG query using the service function
        result = execute_rag(
            question=question,
            collection='news',
            persist_directory=None,  # Will use default from settings
            embedding_model=None,  # Auto-detect
            generation_model=None,  # Auto-detect
            ollama_host=ollama_host,
            top_k=top_k,
            max_context_length=max_context_length
        )
        
        if not result['success']:
            error = result.get('error', 'Unknown error')
            # Map error messages to appropriate HTTP status codes
            if 'does not exist' in error or 'not found' in error.lower() or 'No relevant chunks found' in error:
                status = 404
            elif 'Could not detect' in error or 'Failed to' in error:
                status = 500
            else:
                status = 500
            return JsonResponse({'error': error}, status=status)
        
        # Get all story IDs from chunks that were actually used to compose the answer
        chunks = result.get('chunks', [])
        story_ids = []
        story_id_to_chunks = {}  # Track which chunks belong to which story
        
        for chunk in chunks:
            metadata = chunk.get('metadata', {})
            story_id = metadata.get('story_id')
            if story_id:
                if story_id not in story_ids:
                    story_ids.append(story_id)
                if story_id not in story_id_to_chunks:
                    story_id_to_chunks[story_id] = []
                story_id_to_chunks[story_id].append({
                    'chunk_index': metadata.get('chunk_index', ''),
                    'similarity': chunk.get('similarity', 0),
                    'distance': chunk.get('distance', 0)
                })
        
        # Fetch full Story objects with related data
        stories_dict = {}
        if story_ids:
            stories = Story.objects.filter(id__in=story_ids).select_related(
                'website_single', 
                'category',
                'website'
            )
            for story in stories:
                article_url = story.website_single.url if story.website_single else None
                stories_dict[story.id] = {
                    'id': story.id,
                    'title': story.title,
                    'content': story.content,
                    'date_published': story.date_published.isoformat() if story.date_published else None,
                    'author': story.author,
                    'website_url': article_url,
                    'category': story.category.name if story.category else None,
                    'created': story.created.isoformat() if story.created else None,
                    'chunks_used': story_id_to_chunks.get(story.id, [])
                }
        
        # Build sources list with complete story information
        sources = []
        seen_story_ids = set()
        
        # Iterate through chunks to maintain order and include all used stories
        for chunk in chunks:
            metadata = chunk.get('metadata', {})
            story_id = metadata.get('story_id')
            if story_id and story_id not in seen_story_ids:
                story_info = stories_dict.get(story_id, {})
                if story_info:
                    sources.append({
                        'story_id': story_id,
                        'title': story_info.get('title', 'Unknown'),
                        'content': story_info.get('content', ''),
                        'date_published': story_info.get('date_published'),
                        'author': story_info.get('author'),
                        'website_url': story_info.get('website_url'),
                        'category': story_info.get('category'),
                        'created': story_info.get('created'),
                        'chunks_used': story_info.get('chunks_used', []),
                        'num_chunks_used': len(story_info.get('chunks_used', []))
                    })
                    seen_story_ids.add(story_id)
        
        # Get statistics from result
        stats = result.get('stats', {})
        filtered_chunks_count = stats.get('num_chunks', len(chunks))
        original_chunks_count = stats.get('original_chunks', filtered_chunks_count)
        
        return JsonResponse({
            'answer': result['answer'],
            'sources': sources,
            'chunks_retrieved': filtered_chunks_count,
            'original_chunks': original_chunks_count,
            'filtered_chunks': filtered_chunks_count,
            'stats': {
                'min_distance': stats.get('min_distance', 0),
                'max_distance': stats.get('max_distance', 0),
                'avg_distance': stats.get('avg_distance', 0),
                'collection_count': stats.get('collection_count', 0)
            }
        })
    
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Unexpected error: {str(e)}'}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def rag_query_api_rerank(request):
    """API endpoint for RAG queries."""
    try:
        data = json.loads(request.body)
        question = data.get('question', '').strip()
        top_k = data.get('top_k', 5)
        max_context_length = data.get('max_context_length', 4000)
        
        if not question:
            return JsonResponse({'error': 'Question is required'}, status=400)
        
        # Configure Ollama host
        ollama_host = os.environ.get('OLLAMA_HOST', 'http://172.28.112.1:11434')

        result = execute_rag_rerank(
            question=question,
            collection='news',
            persist_directory=None,
            embedding_model=None,
            generation_model=None,
            ollama_host=ollama_host,
            top_k=top_k,
            max_context_length=max_context_length
        )
        
        if not result['success']:
            error = result.get('error', 'Unknown error')
            # Map error messages to appropriate HTTP status codes
            if 'does not exist' in error or 'not found' in error.lower() or 'No relevant chunks found' in error:
                status = 404
            elif 'Could not detect' in error or 'Failed to' in error:
                status = 500
            else:
                status = 500
            return JsonResponse({'error': error}, status=status)
        
        # Get all story IDs from chunks that were actually used to compose the answer
        chunks = result.get('chunks', [])
        story_ids = []
        story_id_to_chunks = {}  # Track which chunks belong to which story
        
        for chunk in chunks:
            metadata = chunk.get('metadata', {})
            story_id = metadata.get('story_id')
            if story_id:
                if story_id not in story_ids:
                    story_ids.append(story_id)
                if story_id not in story_id_to_chunks:
                    story_id_to_chunks[story_id] = []
                story_id_to_chunks[story_id].append({
                    'chunk_index': metadata.get('chunk_index', ''),
                    'similarity': chunk.get('similarity', 0),
                    'distance': chunk.get('distance', 0)
                })
        
        # Fetch full Story objects with related data
        stories_dict = {}
        if story_ids:
            stories = Story.objects.filter(id__in=story_ids).select_related(
                'website_single', 
                'category',
                'website'
            )
            for story in stories:
                article_url = story.website_single.url if story.website_single else None
                stories_dict[story.id] = {
                    'id': story.id,
                    'title': story.title,
                    'content': story.content,
                    'date_published': story.date_published.isoformat() if story.date_published else None,
                    'author': story.author,
                    'website_url': article_url,
                    'category': story.category.name if story.category else None,
                    'created': story.created.isoformat() if story.created else None,
                    'chunks_used': story_id_to_chunks.get(story.id, [])
                }
        
        # Build sources list with complete story information
        sources = []
        seen_story_ids = set()
        
        # Iterate through chunks to maintain order and include all used stories
        for chunk in chunks:
            metadata = chunk.get('metadata', {})
            story_id = metadata.get('story_id')
            if story_id and story_id not in seen_story_ids:
                story_info = stories_dict.get(story_id, {})
                if story_info:
                    sources.append({
                        'story_id': story_id,
                        'title': story_info.get('title', 'Unknown'),
                        'content': story_info.get('content', ''),
                        'date_published': story_info.get('date_published'),
                        'author': story_info.get('author'),
                        'website_url': story_info.get('website_url'),
                        'category': story_info.get('category'),
                        'created': story_info.get('created'),
                        'chunks_used': story_info.get('chunks_used', []),
                        'num_chunks_used': len(story_info.get('chunks_used', []))
                    })
                    seen_story_ids.add(story_id)
        
        # Get statistics from result
        stats = result.get('stats', {})
        filtered_chunks_count = stats.get('num_chunks', len(chunks))
        original_chunks_count = stats.get('original_chunks', filtered_chunks_count)
        
        return JsonResponse({
            'answer': result['answer'],
            'sources': sources,
            'chunks_retrieved': filtered_chunks_count,
            'original_chunks': original_chunks_count,
            'filtered_chunks': filtered_chunks_count,
            'stats': {
                'min_distance': stats.get('min_distance', 0),
                'max_distance': stats.get('max_distance', 0),
                'avg_distance': stats.get('avg_distance', 0),
                'collection_count': stats.get('collection_count', 0)
            }
        })
    
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Unexpected error: {str(e)}'}, status=500)


def index(request):
    return HttpResponse("Hello, world. You're at the news index.")
