"""
Service for managing regex patterns based on crawling methods.
"""


class CrawlingPatternService:
    """
    Service that provides regex patterns for stories and websites
    based on the crawling method.
    """
    
    # Pattern mappings for different crawling methods
    PATTERNS = {
        'defimedia': {
            'stories': [
                r'^https?://defimedia\.info/'
            ],
            'websites': [
                r'^https?://defimedia\.info/categorie/'
            ],
            'exclude': [
                r'^https?://defimedia\.info/category/',
                r'^https?://defimedia\.info/categorie/',
                r'^https?://defimedia\.info/recherche-articles/'
            ]
        },
        'lexpress': {
            'stories': [
                r'^https?://lexpress\.mu/s/'
            ],
            'websites': [
                r'^https?://lexpress\.mu/'
            ],
            'exclude': [
                
            ]
        },
        'plus': {
            'stories': [
                r'^https?://5plus\.mu/'
            ],
            'websites': [
                r'^https?://5plus\.mu/'
            ],
            'exclude': [
                r'^https?://5plus\.mu/category/'
            ]
        },
        'lemauricien': {
            'stories': [
                r'^https?://www\.lemauricien\.com/'
            ],
            'websites': [
                r'^https?://www\.lemauricien\.com/'
            ],
            'exclude': [
                r'^https?://www\.lemauricien\.com/category/'
            ]
        }
    }
    
    @classmethod
    def get_patterns(cls, crawling_method):
        """
        Get regex patterns for stories and websites based on crawling method.
        
        Args:
            crawling_method (str): The crawling method identifier
            
        Returns:
            tuple: (regex_patterns_stories, regex_patterns_websites, regex_patterns_exclude)
                   Returns empty lists if crawling_method is not found
        """
        method_patterns = cls.PATTERNS.get(crawling_method, {})
        
        regex_patterns_stories = method_patterns.get('stories', [])
        regex_patterns_websites = method_patterns.get('websites', [])
        regex_patterns_exclude = method_patterns.get('exclude', [])
        
        return regex_patterns_stories, regex_patterns_websites, regex_patterns_exclude

