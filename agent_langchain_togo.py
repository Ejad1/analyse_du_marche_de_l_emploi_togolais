"""
agent_langchain_togo.py
Prototype d'agent LangChain pour trouver, valider, scraper des sites d'emploi du Togo,
convertir HTML -> Markdown (Crawl4AI si dispo), analyser et produire un rapport.
"""

import os
import time
import json
import re
import csv
import glob
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup
import pandas as pd
from markdownify import markdownify as mdify
from dotenv import load_dotenv

# LangChain imports
from langchain.tools import tool
from langchain.agents import initialize_agent, AgentType
from langchain import LLMChain
from langchain_mistralai.chat_models import ChatMistralAI  # Mistral AI


try:
    import crawl4ai
    HAS_CRAWL4AI = True
except Exception:
    HAS_CRAWL4AI = False

load_dotenv()

# ---------- Configuration ----------
USER_AGENT = "TogoJobAgent/1.0 (+https://example.org)"
OUTPUT_DIR = "results_md"
os.makedirs(OUTPUT_DIR, exist_ok=True)
CSV_INDEX = os.path.join(OUTPUT_DIR, "index_offers.csv")

# Candidate seed sites (tu peux ajouter)
SEED_SITES = [
    "https://www.emploi.tg",
    "https://miabejob.com", 
    "https://www.emploitogo.info",
    "https://anpetogo.org",
]

# ---------- Helper Functions ----------

def get_llm():
    """Initialise le modèle Mistral AI pour l'agent."""
    api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        raise ValueError("MISTRAL_API_KEY non définie dans l'environnement")
    return ChatMistralAI(api_key=api_key, model="mistral-large-latest", temperature=0.1)

# ---------- Helpers ----------
def fetch_url(url: str, timeout: int = 15) -> Optional[requests.Response]:
    headers = {"User-Agent": USER_AGENT}
    try:
        r = requests.get(url, headers=headers, timeout=timeout)
        r.raise_for_status()
        return r
    except Exception as e:
        print(f"[fetch_url] erreur fetching {url}: {e}")
        return None

def get_robot_parser(base_url: str) -> Optional[RobotFileParser]:
    parsed = urlparse(base_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
        return rp
    except Exception as e:
        print(f"[robots] impossible de lire {robots_url}: {e}")
        return None

def allowed_by_robots(rp: Optional[RobotFileParser], url: str) -> bool:
    if rp is None:
        return True
    try:
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        return True

def simple_extract_offers_list(page_html: str, base_url: str) -> List[Dict]:
    """
    Heuristique simple pour extraire liens/titres qui ressemblent à des offres.
    Retourne une liste d'objets {title, url}.
    """
    soup = BeautifulSoup(page_html, "html.parser")
    candidates = []
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        href = a["href"]
        if not text:
            continue
        # heuristique : mots-clés
        if any(kw in text.lower() for kw in ("offre", "emploi", "job", "poste", "vacance")) or any(kw in href.lower() for kw in ("/job", "/offre", "/emploi", "/careers")):
            full = urljoin(base_url, href)
            candidates.append({"title": text, "url": full})
    # unique by url
    seen = set()
    uniq = []
    for c in candidates:
        if c["url"] not in seen:
            seen.add(c["url"])
            uniq.append(c)
    return uniq

def convert_html_to_markdown(html: str, source_url: str) -> str:
    """
    Préfère crawl4ai si disponible (meilleur parsing), sinon fallback markdownify.
    """
    if HAS_CRAWL4AI:
        try:
            client = crawl4ai.Client()
            # La librairie peut accepter raw HTML; cette partie peut varier selon version.
            res = client.extract_from_html(html=html, url=source_url)
            # res attendu contenant 'markdown' ou 'content'; fallback sur res.text
            md = res.get("markdown") or res.get("content") or res.get("text") or mdify(html)
            return md
        except Exception as e:
            print("[crawl4ai] erreur, fallback markdownify:", e)
            return mdify(html)
    else:
        return mdify(html)

def safe_filename(s: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in s)[:200]

# ---------- LangChain tools ----------
@tool
def explore_sites(seed_text: str = "") -> str:
    """
    Explores seed sites list and returns a JSON list of candidate site URLs with a short summary.
    seed_text : tu peux demander une recherche spécifique
    """
    results = []
    candidates = SEED_SITES.copy()
    # on peut également ajouter ici un "web search" si tu veux (mais hors scope offline)
    for site in candidates:
        r = fetch_url(site)
        rp = get_robot_parser(site)
        summary = {
            "site": site,
            "reachable": bool(r),
            "robots_present": rp is not None,
            "offers_link_samples": []
        }
        if r:
            # cherche rapidement liens 'emploi' sur la page d'accueil
            offers = simple_extract_offers_list(r.text, site)[:6]
            summary["offers_link_samples"] = offers
        results.append(summary)
    return json.dumps(results, ensure_ascii=False, indent=2)

@tool
def validate_sites(sites_json: str) -> str:
    """
    Prend la sortie d'explore_sites (JSON) => retient les sites pertinents selon heuristiques.
    Heuristique : au moins 3 liens d'offres détectés OU reachable + robots present.
    """
    sites = json.loads(sites_json)
    kept = []
    for s in sites:
        n_links = len(s.get("offers_link_samples", []))
        if n_links >= 3 or (s["reachable"] and s["robots_present"]):
            kept.append(s["site"])
    return json.dumps({"kept": kept}, ensure_ascii=False, indent=2)

@tool
def check_robots(site_url: str) -> str:
    """
    Retourne un résumé du robots.txt et des règles applicables (Disallow, Crawl-delay, sitemaps).
    """
    rp = get_robot_parser(site_url)
    if not rp:
        return json.dumps({"site": site_url, "robots": None})
    # RobotFileParser ne donne pas une liste facile des Disallow; on peut fetch and parse manually:
    parsed = urlparse(site_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        txt = requests.get(robots_url, headers={"User-Agent": USER_AGENT}, timeout=10).text
    except Exception:
        txt = ""
    return json.dumps({"site": site_url, "robots_txt": txt}, ensure_ascii=False)

@tool
def analyze_site_structure(site_url: str) -> str:
    """
    Analyse intelligemment la structure HTML d'un site d'emploi avec l'IA.
    Identifie les sélecteurs CSS optimaux et la stratégie de pagination.
    """
    home = fetch_url(site_url)
    if not home:
        return json.dumps({"site": site_url, "error": "site not reachable"})
    
    soup = BeautifulSoup(home.text, "html.parser")
    
    # Extraire un échantillon du HTML pour l'analyse IA
    sample_html = str(soup)[:8000]  # Limiter pour l'IA
    
    # Utiliser l'IA pour analyser la structure
    llm = get_llm()
    analysis_prompt = f"""
    Analyse ce HTML d'un site d'emploi togolais et identifie:
    
    1. Les sélecteurs CSS pour:
       - Conteneur principal des offres d'emploi
       - Titre du poste
       - Nom de l'entreprise  
       - Lieu/localisation
       - Date de publication
       - Type de contrat
       - Description
       - Lien vers l'offre complète
    
    2. Stratégie de pagination:
       - Sélecteur du bouton "suivant"
       - URL pattern de pagination
       
    3. URL de base pour les offres d'emploi
    
    HTML à analyser:
    {sample_html}
    
    Réponds en JSON avec cette structure:
    {{
        "selectors": {{
            "job_container": "sélecteur CSS",
            "title": "sélecteur CSS",
            "company": "sélecteur CSS", 
            "location": "sélecteur CSS",
            "date": "sélecteur CSS",
            "contract_type": "sélecteur CSS",
            "description": "sélecteur CSS",
            "job_link": "sélecteur CSS"
        }},
        "pagination": {{
            "next_button": "sélecteur CSS",
            "url_pattern": "pattern URL"
        }},
        "base_url": "URL de base des offres"
    }}
    """
    
    try:
        response = llm.invoke(analysis_prompt)
        # Nettoyer la réponse pour extraire le JSON
        content = response.content if hasattr(response, 'content') else str(response)
        
        # Essayer de trouver du JSON dans la réponse
        json_patterns = [
            r'\{[^{}]*\{[^{}]*\}[^{}]*\}',  # JSON imbriqué
            r'\{.*?\}',  # JSON simple
        ]
        
        for pattern in json_patterns:
            json_matches = re.findall(pattern, content, re.DOTALL)
            for match in json_matches:
                try:
                    analysis = json.loads(match)
                    if isinstance(analysis, dict) and "selectors" in analysis:
                        return json.dumps({"site": site_url, "analysis": analysis}, ensure_ascii=False)
                except json.JSONDecodeError:
                    continue
        
        # Si aucun JSON valide trouvé, utiliser des sélecteurs par défaut intelligents
        print(f"[DEBUG] Réponse IA reçue: {content[:500]}...")
        default_selectors = get_default_selectors_for_site(site_url, soup)
        return json.dumps({"site": site_url, "analysis": default_selectors}, ensure_ascii=False)
        
    except Exception as e:
        print(f"[ERROR] Erreur analyse IA: {e}")
        # Fallback avec sélecteurs par défaut
        default_selectors = get_default_selectors_for_site(site_url, soup)
        return json.dumps({"site": site_url, "analysis": default_selectors}, ensure_ascii=False)

def get_default_selectors_for_site(site_url, soup):
    """Génère des sélecteurs par défaut basés sur l'analyse heuristique du site."""
    domain = urlparse(site_url).netloc
    
    # Sélecteurs spécifiques par site
    if "emploi.tg" in domain:
        return {
            "selectors": {
                "job_container": "div.card-job-detail",
                "title": "h3 a",
                "company": "a.card-job-company", 
                "location": "h3",  # Extraction via parsing du titre
                "date": "time",
                "contract_type": "li:contains('Contrat')",
                "description": "div.card-job-description p",
                "job_link": "h3 a"
            },
            "pagination": {
                "next_button": "a[title='Aller à la page suivante']",
                "url_pattern": "{base_url}?page={page}"
            },
            "base_url": "https://www.emploi.tg/recherche-jobs-togo"
        }
    elif "emploitogo.info" in domain:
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
            "base_urls": [  # Multiple URLs pour couvrir plus de contenu
                "https://www.emploitogo.info/category/emploi/",
                "https://www.emploitogo.info/category/recrutement/",
                "https://www.emploitogo.info/jobs/"
            ]
        }
    else:
        # Sélecteurs génériques pour sites inconnus
        return {
            "selectors": {
                "job_container": "article, .job, .post, .listing, .offer",
                "title": "h1, h2, h3, .title, .job-title",
                "company": ".company, .employer, .organization",
                "location": ".location, .place, .city",
                "date": "time, .date, .posted",
                "contract_type": ".contract, .type, .employment",
                "description": ".description, .content, .summary, p",
                "job_link": "a"
            },
            "pagination": {
                "next_button": "a.next, a:contains('Next'), a:contains('Suivant')",
                "url_pattern": "{base_url}?page={page}"
            },
            "base_url": site_url
        }

@tool  
def smart_scrape_jobs(site_url: str, max_pages: int = 10) -> str:
    """
    Scrape intelligent d'offres d'emploi utilisant l'analyse IA des sélecteurs.
    Extrait les données structurées et les sauvegarde en CSV.
    """
    # D'abord analyser la structure du site
    analysis_result = analyze_site_structure(site_url)
    analysis_data = json.loads(analysis_result)
    
    if "error" in analysis_data:
        return analysis_result
        
    selectors = analysis_data["analysis"]["selectors"]
    pagination = analysis_data["analysis"]["pagination"]
    
    # Vérifier si le site a des URLs multiples (cas d'emploitogo.info)
    domain = urlparse(site_url).netloc
    
    # Liste des URLs à scraper - cas spécial pour emploitogo.info
    urls_to_scrape = []
    if "emploitogo.info" in domain:
        urls_to_scrape = [
            "https://www.emploitogo.info/category/emploi/",
            "https://www.emploitogo.info/category/recrutement/",
            "https://www.emploitogo.info/jobs/"
        ]
    else:
        base_url = analysis_data["analysis"].get("base_url", site_url)
        urls_to_scrape = [base_url]
    
    all_jobs = []
    
    # Scraper chaque URL
    for base_url in urls_to_scrape:
        print(f"\n🔍 Scraping section: {base_url}")
        
        current_url = base_url
        page_num = 1
        
        while current_url and page_num <= max_pages:
            print(f"Scraping page {page_num}: {current_url}")
            
            page_response = fetch_url(current_url)
            if not page_response:
                break
                
            soup = BeautifulSoup(page_response.text, "html.parser")
            
            # Extraire les offres avec les sélecteurs IA
            job_containers = soup.select(selectors["job_container"])
            
            if not job_containers:
                print(f"Aucune offre trouvée avec le sélecteur: {selectors['job_container']}")
                break
                
            page_jobs = []
            for container in job_containers:
                job_data = extract_job_with_ai_selectors(container, selectors, site_url)
                if job_data:
                    page_jobs.append(job_data)
                    
            all_jobs.extend(page_jobs)
            print(f"Page {page_num}: {len(page_jobs)} offres extraites")
            
            # Gestion de la pagination
            next_link = soup.select_one(pagination["next_button"])
            if next_link and next_link.get("href"):
                next_href = next_link["href"]
                if next_href.startswith("/"):
                    current_url = f"{urlparse(base_url).scheme}://{urlparse(base_url).netloc}{next_href}"
                else:
                    current_url = next_href
                page_num += 1
                time.sleep(2)  # Politesse
            else:
                break
    
    # Déduplication des jobs par titre et entreprise
    unique_jobs = []
    seen_jobs = set()
    for job in all_jobs:
        job_key = f"{job.get('title', '')}{job.get('company', '')}"
        if job_key not in seen_jobs:
            unique_jobs.append(job)
            seen_jobs.add(job_key)
    
    # Sauvegarder en CSV
    if unique_jobs:
        csv_file = os.path.join(OUTPUT_DIR, f"{urlparse(site_url).netloc}_jobs.csv")
        save_jobs_to_csv(unique_jobs, csv_file)
        
    return json.dumps({
        "site": site_url,
        "total_jobs": len(unique_jobs),
        "sections_scraped": len(urls_to_scrape),
        "csv_file": csv_file if unique_jobs else None
    }, ensure_ascii=False)

def extract_job_with_ai_selectors(container, selectors, base_site_url):
    """Extrait les données d'une offre d'emploi avec les sélecteurs IA."""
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
        
        # Post-traitement spécifique par site
        if "emploi.tg" in domain and job_data.get("title"):
            # Pour emploi.tg, le titre contient "Titre - Lieu"
            title_full = job_data["title"]
            if " - " in title_full:
                parts = title_full.rsplit(" - ", 1)
                job_data["title"] = parts[0].strip()
                job_data["location"] = parts[1].strip()
        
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
                return None
                
            # Privilégier si dans une URL d'emploi
            in_job_url = any(pattern in job_link for pattern in job_url_patterns)
            
            # Garder si contient des mots-clés d'emploi OU si dans URL d'emploi OU si "recrute" dans le contenu
            content_text = container.get_text().lower()
            has_job_keywords = any(keyword in title for keyword in job_keywords)
            has_recruitment_content = "recrute" in content_text or "candidat" in content_text or "embauche" in content_text
            
            if not (has_job_keywords or has_recruitment_content or in_job_url):
                return None
        
        # Générer un ID unique
        title = job_data.get("title", "")
        company = job_data.get("company", "")
        if title:
            job_id = re.sub(r'[^a-zA-Z0-9]', '_', f"{title}_{company}")[:50]
            job_data["id"] = f"{domain}_{job_id}"
            job_data["source_site"] = domain
            job_data["scraped_date"] = time.strftime("%Y-%m-%d %H:%M:%S")
            
        return job_data if title else None
        
    except Exception as e:
        print(f"Erreur extraction: {e}")
        return None

def save_jobs_to_csv(jobs_data, csv_file):
    """Sauvegarde les offres d'emploi en CSV avec déduplication."""
    if not jobs_data:
        return
        
    fieldnames = ["id", "title", "company", "location", "date", "contract_type", 
                  "description", "job_link", "source_site", "scraped_date"]
    
    # Créer le répertoire si nécessaire
    os.makedirs(os.path.dirname(csv_file), exist_ok=True)
    
    # Charger les IDs existants pour éviter les doublons
    existing_ids = set()
    if os.path.exists(csv_file):
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            existing_ids = {row.get('id', '') for row in reader}
    
    # Filtrer les nouveaux jobs
    new_jobs = [job for job in jobs_data if job.get('id') not in existing_ids]
    
    # Écrire dans le CSV
    mode = 'a' if os.path.exists(csv_file) else 'w'
    with open(csv_file, mode, newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if mode == 'w':
            writer.writeheader()
        for job in new_jobs:
            # Nettoyer la description
            if job.get('description'):
                job['description'] = re.sub(r'\s+', ' ', job['description']).strip()
            writer.writerow({field: job.get(field, '') for field in fieldnames})
    
    print(f"Sauvegardé {len(new_jobs)} nouvelles offres dans {csv_file}")

@tool
def intelligent_job_analysis(csv_files: str = "") -> str:
    """
    Analyse intelligente des offres d'emploi collectées avec l'IA.
    Utilise Mistral pour identifier tendances, compétences et insights.
    """
    # Charger tous les CSV de jobs
    all_jobs = []
    csv_pattern = os.path.join(OUTPUT_DIR, "*_jobs.csv")
    
    for csv_file in glob.glob(csv_pattern):
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                all_jobs.extend(list(reader))
        except Exception as e:
            print(f"Erreur lecture {csv_file}: {e}")
    
    if not all_jobs:
        return json.dumps({"error": "Aucune donnée d'emploi trouvée"})
    
    # Préparer les données pour l'analyse IA
    jobs_sample = all_jobs[:50]  # Limiter pour l'IA
    jobs_text = "\n".join([
        f"Titre: {job.get('title', '')} | Entreprise: {job.get('company', '')} | "
        f"Lieu: {job.get('location', '')} | Type: {job.get('contract_type', '')} | "
        f"Description: {job.get('description', '')[:200]}..."
        for job in jobs_sample
    ])
    
    llm = get_llm()
    analysis_prompt = f"""
    Analyse ces offres d'emploi du marché togolais et fournis:
    
    1. TOP 10 des compétences les plus demandées
    2. TOP 5 des secteurs qui recrutent le plus  
    3. TOP 5 des villes avec le plus d'offres
    4. Types de contrats les plus fréquents
    5. Tendances observées (télétravail, salaires, profils recherchés)
    6. Recommandations pour les candidats
    
    Données ({len(all_jobs)} offres au total):
    {jobs_text}
    
    Réponds en JSON structuré avec ces sections.
    """
    
    try:
        response = llm.invoke(analysis_prompt)
        content = response.content if hasattr(response, 'content') else str(response)
        
        # Essayer d'extraire du JSON valide
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            analysis = json.loads(json_match.group())
        else:
            # Fallback: créer une analyse simple
            analysis = {
                "summary": content,
                "total_jobs_analyzed": len(all_jobs),
                "data_sources": list(set(job.get('source_site', '') for job in all_jobs))
            }
        
        # Sauvegarder l'analyse
        analysis_file = os.path.join(OUTPUT_DIR, "job_market_analysis.json")
        with open(analysis_file, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)
            
        return json.dumps({
            "analysis": analysis,
            "total_jobs": len(all_jobs),
            "analysis_file": analysis_file
        }, ensure_ascii=False)
        
    except Exception as e:
        return json.dumps({"error": f"Erreur analyse IA: {str(e)}"})

@tool
def generate_report(report_title: str = "Rapport Togo Jobs") -> str:
    """
    Génère un rapport intelligent combinant les données CSV d'offres et l'analyse IA.
    """
    report_name = os.path.join(OUTPUT_DIR, safe_filename(report_title) + ".md")
    
    # Trouver tous les fichiers CSV de jobs
    csv_files = glob.glob(os.path.join(OUTPUT_DIR, "*_jobs.csv"))
    analysis_file = os.path.join(OUTPUT_DIR, "job_market_analysis.json")
    
    with open(report_name, "w", encoding="utf-8") as out:
        out.write(f"# {report_title}\n\n")
        out.write(f"*Généré le {time.strftime('%Y-%m-%d %H:%M:%S')}*\n\n")
        
        # Section 1: Résumé des données collectées
        out.write("## 📊 Données Collectées\n\n")
        total_jobs = 0
        
        for csv_file in csv_files:
            site_name = os.path.basename(csv_file).replace("_jobs.csv", "")
            try:
                with open(csv_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    jobs = list(reader)
                    job_count = len(jobs)
                    total_jobs += job_count
                    
                out.write(f"- **{site_name}**: {job_count} offres\n")
                
                # Échantillon de quelques offres
                if jobs:
                    out.write(f"  - Exemple: *{jobs[0].get('title', 'N/A')}* chez *{jobs[0].get('company', 'N/A')}*\n")
                    
            except Exception as e:
                out.write(f"- **{site_name}**: Erreur de lecture ({str(e)})\n")
        
        out.write(f"\n**Total: {total_jobs} offres d'emploi collectées**\n\n")
        
        # Section 2: Analyse IA (si disponible)
        if os.path.exists(analysis_file):
            out.write("## 🤖 Analyse Intelligente du Marché\n\n")
            try:
                with open(analysis_file, 'r', encoding='utf-8') as f:
                    analysis = json.load(f)
                
                # Formater l'analyse de manière lisible
                if "analysis" in analysis:
                    ai_analysis = analysis["analysis"]
                    for section, content in ai_analysis.items():
                        out.write(f"### {section.replace('_', ' ').title()}\n\n")
                        if isinstance(content, list):
                            for item in content:
                                out.write(f"- {item}\n")
                        elif isinstance(content, dict):
                            for k, v in content.items():
                                out.write(f"- **{k}**: {v}\n")
                        else:
                            out.write(f"{content}\n")
                        out.write("\n")
                        
            except Exception as e:
                out.write(f"Erreur de lecture de l'analyse: {str(e)}\n\n")
        
        # Section 3: Fichiers générés
        out.write("## 📁 Fichiers Générés\n\n")
        for csv_file in csv_files:
            out.write(f"- `{os.path.basename(csv_file)}`: Données structurées\n")
        
        if os.path.exists(analysis_file):
            out.write(f"- `{os.path.basename(analysis_file)}`: Analyse IA du marché\n")
            
        out.write("\n---\n\n")
        out.write("*Rapport généré par l'Agent IA Intelligent pour l'emploi au Togo*\n")
    
    return json.dumps({"report": report_name})

# ---------- Build and initialize agent ----------
def build_agent():
    # Create LLM - Using Mistral AI
    # Option A: Mistral AI (si MISTRAL_API_KEY set)
    # Modèles disponibles:
    # - "mistral-large-latest" : Le plus performant, recommandé pour tâches complexes
    # - "mistral-medium-latest" : Bon équilibre performance/coût  
    # - "mistral-small-latest" : Plus rapide et économique
    # - "codestral-latest" : Spécialisé pour le code
    if os.getenv("MISTRAL_API_KEY"):
        llm = ChatMistralAI(
            model="mistral-large-latest",  # ou "mistral-medium-latest", "mistral-small-latest"
            temperature=0,
            api_key=os.getenv("MISTRAL_API_KEY")
        )
    else:
        # Option B: Fallback - essaie avec une clé OpenAI si disponible
        if os.getenv("OPENAI_API_KEY"):
            from langchain.chat_models import ChatOpenAI
            llm = ChatOpenAI(temperature=0, model="gpt-4o-mini")
        else:
            # Si aucune clé n'est disponible, utilise Mistral sans clé (pour test local si configuré)
            print("⚠️  Aucune clé API trouvée. Veuillez définir MISTRAL_API_KEY dans votre fichier .env")
            llm = ChatMistralAI(
                model="mistral-large-latest",
                temperature=0
            )
    tools = [explore_sites, validate_sites, check_robots, analyze_site_structure, smart_scrape_jobs, intelligent_job_analysis, generate_report]
    agent = initialize_agent(
        tools,
        llm,
        agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
    )
    return agent

if __name__ == "__main__":
    agent = build_agent()

    # Session intelligente d'agent IA : 1) explorer, 2) valider, 3) analyser et scraper, 4) analyser avec IA
    print("AGENT IA INTELLIGENT POUR OFFRES D'EMPLOI TOGO")
    print("=" * 50)
    
    print("\n1️⃣ Exploration des sites d'emploi...")
    explored = explore_sites.run("sites emplois Togo jobs")
    print("Sites explorés:", json.loads(explored)[:2])  # Afficher 2 premiers

    print("\n2️⃣ Validation des sites accessibles...")
    kept_js = validate_sites.run(explored)
    kept_data = json.loads(kept_js)
    kept_sites = kept_data["kept"]
    print(f"Sites validés: {len(kept_sites)} sites")

    # Scraper intelligemment chaque site validé (sans Selenium)
    non_selenium_sites = [s for s in kept_sites if "emploitogo.com" not in s and "miabejob.com" not in s]
    
    print(f"\n3️⃣ Scraping intelligent de {len(non_selenium_sites)} sites...")
    for i, site in enumerate(non_selenium_sites, 1):
        print(f"\n🔍 Site {i}/{len(non_selenium_sites)}: {site}")
        
        print("  📊 Analyse de la structure...")
        analysis = analyze_site_structure.run(site)
        analysis_data = json.loads(analysis)
        
        if "error" not in analysis_data:
            print("  ✅ Structure analysée avec succès")
            
            print("  🚀 Scraping intelligent en cours...")
            result = smart_scrape_jobs.run({"site_url": site, "max_pages": 5})
            result_data = json.loads(result)
            
            if result_data.get("total_jobs", 0) > 0:
                print(f"  ✅ {result_data['total_jobs']} offres extraites en {result_data['sections_scraped']} sections")
            else:
                print("  ⚠️ Aucune offre extraite")
        else:
            print(f"  ❌ Erreur d'analyse: {analysis_data['error']}")

    print("\n4️⃣ Analyse intelligente du marché de l'emploi...")
    market_analysis = intelligent_job_analysis.run({})
    analysis_result = json.loads(market_analysis)
    
    if "error" not in analysis_result:
        print(f"✅ Analyse terminée: {analysis_result['total_jobs']} offres analysées")
        print(f"📁 Rapport sauvegardé: {analysis_result['analysis_file']}")
    else:
        print(f"❌ Erreur d'analyse: {analysis_result['error']}")

    print("\n5️⃣ Génération du rapport final...")
    final_report = generate_report.run("Rapport_Agent_IA_Togo_Jobs")
    print(f"📋 Rapport final: {final_report}")
    
    print(f"\n🎉 TERMINÉ! Résultats dans le dossier: {OUTPUT_DIR}")
    print("📊 Fichiers générés:")
    print("  - *_jobs.csv : Offres par site")  
    print("  - job_market_analysis.json : Analyse IA du marché")
    print("  - Rapport_Agent_IA_Togo_Jobs.md : Rapport final")
