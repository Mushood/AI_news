"""
Django management command to analyze sentiment of StoryProcessed summaries using Ollama (Llama 3.2).
"""

import os
from django.core.management.base import BaseCommand
from news.models import StoryProcessed
import ollama


class Command(BaseCommand):
    help = 'Analyzes sentiment of StoryProcessed summaries using Ollama (Llama 3.2)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=100,
            help='Limit the number of StoryProcessed objects to analyze (default: 100)',
        )
        parser.add_argument(
            '--model',
            type=str,
            default='llama3.2',
            help='Ollama model to use for sentiment analysis (default: llama3.2)',
        )
        parser.add_argument(
            '--host',
            type=str,
            default='http://172.28.112.1:11434',
            help='Ollama host URL (default: http://172.28.112.1:11434)',
        )
        parser.add_argument(
            '--skip-analyzed',
            action='store_true',
            help='Skip StoryProcessed objects that already have sentiment analysis',
        )

    def handle(self, *args, **options):
        limit = options.get('limit', 100)
        model_name = options.get('model', 'llama3.2')
        ollama_host = options.get('host', 'http://172.28.112.1:11434')
        skip_analyzed = options.get('skip_analyzed', False)
        
        # Configure Ollama host
        os.environ['OLLAMA_HOST'] = ollama_host
        
        self.stdout.write(self.style.SUCCESS('Starting sentiment analysis...'))
        self.stdout.write(f'Ollama host: {ollama_host}')
        self.stdout.write(f'Model: {model_name}')
        
        # Get StoryProcessed objects to analyze
        query = StoryProcessed.objects.filter(
            summary__isnull=False
        ).exclude(summary='')
        
        if skip_analyzed:
            query = query.filter(sentiment__isnull=True)
        
        story_processed_list = query.select_related('story').order_by('id')[:limit]
        
        if not story_processed_list:
            self.stdout.write(self.style.WARNING('No StoryProcessed objects found to analyze.'))
            return
        
        total_count = len(story_processed_list)
        self.stdout.write(f'Found {total_count} StoryProcessed object{"s" if total_count != 1 else ""} to analyze.\n')
        
        success_count = 0
        error_count = 0
        
        for story_processed in story_processed_list:
            story_title = story_processed.story.title[:50] if story_processed.story else 'Unknown'
            self.stdout.write(f'Analyzing StoryProcessed ID {story_processed.id}: {story_title}...')
            
            try:
                summary = story_processed.summary
                
                # Limit summary length to avoid token limits
                # Keep first 3000 characters (roughly 750 tokens for Llama)
                content_preview = summary[:3000] if len(summary) > 3000 else summary
                
                if len(summary) > 3000:
                    self.stdout.write(f'  Summary truncated from {len(summary)} to 3000 characters')
                
                # Prepare prompt for sentiment analysis
                prompt = f"""
Analyze the sentiment of the following article summary.

Determine if the overall sentiment is:
- POSITIVE: The article has a positive, optimistic, or favorable tone
- NEGATIVE: The article has a negative, pessimistic, or unfavorable tone  
- NEUTRAL: The article is factual, balanced, or does not express clear sentiment

Article Summary:
{content_preview}

Respond with ONLY one word: POSITIVE, NEGATIVE, or NEUTRAL (no explanation, no other text).
"""
                
                # Generate sentiment analysis using Ollama
                self.stdout.write(f'  Analyzing sentiment with {model_name}...')
                response = ollama.generate(
                    model=model_name,
                    prompt=prompt,
                    options={'num_predict': 10}  # Short response, just one word
                )
                
                sentiment_response = response.get('response', '').strip().upper()
                
                if not sentiment_response:
                    self.stdout.write(self.style.ERROR('  No sentiment response generated'))
                    error_count += 1
                    continue
                
                # Parse the response to extract sentiment
                # Look for POSITIVE, NEGATIVE, or NEUTRAL in the response
                sentiment_normalized = None
                if 'POSITIVE' in sentiment_response:
                    sentiment_normalized = 'positive'
                elif 'NEGATIVE' in sentiment_response:
                    sentiment_normalized = 'negative'
                elif 'NEUTRAL' in sentiment_response:
                    sentiment_normalized = 'neutral'
                else:
                    # Fallback: try to extract from response
                    sentiment_lower = sentiment_response.lower()
                    if 'positive' in sentiment_lower:
                        sentiment_normalized = 'positive'
                    elif 'negative' in sentiment_lower:
                        sentiment_normalized = 'negative'
                    elif 'neutral' in sentiment_lower:
                        sentiment_normalized = 'neutral'
                    else:
                        self.stdout.write(self.style.WARNING(
                            f'  Could not parse sentiment from response: {sentiment_response}'
                        ))
                        # Default to neutral if unclear
                        sentiment_normalized = 'neutral'
                
                # Save results - store the sentiment label (negative/neutral/positive)
                # Use a default confidence score of 0.5 since LLM doesn't provide scores
                story_processed.sentiment = sentiment_normalized
                story_processed.sentiment_score = 0.5  # Default score since LLM doesn't provide confidence
                story_processed.save()
                
                # Display results
                sentiment_display = sentiment_normalized.upper()
                
                self.stdout.write(self.style.SUCCESS(
                    f'  Sentiment: {sentiment_display}'
                ))
                
                success_count += 1
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(
                    f'  Error analyzing StoryProcessed ID {story_processed.id}: {e}'
                ))
                error_count += 1
                continue
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('Summary:'))
        self.stdout.write(f'  Successfully analyzed: {success_count}')
        self.stdout.write(f'  Errors: {error_count}')
        self.stdout.write(f'  Total: {total_count}')
