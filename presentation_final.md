# Présentation – Analyse du Marché de l’Emploi au Togo

## 1. Problème
- Offres dispersées sur plusieurs sites
- Pas de vue consolidée (secteurs, compétences, tendances)
- Difficile pour candidats / décideurs d’identifier besoins réels
- Manque de données structurées pour formation et orientation

## 2. Solution (Approche Terre à Terre)
- Scraper régulièrement 4 sites clés
- Normaliser titres, entreprises, lieux, secteurs
- Extraire compétences via liste de mots-clés + comptages
- Calculer indicateurs simples (volumes, répartition, évolution)
- Générer rapports + dashboard + workflow automatisable (n8n)

## 3. Aspect Technique (Simplifié)
- Python: requests + BeautifulSoup (HTML statique)
- Pandas: nettoyage, fusion, déduplication (hash titre+entreprise+date)
- Extraction compétences: liste manuelle enrichie + fréquence
- Aucune NLP avancée (pas d’embeddings, pas de classification ML)
- Mistral API uniquement pour courts résumés optionnels
- Sorties: CSV, JSON, HTML, PNG (graphiques), PDF présentation

## 4. Résultats (Exemples)
- >1800 offres agrégées
- 8 secteurs principaux identifiés
- Sites couverts: emploi.tg, emploitogo.info, miabejob.com, anpetogo.org
- Top compétences (ex): communication, gestion de projet, Excel, comptabilité
- Tendances: pics hebdomadaires (début semaine), secteurs dominants (administratif, finance, IT émergent)

## 5. Interprétation
- Forte demande polyvalente (compétences transversales)
- IT progresse mais reste sous-représenté vs administratif/gestion
- Besoin de structuration des descriptions (beaucoup de bruit)
- Indices pour adapter programmes de formation (bureautique, gestion projet, finances)

## 6. Défis Relevés
- Variabilité HTML (changements mineurs casse sélecteurs)
- Duplications d’offres multi-pages
- Incohérences de formats de date / accents / encodage
- Compétences implicites difficiles sans NLP avancé
- Limitation pages paginées profondes (performance)

## 7. Perspectives Futures
- Embeddings pour regrouper synonymes de compétences
- Enrichissement géographique (régions, cartes)
- API publique (FastAPI) + visualisation temps réel
- Détection automatique nouvelles sources
- Analyse prédictive tendances secteurs
- Interface recommandation candidats (matching simple)

## 8. Conclusion
Pipeline opérationnel, fiable, extensible. Base solide pour couches d’analyse avancée ultérieures (NLP, recommandation). Première consolidation structurée du marché de l’emploi togolais dans ce scope.

## 9. Contacts
- Auteur: [Ton Nom]
- Email: [Email]
- Git/Repo: (lien si public)
- Disponible pour collaboration / extension académique