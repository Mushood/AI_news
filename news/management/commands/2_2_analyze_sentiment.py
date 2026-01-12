"""
Django management command to analyze sentiment of StoryProcessed summaries using Hugging Face.
"""

from django.core.management.base import BaseCommand
from news.models import StoryProcessed
from transformers import pipeline
import torch


class Command(BaseCommand):
    help = 'Analyzes sentiment of StoryProcessed summaries using Hugging Face sentiment analysis model'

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
            default='cardiffnlp/twitter-roberta-base-sentiment-latest',
            help='Hugging Face model to use for sentiment analysis (default: cardiffnlp/twitter-roberta-base-sentiment-latest)',
        )
        parser.add_argument(
            '--skip-analyzed',
            action='store_true',
            help='Skip StoryProcessed objects that already have sentiment analysis',
        )
        parser.add_argument(
            '--device',
            type=str,
            default='auto',
            choices=['auto', 'cpu', 'cuda'],
            help='Device to use for inference: auto (detect), cpu, or cuda (default: auto)',
        )

    def handle(self, *args, **options):
        limit = options.get('limit', 100)
        model_name = options.get('model', 'cardiffnlp/twitter-roberta-base-sentiment-latest')
        skip_analyzed = options.get('skip_analyzed', False)
        device_option = options.get('device', 'auto')
        
        self.stdout.write(self.style.SUCCESS('Starting sentiment analysis...'))
        self.stdout.write(f'Model: {model_name}')
        
        # Determine device
        if device_option == 'auto':
            device = 0 if torch.cuda.is_available() else -1
            device_name = 'CUDA' if device == 0 else 'CPU'
        elif device_option == 'cuda':
            device = 0
            device_name = 'CUDA'
        else:
            device = -1
            device_name = 'CPU'
        
        self.stdout.write(f'Using device: {device_name}')
        
        # Initialize sentiment analysis pipeline
        self.stdout.write('Loading Hugging Face sentiment analysis model...')
        try:
            classifier = pipeline(
                'sentiment-analysis',
                model=model_name,
                device=device,
                model_kwargs={'max_length': 512}  # Set max length in model kwargs
            )
            # Configure tokenizer to truncate
            if hasattr(classifier.tokenizer, 'model_max_length'):
                classifier.tokenizer.model_max_length = 512
            classifier.tokenizer.truncation_side = 'right'  # Truncate from the end
            self.stdout.write(self.style.SUCCESS('Model loaded successfully!'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to load model: {e}'))
            return
        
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
                
                # Use tokenizer to properly truncate to 512 tokens
                # This ensures we stay within the model's token limit
                tokens = classifier.tokenizer.encode(
                    summary,
                    max_length=512,
                    truncation=True,
                    return_tensors=None
                )
                
                # Decode back to text (this ensures proper truncation)
                truncated_summary = classifier.tokenizer.decode(tokens, skip_special_tokens=True)
                
                if len(summary) != len(truncated_summary):
                    original_token_count = len(classifier.tokenizer.encode(summary, add_special_tokens=False))
                    self.stdout.write(f'  Summary truncated from {original_token_count} to 512 tokens')
                
                # Perform sentiment analysis on truncated text
                result = classifier(truncated_summary)
                
                # Extract label and score
                # This model uses: 0 -> Negative, 1 -> Neutral, 2 -> Positive
                # Pipeline returns readable labels: 'Negative', 'Neutral', or 'Positive'
                sentiment_label = result[0]['label']
                sentiment_score = result[0]['score']
                
                # Map labels to normalized names (handle both formats)
                # Model labels: 0 -> Negative, 1 -> Neutral, 2 -> Positive
                label_mapping = {
                    'LABEL_0': 'negative',
                    'LABEL_1': 'neutral',
                    'LABEL_2': 'positive',
                    'Negative': 'negative',
                    'Neutral': 'neutral',
                    'Positive': 'positive',
                    '0': 'negative',
                    '1': 'neutral',
                    '2': 'positive'
                }
                
                # Get normalized label (convert to lowercase if not in mapping)
                sentiment_normalized = label_mapping.get(sentiment_label, sentiment_label.lower())
                
                # Save results - store the sentiment label (negative/neutral/positive)
                story_processed.sentiment = sentiment_normalized
                story_processed.sentiment_score = sentiment_score
                story_processed.save()
                
                # Display results
                sentiment_display = sentiment_normalized.upper() if sentiment_normalized in ['negative', 'neutral', 'positive'] else sentiment_label.upper()
                
                self.stdout.write(self.style.SUCCESS(
                    f'  Sentiment: {sentiment_display} (score: {sentiment_score:.4f})'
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
