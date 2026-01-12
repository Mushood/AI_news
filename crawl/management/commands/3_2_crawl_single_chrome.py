# crawl/management/commands/read_single.py

import time
import platform
import requests
from django.core.management.base import BaseCommand
from crawl.models import WebsiteSingle
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
import random


class Command(BaseCommand):
    help = 'Read pages from WebsiteSingle and save HTML content'

    def _setup_driver(self):
        """Initialize Chrome WebDriver with appropriate options."""
        chrome_options = ChromeOptions()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--window-size=1366,768")
        chrome_options.add_argument("--lang=en-US,en")
        chrome_options.binary_location = "/usr/bin/chromium-browser"

        # Try to initialize ChromeDriver with automatic management
        try:
            service = ChromeService(ChromeDriverManager(version="137.0.7151.55").install())
        except Exception as e:
            print(f"Failed to install ChromeDriver using ChromeDriverManager: {e}")
            try:
                service = ChromeService(executable_path='/usr/lib/chromium-browser/chromedriver')
            except Exception as e2:
                print(f"Failed to use common executable_path /usr/lib/chromium-browser/chromedriver: {e2}")
                service = ChromeService(executable_path='/usr/bin/chromedriver')

        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                """
            }
        )
        driver.execute_cdp_cmd(
            "Emulation.setTimezoneOverride",
            {"timezoneId": "Europe/London"}
        )
        # Set page load timeout to prevent hanging
        driver.set_page_load_timeout(60)  # 60 seconds timeout for page load
        print("WebDriver initialized.")
        wait = WebDriverWait(driver, 10)
        return driver

    def handle(self, *args, **kwargs):
        # try:
        #     response = requests.get('https://api.ipify.org')
        #     my_ip = response.text
        #     self.stdout.write(self.style.SUCCESS(f'Current public IP address: {my_ip}'))
        # except Exception as e:
        #     self.stdout.write(self.style.ERROR(f'Could not get public IP address: {e}'))
        
        # Initialize WebDriver once for all entries
        self.stdout.write('Initializing Chrome WebDriver...')
        try:
            driver = self._setup_driver()
            wait = WebDriverWait(driver, 3)
            self.stdout.write(self.style.SUCCESS('WebDriver initialized successfully.'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to initialize WebDriver: {e}'))
            return

        try:
            counter = 0
            last_website_id = None
            
            while counter < 1000:
                counter += 1
                self.stdout.write(f'\n--- Iteration {counter} ---')
                
                # Build query to get WebsiteSingle entries that need to be read
                website_single = WebsiteSingle.objects.filter(completed=False, running=False, website_list__website__crawling_script='multiple').order_by('id').first()
                
                if not website_single:
                    self.stdout.write(self.style.WARNING(f'No WebsiteSingle entries to process for iteration {counter}.'))
                    break
                
                # Get the website_id through the relationship
                website_id = website_single.website_list.website_id
                self.stdout.write(f'Reading {website_single.url} (website_id: {website_id})')
                
                # Track the last website_id for exclusion in next iteration
                last_website_id = 1
                
                # Mark as running
                website_single.running = True
                website_single.save()
                
                try:
                    # Navigate to the URL with timeout handling
                    try:
                        driver.get(website_single.url)

#                         actions = ActionChains(driver)

# # Small mouse movement
#                         actions.move_by_offset(
#                             random.randint(5, 50),
#                             random.randint(5, 50)
#                         ).perform()

#                         # Scroll like a human
#                         scroll_height = driver.execute_script("return document.body.scrollHeight")
#                         current = 0

#                         while current < scroll_height * 0.6:
#                             step = random.randint(200, 500)
#                             current += step
#                             driver.execute_script(f"window.scrollTo(0, {current});")
#                             time.sleep(random.uniform(0.4, 1.2))
                            
#                         self.stdout.write('  Navigation complete.')
                    except Exception as timeout_error:
                        # If page load times out, try to get whatever content is available
                        self.stdout.write(self.style.WARNING(f'  Page load timeout, attempting to get partial content: {timeout_error}'))
                        # Continue to try getting page source even if load timed out
                    
                    try:
                        # Wait for page to load (with shorter timeout since page load might have timed out)
                        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
                        self.stdout.write('  Page body loaded.')
                    except Exception as wait_error:
                        self.stdout.write(self.style.WARNING(f'  Body wait timeout, continuing anyway: {wait_error}'))
                    
                    # Wait a bit for dynamic content to load
                    time.sleep(3)
                    
                    # Get page source and save to HTML field
                    page_source = driver.page_source
                    website_single.html = page_source
                    website_single.completed = True
                    website_single.running = False
                    website_single.save()

                    driver.delete_all_cookies()
                    
                    self.stdout.write(self.style.SUCCESS(f'  Successfully saved HTML for {website_single.url}'))
                    
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to read {website_single.url}: {e}'))
                    # Mark as not running on error
                    website_single.running = False
                    website_single.save()
                
        finally:
            # Always close the driver
            self.stdout.write('\nClosing WebDriver...')
            driver.quit()
            self.stdout.write(self.style.SUCCESS('WebDriver closed.'))

