from django.db import models

class Website(models.Model):
    url = models.CharField(max_length=1000)
    active = models.BooleanField(default=True)
    category = models.CharField(max_length=200)
    crawling_method = models.CharField(max_length=200)
    crawling_script = models.CharField(max_length=200, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.url

class WebsiteList(models.Model):
    url = models.CharField(max_length=1000)
    html = models.TextField()
    raw = models.TextField(null=True, blank=True)
    website = models.ForeignKey(Website, on_delete=models.CASCADE)
    running = models.BooleanField(default=False)
    completed = models.BooleanField(default=False)
    extracted = models.BooleanField(default=False)
    page = models.IntegerField()
    pagination_type = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.url

class WebsiteSingle(models.Model):
    website_list = models.ForeignKey(WebsiteList, on_delete=models.CASCADE)
    url = models.CharField(max_length=1000)
    html = models.TextField()
    raw = models.TextField(null=True, blank=True)
    running = models.BooleanField(default=False)
    completed = models.BooleanField(default=False)
    extracted = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title if self.title else "Untitled Story"
