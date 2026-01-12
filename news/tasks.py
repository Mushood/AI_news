"""
Celery tasks for news app.

These tasks are thin wrappers around Django management commands,
avoiding code duplication by calling the existing command implementations.
"""
import os
from io import StringIO
from celery import shared_task
from django.core.management import call_command


@shared_task(bind=True, max_retries=3)
def extract_stories_content(self, limit=1000, skip_existing=False):
    """
    Extract story content from WebsiteSingle objects by calling the management command.
    
    Args:
        limit: Maximum number of WebsiteSingle objects to process (default: 1000)
        skip_existing: Skip WebsiteSingle objects that already have a Story (default: False)
        
    Returns:
        dict: Result with 'success' and 'message' keys
    """
    try:
        # Capture command output
        out = StringIO()
        
        # Build command arguments
        cmd_args = []
        if limit:
            cmd_args.extend(['--limit', str(limit)])
        if skip_existing:
            cmd_args.append('--skip-existing')
        
        # Call the management command
        call_command('get_stories_content', *cmd_args, stdout=out, stderr=out)
        
        output = out.getvalue()
        
        return {
            'success': True,
            'message': 'Story extraction completed',
            'output': output
        }
    except Exception as e:
        # Retry on failure
        raise self.retry(exc=e, countdown=60)


@shared_task(bind=True, max_retries=3)
def summarize_stories(self, limit=1, model_name='llama3.2', ollama_host=None, max_summary_length=1000):
    """
    Summarize stories by calling the management command.
    
    Args:
        limit: Maximum number of stories to process (default: 1)
        model_name: Ollama model to use (default: llama3.2)
        ollama_host: Ollama host URL (default: from environment or default)
        max_summary_length: Maximum summary length in characters (default: 1000)
        
    Returns:
        dict: Result with 'success' and 'message' keys
    """
    try:
        # Set Ollama host if provided
        if ollama_host:
            os.environ['OLLAMA_HOST'] = ollama_host
        
        # Capture command output
        out = StringIO()
        
        # Build command arguments
        cmd_args = [
            '--limit', str(limit),
            '--model', model_name,
            '--max-summary-length', str(max_summary_length)
        ]
        if ollama_host:
            cmd_args.extend(['--host', ollama_host])
        
        # Call the management command
        call_command('summarize_stories', *cmd_args, stdout=out, stderr=out)
        
        output = out.getvalue()
        
        return {
            'success': True,
            'message': 'Story summarization completed',
            'output': output
        }
    except Exception as e:
        # Retry on failure
        raise self.retry(exc=e, countdown=60)
