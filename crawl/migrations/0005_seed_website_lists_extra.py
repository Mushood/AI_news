from django.db import migrations

def seed_website_lists(apps, schema_editor):
    Website = apps.get_model('crawl', 'Website')
    WebsiteList = apps.get_model('crawl', 'WebsiteList')
    
    # Get the websites
    leexpress_website = Website.objects.get(url='https://lexpress.mu/')
    defimedia_website = Website.objects.get(url='https://defimedia.info/')
    
    # List of URLs to seed for leexpress
    leexpress_urls = [
        'https://lexpress.mu/politique?page=',
        'https://lexpress.mu/politique/confidentiels?page=',
        'https://lexpress.mu/societe?page=',
        'https://lexpress.mu/societe/police-et-justice?page=',
        'https://lexpress.mu/societe/education?page=',
        'https://lexpress.mu/societe/environnement?page=',
        'https://lexpress.mu/societe/sante?page=',
        'https://lexpress.mu/societe/visages?page=',
        'https://lexpress.mu/societe/who-cares?page=',
        'https://lexpress.mu/societe/retrospectives?page=',
        'https://lexpress.mu/economie?page=',
        'https://lexpress.mu/economie/entreprises?page=',
        'https://lexpress.mu/economie/infrastructures?page=',
        'https://lexpress.mu/economie/finance?page=',
        'https://lexpress.mu/regions?page=',
        'https://lexpress.mu/regions/nord?page=',
        'https://lexpress.mu/regions/sud?page=',
        'https://lexpress.mu/regions/est?page=',
        'https://lexpress.mu/regions/ouest?page=',
        'https://lexpress.mu/regions/iles-eparses?page=',
        'https://lexpress.mu/idees?page=',
        'https://lexpress.mu/idees/editorial?page=',
        'https://lexpress.mu/idees/tribune?page=',
        'https://lexpress.mu/idees/opinions?page=',
        'https://lexpress.mu/idees/focus?page=',
        'https://lexpress.mu/sport?page=',
        'https://lexpress.mu/sport/local?page=',
        'https://lexpress.mu/sport/monde?page=',
        'https://lexpress.mu/sport/turf?page=',
        'https://lexpress.mu/sport/lekip?page=',
        'https://lexpress.mu/international?page=',
        'https://lexpress.mu/international/ocean-indien?page=',
        'https://lexpress.mu/international/mauriciens-du-monde?page=',
        'https://lexpress.mu/loisirs?page=',
        'https://lexpress.mu/loisirs/culture?page=',
        'https://lexpress.mu/loisirs/cinema?page=',
        'https://lexpress.mu/loisirs/hollywood-bollywood?page=',
        'https://lexpress.mu/loisirs/cuisine?page=',
        'https://lexpress.mu/loisirs/coups-de-coeur?page=',
        'https://lexpress.mu/loisirs/bien-etre?page=',
        'https://lexpress.mu/loisirs/science-et-tech?page=',
        'https://lexpress.mu/loisirs/arts?page=',
        'https://lexpress.mu/multimedia?page=',
        'https://lexpress.mu/multimedia/video?page=',
        'https://lexpress.mu/multimedia/podcast?page=',
        'https://lexpress.mu/multimedia/diaporama?page=',
        'https://lexpress.mu/multimedia/radio?page=',
    ]
    
    # List of URLs to seed for defimedia
    defimedia_urls = [
        'https://defimedia.info/category/bollywood?page=',
        'https://defimedia.info/recherche-articles?page=',
        'https://defimedia.info/categorie/live-news?page=',
        'https://defimedia.info/categorie/actualites?page=',
        'https://defimedia.info/categorie/faits-divers?page=',
        'https://defimedia.info/category/xplik-ou-cas?page=',
        'https://defimedia.info/category/defi-zen?page=',
        'https://defimedia.info/categorie/politique?page=',
        'https://defimedia.info/categorie/people?page=',
        'https://defimedia.info/categorie/magazine?page=',
        'https://defimedia.info/categorie/news-sunday?page=',
        'https://defimedia.info/categorie/techno?page=',
        'https://defimedia.info/categorie/budget?page=',
        'https://defimedia.info/category/teleplus?page=',
    ]
    
    # Create WebsiteList entries for leexpress (pages 2-40)
    for url in leexpress_urls:
        for page_num in range(2, 41):  # Pages 2 to 40
            page_url = f"{url}{page_num}"
            WebsiteList.objects.get_or_create(
                url=page_url,
                defaults={
                    'website': leexpress_website,
                    'html': '',
                    'page': page_num,
                    'pagination_type': '',
                    'running': False,
                    'completed': False,
                }
            )
    
    # Create WebsiteList entries for defimedia (pages 2-40)
    for url in defimedia_urls:
        for page_num in range(2, 41):  # Pages 2 to 40
            page_url = f"{url}{page_num}"
            WebsiteList.objects.get_or_create(
                url=page_url,
                defaults={
                    'website': defimedia_website,
                    'html': '',
                    'page': page_num,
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
