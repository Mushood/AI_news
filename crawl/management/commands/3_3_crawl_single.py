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
from webdriver_manager.chrome import ChromeDriverManager

class Command(BaseCommand):
    help = 'Read pages from WebsiteSingle and save HTML content'

    def _setup_driver(self):
        """Initialize Chrome WebDriver with appropriate options."""
        chrome_options = ChromeOptions()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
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
        print("WebDriver initialized.")
        wait = WebDriverWait(driver, 10)
        return driver

    def handle(self, *args, **kwargs):
        # Get WebsiteSingle entries that need to be read (not completed and not running)
        website_singles = WebsiteSingle.objects.filter(completed=False, running=False).order_by('id')[:1]
        
        try:
            response = requests.get('https://api.ipify.org')
            my_ip = response.text
            self.stdout.write(self.style.SUCCESS(f'Current public IP address: {my_ip}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Could not get public IP address: {e}'))
            
        if not website_singles.exists():
            self.stdout.write(self.style.WARNING('No WebsiteSingle entries to process.'))
            return
        
        self.stdout.write(f'Found {website_singles.count()} WebsiteSingle entr{"y" if website_singles.count() == 1 else "ies"} to process.')
        
        # Initialize WebDriver once for all entries
        self.stdout.write('Initializing Chrome WebDriver...')
        try:
            driver = self._setup_driver()
            wait = WebDriverWait(driver, 10)
            self.stdout.write(self.style.SUCCESS('WebDriver initialized successfully.'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to initialize WebDriver: {e}'))
            return

        try:
            for website_single in website_singles:
                self.stdout.write(f'Reading {website_single.url}')
                
                # Mark as running
                website_single.running = True
                website_single.save()
                
                try:
                    # Navigate to the URL
                    driver.get(website_single.url)
                    self.stdout.write('  Navigation complete.')
                    
                    # Wait for page to load
                    wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
                    self.stdout.write('  Page body loaded.')
                    
                    # Wait a bit for dynamic content to load
                    time.sleep(3)
                    
                    # Get page source and save to HTML field
                    page_source = driver.page_source
                    website_single.html = page_source
                    website_single.completed = True
                    website_single.running = False
                    website_single.save()
                    
                    self.stdout.write(self.style.SUCCESS(f'  Successfully saved HTML for {website_single.url}'))
                    
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to read {website_single.url}: {e}'))
                    # Mark as not running on error
                    website_single.running = False
                    website_single.save()
                    continue
                
        finally:
            # Always close the driver
            self.stdout.write('Closing WebDriver...')
            driver.quit()
            self.stdout.write(self.style.SUCCESS('WebDriver closed.'))

