#!/usr/bin/env python3
"""Test spécifique pour emploitogo.info avec le nouveau filtrage"""

import requests
from bs4 import BeautifulSoup
import time
from urllib.parse import urljoin, urlparse
import csv

# Headers pour éviter les blocages
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

def get_default_selectors_for_site(domain):
    """Retourne les sélecteurs par défaut pour un site donné"""
    if "emploitogo.info" in domain:
        return {
            "selectors": {
                "job_container": "article, div.post, .post-item, .entry",
                "title": ".entry-title a, h2.entry-title a, h1.entry-title, h2 a, h3 a",
                "company": "strong:contains('recrute'), b:contains('recrute'), p:contains('recrute')",
                "location": "p:contains('lieu'), p:contains('localisation'), p:contains('Lomé'), p:contains('Kara')",
                "date": ".entry-date, .post-date, time",
                "contract_type": "p:contains('contrat'), p:contains('CDD'), p:contains('CDI'), p:contains('stage')",
                "description": ".entry-content p:first-of-type, .post-content p:first-of-type, .entry-summary",
                "job_link": ".entry-title a, h2.entry-title a, h2 a, h3 a"
            },
            "pagination": {
                "next_button": "a.next, a:contains('suivant'), .next-page",
                "url_pattern": "{base_url}/page/{page}"
            },
            "base_url": "https://www.emploitogo.info/category/emploi/"  # URL qui contient plus d'offres
        }

def extract_job_with_ai_selectors(container, selectors, base_site_url):
    """Extrait les données d'une offre d'emploi avec filtrage intelligent."""
    try:
        job_data = {}
        domain = urlparse(base_site_url).netloc
        
        # Extraire chaque champ avec son sélecteur
        for field, selector in selectors.items():
            if field == "job_container":
                continue
                
            element = container.select_one(selector)
            if element:
                if field == "job_link":
                    href = element.get("href", "")
                    if href.startswith("/"):
                        job_data[field] = f"{base_site_url.rstrip('/')}{href}"
                    else:
                        job_data[field] = href
                else:
                    job_data[field] = element.get_text(strip=True)
        
        # Filtrage intelligent pour emploitogo.info
        if "emploitogo.info" in domain:
            title = job_data.get("title", "").lower()
            job_link = job_data.get("job_link", "").lower()
            
            # Mots-clés à éviter (formations, articles non-emploi)
            exclude_keywords = [
                "formation", "cours", "stage de formation", "atelier", "séminaire",
                "webinaire", "conférence", "programme", "édition", "vacances",
                "beauté", "promotion", "excellence", "académique", "éducation",
                "masterclass", "coaching", "développement personnel", "certification"
            ]
            
            # Mots-clés d'emploi à privilégier  
            job_keywords = [
                "recrute", "poste", "emploi", "candidature", "offre", "opportunity",
                "chef", "directeur", "manager", "assistant", "technicien",
                "comptable", "commercial", "ingénieur", "responsable", "cdd", "cdi",
                "intérim", "freelance", "consultant", "vacancy", "hiring", "job"
            ]
            
            # URLs qui contiennent des offres d'emploi
            job_url_patterns = ["/emploi/", "/jobs/", "/offres/", "/recrutement/", "/category/emploi/"]
            
            # Exclure si contient des mots-clés d'exclusion
            if any(keyword in title for keyword in exclude_keywords):
                print(f"  ❌ EXCLU (formation/cours): {title[:50]}...")
                return None
                
            # Privilégier si dans une URL d'emploi
            in_job_url = any(pattern in job_link for pattern in job_url_patterns)
            
            # Garder si contient des mots-clés d'emploi OU si dans URL d'emploi OU si "recrute" dans le contenu
            content_text = container.get_text().lower()
            has_job_keywords = any(keyword in title for keyword in job_keywords)
            has_recruitment_content = "recrute" in content_text or "candidat" in content_text or "embauche" in content_text
            
            if not (has_job_keywords or has_recruitment_content or in_job_url):
                print(f"  ⚠️ FILTRÉ (pas d'emploi): {title[:50]}...")
                return None
            else:
                print(f"  ✅ GARDÉ: {title[:50]}...")
        
        # Générer un ID unique
        title = job_data.get("title", "")
        if title:
            job_data["id"] = f"emploitogo_{hash(title)}_{int(time.time())}"
            job_data["source_site"] = domain
            job_data["scraped_date"] = time.strftime("%Y-%m-%d %H:%M:%S")
            
        return job_data if title else None
        
    except Exception as e:
        print(f"Erreur extraction: {e}")
        return None

def test_emploitogo():
    """Test du scraping emploitogo.info avec filtrage intelligent"""
    
    base_url = "https://www.emploitogo.info/category/emploi/"
    site_config = get_default_selectors_for_site("emploitogo.info")
    selectors = site_config["selectors"]
    
    print("🔍 Test emploitogo.info avec filtrage intelligent")
    print(f"📍 URL de base: {base_url}")
    print()
    
    all_jobs = []
    
    # Tester plusieurs pages
    for page in range(1, 4):  # 3 pages
        if page == 1:
            url = base_url
        else:
            url = f"{base_url}page/{page}/"
            
        print(f"📄 Page {page}: {url}")
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Chercher les conteneurs d'articles
            containers = soup.select(selectors["job_container"])
            print(f"  📦 {len(containers)} conteneurs trouvés")
            
            page_jobs = 0
            for i, container in enumerate(containers):
                job_data = extract_job_with_ai_selectors(container, selectors, base_url)
                if job_data:
                    all_jobs.append(job_data)
                    page_jobs += 1
            
            print(f"  ✅ {page_jobs} offres valides extraites")
            
            # Pause entre les pages
            time.sleep(1)
            
        except Exception as e:
            print(f"  ❌ Erreur page {page}: {e}")
            break
        
        print()
    
    print(f"🎯 RÉSULTAT FINAL: {len(all_jobs)} offres d'emploi valides")
    
    # Sauvegarder en CSV pour inspection
    if all_jobs:
        csv_file = "test_emploitogo_filtered.csv"
        fieldnames = ["id", "title", "company", "location", "date", "contract_type", 
                      "description", "job_link", "source_site", "scraped_date"]
        
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_jobs)
        
        print(f"💾 Sauvegardé dans: {csv_file}")
        
        # Afficher quelques exemples
        print("\n📋 Aperçu des offres trouvées:")
        for i, job in enumerate(all_jobs[:5]):
            print(f"  {i+1}. {job.get('title', 'N/A')[:60]}...")
    else:
        print("❌ Aucune offre d'emploi valide trouvée")

if __name__ == "__main__":
    test_emploitogo()