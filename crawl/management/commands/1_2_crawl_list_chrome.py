# websites/management/commands/crawl.py

import re
import time
import platform
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand
from crawl.models import Website, WebsiteList
from crawl.services import CrawlingPatternService
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

class Command(BaseCommand):
    help = 'Crawl websites for new stories'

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
        websites = Website.objects.order_by('id')
        
        # Initialize WebDriver once for all websites
        self.stdout.write('Initializing Chrome WebDriver...')
        try:
            driver = self._setup_driver()
            wait = WebDriverWait(driver, 10)
            self.stdout.write(self.style.SUCCESS('WebDriver initialized successfully.'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Failed to initialize WebDriver: {e}'))
            return

        try:
            for website in websites:
                # Get regex patterns based on the website's crawling method
                regex_patterns_stories, regex_patterns_websites, _ = CrawlingPatternService.get_patterns(
                    website.crawling_method
                )
                self.stdout.write(f'Crawling {website.url}')
                
                try:
                    # Navigate to the URL
                    driver.get(website.url)
                    self.stdout.write('  Navigation complete.')
                    
                    # Wait for page to load
                    wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
                    self.stdout.write('  Page body loaded.')
                    
                    # Wait a bit for dynamic content to load
                    time.sleep(3)
                    
                    # Get page source and parse with BeautifulSoup
                    page_source = driver.page_source
                    soup = BeautifulSoup(page_source, 'html.parser')

                    # Find all a href links
                    for link in soup.find_all('a', href=True):
                        href_url = link['href']

                        # Ensure the link is absolute
                        if href_url.startswith('/'):
                            href_url = urljoin(website.url, href_url)
                        elif href_url.startswith('?page='):
                            href_url = urljoin(website.url, href_url)
                        elif not href_url.startswith('http'):
                            href_url = urljoin(website.url, href_url)

                        # Combine both pattern lists to check if URL matches any pattern
                        all_patterns = regex_patterns_stories + regex_patterns_websites
                        
                        # If URL matches any pattern, create WebsiteList entry
                        if any(re.match(pattern, href_url) for pattern in all_patterns):
                            # Check if the WebsiteList with the given URL already exists
                            website_list = WebsiteList.objects.filter(url=href_url).first()
                            if website_list:
                                self.stdout.write(self.style.WARNING(f'WebsiteList already exists for {href_url}'))
                            else:
                                # Create a new WebsiteList entry
                                website_list = WebsiteList.objects.create(
                                    url=href_url, 
                                    website=website, 
                                    completed=False,
                                    html='',
                                    page=1,
                                    pagination_type=''
                                )
                                self.stdout.write(self.style.SUCCESS(f'Created new WebsiteList for {href_url}'))

                except Exception as e:
                    self.stdout.write(self.style.ERROR(f'Failed to crawl {website.url}: {e}'))
                    continue

                website.active = False
                website.save()
                
        finally:
            # Always close the driver
            self.stdout.write('Closing WebDriver...')
            driver.quit()
            self.stdout.write(self.style.SUCCESS('WebDriver closed.'))