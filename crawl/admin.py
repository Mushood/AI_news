from django.contrib import admin
from .models import Website, WebsiteList, WebsiteSingle


@admin.register(Website)
class WebsiteAdmin(admin.ModelAdmin):
    list_display = ('id', 'url', 'active', 'category', 'crawling_method', 'crawling_script', 'created', 'updated')
    list_filter = ('active', 'category', 'crawling_method', 'created', 'updated')
    search_fields = ('url', 'category', 'crawling_method', 'crawling_script')
    readonly_fields = ('created', 'updated')
    list_editable = ('active',)
    fieldsets = (
        ('Basic Information', {
            'fields': ('url', 'active', 'category', 'crawling_method', 'crawling_script')
        }),
        ('Timestamps', {
            'fields': ('created', 'updated'),
            'classes': ('collapse',)
        }),
    )


@admin.register(WebsiteList)
class WebsiteListAdmin(admin.ModelAdmin):
    list_display = ('id', 'url', 'website', 'running', 'completed', 'extracted', 'page', 'pagination_type', 'created', 'updated')
    list_filter = ('running', 'completed', 'extracted', 'pagination_type', 'created', 'updated', 'website')
    search_fields = ('url', 'website__url', 'website__category')
    readonly_fields = ('created', 'updated')
    raw_id_fields = ('website',)
    list_editable = ('running', 'completed', 'extracted')
    fieldsets = (
        ('Basic Information', {
            'fields': ('url', 'website', 'page', 'pagination_type')
        }),
        ('Status Flags', {
            'fields': ('running', 'completed', 'extracted')
        }),
        ('Content', {
            'fields': ('html', 'raw'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created', 'updated'),
            'classes': ('collapse',)
        }),
    )


@admin.register(WebsiteSingle)
class WebsiteSingleAdmin(admin.ModelAdmin):
    list_display = ('id', 'url', 'website_list', 'running', 'completed', 'extracted', 'created', 'updated')
    list_filter = ('running', 'completed', 'extracted', 'created', 'updated', 'website_list__website')
    search_fields = ('url', 'website_list__url', 'website_list__website__url')
    readonly_fields = ('created', 'updated')
    raw_id_fields = ('website_list',)
    list_editable = ('running', 'completed', 'extracted')
    fieldsets = (
        ('Basic Information', {
            'fields': ('url', 'website_list')
        }),
        ('Status Flags', {
            'fields': ('running', 'completed', 'extracted')
        }),
        ('Content', {
            'fields': ('html', 'raw'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created', 'updated'),
            'classes': ('collapse',)
        }),
    )
