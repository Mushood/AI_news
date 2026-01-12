"""
Service for extracting story content from HTML based on crawling methods.
"""

import os
from pathlib import Path
from bs4 import BeautifulSoup
from datetime import datetime
import re
import chromadb
import ollama
import numpy as np
import sys
from django.conf import settings
from django.utils import timezone
import pinecone


class StoryExtractorService:
    """
    Service that extracts title, content, and published date from HTML
    based on the crawling method.
    """
    
    @classmethod
    def extract_story(cls, html, crawling_method, url=''):
        """
        Extract story information from HTML based on crawling method.
        
        Args:
            html (str): The HTML content to parse
            crawling_method (str): The crawling method identifier
            url (str): Optional URL for context
            
        Returns:
            dict: Dictionary with 'title', 'content', 'date_published', and 'author' keys
                  Returns None if extraction fails
        """
        if crawling_method == 'lexpress':
            return cls._extract_lexpress(html, url)
        elif crawling_method == 'defimedia':
            return cls._extract_defimedia(html, url)
        elif crawling_method == 'lemauricien':
            return cls._extract_lemauricien(html, url)
        elif crawling_method == 'plus':
            return cls._extract_plus(html, url)
        else:
            return cls._extract_generic(html, url)
    
    @classmethod
    def _extract_lexpress(cls, html, url=''):
        """Extract story from L'Express HTML."""
        soup = BeautifulSoup(html, 'html.parser')
        result = {
            'title': None,
            'content': None,
            'date_published': None,
            'author': None
        }
        
        try:
            # Extract title - common patterns for L'Express
            title_elem = (
                soup.find('h1', class_=re.compile(r'title|headline|article-title', re.I)) or
                soup.find('h1') or
                soup.find('meta', property='og:title')
            )
            if title_elem:
                if title_elem.name == 'meta':
                    result['title'] = title_elem.get('content', '').strip()
                else:
                    result['title'] = title_elem.get_text(strip=True)
            
            # Extract content - look for article body
            content_elem = soup.find('div', class_='custom-div')
            if content_elem:
                # Remove script and style elements
                for script in content_elem(["script", "style", "nav", "header", "footer", "aside"]):
                    script.decompose()
                result['content'] = content_elem.get_text(separator='\n', strip=True)
            # Extract published date
            date_elem = (
                soup.find('time', datetime=True) or
                soup.find('time') or
                soup.find('span', class_=re.compile(r'date|published|time', re.I)) or
                soup.find('meta', property='article:published_time') or
                soup.find('meta', itemprop='datePublished')
            )
            if date_elem:
                if date_elem.name == 'meta':
                    date_str = date_elem.get('content', '')
                elif date_elem.get('datetime'):
                    date_str = date_elem.get('datetime')
                else:
                    date_str = date_elem.get_text(strip=True)
                
                if date_str:
                    result['date_published'] = cls._parse_date(date_str)
            
            # Extract author
            author_elem = (
                soup.find('span', class_=re.compile(r'author|byline|writer', re.I)) or
                soup.find('meta', property='article:author') or
                soup.find('meta', itemprop='author') or
                soup.find('a', class_=re.compile(r'author', re.I))
            )
            if author_elem:
                if author_elem.name == 'meta':
                    result['author'] = author_elem.get('content', '').strip()
                else:
                    result['author'] = author_elem.get_text(strip=True)
        
        except Exception as e:
            print(f"Error extracting L'Express story: {e}")
            return None
        
        return result if result['title'] and result['content'] else None
    
    @classmethod
    def _extract_defimedia(cls, html, url=''):
        """Extract story from DefiMedia HTML."""
        soup = BeautifulSoup(html, 'html.parser')
        result = {
            'title': None,
            'content': None,
            'date_published': None,
            'author': None
        }
        
        try:
            # Extract title
            title_elem = (
                soup.find('h1', class_=re.compile(r'title|headline|article-title', re.I)) or
                soup.find('h1') or
                soup.find('meta', property='og:title')
            )
            if title_elem:
                if title_elem.name == 'meta':
                    result['title'] = title_elem.get('content', '').strip()
                else:
                    result['title'] = title_elem.get_text(strip=True)
            
            # Extract content
            content_elem = (
                soup.find('article')
            )
            if content_elem:
                # Remove script and style elements
                for script in content_elem(["script", "style", "nav", "header", "footer", "aside"]):
                    script.decompose()
                result['content'] = content_elem.get_text(separator='\n', strip=True)
            
            # Extract published date
            date_elem = (
                soup.find('time', datetime=True) or
                soup.find('time') or
                soup.find('span', class_=re.compile(r'date|published|time|submitted', re.I)) or
                soup.find('meta', property='article:published_time') or
                soup.find('meta', itemprop='datePublished'),
                
            )
            if date_elem:
                if date_elem.name == 'meta':
                    date_str = date_elem.get('content', '')
                elif date_elem.get('datetime'):
                    date_str = date_elem.get('datetime')
                else:
                    date_str = date_elem.get_text(strip=True)
                
                if date_str:
                    result['date_published'] = cls._parse_date(date_str)
            
            # Extract author
            author_elem = (
                soup.find('span', class_=re.compile(r'author|byline|writer', re.I)) or
                soup.find('meta', property='article:author') or
                soup.find('meta', itemprop='author') or
                soup.find('a', class_=re.compile(r'author', re.I))
            )
            if author_elem:
                if author_elem.name == 'meta':
                    result['author'] = author_elem.get('content', '').strip()
                else:
                    result['author'] = author_elem.get_text(strip=True)
        
        except Exception as e:
            print(f"Error extracting DefiMedia story: {e}")
            return None
        
        return result if result['title'] and result['content'] else None
    
    @classmethod
    def _extract_lemauricien(cls, html, url=''):
        """Extract story from Le Mauricien HTML."""
        soup = BeautifulSoup(html, 'html.parser')
        result = {
            'title': None,
            'content': None,
            'date_published': None,
            'author': None
        }
        
        try:
            # Extract title - Le Mauricien uses tdb-title-text class
            title_elem = (
                soup.find('h1', class_='tdb-title-text') or
                soup.find('h1') or
                soup.find('meta', property='og:title') or
                soup.find('meta', itemprop='headline')
            )
            if title_elem:
                if title_elem.name == 'meta':
                    result['title'] = title_elem.get('content', '').strip()
                else:
                    result['title'] = title_elem.get_text(strip=True)
            
            # Extract content - Le Mauricien uses tdb_single_content block
            content_elem = (
                soup.find('div', class_=re.compile(r'tdb_single_content', re.I)) or
                soup.find('div', class_='tdb-block-inner')
            )
            if content_elem:
                # Find the inner content block (tdb-block-inner)
                inner_content = content_elem.find('div', class_='tdb-block-inner')
                if not inner_content:
                    inner_content = content_elem
                
                # Remove script, style, and ad elements
                for unwanted in inner_content.find_all(["script", "style", "nav", "header", "footer", "aside"]):
                    unwanted.decompose()
                
                # Remove ad divs
                for ad_div in inner_content.find_all('div', class_=re.compile(r'td-a-ad|id_.*_ad|adsbygoogle|ad-fluid', re.I)):
                    ad_div.decompose()
                
                # Remove ins elements (ads)
                for ins_elem in inner_content.find_all('ins'):
                    ins_elem.decompose()
                
                # Get all paragraph text, filtering out ad-related text
                paragraphs = inner_content.find_all('p')
                content_text = []
                for p in paragraphs:
                    text = p.get_text(strip=True)
                    # Skip empty paragraphs and ad-related text
                    if text and not text.startswith('- Publicité') and not text.startswith('- Advertisement') and len(text) > 10:
                        content_text.append(text)
                
                if content_text:
                    result['content'] = '\n\n'.join(content_text)
                else:
                    # Fallback: get all text from inner_content
                    result['content'] = inner_content.get_text(separator='\n', strip=True)
            
            # Extract published date - Le Mauricien uses time element with datetime
            date_elem = (
                soup.find('time', class_='entry-date', datetime=True) or
                soup.find('time', datetime=True) or
                soup.find('time') or
                soup.find('meta', property='article:published_time') or
                soup.find('meta', itemprop='datePublished')
            )
            if date_elem:
                if date_elem.name == 'meta':
                    date_str = date_elem.get('content', '')
                elif date_elem.get('datetime'):
                    date_str = date_elem.get('datetime')
                else:
                    date_str = date_elem.get_text(strip=True)
                
                if date_str:
                    result['date_published'] = cls._parse_date(date_str)
            
            # Extract author - Le Mauricien uses schema.org markup
            # First try to find span with itemprop="author" containing meta with itemprop="name"
            author_span = soup.find('span', itemprop='author')
            if author_span:
                name_meta = author_span.find('meta', itemprop='name')
                if name_meta:
                    result['author'] = name_meta.get('content', '').strip()
            
            # Fallback: try other patterns
            if not result['author']:
                author_elem = (
                    soup.find('meta', itemprop='author') or
                    soup.find('span', itemprop='name') or
                    soup.find('meta', property='article:author')
                )
                if author_elem:
                    if author_elem.name == 'meta':
                        result['author'] = author_elem.get('content', '').strip()
                    else:
                        result['author'] = author_elem.get_text(strip=True)
        
        except Exception as e:
            print(f"Error extracting Le Mauricien story: {e}")
            return None
        
        return result if result['title'] and result['content'] else None
    
    @classmethod
    def _extract_plus(cls, html, url=''):
        """Extract story from 5plus.mu HTML."""
        soup = BeautifulSoup(html, 'html.parser')
        result = {
            'title': None,
            'content': None,
            'date_published': None,
            'author': None
        }
        
        try:
            # Extract title - 5plus uses h1 with text-2xl font-bold
            # Try to find h1 with specific classes first, then fallback to any h1
            title_elem = None
            
            # First, try to find h1 in the main content area
            main_content_div = None
            for div in soup.find_all('div', class_=True):
                classes = div.get('class', [])
                if isinstance(classes, list):
                    class_list = classes
                else:
                    class_list = [classes] if classes else []
                if 'col-span-5' in class_list and 'lg:col-span-3' in class_list:
                    main_content_div = div
                    break
            
            if main_content_div:
                # Look for h1 in main content area
                h1_in_main = main_content_div.find('h1')
                if h1_in_main:
                    title_elem = h1_in_main
            
            # If not found, try all h1 elements
            if not title_elem:
                for h1 in soup.find_all('h1'):
                    classes = h1.get('class', [])
                    if isinstance(classes, list):
                        class_list = classes
                    else:
                        class_list = [classes] if classes else []
                    
                    # Check if both classes exist
                    if 'text-2xl' in class_list and 'font-bold' in class_list:
                        title_elem = h1
                        break
            
            # Fallback: any h1 or meta tag
            if not title_elem:
                title_elem = soup.find('h1') or soup.find('meta', property='og:title')
            
            if title_elem:
                if title_elem.name == 'meta':
                    result['title'] = title_elem.get('content', '').strip()
                else:
                    result['title'] = title_elem.get_text(strip=True)
            
            # Extract content - 5plus content is in div.mt-4 with paragraphs
            # Look for the main content area (col-span-5 lg:col-span-3)
            # BeautifulSoup treats class as a list, so we need to check if both classes exist
            main_content = None
            for div in soup.find_all('div', class_=True):
                classes = div.get('class', [])
                if isinstance(classes, list):
                    class_str = ' '.join(classes)
                else:
                    class_str = str(classes)
                if 'col-span-5' in class_str and 'lg:col-span-3' in class_str:
                    main_content = div
                    break
            
            if main_content:
                # Find the content div (usually has mt-4 class and contains paragraphs with text-align: justify)
                content_divs = main_content.find_all('div', class_='mt-4')
                for content_div in content_divs:
                    # Check if this div contains paragraphs with text-align: justify (article content)
                    paragraphs = content_div.find_all('p', style=re.compile(r'text-align.*justify', re.I))
                    if paragraphs:
                        # Remove script, style, and ad elements
                        for unwanted in content_div.find_all(["script", "style", "nav", "header", "footer", "aside"]):
                            unwanted.decompose()
                        
                        # Remove share buttons
                        for share_div in content_div.find_all('div', class_=re.compile(r'sharethis|share-buttons', re.I)):
                            share_div.decompose()
                        
                        # Remove ad divs and ins elements (ads)
                        for ad_div in content_div.find_all(['div', 'ins'], class_=re.compile(r'adsbygoogle|ad-fluid|publicit', re.I)):
                            ad_div.decompose()
                        for ins_elem in content_div.find_all('ins'):
                            ins_elem.decompose()
                        
                        # Get all paragraph text
                        content_text = []
                        for p in content_div.find_all('p'):
                            text = p.get_text(strip=True)
                            # Skip empty paragraphs, very short ones, and non-breaking spaces
                            if text and len(text) > 20 and text != '&nbsp;':
                                content_text.append(text)
                        
                        if content_text:
                            result['content'] = '\n\n'.join(content_text)
                            break
                
                # If not found with text-align: justify, try any div with mt-4 containing paragraphs
                if not result['content']:
                    for content_div in content_divs:
                        paragraphs = content_div.find_all('p')
                        if paragraphs:
                            # Remove unwanted elements
                            for unwanted in content_div.find_all(["script", "style", "nav", "header", "footer", "aside"]):
                                unwanted.decompose()
                            for share_div in content_div.find_all('div', class_=re.compile(r'sharethis|share-buttons', re.I)):
                                share_div.decompose()
                            for ad_div in content_div.find_all(['div', 'ins'], class_=re.compile(r'adsbygoogle|ad-fluid|publicit', re.I)):
                                ad_div.decompose()
                            for ins_elem in content_div.find_all('ins'):
                                ins_elem.decompose()
                            
                            content_text = []
                            for p in paragraphs:
                                text = p.get_text(strip=True)
                                if text and len(text) > 20 and text != '&nbsp;':
                                    content_text.append(text)
                            
                            if content_text:
                                result['content'] = '\n\n'.join(content_text)
                                break
            else:
                # Fallback: look for any div with mt-4 containing paragraphs with text-align: justify
                content_divs = soup.find_all('div', class_='mt-4')
                for div in content_divs:
                    paragraphs = div.find_all('p', style=re.compile(r'text-align.*justify', re.I))
                    if paragraphs:
                        # Remove unwanted elements
                        for unwanted in div.find_all(["script", "style", "nav", "header", "footer", "aside"]):
                            unwanted.decompose()
                        for share_div in div.find_all('div', class_=re.compile(r'sharethis|share-buttons', re.I)):
                            share_div.decompose()
                        for ad_div in div.find_all(['div', 'ins'], class_=re.compile(r'adsbygoogle|ad-fluid|publicit', re.I)):
                            ad_div.decompose()
                        for ins_elem in div.find_all('ins'):
                            ins_elem.decompose()
                        
                        content_text = []
                        for p in div.find_all('p'):
                            text = p.get_text(strip=True)
                            if text and len(text) > 20 and text != '&nbsp;':
                                content_text.append(text)
                        if content_text:
                            result['content'] = '\n\n'.join(content_text)
                            break
            
            # Extract published date - 5plus uses a span with date text
            # Look for date in the format "6 août 2019" or similar
            # First try to find the date paragraph with text-gray-800 text-sm
            date_p = soup.find('p', class_=re.compile(r'text-gray-800.*text-sm', re.I))
            if date_p:
                # Find all spans and check their text for date pattern
                spans = date_p.find_all('span')
                for span in spans:
                    span_text = span.get_text(strip=True)
                    if re.match(r'\d+\s+\w+\s+\d{4}', span_text):
                        date_str = span_text
                        result['date_published'] = cls._parse_date(date_str)
                        break
            
            # Fallback: try meta tags
            if not result['date_published']:
                date_elem = (
                    soup.find('meta', property='article:published_time') or
                    soup.find('meta', itemprop='datePublished')
                )
                if date_elem:
                    date_str = date_elem.get('content', '')
                    if date_str:
                        result['date_published'] = cls._parse_date(date_str)
            
            # Extract author - 5plus may not always have author info
            author_elem = (
                soup.find('meta', property='article:author') or
                soup.find('meta', itemprop='author') or
                soup.find('span', class_=re.compile(r'author|byline|writer', re.I))
            )
            if author_elem:
                if author_elem.name == 'meta':
                    result['author'] = author_elem.get('content', '').strip()
                else:
                    result['author'] = author_elem.get_text(strip=True)
        
        except Exception as e:
            print(f"Error extracting 5plus story: {e}")
            return None
        
        return result if result['title'] and result['content'] else None
    
    @classmethod
    def _extract_generic(cls, html, url=''):
        """Generic extraction method for unknown crawling methods."""
        soup = BeautifulSoup(html, 'html.parser')
        result = {
            'title': None,
            'content': None,
            'date_published': None,
            'author': None
        }
        
        try:
            # Try common patterns
            title_elem = (
                soup.find('h1') or
                soup.find('meta', property='og:title') or
                soup.find('title')
            )
            if title_elem:
                if title_elem.name == 'meta':
                    result['title'] = title_elem.get('content', '').strip()
                else:
                    result['title'] = title_elem.get_text(strip=True)
            
            content_elem = (
                soup.find('article') or
                soup.find('main') or
                soup.find('div', class_=re.compile(r'content|article|post', re.I))
            )
            if content_elem:
                for script in content_elem(["script", "style", "nav", "header", "footer", "aside"]):
                    script.decompose()
                result['content'] = content_elem.get_text(separator='\n', strip=True)
            
            date_elem = (
                soup.find('time', datetime=True) or
                soup.find('time') or
                soup.find('meta', property='article:published_time')
            )
            if date_elem:
                if date_elem.name == 'meta':
                    date_str = date_elem.get('content', '')
                elif date_elem.get('datetime'):
                    date_str = date_elem.get('datetime')
                else:
                    date_str = date_elem.get_text(strip=True)
                
                if date_str:
                    result['date_published'] = cls._parse_date(date_str)
        
        except Exception as e:
            print(f"Error extracting generic story: {e}")
            return None
        
        return result if result['title'] and result['content'] else None
    
    @classmethod
    def _parse_date(cls, date_str):
        """
        Parse date string into datetime object.
        Supports multiple date formats including French month names.
        """
        if not date_str:
            return None
        
        # French month names mapping
        french_months = {
            'janvier': 1, 'février': 2, 'fevrier': 2, 'mars': 3,
            'avril': 4, 'mai': 5, 'juin': 6,
            'juillet': 7, 'août': 8, 'aout': 8,
            'septembre': 9, 'octobre': 10,
            'novembre': 11, 'décembre': 12, 'decembre': 12
        }
        
        # Try to parse French date format: "25 novembre 2025"
        date_str_clean = date_str.strip()
        for month_name, month_num in french_months.items():
            # Pattern: "25 novembre 2025" or "25 novembre, 2025"
            pattern = r'(\d{1,2})\s+' + re.escape(month_name) + r'(?:,|\s+)(\d{4})'
            match = re.search(pattern, date_str_clean, re.IGNORECASE)
            if match:
                day = int(match.group(1))
                year = int(match.group(2))
                try:
                    dt = datetime(year, month_num, day)
                    # Make timezone-aware if naive
                    if timezone.is_naive(dt):
                        dt = timezone.make_aware(dt)
                    return dt
                except ValueError:
                    continue
        
        # Common date formats
        date_formats = [
            '%Y-%m-%dT%H:%M:%S%z',  # ISO 8601 with timezone
            '%Y-%m-%dT%H:%M:%S',     # ISO 8601 without timezone
            '%Y-%m-%d %H:%M:%S',     # Standard format
            '%d/%m/%Y %H:%M',        # French format
            '%d %B %Y',              # "25 November 2025" (English)
            '%B %d, %Y',             # "November 25, 2025" (English)
            '%Y-%m-%d',              # Simple date
        ]
        
        for fmt in date_formats:
            try:
                dt = datetime.strptime(date_str_clean, fmt)
                # Make timezone-aware if naive
                if timezone.is_naive(dt):
                    dt = timezone.make_aware(dt)
                return dt
            except ValueError:
                continue
        
        # Try parsing with dateutil if available (more flexible)
        try:
            from dateutil import parser
            dt = parser.parse(date_str_clean)
            # Make timezone-aware if naive
            if timezone.is_naive(dt):
                dt = timezone.make_aware(dt)
            return dt
        except ImportError:
            pass
        except Exception:
            pass
        
        return None


def search_chromadb(
    query_embedding,
    collection_obj,
    top_k=5
):
    """
    Search for relevant documents in ChromaDB using a query embedding.
    
    Args:
        query_embedding (list): The embedding vector to search with
        collection_obj: ChromaDB collection object
        top_k (int): Number of top chunks to retrieve (default: 5)
    
    Returns:
        dict: Dictionary with the following keys:
            - 'success' (bool): Whether the search was successful
            - 'chunks' (list): List of chunks with metadata, distance, and similarity
            - 'distance_values' (list): All distance values from the query
            - 'collection_count' (int): Total documents in collection
            - 'error' (str): Error message (if unsuccessful)
    """
    try:
        # Query ChromaDB
        results = collection_obj.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=['documents', 'metadatas', 'distances']
        )

        if not results['ids'] or not results['ids'][0]:
            return {
                'success': False,
                'error': 'No relevant documents found.'
            }
        
        # Extract retrieved chunks with distances
        docs = results['documents'][0]
        metadatas = results['metadatas'][0]
        ids = results['ids'][0]
        distances = results['distances'][0]
        
        # Calculate similarity from distance
        def similarity_from_distance(d):
            return 1 / (1 + d)
        
        # Prepare chunks list
        chunks = []
        for doc, metadata, chunk_id, dist in zip(docs, metadatas, ids, distances):
            chunks.append({
                'doc': doc,
                'metadata': metadata,
                'id': chunk_id,
                'title': metadata.get('title', 'Unknown'),
                'distance': dist,
                'similarity': similarity_from_distance(dist)
            })
        
        collection_count = collection_obj.count()
        distance_values = distances.tolist() if hasattr(distances, 'tolist') else list(distances)
        
        return {
            'success': True,
            'chunks': chunks,
            'distance_values': distance_values,
            'collection_count': collection_count
        }
        
    except Exception as e:
        import traceback
        return {
            'success': False,
            'error': f'Error during ChromaDB search: {e}',
            'traceback': traceback.format_exc()
        }


def search_pinecone(
    query_embedding,
    index_obj=None,
    index_name=None,
    api_key=None,
    top_k=5
):
    """
    Search for relevant documents in Pinecone using a query embedding.
    
    Args:
        query_embedding (list): The embedding vector to search with (must be 1024 dimensions)
        index_obj: Pinecone Index object (if None, will create from index_name)
        index_name (str): Pinecone index name (required if index_obj is None)
        api_key (str): Pinecone API key (required if index_obj is None)
        top_k (int): Number of top chunks to retrieve (default: 5)
    
    Returns:
        dict: Dictionary with the following keys:
            - 'success' (bool): Whether the search was successful
            - 'chunks' (list): List of chunks with metadata, distance, and similarity
            - 'distance_values' (list): All distance values from the query
            - 'collection_count' (int): Total vectors in index
            - 'error' (str): Error message (if unsuccessful)
    """
    try:
        # Get or create index object
        if index_obj is None:
            if index_name is None:
                index_name = settings.PINECONE_INDEX_NAME
            if api_key is None:
                api_key = settings.PINECONE_API_KEY
            
            pc = pinecone.Pinecone(api_key=api_key)
            index_obj = pc.Index(index_name)
        
        # Verify embedding dimension
        if len(query_embedding) != 1024:
            # Adjust dimension if needed
            if len(query_embedding) > 1024:
                query_embedding = query_embedding[:1024]
            else:
                query_embedding = query_embedding + [0.0] * (1024 - len(query_embedding))
        
        # Query Pinecone
        results = index_obj.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True
        )
        
        if not results.matches or len(results.matches) == 0:
            return {
                'success': False,
                'error': 'No relevant documents found.'
            }
        
        # Extract retrieved chunks with scores
        # Pinecone uses cosine similarity (higher is better), so we convert to distance
        chunks = []
        distance_values = []
        
        for match in results.matches:
            # Pinecone returns scores (cosine similarity: 0-1, higher is better)
            # Convert to distance for consistency with ChromaDB (lower is better)
            score = match.score
            # For cosine similarity: distance = 1 - score
            distance = 1 - score if score <= 1 else score
            
            # Calculate similarity from distance (same as ChromaDB)
            def similarity_from_distance(d):
                return 1 / (1 + d)
            
            metadata = match.metadata or {}
            
            chunks.append({
                'doc': metadata.get('chunk_text', ''),  # Text stored in metadata
                'metadata': metadata,
                'id': match.id,
                'title': metadata.get('title', 'Unknown'),
                'distance': distance,
                'similarity': similarity_from_distance(distance)
            })
            
            distance_values.append(distance)
        
        # Get index stats for total count
        try:
            stats = index_obj.describe_index_stats()
            collection_count = stats.get('total_vector_count', 0)
        except:
            collection_count = 0
        
        return {
            'success': True,
            'chunks': chunks,
            'distance_values': distance_values,
            'collection_count': collection_count
        }
        
    except Exception as e:
        import traceback
        return {
            'success': False,
            'error': f'Error during Pinecone search: {e}',
            'traceback': traceback.format_exc()
        }


def filter_relevant_chunks(
    chunks,
    question,
    generation_model_name
):
    """
    Filter chunks by asking LLM if each chunk is relevant to the question.
    
    Args:
        chunks (list): List of chunk dictionaries with 'doc', 'metadata', etc.
        question (str): The question to evaluate relevance against
        generation_model_name (str): Ollama model to use for relevance evaluation
    
    Returns:
        list: List of chunks that are relevant to the question
    """
    if not chunks:
        return []
    
    relevant_chunks = []
    
    for chunk in chunks:
        chunk_text = chunk.get('doc', '')
        chunk_title = chunk.get('title', chunk.get('metadata', {}).get('title', 'Unknown'))
        
        if not chunk_text:
            continue
        
        # Create prompt to evaluate relevance
        relevance_prompt = f"""You are evaluating whether a text chunk is relevant to answer a question.

QUESTION: {question}

CHUNK (from article: {chunk_title}):
{chunk_text[:2000]}

Is this chunk relevant to answering the question? Answer with ONLY "YES" or "NO" (no explanation, no other text)."""
        
        try:
            response = ollama.generate(
                model=generation_model_name,
                prompt=relevance_prompt,
                options={'num_predict': 10}  # Very short response, just YES/NO
            )
            
            answer = response.get('response', '').strip().upper()

            print("answer:", answer)
            
            # Check if the chunk is relevant
            if answer.startswith('YES'):
                relevant_chunks.append(chunk)
        except Exception as e:
            # If evaluation fails, include the chunk to be safe
            # (better to have potentially irrelevant chunk than miss relevant one)
            relevant_chunks.append(chunk)
            continue
    
    return relevant_chunks


def rerank_chunks(
    chunks,
    question,
    reranker_model_name='llama3.2',
    ollama_host='http://172.28.112.1:11434'
):
    """
    Rerank chunks by scoring their relevance to the question using an LLM.
    Scores chunks on a 0-10 scale and returns them sorted by relevance (highest first).
    
    Args:
        chunks (list): List of chunk dictionaries with 'doc', 'metadata', etc.
        question (str): The question to evaluate relevance against
        reranker_model_name (str): Ollama model to use for reranking (default: 'llama3.2')
        ollama_host (str): Ollama host URL (default: 'http://172.28.112.1:11434')
    
    Returns:
        list: List of chunks reranked by relevance score, each with a 'relevance_score' field
    """
    if not chunks:
        return []
    
    # Configure Ollama
    os.environ['OLLAMA_HOST'] = ollama_host
    
    scored_chunks = []
    
    for chunk in chunks:
        chunk_text = chunk.get('doc', '')
        chunk_title = chunk.get('title', chunk.get('metadata', {}).get('title', 'Unknown'))
        
        if not chunk_text:
            # If no text, assign low score and continue
            chunk['relevance_score'] = 0.0
            scored_chunks.append(chunk)
            continue
        
        # Create prompt to score relevance on a 0-10 scale
        rerank_prompt = f"""You are evaluating how relevant a text chunk is to answering a question.
Score the relevance on a scale of 0-10, where:
- 0-2: Not relevant at all
- 3-4: Slightly relevant but not very useful
- 5-6: Moderately relevant, contains some useful information
- 7-8: Highly relevant, contains important information
- 9-10: Extremely relevant, directly answers the question

QUESTION: {question}

CHUNK (from article: {chunk_title}):
{chunk_text[:2000]}

Rate the relevance of this chunk to answering the question. Respond with ONLY a number between 0 and 10 (no explanation, no other text)."""
        
        try:
            response = ollama.generate(
                model=reranker_model_name,
                prompt=rerank_prompt,
                options={'num_predict': 5}  # Very short response, just a number
            )
            
            answer = response.get('response', '').strip()
            
            # Extract numeric score from response
            score = 0.0
            try:
                # Try to extract first number from the response
                numbers = re.findall(r'\d+\.?\d*', answer)
                if numbers:
                    score = float(numbers[0])
                    # Clamp score to 0-10 range
                    score = max(0.0, min(10.0, score))
                else:
                    # If no number found, default to 5 (moderate relevance)
                    score = 5.0
            except (ValueError, TypeError):
                # If parsing fails, default to 5 (moderate relevance)
                score = 5.0
            
            # Add relevance score to chunk
            chunk['relevance_score'] = score
            scored_chunks.append(chunk)
            
        except Exception as e:
            # If evaluation fails, assign moderate score to be safe
            # (better to keep chunk with moderate score than lose it)
            chunk['relevance_score'] = 5.0
            scored_chunks.append(chunk)
            print(f"Error scoring chunk: {e}")
            continue
    
    # Sort chunks by relevance score (highest first)
    reranked_chunks = sorted(scored_chunks, key=lambda x: x.get('relevance_score', 0.0), reverse=True)
    
    return reranked_chunks


def execute_rag(
    question,
    collection='news',
    persist_directory=None,
    embedding_model=None,
    generation_model=None,
    ollama_host='http://172.28.112.1:11434',
    top_k=5,
    max_context_length=4000,
    max_distance=None
):
    """
    Execute a RAG (Retrieval-Augmented Generation) query on the vectorized news database.
    
    Args:
        question (str): The question to answer
        collection (str): ChromaDB collection name (default: 'news')
        persist_directory (str): Directory where ChromaDB data is stored. 
                                 If None, defaults to ./chromadb
        embedding_model (str): Ollama model to use for embeddings. 
                               If None, defaults to mxbai-embed-large (matching vectorize_stories.py)
        generation_model (str): Ollama model to use for answer generation.
                                If None, auto-detects from available models
        ollama_host (str): Ollama host URL (default: 'http://172.28.112.1:11434')
        top_k (int): Number of top chunks to retrieve (default: 5)
        max_context_length (int): Maximum context length for generation (default: 4000)
        max_distance (float): Maximum distance threshold (lower = more strict).
                              If None, uses relative threshold based on top results
    
    Returns:
        dict: Dictionary with the following keys:
            - 'success' (bool): Whether the query was successful
            - 'answer' (str): The generated answer (if successful)
            - 'sources' (list): List of source metadata dictionaries
            - 'chunks' (list): List of retrieved chunks with metadata
            - 'error' (str): Error message (if unsuccessful)
            - 'stats' (dict): Statistics about the query (distances, counts, etc.)
    """
    # Configure Ollama
    os.environ['OLLAMA_HOST'] = ollama_host
    
    # Set default persist directory if not provided
    if persist_directory is None:
        persist_directory = str(Path(settings.BASE_DIR) / 'chromadb')
    
    # Default to mxbai-embed-large for embeddings (matching vectorize_stories.py default)
    # This ensures we use the same model that was used to create the collection (1024 dimensions)
    if embedding_model is None:
        embedding_model = 'mxbai-embed-large'
    
    # Helper function to get or detect model name
    def get_model_name(model_name, purpose="generation"):
        """Get or detect Ollama model name"""
        if model_name:
            return model_name
        
        try:
            models = ollama.list()
            available_models = models['models']
            
            if not available_models:
                return None
            
            # For embedding models, prefer mxbai-embed-large (to match vectorize_stories.py)
            if purpose == "embedding":
                for model in available_models:
                    if not isinstance(model, dict):
                        try:
                            if hasattr(model, 'dict'):
                                model = model.dict()
                            elif hasattr(model, '__dict__'):
                                model = model.__dict__
                            else:
                                model = dict(model) if hasattr(model, 'keys') else model
                        except:
                            continue
                    
                    if isinstance(model, dict):
                        name = model.get('name') or model.get('model')
                    else:
                        name = getattr(model, 'name', getattr(model, 'model', None))
                    
                    if name == 'mxbai-embed-large':
                        return name
            
            # Use the same model detection logic for other cases
            first_model = available_models[0]
            if not isinstance(first_model, dict):
                try:
                    if hasattr(first_model, 'dict'):
                        first_model = first_model.dict()
                    elif hasattr(first_model, '__dict__'):
                        first_model = first_model.__dict__
                    else:
                        first_model = dict(first_model) if hasattr(first_model, 'keys') else first_model
                except:
                    pass
            
            if isinstance(first_model, dict):
                detected_name = first_model.get('name') or first_model.get('model')
            else:
                detected_name = getattr(first_model, 'name', getattr(first_model, 'model', None))
            
            return detected_name if detected_name and detected_name != 'Unknown' else None
        except Exception as e:
            return None
    
    # Get or detect models
    embedding_model_name = get_model_name(embedding_model, "embedding")
    generation_model_name = get_model_name(generation_model, "generation")
    
    # Handle model assignment - don't use embedding-only models for generation
    # If only generation_model is specified, we can use it for both (generation models can do embeddings)
    # BUT: Don't override if we've already set mxbai-embed-large as the default
    if generation_model and embedding_model != 'mxbai-embed-large' and embedding_model_name != 'mxbai-embed-large':
        embedding_model_name = generation_model_name
    # If only embedding_model is specified, detect a separate generation model
    # (don't use embedding-only models like mxbai-embed-large for generation)
    elif embedding_model and not generation_model:
        # Keep the embedding model, but detect a generation model separately
        if not generation_model_name:
            # Try to find a generation-capable model (skip embedding-only models)
            try:
                models = ollama.list()
                available_models = models['models']
                for model in available_models:
                    if not isinstance(model, dict):
                        try:
                            if hasattr(model, 'dict'):
                                model = model.dict()
                            elif hasattr(model, '__dict__'):
                                model = model.__dict__
                            else:
                                model = dict(model) if hasattr(model, 'keys') else model
                        except:
                            continue
                    
                    if isinstance(model, dict):
                        name = model.get('name') or model.get('model')
                    else:
                        name = getattr(model, 'name', getattr(model, 'model', None))
                    
                    # Skip embedding-only models for generation (mxbai-embed-large, etc.)
                    if name and name != 'mxbai-embed-large' and 'embed' not in name.lower():
                        generation_model_name = name
                        break
            except:
                pass
    
    # Safety check: Ensure generation model is not an embedding-only model
    # If detected generation model is mxbai-embed-large or contains 'embed', find a different one
    if generation_model_name and (generation_model_name == 'mxbai-embed-large' or 'embed' in generation_model_name.lower()):
        try:
            models = ollama.list()
            available_models = models['models']
            for model in available_models:
                if not isinstance(model, dict):
                    try:
                        if hasattr(model, 'dict'):
                            model = model.dict()
                        elif hasattr(model, '__dict__'):
                            model = model.__dict__
                        else:
                            model = dict(model) if hasattr(model, 'keys') else model
                    except:
                        continue
                
                if isinstance(model, dict):
                    name = model.get('name') or model.get('model')
                else:
                    name = getattr(model, 'name', getattr(model, 'model', None))
                
                # Prefer llama3.2, or any non-embedding model
                if name and name != 'mxbai-embed-large' and 'embed' not in name.lower():
                    generation_model_name = name
                    # Prefer llama3.2 if available
                    if name == 'llama3.2':
                        break
        except:
            pass
    
    if not embedding_model_name:
        return {
            'success': False,
            'error': 'Could not detect embedding model. Please specify embedding_model parameter.'
        }
    
    if not generation_model_name:
        return {
            'success': False,
            'error': 'Could not detect generation model. Please specify generation_model parameter.'
        }
    
    # Test embedding model
    try:
        test_response = ollama.embeddings(model=embedding_model_name, prompt="test")
        if 'embedding' not in test_response:
            return {
                'success': False,
                'error': 'Embedding model does not support embeddings'
            }
    except Exception as e:
        return {
            'success': False,
            'error': f'Failed to test embedding model: {e}'
        }
    
    # Initialize ChromaDB
    try:
        if not os.path.exists(persist_directory):
            return {
                'success': False,
                'error': f'ChromaDB directory does not exist: {persist_directory}. Please run vectorize_stories first.'
            }
        
        client = chromadb.PersistentClient(path=persist_directory)
        
        try:
            collection_obj = client.get_collection(name=collection)
            collection_count = collection_obj.count()
        except Exception as e:
            return {
                'success': False,
                'error': f'Collection "{collection}" not found: {e}. Please run vectorize_stories first.'
            }
    except Exception as e:
        return {
            'success': False,
            'error': f'Failed to connect to ChromaDB: {e}'
        }
    
    # Generate query embedding
    try:
        query_embedding = ollama.embeddings(
            model=embedding_model_name,
            prompt=question
        )['embedding']
    except Exception as e:
        return {
            'success': False,
            'error': f'Failed to generate query embedding: {e}'
        }
    
    # Search ChromaDB for relevant documents
    expanded_top_k = top_k * 3
    search_result = search_chromadb(
        query_embedding=query_embedding,
        collection_obj=collection_obj,
        top_k=expanded_top_k
    )

    print("search_result:", search_result)
    
    if not search_result['success']:
        return {
            'success': False,
            'error': search_result.get('error', 'ChromaDB search failed')
        }
    
    chunks = search_result['chunks']
    distance_values = search_result['distance_values']
    collection_count = search_result['collection_count']
    
    # Filter chunks by LLM relevance evaluation
    filtered_chunks = filter_relevant_chunks(
        chunks=chunks,
        question=question,
        generation_model_name=generation_model_name
    )

    print("filtered_chunks:", filtered_chunks)
    
    if not filtered_chunks:
        return {
            'success': False,
            'error': 'No relevant chunks found after filtering.'
        }
    
    # ============================================================
    # 6. Build Context
    # ============================================================
    try:
        context_parts = []
        for i, ch in enumerate(filtered_chunks, start=1):
            title = ch.get('title', ch.get('metadata', {}).get('title', 'Unknown'))
            context_parts.append(
                f"[Chunk {i} — {title}]\n{ch['doc']}"
            )
        
        context = "\n\n".join(context_parts)
        
        # Cap context
        if len(context) > max_context_length:
            context = context[:max_context_length].rsplit('\n', 1)[0]
            context += "\n[... context truncated ...]"
        
        # ============================================================
        # 7. GENERATE ANSWER WITH OLLAMA
        # ============================================================
        prompt = f"""
You are a helpful assistant answering questions strictly based on the context.

<CONTEXT>
{context}
</CONTEXT>

QUESTION: {question}

RULES:
- Answer ONLY using the context above.
- If context lacks the information, say "The context does not contain enough information."
- Be concise.
"""
        
        response = ollama.generate(
            model=generation_model_name,
            prompt=prompt,
            options={'num_predict': 500}  # Limit response length
        )
        
        answer = response.get('response', '').strip()
        
        if not answer:
            return {
                'success': False,
                'error': 'No answer generated.'
            }
        
        # ============================================================
        # 8. Prepare output
        # ============================================================
        sources = []
        seen = set()
        for ch in filtered_chunks:
            title = ch.get('title', ch.get('metadata', {}).get('title', 'Unknown'))
            if title not in seen:
                sources.append({
                    'title': title,
                    'story_id': ch.get('metadata', {}).get('story_id'),
                    'chunk_index': ch.get('metadata', {}).get('chunk_index', '')
                })
                seen.add(title)
        
        # Prepare chunks list with full metadata
        chunks_output = []
        for chunk in filtered_chunks:
            chunks_output.append({
                'content': chunk['doc'],
                'metadata': chunk.get('metadata', {}),
                'id': chunk['id'],
                'distance': chunk['distance'],
                'similarity': chunk['similarity']
            })
        
        return {
            'success': True,
            'answer': answer,
            'sources': sources,
            'chunks': chunks_output,
            'stats': {
                'num_chunks': len(filtered_chunks),
                'original_chunks': len(chunks),
                'min_distance': min(distance_values) if distance_values else 0,
                'max_distance': max(distance_values) if distance_values else 0,
                'avg_distance': sum(distance_values) / len(distance_values) if distance_values else 0,
                'collection_count': collection_count
            }
        }
        
    except Exception as e:
        import traceback
        return {
            'success': False,
            'error': f'Error during retrieval or generation: {e}',
            'traceback': traceback.format_exc()
        }


def execute_rag_rerank(
    question,
    collection='news',
    persist_directory=None,
    embedding_model=None,
    generation_model=None,
    ollama_host='http://172.28.112.1:11434',
    top_k=5,
    max_context_length=4000,
    max_distance=None,
    reranker_model=None
):
    """
    Execute a RAG (Retrieval-Augmented Generation) query on the vectorized news database.
    Uses reranking instead of binary filtering to score and sort chunks by relevance.
    
    Args:
        question (str): The question to answer
        collection (str): ChromaDB collection name (default: 'news')
        persist_directory (str): Directory where ChromaDB data is stored. 
                                 If None, defaults to ./chromadb
        embedding_model (str): Ollama model to use for embeddings. 
                               If None, defaults to mxbai-embed-large (matching vectorize_stories.py)
        generation_model (str): Ollama model to use for answer generation.
                                If None, auto-detects from available models
        ollama_host (str): Ollama host URL (default: 'http://172.28.112.1:11434')
        top_k (int): Number of top chunks to retrieve (default: 5)
        max_context_length (int): Maximum context length for generation (default: 4000)
        max_distance (float): Maximum distance threshold (lower = more strict).
                              If None, uses relative threshold based on top results
        reranker_model (str): Ollama model to use for reranking (default: 'llama3.2')
    
    Returns:
        dict: Dictionary with the following keys:
            - 'success' (bool): Whether the query was successful
            - 'answer' (str): The generated answer (if successful)
            - 'sources' (list): List of source metadata dictionaries
            - 'chunks' (list): List of retrieved chunks with metadata and relevance_score
            - 'error' (str): Error message (if unsuccessful)
            - 'stats' (dict): Statistics about the query (distances, counts, etc.)
    """
    # Configure Ollama
    os.environ['OLLAMA_HOST'] = ollama_host
    
    # Set default persist directory if not provided
    if persist_directory is None:
        persist_directory = str(Path(settings.BASE_DIR) / 'chromadb')
    
    # Default to mxbai-embed-large for embeddings (matching vectorize_stories.py default)
    # This ensures we use the same model that was used to create the collection (1024 dimensions)
    if embedding_model is None:
        embedding_model = 'mxbai-embed-large'
    
    # Default reranker model
    if reranker_model is None:
        reranker_model = 'llama3.2'
    
    # Helper function to get or detect model name
    def get_model_name(model_name, purpose="generation"):
        """Get or detect Ollama model name"""
        if model_name:
            return model_name
        
        try:
            models = ollama.list()
            available_models = models['models']
            
            if not available_models:
                return None
            
            # For embedding models, prefer mxbai-embed-large (to match vectorize_stories.py)
            if purpose == "embedding":
                for model in available_models:
                    if not isinstance(model, dict):
                        try:
                            if hasattr(model, 'dict'):
                                model = model.dict()
                            elif hasattr(model, '__dict__'):
                                model = model.__dict__
                            else:
                                model = dict(model) if hasattr(model, 'keys') else model
                        except:
                            continue
                    
                    if isinstance(model, dict):
                        name = model.get('name') or model.get('model')
                    else:
                        name = getattr(model, 'name', getattr(model, 'model', None))
                    
                    if name == 'mxbai-embed-large':
                        return name
            
            # Use the same model detection logic for other cases
            first_model = available_models[0]
            if not isinstance(first_model, dict):
                try:
                    if hasattr(first_model, 'dict'):
                        first_model = first_model.dict()
                    elif hasattr(first_model, '__dict__'):
                        first_model = first_model.__dict__
                    else:
                        first_model = dict(first_model) if hasattr(first_model, 'keys') else first_model
                except:
                    pass
            
            if isinstance(first_model, dict):
                detected_name = first_model.get('name') or first_model.get('model')
            else:
                detected_name = getattr(first_model, 'name', getattr(first_model, 'model', None))
            
            return detected_name if detected_name and detected_name != 'Unknown' else None
        except Exception as e:
            return None
    
    # Get or detect models
    embedding_model_name = get_model_name(embedding_model, "embedding")
    generation_model_name = get_model_name(generation_model, "generation")
    
    # Handle model assignment - don't use embedding-only models for generation
    # If only generation_model is specified, we can use it for both (generation models can do embeddings)
    # BUT: Don't override if we've already set mxbai-embed-large as the default
    if generation_model and embedding_model != 'mxbai-embed-large' and embedding_model_name != 'mxbai-embed-large':
        embedding_model_name = generation_model_name
    # If only embedding_model is specified, detect a separate generation model
    # (don't use embedding-only models like mxbai-embed-large for generation)
    elif embedding_model and not generation_model:
        # Keep the embedding model, but detect a generation model separately
        if not generation_model_name:
            # Try to find a generation-capable model (skip embedding-only models)
            try:
                models = ollama.list()
                available_models = models['models']
                for model in available_models:
                    if not isinstance(model, dict):
                        try:
                            if hasattr(model, 'dict'):
                                model = model.dict()
                            elif hasattr(model, '__dict__'):
                                model = model.__dict__
                            else:
                                model = dict(model) if hasattr(model, 'keys') else model
                        except:
                            continue
                    
                    if isinstance(model, dict):
                        name = model.get('name') or model.get('model')
                    else:
                        name = getattr(model, 'name', getattr(model, 'model', None))
                    
                    # Skip embedding-only models for generation (mxbai-embed-large, etc.)
                    if name and name != 'mxbai-embed-large' and 'embed' not in name.lower():
                        generation_model_name = name
                        break
            except:
                pass
    
    # Safety check: Ensure generation model is not an embedding-only model
    # If detected generation model is mxbai-embed-large or contains 'embed', find a different one
    if generation_model_name and (generation_model_name == 'mxbai-embed-large' or 'embed' in generation_model_name.lower()):
        try:
            models = ollama.list()
            available_models = models['models']
            for model in available_models:
                if not isinstance(model, dict):
                    try:
                        if hasattr(model, 'dict'):
                            model = model.dict()
                        elif hasattr(model, '__dict__'):
                            model = model.__dict__
                        else:
                            model = dict(model) if hasattr(model, 'keys') else model
                    except:
                        continue
                
                if isinstance(model, dict):
                    name = model.get('name') or model.get('model')
                else:
                    name = getattr(model, 'name', getattr(model, 'model', None))
                
                # Prefer llama3.2, or any non-embedding model
                if name and name != 'mxbai-embed-large' and 'embed' not in name.lower():
                    generation_model_name = name
                    # Prefer llama3.2 if available
                    if name == 'llama3.2':
                        break
        except:
            pass
    
    if not embedding_model_name:
        return {
            'success': False,
            'error': 'Could not detect embedding model. Please specify embedding_model parameter.'
        }
    
    if not generation_model_name:
        return {
            'success': False,
            'error': 'Could not detect generation model. Please specify generation_model parameter.'
        }
    
    # Test embedding model
    try:
        test_response = ollama.embeddings(model=embedding_model_name, prompt="test")
        if 'embedding' not in test_response:
            return {
                'success': False,
                'error': 'Embedding model does not support embeddings'
            }
    except Exception as e:
        return {
            'success': False,
            'error': f'Failed to test embedding model: {e}'
        }
    
    # Initialize ChromaDB
    try:
        if not os.path.exists(persist_directory):
            return {
                'success': False,
                'error': f'ChromaDB directory does not exist: {persist_directory}. Please run vectorize_stories first.'
            }
        
        client = chromadb.PersistentClient(path=persist_directory)
        
        try:
            collection_obj = client.get_collection(name=collection)
            collection_count = collection_obj.count()
        except Exception as e:
            return {
                'success': False,
                'error': f'Collection "{collection}" not found: {e}. Please run vectorize_stories first.'
            }
    except Exception as e:
        return {
            'success': False,
            'error': f'Failed to connect to ChromaDB: {e}'
        }
    
    # Generate query embedding
    try:
        query_embedding = ollama.embeddings(
            model=embedding_model_name,
            prompt=question
        )['embedding']
    except Exception as e:
        return {
            'success': False,
            'error': f'Failed to generate query embedding: {e}'
        }
    
    # Search ChromaDB for relevant documents
    expanded_top_k = top_k * 3
    search_result = search_chromadb(
        query_embedding=query_embedding,
        collection_obj=collection_obj,
        top_k=expanded_top_k
    )

    print("search_result:", search_result)
    
    if not search_result['success']:
        return {
            'success': False,
            'error': search_result.get('error', 'ChromaDB search failed')
        }
    
    chunks = search_result['chunks']
    distance_values = search_result['distance_values']
    collection_count = search_result['collection_count']
    
    # Rerank chunks by relevance score instead of filtering
    reranked_chunks = rerank_chunks(
        chunks=chunks,
        question=question,
        reranker_model_name=reranker_model,
        ollama_host=ollama_host
    )

    print("reranked_chunks:", reranked_chunks)
    
    if not reranked_chunks:
        return {
            'success': False,
            'error': 'No chunks found after reranking.'
        }
    
    # Take top_k chunks after reranking (they're already sorted by relevance_score)
    top_reranked_chunks = reranked_chunks[:top_k]
    
    # ============================================================
    # 6. Build Context
    # ============================================================
    try:
        context_parts = []
        for i, ch in enumerate(top_reranked_chunks, start=1):
            title = ch.get('title', ch.get('metadata', {}).get('title', 'Unknown'))
            relevance_score = ch.get('relevance_score', 0.0)
            context_parts.append(
                f"[Chunk {i} — {title} (Relevance: {relevance_score:.2f}/10)]\n{ch['doc']}"
            )
        
        context = "\n\n".join(context_parts)
        
        # Cap context
        if len(context) > max_context_length:
            context = context[:max_context_length].rsplit('\n', 1)[0]
            context += "\n[... context truncated ...]"
        
        # ============================================================
        # 7. GENERATE ANSWER WITH OLLAMA
        # ============================================================
        prompt = f"""
You are a helpful assistant answering questions strictly based on the context.

<CONTEXT>
{context}
</CONTEXT>

QUESTION: {question}

RULES:
- Answer ONLY using the context above.
- If context lacks the information, say "The context does not contain enough information."
- Be concise.
"""
        
        response = ollama.generate(
            model=generation_model_name,
            prompt=prompt,
            options={'num_predict': 500}  # Limit response length
        )
        
        answer = response.get('response', '').strip()
        
        if not answer:
            return {
                'success': False,
                'error': 'No answer generated.'
            }
        
        # ============================================================
        # 8. Prepare output
        # ============================================================
        sources = []
        seen = set()
        for ch in top_reranked_chunks:
            title = ch.get('title', ch.get('metadata', {}).get('title', 'Unknown'))
            if title not in seen:
                sources.append({
                    'title': title,
                    'story_id': ch.get('metadata', {}).get('story_id'),
                    'chunk_index': ch.get('metadata', {}).get('chunk_index', ''),
                    'relevance_score': ch.get('relevance_score', 0.0)
                })
                seen.add(title)
        
        # Prepare chunks list with full metadata including relevance_score
        chunks_output = []
        for chunk in top_reranked_chunks:
            chunks_output.append({
                'content': chunk['doc'],
                'metadata': chunk.get('metadata', {}),
                'id': chunk['id'],
                'distance': chunk['distance'],
                'similarity': chunk['similarity'],
                'relevance_score': chunk.get('relevance_score', 0.0)
            })
        
        return {
            'success': True,
            'answer': answer,
            'sources': sources,
            'chunks': chunks_output,
            'stats': {
                'num_chunks': len(top_reranked_chunks),
                'original_chunks': len(chunks),
                'reranked_chunks': len(reranked_chunks),
                'min_distance': min(distance_values) if distance_values else 0,
                'max_distance': max(distance_values) if distance_values else 0,
                'avg_distance': sum(distance_values) / len(distance_values) if distance_values else 0,
                'collection_count': collection_count,
                'avg_relevance_score': sum(ch.get('relevance_score', 0.0) for ch in top_reranked_chunks) / len(top_reranked_chunks) if top_reranked_chunks else 0.0
            }
        }
        
    except Exception as e:
        import traceback
        return {
            'success': False,
            'error': f'Error during retrieval or generation: {e}',
            'traceback': traceback.format_exc()
        }


def execute_rag_pinecone(
    question,
    index_name=None,
    api_key=None,
    embedding_model='mxbai-embed-large',
    generation_model='llama3.2',
    ollama_host='http://172.28.112.1:11434',
    top_k=5,
    max_context_length=4000,
    max_distance=None
):
    """
    Execute a RAG (Retrieval-Augmented Generation) query on the vectorized news database using Pinecone.
    
    Args:
        question (str): The question to answer
        index_name (str): Pinecone index name (default: from settings)
        api_key (str): Pinecone API key (default: from settings)
        embedding_model (str): Ollama model to use for embeddings. 
                               If None, auto-detects from available models
        generation_model (str): Ollama model to use for answer generation.
                                If None, auto-detects from available models
        ollama_host (str): Ollama host URL (default: 'http://172.28.112.1:11434')
        top_k (int): Number of top chunks to retrieve (default: 5)
        max_context_length (int): Maximum context length for generation (default: 4000)
        max_distance (float): Maximum distance threshold (lower = more strict).
                              If None, uses relative threshold based on top results
    
    Returns:
        dict: Dictionary with the following keys:
            - 'success' (bool): Whether the query was successful
            - 'answer' (str): The generated answer (if successful)
            - 'sources' (list): List of source metadata dictionaries
            - 'chunks' (list): List of retrieved chunks with metadata
            - 'error' (str): Error message (if unsuccessful)
            - 'stats' (dict): Statistics about the query (distances, counts, etc.)
    """
    # Configure Ollama
    os.environ['OLLAMA_HOST'] = ollama_host
    
    # Use settings defaults if not provided
    if index_name is None:
        index_name = settings.PINECONE_INDEX_NAME
    if api_key is None:
        api_key = settings.PINECONE_API_KEY
    
    # Use function defaults if None is explicitly passed
    if embedding_model is None:
        embedding_model = 'mxbai-embed-large'
    if generation_model is None:
        generation_model = 'llama3.2'
    
    # Helper function to get or detect model name
    def get_model_name(model_name, purpose="generation"):
        """Get or detect Ollama model name"""
        if model_name:
            return model_name
        
        try:
            models = ollama.list()
            available_models = models['models']
            
            if not available_models:
                return None
            
            # For embedding models, prefer mxbai-embed-large
            if purpose == "embedding":
                for model in available_models:
                    if not isinstance(model, dict):
                        try:
                            if hasattr(model, 'dict'):
                                model = model.dict()
                            elif hasattr(model, '__dict__'):
                                model = model.__dict__
                            else:
                                model = dict(model) if hasattr(model, 'keys') else model
                        except:
                            continue
                    
                    if isinstance(model, dict):
                        name = model.get('name') or model.get('model')
                    else:
                        name = getattr(model, 'name', getattr(model, 'model', None))
                    
                    if name == 'mxbai-embed-large':
                        return name
            
            # Use the same model detection logic for other cases
            first_model = available_models[0]
            if not isinstance(first_model, dict):
                try:
                    if hasattr(first_model, 'dict'):
                        first_model = first_model.dict()
                    elif hasattr(first_model, '__dict__'):
                        first_model = first_model.__dict__
                    else:
                        first_model = dict(first_model) if hasattr(first_model, 'keys') else first_model
                except:
                    pass
            
            if isinstance(first_model, dict):
                detected_name = first_model.get('name') or first_model.get('model')
            else:
                detected_name = getattr(first_model, 'name', getattr(first_model, 'model', None))
            
            return detected_name if detected_name and detected_name != 'Unknown' else None
        except Exception as e:
            return None
    
    # Get or detect models
    embedding_model_name = get_model_name(embedding_model, "embedding")
    generation_model_name = get_model_name(generation_model, "generation")
    
    # Handle model assignment - don't use embedding-only models for generation
    # If only generation_model is specified, we can use it for both (generation models can do embeddings)
    if generation_model and not embedding_model:
        embedding_model_name = generation_model_name
    # If only embedding_model is specified, detect a separate generation model
    # (don't use embedding-only models like mxbai-embed-large for generation)
    elif embedding_model and not generation_model:
        # Keep the embedding model, but detect a generation model separately
        if not generation_model_name:
            # Try to find a generation-capable model (skip embedding-only models)
            try:
                models = ollama.list()
                available_models = models['models']
                for model in available_models:
                    if not isinstance(model, dict):
                        try:
                            if hasattr(model, 'dict'):
                                model = model.dict()
                            elif hasattr(model, '__dict__'):
                                model = model.__dict__
                            else:
                                model = dict(model) if hasattr(model, 'keys') else model
                        except:
                            continue
                    
                    if isinstance(model, dict):
                        name = model.get('name') or model.get('model')
                    else:
                        name = getattr(model, 'name', getattr(model, 'model', None))
                    
                    # Skip embedding-only models for generation (mxbai-embed-large, etc.)
                    if name and name != 'mxbai-embed-large' and 'embed' not in name.lower():
                        generation_model_name = name
                        break
            except:
                pass
    
    # Safety check: Ensure generation model is not an embedding-only model
    # If detected generation model is mxbai-embed-large or contains 'embed', find a different one
    if generation_model_name and (generation_model_name == 'mxbai-embed-large' or 'embed' in generation_model_name.lower()):
        try:
            models = ollama.list()
            available_models = models['models']
            for model in available_models:
                if not isinstance(model, dict):
                    try:
                        if hasattr(model, 'dict'):
                            model = model.dict()
                        elif hasattr(model, '__dict__'):
                            model = model.__dict__
                        else:
                            model = dict(model) if hasattr(model, 'keys') else model
                    except:
                        continue
                
                if isinstance(model, dict):
                    name = model.get('name') or model.get('model')
                else:
                    name = getattr(model, 'name', getattr(model, 'model', None))
                
                # Prefer llama3.2, or any non-embedding model
                if name and name != 'mxbai-embed-large' and 'embed' not in name.lower():
                    generation_model_name = name
                    # Prefer llama3.2 if available
                    if name == 'llama3.2':
                        break
        except:
            pass
    
    if not embedding_model_name:
        return {
            'success': False,
            'error': 'Could not detect embedding model. Please specify embedding_model parameter.'
        }
    
    if not generation_model_name:
        return {
            'success': False,
            'error': 'Could not detect generation model. Please specify generation_model parameter.'
        }
    
    # Test embedding model
    try:
        test_response = ollama.embeddings(model=embedding_model_name, prompt="test")
        if 'embedding' not in test_response:
            return {
                'success': False,
                'error': 'Embedding model does not support embeddings'
            }
    except Exception as e:
        return {
            'success': False,
            'error': f'Failed to test embedding model: {e}'
        }
    
    # Initialize Pinecone
    try:
        pc = pinecone.Pinecone(api_key=api_key)
        
        # Verify index exists
        indexes = pc.list_indexes()
        index_names = [idx.name for idx in indexes]
        
        if index_name not in index_names:
            return {
                'success': False,
                'error': f'Index "{index_name}" not found in Pinecone. Available indexes: {index_names}. Please run vectorize_stories_pinecone first.'
            }
        
        index_obj = pc.Index(index_name)
        
        # Get index stats
        stats = index_obj.describe_index_stats()
        collection_count = stats.get('total_vector_count', 0)
    except Exception as e:
        return {
            'success': False,
            'error': f'Failed to connect to Pinecone: {e}'
        }
    
    # Generate query embedding
    try:
        query_embedding = ollama.embeddings(
            model=embedding_model_name,
            prompt=question
        )['embedding']
        
        # Adjust embedding dimension to 1024 if needed
        if len(query_embedding) != 1024:
            if len(query_embedding) > 1024:
                query_embedding = query_embedding[:1024]
            else:
                query_embedding = query_embedding + [0.0] * (1024 - len(query_embedding))
    except Exception as e:
        return {
            'success': False,
            'error': f'Failed to generate query embedding: {e}'
        }
    
    # Search Pinecone for relevant documents
    expanded_top_k = top_k * 3
    search_result = search_pinecone(
        query_embedding=query_embedding,
        index_obj=index_obj,
        top_k=expanded_top_k
    )

    print("search_result:", search_result)
    
    if not search_result['success']:
        return {
            'success': False,
            'error': search_result.get('error', 'Pinecone search failed')
        }
    
    chunks = search_result['chunks']
    distance_values = search_result['distance_values']
    collection_count = search_result['collection_count']
    
    # Filter chunks by LLM relevance evaluation
    filtered_chunks = filter_relevant_chunks(
        chunks=chunks,
        question=question,
        generation_model_name=generation_model_name
    )

    print("filtered_chunks:", filtered_chunks)
    
    if not filtered_chunks:
        return {
            'success': False,
            'error': 'No relevant chunks found after filtering.'
        }
    
    # ============================================================
    # 6. Build Context
    # ============================================================
    try:
        context_parts = []
        for i, ch in enumerate(filtered_chunks, start=1):
            title = ch.get('title', ch.get('metadata', {}).get('title', 'Unknown'))
            context_parts.append(
                f"[Chunk {i} — {title}]\n{ch['doc']}"
            )
        
        context = "\n\n".join(context_parts)
        
        # Cap context
        if len(context) > max_context_length:
            context = context[:max_context_length].rsplit('\n', 1)[0]
            context += "\n[... context truncated ...]"
        
        # ============================================================
        # 7. GENERATE ANSWER WITH OLLAMA
        # ============================================================
        prompt = f"""
You are a helpful assistant answering questions strictly based on the context.

<CONTEXT>
{context}
</CONTEXT>

QUESTION: {question}

RULES:
- Answer ONLY using the context above.
- If context lacks the information, say "The context does not contain enough information."
- Be concise.
"""
        
        response = ollama.generate(
            model=generation_model_name,
            prompt=prompt,
            options={'num_predict': 500}  # Limit response length
        )
        
        answer = response.get('response', '').strip()
        
        if not answer:
            return {
                'success': False,
                'error': 'No answer generated.'
            }
        
        # ============================================================
        # 8. Prepare output
        # ============================================================
        sources = []
        seen = set()
        for ch in filtered_chunks:
            title = ch.get('title', ch.get('metadata', {}).get('title', 'Unknown'))
            if title not in seen:
                sources.append({
                    'title': title,
                    'story_id': ch.get('metadata', {}).get('story_id'),
                    'chunk_index': ch.get('metadata', {}).get('chunk_index', '')
                })
                seen.add(title)
        
        # Prepare chunks list with full metadata
        chunks_output = []
        for chunk in filtered_chunks:
            chunks_output.append({
                'content': chunk['doc'],
                'metadata': chunk.get('metadata', {}),
                'id': chunk['id'],
                'distance': chunk['distance'],
                'similarity': chunk['similarity']
            })
        
        return {
            'success': True,
            'answer': answer,
            'sources': sources,
            'chunks': chunks_output,
            'stats': {
                'num_chunks': len(filtered_chunks),
                'original_chunks': len(chunks),
                'min_distance': min(distance_values) if distance_values else 0,
                'max_distance': max(distance_values) if distance_values else 0,
                'avg_distance': sum(distance_values) / len(distance_values) if distance_values else 0,
                'collection_count': collection_count
            }
        }
        
    except Exception as e:
        import traceback
        return {
            'success': False,
            'error': f'Error during retrieval or generation: {e}',
            'traceback': traceback.format_exc()
        }

