# crawl/management/commands/extract_single.py

import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand
from crawl.models import WebsiteList, WebsiteSingle
from crawl.services import CrawlingPatternService


class Command(BaseCommand):
    help = 'Extract story links from WebsiteList HTML and create WebsiteSingle entries'

    def handle(self, *args, **kwargs):
        # Get WebsiteList entries with non-empty HTML that haven't been extracted yet, ordered by id
        website_lists = WebsiteList.objects.exclude(html='').filter(html__isnull=False, extracted=False).order_by('id')[:1000]
        
        if not website_lists.exists():
            self.stdout.write(self.style.WARNING('No WebsiteList entries with HTML content found.'))
            return
        
        total_count = website_lists.count()
        self.stdout.write(f'Found {total_count} WebsiteList entr{"y" if total_count == 1 else "ies"} with HTML content to process.\n')
        
        total_extracted = 0
        
        for website_list in website_lists:
            self.stdout.write(f'Processing WebsiteList ID {website_list.id}: {website_list.url}')
            
            try:
                # Get regex patterns for stories and exclude patterns based on the website's crawling method
                regex_patterns_stories, _, regex_patterns_exclude = CrawlingPatternService.get_patterns(
                    website_list.website.crawling_method
                )
                
                if not regex_patterns_stories:
                    self.stdout.write(self.style.WARNING(f'  No story patterns found for crawling method: {website_list.website.crawling_method}'))
                    continue
                
                # Parse HTML with BeautifulSoup
                soup = BeautifulSoup(website_list.html, 'html.parser')
                
                # Find all links
                links = soup.find_all('a', href=True)
                self.stdout.write(f'  Found {len(links)} links in HTML')
                
                # Extract URLs that match story patterns
                story_urls = []
                for link in links:
                    href = link.get('href', '').strip()
                    
                    if not href:
                        continue
                    
                    # Convert relative URLs to absolute
                    if href.startswith('/'):
                        href = urljoin(website_list.url, href)
                    elif href.startswith('?'):
                        href = urljoin(website_list.url, href)
                    elif not href.startswith('http'):
                        href = urljoin(website_list.url, href)
                    
                    # Check if URL matches any story pattern
                    if any(re.match(pattern, href) for pattern in regex_patterns_stories):
                        story_urls.append(href)
                
                # Remove duplicates while preserving order
                unique_story_urls = list(dict.fromkeys(story_urls))
                self.stdout.write(f'  Found {len(unique_story_urls)} unique story URLs matching patterns')
                
                # Create WebsiteSingle entries
                created_count = 0
                skipped_count = 0
                
                for story_url in unique_story_urls:
                    # Check if URL matches any exclude pattern
                    if regex_patterns_exclude and any(re.match(pattern, story_url) for pattern in regex_patterns_exclude):
                        skipped_count += 1
                        continue

                    # Explicitly check if WebsiteSingle already exists for this URL
                    if WebsiteSingle.objects.filter(url=story_url).exists():
                        skipped_count += 1
                        continue
                    
                    # Create new WebsiteSingle entry
                    website_single = WebsiteSingle.objects.create(
                        url=story_url,
                        website_list=website_list,
                        html='',
                        running=False,
                        completed=False,
                    )
                    
                    created_count += 1
                    total_extracted += 1
                
                self.stdout.write(self.style.SUCCESS(
                    f'  Created {created_count} new WebsiteSingle entr{"y" if created_count == 1 else "ies"}'
                ))
                if skipped_count > 0:
                    self.stdout.write(f'  Skipped {skipped_count} existing entr{"y" if skipped_count == 1 else "ies"}')
                
                # Mark WebsiteList as extracted
                website_list.extracted = True
                website_list.save()
                self.stdout.write(self.style.SUCCESS(f'  Marked WebsiteList ID {website_list.id} as extracted'))
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  Error processing WebsiteList ID {website_list.id}: {e}'))
                continue
        
        self.stdout.write(f'\n{self.style.SUCCESS(f"Total: {total_extracted} WebsiteSingle entr{"y" if total_extracted == 1 else "ies"} created.")}')

