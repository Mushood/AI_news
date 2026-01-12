from django.db import migrations

def seed_website_lists(apps, schema_editor):
    Website = apps.get_model('crawl', 'Website')
    WebsiteList = apps.get_model('crawl', 'WebsiteList')
    
    Website.objects.create(url='https://5plus.mu/', active=True, crawling_method='plus', category='news')
    Website.objects.create(url='https://www.lemauricien.com/', active=True, crawling_method='lemauricien', category='news')
    
    # Get the websites
    plus_website = Website.objects.get(url='https://5plus.mu/')
    lemauricien_website = Website.objects.get(url='https://www.lemauricien.com/')
    
    # List of URLs to seed for plus
    plus_urls = [
        'https://5plus.mu/politique',
        'https://5plus.mu/politique/confidentiels',
        'https://5plus.mu/societe',
        # Main categories
        'https://5plus.mu/c/news',
        'https://5plus.mu/c/opinions',
        'https://5plus.mu/c/visages',
        'https://5plus.mu/c/parlons-en',
        'https://5plus.mu/c/bien-etre',
        'https://5plus.mu/c/mode-de-vie',
        'https://5plus.mu/c/arts-et-tendances',
        'https://5plus.mu/c/divertissement',
        'https://5plus.mu/c/sport',
        # News subcategories
        'https://5plus.mu/r/cover-story',
        'https://5plus.mu/r/faits-divers',
        'https://5plus.mu/r/actualite',
        'https://5plus.mu/r/politique',
        'https://5plus.mu/r/societe',
        'https://5plus.mu/r/mon-mot-a-dire',
        'https://5plus.mu/r/news-international',
        # Opinions subcategories
        'https://5plus.mu/r/edito',
        'https://5plus.mu/r/traits-d-humeur',
        'https://5plus.mu/r/billet',
        'https://5plus.mu/r/anou-koze',
        # Visages subcategories
        'https://5plus.mu/r/coups-de-coeur',
        'https://5plus.mu/r/rendez-vous-avec',
        'https://5plus.mu/r/que-sont-ils-devenus',
        'https://5plus.mu/r/celebrites',
        'https://5plus.mu/people',
        # Parlons-En subcategories
        'https://5plus.mu/r/eclairage',
        'https://5plus.mu/r/allo-veto',
        'https://5plus.mu/r/zoom-sur',
        'https://5plus.mu/r/balad-dan',
        'https://5plus.mu/r/incursion',
        # Bien-être subcategories
        'https://5plus.mu/r/sante',
        'https://5plus.mu/r/psycho',
        'https://5plus.mu/r/sexo',
        'https://5plus.mu/r/beaute',
        # Mode de vie subcategories
        'https://5plus.mu/r/shopping-plus',
        'https://5plus.mu/r/diy',
        'https://5plus.mu/r/techno',
        'https://5plus.mu/r/recettes',
        # Arts et Tendances subcategories
        'https://5plus.mu/r/musique',
        'https://5plus.mu/r/arts',
        'https://5plus.mu/r/publications',
        # Divertissement subcategories
        'https://5plus.mu/r/cinema',
        'https://5plus.mu/r/bollywood',
        'https://5plus.mu/r/audiovisuel',
        'https://5plus.mu/r/bon-plans',
        # Sport subcategories
        'https://5plus.mu/r/hippisme',
        'https://5plus.mu/r/sport-local',
        'https://5plus.mu/r/sport-international',
    ]

    # List of URLs to seed for lemauricien
    lemauricien_urls = [
        'https://www.lemauricien.com/category/actualites/politique/',
        'https://www.lemauricien.com/category/actualites/economie/',
        'https://www.lemauricien.com/category/actualites/faits-divers/',
        'https://www.lemauricien.com/category/actualites/societe/',
        'https://www.lemauricien.com/category/opinions/forum/',
        'https://www.lemauricien.com/category/opinions/',
        'https://www.lemauricien.com/category/actualites/technologie/',
        'https://www.lemauricien.com/category/sports/',
        'https://www.lemauricien.com/category/actualites/magazine/',
        'https://www.lemauricien.com/category/actualites/international/',
    ]
    
    # Create WebsiteList entries for plus
    for url in plus_urls:
        WebsiteList.objects.get_or_create(
            url=url,
            defaults={
                'website': plus_website,
                'html': '',
                'page': 1,
                'pagination_type': '',
                'running': False,
                'completed': False,
            }
        )
    
    # Create WebsiteList entries for lemauricien
    for url in lemauricien_urls:
        WebsiteList.objects.get_or_create(
            url=url,
            defaults={
                'website': lemauricien_website,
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
