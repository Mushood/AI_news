import json
from django.contrib import admin
from django.utils.html import format_html
from .models import Article


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    """Admin interface for Article model."""
    list_display = (
        'id',
        'topic_display',
        'status',
        'progress_display',
        'current_step',
        'created',
        'updated'
    )
    list_display_links = ('id', 'topic_display')
    search_fields = ('topic', 'initial_prompt', 'final_article')
    list_filter = (
        'status',
        'created',
        'updated'
    )
    readonly_fields = (
        'id',
        'created',
        'updated',
        'progress_display',
        'research_questions_display',
        'outline_display',
        'fact_check_results_display',
        'final_article_display',
        'sources_display'
    )
    fieldsets = (
        ('Basic Information', {
            'fields': ('topic', 'initial_prompt', 'status', 'current_step', 'progress_display')
        }),
        ('Research Phase', {
            'fields': ('research_questions_display', 'temporal_evaluation', 'bbc_articles'),
            'classes': ('collapse',)
        }),
        ('Research Results', {
            'fields': ('research_results_current', 'research_results_1yr', 'research_results_1_2yr'),
            'classes': ('collapse',)
        }),
        ('Writing Phase', {
            'fields': ('outline_display', 'sections'),
            'classes': ('collapse',)
        }),
        ('Fact Checking', {
            'fields': ('fact_check_results_display', 'verified_sections'),
            'classes': ('collapse',)
        }),
        ('Output', {
            'fields': ('final_article_display', 'sources_display')
        }),
        ('Metadata', {
            'fields': ('iteration_count', 'error', 'created', 'updated'),
            'classes': ('collapse',)
        }),
    )
    ordering = ('-created',)
    list_per_page = 50
    
    def topic_display(self, obj):
        """Display truncated topic."""
        if obj.topic:
            truncated = obj.topic[:60] + '...' if len(obj.topic) > 60 else obj.topic
            return format_html('<span title="{}">{}</span>', obj.topic, truncated)
        return '-'
    topic_display.short_description = 'Topic'
    
    def progress_display(self, obj):
        """Display progress as a percentage."""
        progress = obj.get_progress_percentage()
        color = 'green' if progress == 100 else 'orange' if progress > 50 else 'red'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}%</span>',
            color,
            progress
        )
    progress_display.short_description = 'Progress'
    
    def research_questions_display(self, obj):
        """Display research questions as a list."""
        if obj.research_questions:
            return format_html(
                '<ul>{}</ul>',
                ''.join([f'<li>{q}</li>' for q in obj.research_questions])
            )
        return 'No research questions'
    research_questions_display.short_description = 'Research Questions'
    
    def outline_display(self, obj):
        """Display outline in a readable format."""
        if obj.outline:
            return format_html('<pre>{}</pre>', json.dumps(obj.outline, indent=2))
        return 'No outline'
    outline_display.short_description = 'Outline'
    
    def fact_check_results_display(self, obj):
        """Display fact check results."""
        if obj.fact_check_results:
            return format_html('<pre>{}</pre>', json.dumps(obj.fact_check_results, indent=2))
        return 'No fact check results'
    fact_check_results_display.short_description = 'Fact Check Results'
    
    def final_article_display(self, obj):
        """Display final article."""
        if obj.final_article:
            return format_html('<div style="max-height: 500px; overflow-y: auto;"><pre style="white-space: pre-wrap;">{}</pre></div>', obj.final_article)
        return 'No final article yet'
    final_article_display.short_description = 'Final Article'
    
    def sources_display(self, obj):
        """Display sources as a list."""
        if obj.sources:
            source_list = []
            for i, source in enumerate(obj.sources, 1):
                url = source.get('url', 'N/A')
                title = source.get('title', 'Unknown')
                source_type = source.get('source_type', 'unknown')
                date = source.get('date', '')
                source_list.append(
                    format_html(
                        '<div style="margin-bottom: 10px;"><strong>{}. {}</strong><br/>'
                        'URL: <a href="{}" target="_blank">{}</a><br/>'
                        'Type: {} | Date: {}<br/></div>',
                        i, title, url, url, source_type, date
                    )
                )
            return format_html(''.join(source_list))
        return 'No sources'
    sources_display.short_description = 'Sources'
