#!/usr/bin/env python3
"""
Exploration manuelle d'emploitogo.info pour comprendre sa structure
"""

import requests
from bs4 import BeautifulSoup
import re

def explore_emploitogo():
    print("🔍 Exploration manuelle d'emploitogo.info")
    print("=" * 50)
    
    # 1. Page d'accueil
    print("\n1. Analyse de la page d'accueil...")
    response = requests.get("https://www.emploitogo.info", timeout=15)
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Chercher des liens vers les offres d'emploi
        print("\n📋 Liens trouvés contenant 'emploi', 'offre', 'recrute':")
        for a in soup.find_all('a', href=True):
            href = a.get('href', '')
            text = a.get_text(strip=True)
            if any(word in href.lower() or word in text.lower() for word in ['emploi', 'offre', 'recrute', 'job']):
                print(f"  - {text[:50]}... -> {href}")
        
        # Chercher les posts/articles récents
        print("\n📰 Structure des articles/posts:")
        articles = soup.find_all(['article', 'div'], class_=re.compile(r'post|entry|article'))
        print(f"  Trouvé {len(articles)} articles/posts")
        
        if articles:
            first_article = articles[0]
            print(f"  Exemple de structure: {first_article.name}")
            print(f"  Classes: {first_article.get('class', [])}")
            
            # Titre
            title_elem = first_article.find(['h1', 'h2', 'h3'], class_=re.compile(r'title|entry'))
            if title_elem:
                print(f"  Titre: {title_elem.get_text(strip=True)[:100]}")
            
            # Lien
            link_elem = first_article.find('a')
            if link_elem:
                print(f"  Lien: {link_elem.get('href', '')}")
    
    # 2. Tester une URL spécifique d'offres
    print("\n2. Test d'URLs spécifiques...")
    test_urls = [
        "https://www.emploitogo.info/offres-emploi/",
        "https://www.emploitogo.info/category/emploi/",
        "https://www.emploitogo.info/category/offres/",
        "https://www.emploitogo.info/jobs/",
        "https://www.emploitogo.info/emploi/"
    ]
    
    for url in test_urls:
        try:
            resp = requests.get(url, timeout=10)
            print(f"  {url} -> Status: {resp.status_code}")
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')
                posts = soup.find_all(['article', 'div'], class_=re.compile(r'post|entry'))
                print(f"    Contient {len(posts)} posts/articles")
        except:
            print(f"  {url} -> Erreur")

if __name__ == "__main__":
    explore_emploitogo()