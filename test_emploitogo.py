#!/usr/bin/env python3
"""
Test rapide pour emploitogo.info seulement
"""

import os
import sys
sys.path.append(os.path.dirname(__file__))

from agent_langchain_togo import smart_scrape_jobs, analyze_site_structure
import json

def test_emploitogo_only():
    site_url = "https://www.emploitogo.info"
    
    print("🔍 Test spécifique pour emploitogo.info")
    print("=" * 50)
    
    print("\n1. Analyse de la structure...")
    analysis = analyze_site_structure.run(site_url)
    analysis_data = json.loads(analysis)
    print(f"Sélecteurs utilisés: {analysis_data.get('analysis', {}).get('selectors', {}).get('job_container')}")
    print(f"URL de base: {analysis_data.get('analysis', {}).get('base_url')}")
    
    print("\n2. Scraping avec filtrage intelligent...")
    result = smart_scrape_jobs.run({"site_url": site_url, "max_pages": 3})
    result_data = json.loads(result)
    
    print(f"\n✅ Résultat: {result_data.get('total_jobs', 0)} offres extraites")
    if result_data.get('csv_file'):
        print(f"📁 Fichier: {result_data['csv_file']}")

if __name__ == "__main__":
    test_emploitogo_only()