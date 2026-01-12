from django.db import models


class StoryCategory(models.Model):
    name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=255, unique=True, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = 'Story Categories'
        ordering = ['name']


class Story(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    category = models.ForeignKey(StoryCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='stories')
    date_published = models.DateTimeField(null=True, blank=True)
    author = models.CharField(max_length=200, null=True, blank=True)
    website = models.ForeignKey('crawl.Website', on_delete=models.CASCADE, related_name='stories')
    website_single = models.ForeignKey('crawl.WebsiteSingle', on_delete=models.CASCADE, related_name='stories', null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    error = models.BooleanField(default=False)
    summarized = models.BooleanField(default=False)
    vectorized = models.BooleanField(default=False)
    running = models.BooleanField(default=False)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name_plural = 'Stories'


class StoryProcessed(models.Model):
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='processed_stories')
    summary = models.TextField(null=True, blank=True)
    summary_length = models.IntegerField(null=True, blank=True)
    region = models.CharField(max_length=255, null=True, blank=True)
    english_version = models.TextField(null=True, blank=True)
    vectorized = models.BooleanField(default=False)
    error = models.BooleanField(default=False)
    sentiment = models.CharField(max_length=255, null=True, blank=True)
    sentiment_score = models.FloatField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"StoryProcessed for: {self.story.title if self.story else 'Unknown'}"

    class Meta:
        verbose_name_plural = 'Stories'
