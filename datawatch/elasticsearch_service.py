"""
Elasticsearch service for indexing and searching documents.
"""

from elasticsearch import Elasticsearch
from elasticsearch_dsl import Document, Text, Keyword, Date, Integer, Boolean, connections
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def get_elasticsearch_client():
    """
    Get an Elasticsearch client instance configured from Django settings.
    
    Returns:
        Elasticsearch: Configured Elasticsearch client
    """
    es_config = settings.ELASTICSEARCH_DSL['default'].copy()
    
    # Normalize hosts to include scheme if missing
    hosts = es_config.get('hosts', [])
    if isinstance(hosts, str):
        hosts = [hosts]
    
    normalized_hosts = []
    for host in hosts:
        host = host.strip()
        # Add http:// scheme if no scheme is present
        if not host.startswith(('http://', 'https://')):
            # Use https if SSL is enabled, otherwise http
            scheme = 'https://' if settings.ELASTICSEARCH_USE_SSL else 'http://'
            host = f"{scheme}{host}"
        normalized_hosts.append(host)
    
    es_config['hosts'] = normalized_hosts
    
    # Add authentication if provided
    if settings.ELASTICSEARCH_USERNAME and settings.ELASTICSEARCH_PASSWORD:
        es_config['http_auth'] = (
            settings.ELASTICSEARCH_USERNAME,
            settings.ELASTICSEARCH_PASSWORD
        )
    
    # Add SSL configuration if needed
    if settings.ELASTICSEARCH_USE_SSL:
        es_config['use_ssl'] = True
        es_config['verify_certs'] = settings.ELASTICSEARCH_VERIFY_CERTS
    
    # Create connection
    connections.create_connection('default', **es_config)
    
    return connections.get_connection()


class ElasticsearchService:
    """
    Service class for Elasticsearch operations.
    """
    
    def __init__(self):
        """Initialize the Elasticsearch service."""
        self.client = get_elasticsearch_client()
        self.index_prefix = settings.ELASTICSEARCH_INDEX_PREFIX
    
    def ping(self):
        """
        Check if Elasticsearch cluster is available.
        
        Returns:
            bool: True if cluster is available, False otherwise
        """
        try:
            return self.client.ping()
        except Exception as e:
            logger.error(f"Elasticsearch ping failed: {e}")
            return False
    
    def get_cluster_info(self):
        """
        Get information about the Elasticsearch cluster.
        
        Returns:
            dict: Cluster information or None if error
        """
        try:
            info = self.client.info()
            return info
        except Exception as e:
            logger.error(f"Failed to get cluster info: {e}")
            return None
    
    def create_index(self, index_name, mappings=None, settings_config=None):
        """
        Create an Elasticsearch index.
        
        Args:
            index_name (str): Name of the index (will be prefixed)
            mappings (dict): Index mappings
            settings_config (dict): Index settings
            
        Returns:
            bool: True if successful, False otherwise
        """
        full_index_name = f"{self.index_prefix}_{index_name}"
        
        try:
            if self.client.indices.exists(index=full_index_name):
                logger.info(f"Index {full_index_name} already exists")
                return True
            
            body = {}
            if mappings:
                body['mappings'] = mappings
            if settings_config:
                body['settings'] = settings_config
            
            self.client.indices.create(index=full_index_name, body=body)
            logger.info(f"Created index: {full_index_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to create index {full_index_name}: {e}")
            return False
    
    def delete_index(self, index_name):
        """
        Delete an Elasticsearch index.
        
        Args:
            index_name (str): Name of the index (will be prefixed)
            
        Returns:
            bool: True if successful, False otherwise
        """
        full_index_name = f"{self.index_prefix}_{index_name}"
        
        try:
            if not self.client.indices.exists(index=full_index_name):
                logger.warning(f"Index {full_index_name} does not exist")
                return True
            
            self.client.indices.delete(index=full_index_name)
            logger.info(f"Deleted index: {full_index_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete index {full_index_name}: {e}")
            return False
    
    def index_document(self, index_name, document_id, document, refresh='wait_for'):
        """
        Index a document in Elasticsearch.
        
        Args:
            index_name (str): Name of the index (will be prefixed)
            document_id (str): Unique identifier for the document
            document (dict): Document data to index
            refresh (str): Refresh policy ('wait_for', 'true', 'false')
            
        Returns:
            dict: Index response or None if error
        """
        full_index_name = f"{self.index_prefix}_{index_name}"
        
        try:
            # Use document parameter directly for elasticsearch-py 8.x compatibility
            response = self.client.index(
                index=full_index_name,
                id=document_id,
                document=document,
                refresh=refresh
            )
            return response
        except Exception as e:
            logger.error(f"Failed to index document {document_id} in {full_index_name}: {e}")
            return None
    
    def bulk_index(self, index_name, documents, refresh='wait_for'):
        """
        Bulk index multiple documents.
        
        Args:
            index_name (str): Name of the index (will be prefixed)
            documents (list): List of dicts with 'id' and 'doc' keys
            refresh (str): Refresh policy
            
        Returns:
            dict: Bulk response or None if error
        """
        full_index_name = f"{self.index_prefix}_{index_name}"
        
        try:
            from elasticsearch.helpers import bulk
            
            actions = [
                {
                    '_index': full_index_name,
                    '_id': doc['id'],
                    '_source': doc['doc']
                }
                for doc in documents
            ]
            
            success, failed = bulk(self.client, actions, refresh=refresh)
            return {
                'success': success,
                'failed': failed
            }
        except Exception as e:
            logger.error(f"Failed to bulk index documents in {full_index_name}: {e}")
            return None
    
    def get_document(self, index_name, document_id):
        """
        Retrieve a document by ID.
        
        Args:
            index_name (str): Name of the index (will be prefixed)
            document_id (str): Document ID
            
        Returns:
            dict: Document data or None if not found/error
        """
        full_index_name = f"{self.index_prefix}_{index_name}"
        
        try:
            response = self.client.get(index=full_index_name, id=document_id)
            return response['_source']
        except Exception as e:
            logger.error(f"Failed to get document {document_id} from {full_index_name}: {e}")
            return None
    
    def delete_document(self, index_name, document_id):
        """
        Delete a document by ID.
        
        Args:
            index_name (str): Name of the index (will be prefixed)
            document_id (str): Document ID
            
        Returns:
            bool: True if successful, False otherwise
        """
        full_index_name = f"{self.index_prefix}_{index_name}"
        
        try:
            self.client.delete(index=full_index_name, id=document_id)
            return True
        except Exception as e:
            logger.error(f"Failed to delete document {document_id} from {full_index_name}: {e}")
            return False
    
    def search(self, index_name, query, size=10, from_=0, **kwargs):
        """
        Search documents in an index.
        
        Args:
            index_name (str): Name of the index (will be prefixed)
            query (dict): Elasticsearch query DSL
            size (int): Number of results to return
            from_ (int): Starting offset
            **kwargs: Additional search parameters
            
        Returns:
            dict: Search results or None if error
        """
        full_index_name = f"{self.index_prefix}_{index_name}"
        
        try:
            # Build query body - using body parameter for compatibility with complex queries
            query_body = {
                'query': query,
                'size': size,
                'from': from_
            }
            query_body.update(kwargs)
            
            # Use body parameter (still supported in elasticsearch-py 8.x for complex queries)
            response = self.client.search(index=full_index_name, body=query_body)
            return response
        except Exception as e:
            logger.error(f"Failed to search in {full_index_name}: {e}")
            return None
    
    def count(self, index_name, query=None):
        """
        Count documents in an index matching a query.
        
        Args:
            index_name (str): Name of the index (will be prefixed)
            query (dict): Optional Elasticsearch query DSL
            
        Returns:
            int: Number of matching documents or 0 if error
        """
        full_index_name = f"{self.index_prefix}_{index_name}"
        
        try:
            if query:
                # Use query parameter for elasticsearch-py 8.x compatibility
                response = self.client.count(index=full_index_name, query=query)
            else:
                response = self.client.count(index=full_index_name)
            return response['count']
        except Exception as e:
            logger.error(f"Failed to count documents in {full_index_name}: {e}")
            return 0

