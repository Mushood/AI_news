from django.db import models
from django.utils import timezone


class Article(models.Model):
    """Model to store article generation workflow state and results."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('researching', 'Researching'),
        ('writing', 'Writing'),
        ('fact_checking', 'Fact Checking'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    # Input
    initial_prompt = models.TextField(help_text="The original topic/prompt for the article")
    topic = models.CharField(max_length=500, help_text="Main topic of the article")
    
    # Research phase
    research_questions = models.JSONField(
        default=list, 
        blank=True,
        help_text="List of research questions identified from the topic"
    )
    temporal_evaluation = models.JSONField(
        default=dict,
        blank=True,
        help_text="Temporal aspects and time periods identified for analysis"
    )
    bbc_articles = models.JSONField(
        default=list,
        blank=True,
        help_text="List of BBC News articles found: [{url, title, content, date}]"
    )
    research_results_current = models.JSONField(
        default=dict,
        blank=True,
        help_text="RAG research results for current time period: {question: RAG_result}"
    )
    research_results_1yr = models.JSONField(
        default=dict,
        blank=True,
        help_text="RAG research results for 1 year ago: {question: RAG_result}"
    )
    research_results_1_2yr = models.JSONField(
        default=dict,
        blank=True,
        help_text="RAG research results for 1-2 years ago: {question: RAG_result}"
    )
    
    # Writing phase
    outline = models.JSONField(
        default=dict,
        blank=True,
        help_text="Article structure: {section: [subsections]}"
    )
    sections = models.JSONField(
        default=dict,
        blank=True,
        help_text="Written sections: {section_name: content}"
    )
    
    # Fact checking phase
    fact_check_results = models.JSONField(
        default=dict,
        blank=True,
        help_text="Fact check results: {section: {verified: bool, confidence: float, issues: List}}"
    )
    verified_sections = models.JSONField(
        default=list,
        blank=True,
        help_text="List of section names that passed fact checking"
    )
    
    # Output
    final_article = models.TextField(
        null=True,
        blank=True,
        help_text="Final compiled article"
    )
    sources = models.JSONField(
        default=list,
        blank=True,
        help_text="List of all source URLs used in the article: [{url, title, source_type, date}]"
    )
    
    # Metadata
    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Current status of the article generation workflow"
    )
    current_step = models.CharField(
        max_length=100,
        blank=True,
        help_text="Current step in the workflow"
    )
    iteration_count = models.IntegerField(
        default=0,
        help_text="Number of iterations/refinements performed"
    )
    error = models.TextField(
        null=True,
        blank=True,
        help_text="Error message if workflow failed"
    )
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created']
        verbose_name = 'Article'
        verbose_name_plural = 'Articles'
    
    def __str__(self):
        return f"Article: {self.topic[:50]}... ({self.status})"
    
    def get_progress_percentage(self):
        """Calculate workflow progress percentage."""
        if self.status == 'completed':
            return 100
        elif self.status == 'failed':
            return 0
        
        steps = [
            'research_questions',
            'bbc_articles',
            'research_results_current',
            'research_results_1yr',
            'research_results_1_2yr',
            'outline',
            'sections',
            'fact_check_results',
            'final_article'
        ]
        
        completed = sum(1 for step in steps if getattr(self, step))
        return int((completed / len(steps)) * 100)
