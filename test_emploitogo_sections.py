#!/usr/bin/env python3
"""Test plus large d'emploitogo.info sur différentes sections"""

import requests
from bs4 import BeautifulSoup
import time

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

def test_emploitogo_sections():
    """Test de différentes sections d'emploitogo.info"""
    
    # URLs à tester
    test_urls = [
        "https://www.emploitogo.info/",  # Page d'accueil
        "https://www.emploitogo.info/category/emploi/",  # Section emploi
        "https://www.emploitogo.info/category/offres/",  # Section offres
        "https://www.emploitogo.info/category/recrutement/",  # Section recrutement
        "https://www.emploitogo.info/jobs/",  # Section jobs
    ]
    
    print("🔍 Test de différentes sections d'emploitogo.info")
    print("=" * 60)
    
    for url in test_urls:
        print(f"\n📍 Test: {url}")
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            print(f"  📡 Status: {response.status_code}")
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Chercher tous les articles/posts
                articles = soup.find_all(['article', 'div'], class_=['post', 'entry', 'article'])
                print(f"  📄 Articles trouvés: {len(articles)}")
                
                # Analyser les titres pour voir le contenu
                titles = []
                for article in articles[:10]:  # Limiter à 10 pour lisibilité
                    title_elem = article.find(['h1', 'h2', 'h3'], class_=['entry-title', 'post-title', 'title'])
                    if not title_elem:
                        title_elem = article.find(['h1', 'h2', 'h3'])
                    if not title_elem:
                        title_elem = article.find('a')
                    
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                        link = ""
                        if title_elem.name == 'a':
                            link = title_elem.get('href', '')
                        else:
                            link_elem = title_elem.find('a')
                            if link_elem:
                                link = link_elem.get('href', '')
                        
                        titles.append({
                            'title': title[:80] + ('...' if len(title) > 80 else ''),
                            'link': link
                        })
                
                if titles:
                    print("  📋 Titres trouvés:")
                    for i, item in enumerate(titles):
                        # Analyser si c'est une offre d'emploi
                        title_lower = item['title'].lower()
                        is_job = any(keyword in title_lower for keyword in [
                            'recrute', 'poste', 'emploi', 'candidature', 'offre',
                            'chef', 'directeur', 'manager', 'assistant', 'technicien'
                        ])
                        is_formation = any(keyword in title_lower for keyword in [
                            'formation', 'cours', 'atelier', 'séminaire'
                        ])
                        
                        if is_job:
                            status = "✅ EMPLOI"
                        elif is_formation:
                            status = "❌ FORMATION"
                        else:
                            status = "🤔 AUTRE"
                        
                        print(f"    {i+1:2d}. {status} | {item['title']}")
                        if item['link']:
                            print(f"        🔗 {item['link']}")
                else:
                    print("  ⚠️ Aucun titre trouvé")
            else:
                print(f"  ❌ Erreur HTTP: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"  ❌ Erreur réseau: {e}")
        except Exception as e:
            print(f"  ❌ Erreur: {e}")
        
        time.sleep(2)  # Pause entre les requêtes
    
    print("\n🎯 Test terminé")

if __name__ == "__main__":
    test_emploitogo_sections()