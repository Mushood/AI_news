from django.db import migrations

def seed_website_lists(apps, schema_editor):
    Website = apps.get_model('crawl', 'Website')
    WebsiteList = apps.get_model('crawl', 'WebsiteList')
    
    # Get the websites
    leexpress_website = Website.objects.get(url='https://lexpress.mu/')
    defimedia_website = Website.objects.get(url='https://defimedia.info/')
    
    # List of URLs to seed for leexpress
    leexpress_urls = [
        'https://lexpress.mu',
        'https://lexpress.mu/politique',
        'https://lexpress.mu/politique/confidentiels',
        'https://lexpress.mu/societe',
        'https://lexpress.mu/societe/police-et-justice',
        'https://lexpress.mu/societe/education',
        'https://lexpress.mu/societe/environnement',
        'https://lexpress.mu/societe/sante',
        'https://lexpress.mu/societe/visages',
        'https://lexpress.mu/societe/who-cares',
        'https://lexpress.mu/societe/retrospectives',
        'https://lexpress.mu/economie',
        'https://lexpress.mu/economie/entreprises',
        'https://lexpress.mu/economie/infrastructures',
        'https://lexpress.mu/economie/finance',
        'https://lexpress.mu/regions',
        'https://lexpress.mu/regions/nord',
        'https://lexpress.mu/regions/sud',
        'https://lexpress.mu/regions/est',
        'https://lexpress.mu/regions/ouest',
        'https://lexpress.mu/regions/iles-eparses',
        'https://lexpress.mu/idees',
        'https://lexpress.mu/idees/editorial',
        'https://lexpress.mu/idees/tribune',
        'https://lexpress.mu/idees/opinions',
        'https://lexpress.mu/idees/focus',
        'https://lexpress.mu/sport',
        'https://lexpress.mu/sport/local',
        'https://lexpress.mu/sport/monde',
        'https://lexpress.mu/sport/turf',
        'https://lexpress.mu/sport/lekip',
        'https://lexpress.mu/international',
        'https://lexpress.mu/international/ocean-indien',
        'https://lexpress.mu/international/mauriciens-du-monde',
        'https://lexpress.mu/loisirs',
        'https://lexpress.mu/loisirs/culture',
        'https://lexpress.mu/loisirs/cinema',
        'https://lexpress.mu/loisirs/hollywood-bollywood',
        'https://lexpress.mu/loisirs/cuisine',
        'https://lexpress.mu/loisirs/coups-de-coeur',
        'https://lexpress.mu/loisirs/bien-etre',
        'https://lexpress.mu/loisirs/science-et-tech',
        'https://lexpress.mu/loisirs/arts',
        'https://lexpress.mu/multimedia',
        'https://lexpress.mu/multimedia/video',
        'https://lexpress.mu/multimedia/podcast',
        'https://lexpress.mu/multimedia/diaporama',
        'https://lexpress.mu/multimedia/radio',
    ]
    
    # List of URLs to seed for defimedia
    defimedia_urls = [
        'https://defimedia.info/category/bollywood',
        'https://defimedia.info/recherche-articles',
        'https://defimedia.info/categorie/live-news',
        'https://defimedia.info/categorie/actualites',
        'https://defimedia.info/categorie/faits-divers',
        'https://defimedia.info/category/xplik-ou-cas',
        'https://defimedia.info/category/defi-zen',
        'https://defimedia.info/categorie/politique',
        'https://defimedia.info/categorie/people',
        'https://defimedia.info/categorie/magazine',
        'https://defimedia.info/categorie/news-sunday',
        'https://defimedia.info/categorie/techno',
        'https://defimedia.info/categorie/budget',
        'https://defimedia.info/category/teleplus',
    ]
    
    # Create WebsiteList entries for leexpress
    for url in leexpress_urls:
        WebsiteList.objects.get_or_create(
            url=url,
            defaults={
                'website': leexpress_website,
                'html': '',
                'page': 1,
                'pagination_type': '',
                'running': False,
                'completed': False,
            }
        )
    
    # Create WebsiteList entries for defimedia
    for url in defimedia_urls:
        WebsiteList.objects.get_or_create(
            url=url,
            defaults={
                'website': defimedia_website,
                'html': '',
                'page': 1,
                'pagination_type': '',
                'running': False,
                'completed': False,
            }
        )

class Migration(migrations.Migration):

    dependencies = [
        ('crawl', '0002_seed_websites'),
    ]

    operations = [
        migrations.RunPython(seed_website_lists),
    ]
