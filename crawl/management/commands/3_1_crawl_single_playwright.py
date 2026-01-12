# crawl/management/commands/read_single_playwright.py

import time
import random
from concurrent.futures import ThreadPoolExecutor
from django.core.management.base import BaseCommand
from django.db import transaction
from crawl.models import WebsiteSingle
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


class Command(BaseCommand):
    help = 'Read pages from WebsiteSingle and save HTML content using Playwright'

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
            website_single = WebsiteSingle.objects.filter(completed=False, running=False).filter(website_list__website__crawling_script='playwright').order_by('id').first()

            if not website_single:
                return None
            
            return {
                'id': website_single.id,
                'url': website_single.url,
                'website_id': website_single.website_list.website_id,
            }
        
        # Run in thread pool to avoid async context
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_fetch)
            return future.result()
    
    def _update_database(self, website_single_id, page_source=None, completed=False, running=False):
        """Update database - runs in a separate thread to avoid async context issues."""
        def _update():
            with transaction.atomic():
                website_single = WebsiteSingle.objects.get(id=website_single_id)
                if page_source is not None:
                    website_single.html = page_source
                website_single.completed = completed
                website_single.running = running
                website_single.save()
        
        # Run in thread pool to avoid async context
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_update)
            return future.result()

    def handle(self, *args, **kwargs):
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
            
            while counter < 1000:
                counter += 1
                self.stdout.write(f'\n--- Iteration {counter} ---')
                
                # Get entry data using thread pool (avoids async context)
                try:
                    entry_data = self._get_next_entry_data()
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to get next entry: {e}'))
                    break
                
                if not entry_data:
                    self.stdout.write(self.style.WARNING(f'No WebsiteSingle entries to process for iteration {counter}.'))
                    break
                
                website_single_id = entry_data['id']
                url = entry_data['url']
                website_id = entry_data['website_id']
                
                self.stdout.write(f'Reading {url} (website_id: {website_id})')
                
                # Mark as running using thread pool
                try:
                    self._update_database(website_single_id, running=True)
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to mark as running: {e}'))
                    continue
                
                # Now do Playwright operations (these are fine in async context)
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
                    
                    # Optional: Human-like scrolling behavior
                    # scroll_height = page.evaluate("document.body.scrollHeight")
                    # current = 0
                    # while current < scroll_height * 0.6:
                    #     step = random.randint(200, 500)
                    #     current += step
                    #     page.evaluate(f"window.scrollTo(0, {current})")
                    #     time.sleep(random.uniform(0.4, 1.2))
                    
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
                        self._update_database(website_single_id, page_source=page_source, completed=True, running=False)
                        self.stdout.write(self.style.SUCCESS(f'  Successfully saved HTML for {url}'))
                    else:
                        self._update_database(website_single_id, running=False)
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to update database: {e}'))
                
        finally:
            # Always close the browser and stop playwright
            try:
                if browser:
                    self.stdout.write('\nClosing Playwright browser...')
                    browser.close()
                    self.stdout.write(self.style.SUCCESS('Playwright browser closed.'))
            except Exception:
                pass
            finally:
                if playwright:
                    playwright.stop()
