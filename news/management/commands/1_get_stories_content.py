"""
Django management command to extract story content from WebsiteSingle objects.
"""

from django.core.management.base import BaseCommand
from crawl.models import WebsiteSingle
from news.models import Story
from news.services import StoryExtractorService


class Command(BaseCommand):
    help = 'Extracts story content from WebsiteSingle objects for news websites'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=1000,
            help='Limit the number of WebsiteSingle objects to process (default: 1000)',
        )
        parser.add_argument(
            '--skip-existing',
            action='store_true',
            help='Skip WebsiteSingle objects that already have a corresponding Story',
        )

    def handle(self, *args, **options):
        limit = options.get('limit', 1000)
        skip_existing = options.get('skip_existing', False)
        
        self.stdout.write(self.style.SUCCESS('Starting story content extraction...'))
        
        # Get WebsiteSingle objects for news websites that have HTML content
        # Exclude those that already have a Story extracted
        website_singles = WebsiteSingle.objects.filter(
            website_list__website__category='news',
            html__isnull=False,
            completed=True,
            extracted=False
        ).exclude(html='').exclude(extracted=True).select_related('website_list__website').order_by('id')[:limit]
        
        if not website_singles.exists():
            self.stdout.write(self.style.WARNING('No WebsiteSingle objects found for news websites with HTML content.'))
            return
        
        total_count = website_singles.count()
        self.stdout.write(f'Found {total_count} WebsiteSingle object{"s" if total_count != 1 else ""} to process.\n')
        
        success_count = 0
        error_count = 0
        skipped_count = 0
        
        for website_single in website_singles:
            website = website_single.website_list.website
            crawling_method = website.crawling_method
            
            self.stdout.write(f'Processing WebsiteSingle ID {website_single.id}: {website_single.url}')
            self.stdout.write(f'  Crawling method: {crawling_method}')

            website_single.extracted = True
            website_single.save()
            
            # Check if a story with this URL already exists (by checking if we've processed this URL)
            # We'll check after extraction to compare titles
            
            try:
                # Extract story content using the service
                story_data = StoryExtractorService.extract_story(
                    website_single.html,
                    crawling_method,
                    website_single.url
                )
                
                if not story_data:
                    self.stdout.write(self.style.WARNING('  Could not extract story data from HTML'))
                    story = Story.objects.create(
                        title='No title found',
                        content='No content found',
                        website=website,
                        website_single=website_single,
                        error=True,
                    )
                    success_count += 1
                    error_count += 1
                    continue
                
                if not story_data.get('title') or not story_data.get('content'):
                    self.stdout.write(self.style.WARNING('  Missing required fields (title or content)'))
                    error_count += 1
                    continue
                
                # Check if story for this WebsiteSingle already exists (safety check)
                existing_story = Story.objects.filter(
                    website_single=website_single
                ).first()

                if existing_story:
                    # Update the story fields
                    existing_story.content = story_data['content']
                    existing_story.date_published = story_data.get('date_published')
                    existing_story.author = story_data.get('author', '')[:200] if story_data.get('author') else None
                    existing_story.website_single = website_single
                    existing_story.save()
                    self.stdout.write(self.style.SUCCESS(
                        f'  Updated existing Story ID {existing_story.id}: {existing_story.title[:50]}...'
                    ))
                    success_count += 1
                else:
                    # Create Story object
                    story = Story.objects.create(
                        title=story_data['title'][:255],  # Ensure it fits max_length
                        content=story_data['content'],
                        date_published=story_data.get('date_published'),
                        author=story_data.get('author', '')[:200] if story_data.get('author') else None,
                        website=website,
                        website_single=website_single
                    )
                    self.stdout.write(self.style.SUCCESS(
                        f'  Successfully created Story ID {story.id}: {story.title[:50]}...'
                    ))
                    success_count += 1
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  Error processing WebsiteSingle ID {website_single.id}: {e}'))
                error_count += 1
                continue
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS(f'Summary:'))
        self.stdout.write(f'  Successfully processed: {success_count}')
        self.stdout.write(f'  Errors: {error_count}')
        self.stdout.write(f'  Skipped: {skipped_count}')
        self.stdout.write(f'  Total: {total_count}')

