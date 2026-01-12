"""
Django management command to summarize stories using Ollama.
"""

import os
from datetime import datetime
from django.core.management.base import BaseCommand
from news.models import Story, StoryProcessed
import ollama


class Command(BaseCommand):
    help = 'Summarizes stories that have not been summarized yet using Ollama'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=3000,
            help='Limit the number of stories to process (default: 3000)',
        )
        parser.add_argument(
            '--model',
            type=str,
            default='llama3.2',
            help='Ollama model to use for summarization (default: llama3.2)',
        )
        parser.add_argument(
            '--host',
            type=str,
            default='http://172.28.112.1:11434',
            help='Ollama host URL (default: http://172.28.112.1:11434)',
        )

    def _get_next_story(self):
        """Get next story to process - fetches one at a time to avoid conflicts."""
        story = Story.objects.filter(
            summarized=False,
            error=False,
            running=False
        ).exclude(content='').order_by('id').first()
        
        return story

    def handle(self, *args, **options):
        limit = options.get('limit', 3000)
        model_name = options.get('model', 'llama3.2')
        ollama_host = options.get('host', 'http://172.28.112.1:11434')
        
        # Configure Ollama host
        os.environ['OLLAMA_HOST'] = ollama_host
        
        self.stdout.write(self.style.SUCCESS('Starting story summarization...'))
        self.stdout.write(f'Ollama host: {ollama_host}')
        self.stdout.write(f'Model: {model_name}')
        
        # Get count of stories that need to be processed (before processing starts)
        count = Story.objects.filter(
            summarized=False,
            error=False,
            running=False
        ).exclude(content='').count()
        
        if count == 0:
            self.stdout.write(self.style.WARNING('No stories found that need summarization.'))
            return
        
        self.stdout.write(f'Found {count} story{"ies" if count != 1 else ""} to process.\n')
        
        success_count = 0
        error_count = 0
        counter = 0
        max_iterations = min(count, limit)  # Process up to limit entries
        
        while counter < max_iterations:
            counter += 1
            self.stdout.write(f'\n--- Iteration {counter} ---')
            
            # Get next story one at a time
            story = self._get_next_story()
            
            if not story:
                self.stdout.write(self.style.WARNING(f'No stories to process for iteration {counter}.'))
                break
            
            self.stdout.write(f'Processing Story ID {story.id}: {story.title[:50]}...')
            
            # Mark as running
            try:
                story.running = True
                story.save()
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Failed to mark story as running: {e}'))
                continue
            
            try:
                # Check if StoryProcessed already exists for this story
                story_processed, created = StoryProcessed.objects.get_or_create(
                    story=story,
                    defaults={'error': False}
                )
                
                if not created and story_processed.summary:
                    self.stdout.write(self.style.WARNING(
                        f'  StoryProcessed already exists with summary. Skipping.'
                    ))
                    # Mark as summarized even if we skip
                    story.summarized = True
                    story.running = False
                    story.save()
                    success_count += 1
                    continue
                
                # Step 1: Translate to English if not already translated
                english_content = story_processed.english_version
                if not english_content:
                    self.stdout.write(f'  Translating to English with {model_name}...')
                    
                    # Limit content for translation to avoid token limits
                    content_to_translate = story.content[:8000]
                    
                    translation_prompt = f"""Translate the following article to English. 
Preserve all facts, names, dates, numbers, and details exactly as they appear.
Do not summarize or omit any information. This is a translation task, not a summarization task.

Article Title: {story.title}

Article Content:
{content_to_translate}

English Translation:
"""
                    
                    try:
                        translation_response = ollama.generate(
                            model=model_name,
                            prompt=translation_prompt,
                            options={'num_predict': 10000}  # Allow longer output for full translation
                        )
                        
                        english_content = translation_response.get('response', '').strip()
                        
                        if not english_content:
                            self.stdout.write(self.style.ERROR('  No translation generated'))
                            story_processed.error = True
                            story_processed.save()
                            story.running = False
                            story.save()
                            error_count += 1
                            continue
                        
                        # Save English version
                        story_processed.english_version = english_content
                        story_processed.save()
                        
                        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        self.stdout.write(self.style.SUCCESS(
                            f'  Translation completed ({len(english_content)} chars) [{timestamp}]'
                        ))
                    except Exception as e:
                        self.stdout.write(self.style.ERROR(f'  Translation failed: {e}'))
                        story_processed.error = True
                        story_processed.save()
                        story.running = False
                        story.save()
                        error_count += 1
                        continue
                else:
                    self.stdout.write(self.style.SUCCESS(
                        f'  Using existing English translation ({len(english_content)} chars)'
                    ))
                
                # Step 2: Summarize using English content
                # Limit content to avoid token limits
                content_preview = english_content[:5000]
                prompt = f"""
                
Forget everything from before. Reset and do this new job.                
                
Summarize the following article for use in a Retrieval-Augmented Generation system.

Your summary MUST contain:

- Title:
- One-sentence overview:
- Key facts bullet list (5–10 items):
- Names of people involved:
- Numbers, stats, quantities:
- Dates and timeline:
- Causes and consequences:
- Any quotes worth keeping:

Rules:
- DO NOT invent any facts.
- Keep ONLY information present in the article.
- Be concise but preserve all critical details.
- Output 250–600 words maximum.
- Your summary should be in English


Article Title: {story.title}

Article Content (English):
{content_preview}

Summary:
"""
                
                # Generate initial summary using Ollama
                self.stdout.write(f'  Generating summary with {model_name}...')
                response = ollama.generate(
                    model=model_name,
                    prompt=prompt,
                    options={'num_predict': 600}  # Limit summary length
                )
                
                summary = response.get('response', '').strip()
                
                if not summary:
                    self.stdout.write(self.style.ERROR('  No summary generated'))
                    story_processed.error = True
                    story_processed.save()
                    story.running = False
                    story.save()
                    error_count += 1
                    continue

                # Save the summary
                story_processed.summary = summary
                story_processed.summary_length = len(summary)
                story_processed.error = False
                story_processed.save()
                
                # Mark story as summarized and not running
                story.summarized = True
                story.running = False
                story.save()
                
                self.stdout.write(self.style.SUCCESS(
                    f'  Successfully summarized (final length: {len(summary)} chars)'
                ))
                success_count += 1
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  Error processing Story ID {story.id}: {e}'))
                
                # Mark as error and not running
                try:
                    story_processed, _ = StoryProcessed.objects.get_or_create(story=story)
                    story_processed.error = True
                    story_processed.save()
                    story.running = False
                    story.save()
                except Exception as save_error:
                    self.stdout.write(self.style.ERROR(f'  Failed to save error state: {save_error}'))
                
                error_count += 1
                continue
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('Summary:'))
        self.stdout.write(f'  Successfully processed: {success_count}')
        self.stdout.write(f'  Errors: {error_count}')
        self.stdout.write(f'  Total processed: {counter}')

