from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from news.models import StoryCategory, Story, StoryProcessed


@admin.register(StoryCategory)
class StoryCategoryAdmin(admin.ModelAdmin):
    """Admin interface for StoryCategory model."""
    list_display = ('id', 'name', 'slug', 'created', 'updated')
    list_display_links = ('id', 'name')
    search_fields = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created', 'updated')
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'description')
        }),
        ('Timestamps', {
            'fields': ('created', 'updated'),
            'classes': ('collapse',)
        }),
    )
    ordering = ('name',)
    list_per_page = 50


class StoryProcessedInline(admin.TabularInline):
    """Inline admin for StoryProcessed within Story admin."""
    model = StoryProcessed
    extra = 0
    readonly_fields = ('created', 'updated', 'summary_length')
    fields = ('summary', 'summary_length', 'english_version', 'region', 
              'sentiment', 'sentiment_score', 'vectorized', 'error', 
              'created', 'updated')
    can_delete = False
    show_change_link = True


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    """Admin interface for Story model."""
    list_display = (
        'id', 
        'title_display', 
        'website_link', 
        'category', 
        'author', 
        'date_published', 
        'status_badges',
        'created',
        'story_processed_link'
    )
    list_display_links = ('id', 'title_display')
    search_fields = ('title', 'content', 'author', 'website__name', 'website__url')
    list_filter = (
        'error',
        'summarized',
        'vectorized',
        'running',
        'category',
        'website',
        'date_published',
        'created',
    )
    readonly_fields = (
        'id',
        'created', 
        'updated',
        'website_single_link',
        'story_processed_count'
    )
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'content', 'category', 'author', 'date_published')
        }),
        ('Relations', {
            'fields': ('website', 'website_single_link', 'story_processed_count')
        }),
        ('Status Flags', {
            'fields': ('error', 'summarized', 'vectorized', 'running'),
            'description': 'Status flags for processing pipeline'
        }),
        ('Timestamps', {
            'fields': ('created', 'updated'),
            'classes': ('collapse',)
        }),
    )
    inlines = [StoryProcessedInline]
    ordering = ('-created',)
    list_per_page = 50
    date_hierarchy = 'date_published'
    
    def title_display(self, obj):
        """Display truncated title with full title on hover."""
        if obj.title:
            truncated = obj.title[:60] + '...' if len(obj.title) > 60 else obj.title
            return format_html(
                '<span title="{}">{}</span>',
                obj.title,
                truncated
            )
        return '-'
    title_display.short_description = 'Title'
    
    def website_link(self, obj):
        """Display website as a clickable link."""
        if obj.website:
            url = reverse('admin:crawl_website_change', args=[obj.website.pk])
            return format_html('<a href="{}">{}</a>', url, obj.website.name or obj.website.url)
        return '-'
    website_link.short_description = 'Website'
    
    def website_single_link(self, obj):
        """Display WebsiteSingle as a clickable link."""
        if obj.website_single:
            url = reverse('admin:crawl_websitesingle_change', args=[obj.website_single.pk])
            return format_html('<a href="{}">WebsiteSingle #{}</a>', url, obj.website_single.id)
        return '-'
    website_single_link.short_description = 'Website Single'
    
    def story_processed_count(self, obj):
        """Display count of StoryProcessed objects."""
        count = obj.processed_stories.count()
        if count > 0:
            url = reverse('admin:news_storyprocessed_changelist') + f'?story__id__exact={obj.id}'
            return format_html('<a href="{}">{} StoryProcessed</a>', url, count)
        return '0'
    story_processed_count.short_description = 'Processed Stories'
    
    def story_processed_link(self, obj):
        """Display link to StoryProcessed in list view."""
        processed = obj.processed_stories.first()
        if processed:
            url = reverse('admin:news_storyprocessed_change', args=[processed.pk])
            return format_html('<a href="{}">View</a>', url)
        return '-'
    story_processed_link.short_description = 'Processed'
    
    def status_badges(self, obj):
        """Display status flags as colored badges."""
        badges = []
        if obj.error:
            badges.append('<span style="background-color: #dc3545; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">Error</span>')
        if obj.summarized:
            badges.append('<span style="background-color: #28a745; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">Summarized</span>')
        if obj.vectorized:
            badges.append('<span style="background-color: #007bff; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">Vectorized</span>')
        if obj.running:
            badges.append('<span style="background-color: #ffc107; color: black; padding: 2px 6px; border-radius: 3px; font-size: 11px;">Running</span>')
        if not badges:
            badges.append('<span style="color: #6c757d; font-size: 11px;">Pending</span>')
        return format_html(' '.join(badges))
    status_badges.short_description = 'Status'
    
    actions = ['mark_as_not_error', 'mark_as_not_running', 'reset_processing_flags']
    
    def mark_as_not_error(self, request, queryset):
        """Action to mark selected stories as not having errors."""
        updated = queryset.update(error=False)
        self.message_user(request, f'{updated} story(ies) marked as not having errors.')
    mark_as_not_error.short_description = 'Mark selected stories as not having errors'
    
    def mark_as_not_running(self, request, queryset):
        """Action to mark selected stories as not running."""
        updated = queryset.update(running=False)
        self.message_user(request, f'{updated} story(ies) marked as not running.')
    mark_as_not_running.short_description = 'Mark selected stories as not running'
    
    def reset_processing_flags(self, request, queryset):
        """Action to reset processing flags."""
        updated = queryset.update(error=False, running=False)
        self.message_user(request, f'{updated} story(ies) processing flags reset.')
    reset_processing_flags.short_description = 'Reset processing flags (error, running)'


@admin.register(StoryProcessed)
class StoryProcessedAdmin(admin.ModelAdmin):
    """Admin interface for StoryProcessed model."""
    list_display = (
        'id',
        'story_link',
        'summary_preview',
        'summary_length',
        'has_english_version',
        'region',
        'sentiment',
        'sentiment_score',
        'status_badges',
        'created',
        'updated'
    )
    list_display_links = ('id', 'story_link')
    search_fields = (
        'story__title',
        'story__content',
        'summary',
        'english_version',
        'region',
        'sentiment'
    )
    list_filter = (
        'vectorized',
        'error',
        'sentiment',
        'region',
        'created',
        'updated',
    )
    readonly_fields = (
        'id',
        'story_link',
        'summary_length',
        'created',
        'updated',
        'summary_preview_field',
        'english_version_preview'
    )
    fieldsets = (
        ('Story Reference', {
            'fields': ('story', 'story_link')
        }),
        ('Summary', {
            'fields': ('summary', 'summary_preview_field', 'summary_length')
        }),
        ('Translation', {
            'fields': ('english_version', 'english_version_preview'),
            'classes': ('collapse',)
        }),
        ('Analysis', {
            'fields': ('region', 'sentiment', 'sentiment_score')
        }),
        ('Status', {
            'fields': ('vectorized', 'error')
        }),
        ('Timestamps', {
            'fields': ('created', 'updated'),
            'classes': ('collapse',)
        }),
    )
    ordering = ('-created',)
    list_per_page = 50
    date_hierarchy = 'created'
    
    def story_link(self, obj):
        """Display story as a clickable link."""
        if obj.story:
            url = reverse('admin:news_story_change', args=[obj.story.pk])
            return format_html(
                '<a href="{}">Story #{}: {}</a>',
                url,
                obj.story.id,
                obj.story.title[:50] + '...' if obj.story.title and len(obj.story.title) > 50 else (obj.story.title or '-')
            )
        return '-'
    story_link.short_description = 'Story'
    
    def summary_preview(self, obj):
        """Display truncated summary in list view."""
        if obj.summary:
            truncated = obj.summary[:100] + '...' if len(obj.summary) > 100 else obj.summary
            return format_html(
                '<span title="{}">{}</span>',
                obj.summary[:500] if len(obj.summary) > 500 else obj.summary,
                truncated
            )
        return '-'
    summary_preview.short_description = 'Summary'
    
    def summary_preview_field(self, obj):
        """Display full summary in detail view."""
        if obj.summary:
            return format_html('<div style="max-height: 300px; overflow-y: auto; padding: 10px; background-color: #f5f5f5; border-radius: 4px;">{}</div>', obj.summary)
        return '-'
    summary_preview_field.short_description = 'Summary Preview'
    
    def english_version_preview(self, obj):
        """Display truncated English version in detail view."""
        if obj.english_version:
            truncated = obj.english_version[:500] + '...' if len(obj.english_version) > 500 else obj.english_version
            return format_html(
                '<div style="max-height: 200px; overflow-y: auto; padding: 10px; background-color: #f5f5f5; border-radius: 4px;">{}</div>',
                truncated
            )
        return '-'
    english_version_preview.short_description = 'English Version Preview'
    
    def has_english_version(self, obj):
        """Display whether English version exists."""
        if obj.english_version:
            length = len(obj.english_version)
            return format_html(
                '<span style="color: #28a745;">Yes ({} chars)</span>',
                length
            )
        return format_html('<span style="color: #dc3545;">No</span>')
    has_english_version.short_description = 'English Version'
    has_english_version.boolean = True
    
    def status_badges(self, obj):
        """Display status flags as colored badges."""
        badges = []
        if obj.vectorized:
            badges.append('<span style="background-color: #007bff; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">Vectorized</span>')
        if obj.error:
            badges.append('<span style="background-color: #dc3545; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">Error</span>')
        if not badges:
            badges.append('<span style="color: #6c757d; font-size: 11px;">Pending</span>')
        return format_html(' '.join(badges))
    status_badges.short_description = 'Status'
    
    actions = ['mark_as_not_error', 'mark_as_vectorized', 'mark_as_not_vectorized']
    
    def mark_as_not_error(self, request, queryset):
        """Action to mark selected StoryProcessed as not having errors."""
        updated = queryset.update(error=False)
        self.message_user(request, f'{updated} StoryProcessed object(s) marked as not having errors.')
    mark_as_not_error.short_description = 'Mark selected as not having errors'
    
    def mark_as_vectorized(self, request, queryset):
        """Action to mark selected StoryProcessed as vectorized."""
        updated = queryset.update(vectorized=True)
        self.message_user(request, f'{updated} StoryProcessed object(s) marked as vectorized.')
    mark_as_vectorized.short_description = 'Mark selected as vectorized'
    
    def mark_as_not_vectorized(self, request, queryset):
        """Action to mark selected StoryProcessed as not vectorized."""
        updated = queryset.update(vectorized=False)
        self.message_user(request, f'{updated} StoryProcessed object(s) marked as not vectorized.')
    mark_as_not_vectorized.short_description = 'Mark selected as not vectorized'
