# crawl/management/commands/reset_website_list.py

from django.core.management.base import BaseCommand
from crawl.models import WebsiteList


class Command(BaseCommand):
    help = 'Reset WebsiteList entries: set completed=False, extracted=False, and html to empty'

    def add_arguments(self, parser):
        parser.add_argument(
            '--all',
            action='store_true',
            help='Reset all WebsiteList entries',
        )
        parser.add_argument(
            '--ids',
            nargs='+',
            type=int,
            help='Reset specific WebsiteList entries by ID',
        )

    def handle(self, *args, **options):
        if options['ids']:
            # Reset specific entries by ID
            website_lists = WebsiteList.objects.filter(id__in=options['ids'])
            count = website_lists.count()
            if count == 0:
                self.stdout.write(self.style.WARNING('No WebsiteList entries found with the provided IDs.'))
                return
            self.stdout.write(f'Resetting {count} WebsiteList entr{"y" if count == 1 else "ies"}...')
        else:
            # Default: reset entries that are completed or extracted
            website_lists = WebsiteList.objects.filter(completed=True) | WebsiteList.objects.filter(extracted=True)
            count = website_lists.count()
            if count == 0:
                self.stdout.write(self.style.WARNING('No WebsiteList entries found that need resetting.'))
                return
            self.stdout.write(f'Resetting {count} WebsiteList entr{"y" if count == 1 else "ies"} (completed or extracted)...')

        # Reset the fields
        updated = website_lists.update(
            completed=False,
            extracted=False,
            html='',
            running=False  # Also reset running flag for safety
        )

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully reset {updated} WebsiteList entr{"y" if updated == 1 else "ies"}.'
            )
        )

