# websites/management/commands/read_list.py

import time
import requests
from concurrent.futures import ThreadPoolExecutor
from django.core.management.base import BaseCommand
from django.db import transaction
from crawl.models import WebsiteList
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


class Command(BaseCommand):
    help = 'Read pages from WebsiteList and save HTML content using Playwright'

    def _setup_browser(self, playwright):
        """Initialize Playwright browser with stealth options to bypass Cloudflare."""
        # Launch browser with stealth options
        browser = playwright.chromium.launch(
            headless=True,  # Set to False for visible mode
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        )
        
        # Create context with realistic settings
        context = browser.new_context(
            viewport={'width': 1366, 'height': 768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='en-US',
            timezone_id='Europe/London',
            # Add extra HTTP headers to appear more like a real browser
            extra_http_headers={
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
        )
        
        # Add script to hide webdriver property
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Override plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Override languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            
            // Override permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        """)
        
        page = context.new_page()
        
        return browser, context, page

    def _get_next_entry_data(self):
        """Get next entry data - runs in a separate thread to avoid async context issues."""
        def _fetch():
            website_list = WebsiteList.objects.filter(completed=False, running=False).order_by('id').first()
            
            if not website_list:
                return None
            
            return {
                'id': website_list.id,
                'url': website_list.url,
            }
        
        # Run in thread pool to avoid async context
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_fetch)
            return future.result()
    
    def _update_database(self, website_list_id, page_source=None, completed=False, running=False):
        """Update database - runs in a separate thread to avoid async context issues."""
        def _update():
            with transaction.atomic():
                website_list = WebsiteList.objects.get(id=website_list_id)
                if page_source is not None:
                    website_list.html = page_source
                website_list.completed = completed
                website_list.running = running
                website_list.save()
        
        # Run in thread pool to avoid async context
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_update)
            return future.result()

    def handle(self, *args, **kwargs):
        # Get count of WebsiteList entries that need to be read (before Playwright starts)
        count = WebsiteList.objects.filter(completed=False, running=False).count()
            
        if count == 0:
            self.stdout.write(self.style.WARNING('No WebsiteList entries to process.'))
            return
        
        self.stdout.write(f'Found {count} WebsiteList entries to process.')
        
        # Initialize Playwright
        self.stdout.write('Initializing Playwright browser...')
        
        playwright = None
        browser = None
        context = None
        page = None
        
        try:
            playwright = sync_playwright().start()
            browser, context, page = self._setup_browser(playwright)
            self.stdout.write(self.style.SUCCESS('Playwright browser initialized successfully.'))
        except Exception as e:
            error_msg = str(e)
            self.stdout.write(self.style.ERROR(f'Failed to initialize Playwright browser: {error_msg}'))
            
            if playwright:
                playwright.stop()
            return

        try:
            counter = 0
            max_iterations = min(count, 1000)  # Process up to 1000 entries
            
            while counter < max_iterations:
                counter += 1
                self.stdout.write(f'\n--- Iteration {counter} ---')
                
                # Get entry data using thread pool (avoids async context)
                try:
                    entry_data = self._get_next_entry_data()
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to get next entry: {e}'))
                    break
                
                if not entry_data:
                    self.stdout.write(self.style.WARNING(f'No WebsiteList entries to process for iteration {counter}.'))
                    break
                
                website_list_id = entry_data['id']
                url = entry_data['url']
                
                self.stdout.write(f'Reading {url}')
                
                # Mark as running using thread pool
                try:
                    self._update_database(website_list_id, running=True)
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to mark as running: {e}'))
                    continue
                
                # Now do Playwright operations (these are fine in sync context)
                page_source = None
                try:
                    # Navigate to the URL with timeout handling
                    try:
                        page.goto(url, wait_until='domcontentloaded', timeout=60000)
                        self.stdout.write('  Navigation complete.')
                    except PlaywrightTimeoutError as timeout_error:
                        # If page load times out, try to get whatever content is available
                        self.stdout.write(self.style.WARNING(f'  Page load timeout, attempting to get partial content: {timeout_error}'))
                    
                    try:
                        # Wait for body element to be present
                        page.wait_for_selector('body', timeout=3000)
                        self.stdout.write('  Page body loaded.')
                    except PlaywrightTimeoutError as wait_error:
                        self.stdout.write(self.style.WARNING(f'  Body wait timeout, continuing anyway: {wait_error}'))
                    
                    # Wait a bit for dynamic content to load
                    time.sleep(1)
                    
                    # Get page source
                    page_source = page.content()
                    
                    # Clear cookies for next iteration
                    context.clear_cookies()
                    
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to read {url}: {e}'))
                    page_source = None
                
                # Update database using thread pool (avoids async context)
                try:
                    if page_source:
                        self._update_database(website_list_id, page_source=page_source, completed=True, running=False)
                        self.stdout.write(self.style.SUCCESS(f'  Successfully saved HTML for {url}'))
                    else:
                        self._update_database(website_list_id, running=False)
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to update database: {e}'))
                
        finally:
            # Always close the browser and stop playwright
            try:
                if browser:
                    self.stdout.write('Closing Playwright browser...')
                    browser.close()
                    self.stdout.write(self.style.SUCCESS('Playwright browser closed.'))
            except Exception:
                pass
            finally:
                if playwright:
                    playwright.stop()