from django.db import migrations

def seed_website_lists(apps, schema_editor):
    Website = apps.get_model('crawl', 'Website')
    WebsiteList = apps.get_model('crawl', 'WebsiteList')
    
    # Get the websites
    plus_website = Website.objects.get(url='https://5plus.mu/')
    lemauricien_website = Website.objects.get(url='https://www.lemauricien.com/')
    
    # List of URLs to seed for plus
    plus_urls = [
        'https://5plus.mu/politique?page=',
        'https://5plus.mu/politique/confidentiels?page=',
        'https://5plus.mu/societe?page=',
        # Main categories
        'https://5plus.mu/c/news?page=',
        'https://5plus.mu/c/opinions?page=',
        'https://5plus.mu/c/visages?page=',
        'https://5plus.mu/c/parlons-en?page=',
        'https://5plus.mu/c/bien-etre?page=',
        'https://5plus.mu/c/mode-de-vie?page=',
        'https://5plus.mu/c/arts-et-tendances?page=',
        'https://5plus.mu/c/divertissement?page=',
        'https://5plus.mu/c/sport?page=',
        # News subcategories
        'https://5plus.mu/r/cover-story?page=',
        'https://5plus.mu/r/faits-divers?page=',
        'https://5plus.mu/r/actualite?page=',
        'https://5plus.mu/r/politique?page=',
        'https://5plus.mu/r/societe?page=',
        'https://5plus.mu/r/mon-mot-a-dire?page=',
        'https://5plus.mu/r/news-international?page=',
        # Opinions subcategories
        'https://5plus.mu/r/edito',
        'https://5plus.mu/r/traits-d-humeur?page=',
        'https://5plus.mu/r/billet?page=',
        'https://5plus.mu/r/anou-koze?page=',
        # Visages subcategories
        'https://5plus.mu/r/coups-de-coeur?page=',
        'https://5plus.mu/r/rendez-vous-avec?page=',
        'https://5plus.mu/r/que-sont-ils-devenus?page=',
        'https://5plus.mu/r/celebrites?page=',
        'https://5plus.mu/people?page=',
        # Parlons-En subcategories
        'https://5plus.mu/r/eclairage?page=',
        'https://5plus.mu/r/allo-veto?page=',
        'https://5plus.mu/r/zoom-sur?page=',
        'https://5plus.mu/r/balad-dan?page=',
        'https://5plus.mu/r/incursion?page=',
        # Bien-être subcategories
        'https://5plus.mu/r/sante?page=',
        'https://5plus.mu/r/psycho?page=',
        'https://5plus.mu/r/sexo?page=',
        'https://5plus.mu/r/beaute?page=',
        # Mode de vie subcategories
        'https://5plus.mu/r/shopping-plus?page=',
        'https://5plus.mu/r/diy?page=',
        'https://5plus.mu/r/techno?page=',
        'https://5plus.mu/r/recettes?page=',
        # Arts et Tendances subcategories
        'https://5plus.mu/r/musique?page=',
        'https://5plus.mu/r/arts?page=',
        'https://5plus.mu/r/publications?page=',
        # Divertissement subcategories
        'https://5plus.mu/r/cinema?page=',
        'https://5plus.mu/r/bollywood?page=',
        'https://5plus.mu/r/audiovisuel?page=',
        'https://5plus.mu/r/bon-plans?page=',
        # Sport subcategories
        'https://5plus.mu/r/hippisme?page=',
        'https://5plus.mu/r/sport-local?page=',
        'https://5plus.mu/r/sport-international?page=',
    ]
    
    # List of URLs to seed for defimedia
    lemauricien_urls = [
        'https://www.lemauricien.com/category/actualites/politique/page/',
        'https://www.lemauricien.com/category/actualites/economie/page/',
        'https://www.lemauricien.com/category/actualites/faits-divers/page/',
        'https://www.lemauricien.com/category/actualites/societe/page/',
        'https://www.lemauricien.com/category/opinions/forum/page/',
        'https://www.lemauricien.com/category/opinions/page/',
        'https://www.lemauricien.com/category/actualites/technologie/page/',
        'https://www.lemauricien.com/category/sports/page/',
        'https://www.lemauricien.com/category/actualites/magazine/page/',
        'https://www.lemauricien.com/category/actualites/international/page/',
    ]
    
    # Create WebsiteList entries for leexpress (pages 2-40)
    for url in plus_urls:
        for page_num in range(2, 41):  # Pages 2 to 40
            page_url = f"{url}{page_num}"
            WebsiteList.objects.get_or_create(
                url=page_url,
                defaults={
                    'website': plus_website,
                    'html': '',
                    'page': page_num,
                    'pagination_type': '',
                    'running': False,
                    'completed': False,
                }
            )
    
    # Create WebsiteList entries for defimedia (pages 2-40)
    for url in lemauricien_urls:
        for page_num in range(2, 41):  # Pages 2 to 40
            page_url = f"{url}{page_num}"
            WebsiteList.objects.get_or_create(
                url=page_url,
                defaults={
                    'website': lemauricien_website,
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
