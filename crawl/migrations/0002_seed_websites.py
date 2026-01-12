from django.db import migrations

def seed_websites(apps, schema_editor):
    Website = apps.get_model('crawl', 'Website')
    Website.objects.create(url='https://lexpress.mu/', active=True, crawling_method='lexpress', category='news')
    Website.objects.create(url='https://defimedia.info/', active=True, crawling_method='defimedia', category='news')

class Migration(migrations.Migration):

    dependencies = [
        ('crawl', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_websites),
    ]
