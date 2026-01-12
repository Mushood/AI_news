# crawl/management/commands/remove_duplicate_urls.py

from django.core.management.base import BaseCommand
from django.db.models import Count
from crawl.models import WebsiteSingle

class Command(BaseCommand):
    help = 'Find and delete all duplicate WebsiteSingle entries with the same URL'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No entries will be deleted\n'))
        
        # Find URLs that appear more than once - get just the URL strings
        duplicate_url_list = list(
            WebsiteSingle.objects
            .values('url')
            .annotate(count=Count('id'))
            .filter(count__gt=1)
            .values_list('url', flat=True)[:50]
        )
        
        if not duplicate_url_list:
            self.stdout.write(self.style.SUCCESS('No duplicate URLs found.'))
            return
        
        total_duplicates = len(duplicate_url_list)
        self.stdout.write(f'Found {total_duplicates} URL{"s" if total_duplicates != 1 else ""} with duplicates.\n')
        
        # Get count of entries that will be deleted (for logging)
        entries_to_delete = WebsiteSingle.objects.filter(url__in=duplicate_url_list)
        total_to_delete = entries_to_delete.count()
        
        if dry_run:
            # Show what would be deleted
            self.stdout.write('URLs with duplicates:')
            for url in duplicate_url_list:
                count = WebsiteSingle.objects.filter(url=url).count()
                ids = list(WebsiteSingle.objects.filter(url=url).values_list('id', flat=True))
                self.stdout.write(f'  {url}: {count} entr{"y" if count == 1 else "ies"} (IDs: {ids})')
        else:
            # Delete all duplicate entries in a single SQL query
            deleted_count, _ = entries_to_delete.delete()
            self.stdout.write(f'Deleted {deleted_count} entr{"y" if deleted_count == 1 else "ies"} in a single operation.')
        
        # Summary
        self.stdout.write('\n' + '=' * 60)
        if dry_run:
            self.stdout.write(self.style.WARNING(
                f'DRY RUN SUMMARY:\n'
                f'  URLs with duplicates: {total_duplicates}\n'
                f'  Entries that would be deleted: {total_to_delete}'
            ))
            self.stdout.write('\nRun without --dry-run to actually delete entries.')
        else:
            self.stdout.write(self.style.SUCCESS(
                f'SUMMARY:\n'
                f'  URLs processed: {total_duplicates}\n'
                f'  Entries deleted: {total_to_delete}'
            ))
