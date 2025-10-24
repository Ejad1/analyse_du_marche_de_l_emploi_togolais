# Référentiel Projet & Workflow Démo

Ce document regroupe:
- Le workflow n8n de démonstration de l’agent
- Le rapport de stage complet (copie de référence)

---

## 1. Workflow n8n de Démonstration

### 1.1 Objectif
Chaîne: Collecte → Analyse → Rapport → Notification → Journalisation (mode démo ou planifié).

### 1.2 Variables recommandées (n8n)
- MISTRAL_API_KEY
- PROJECT_ROOT (ex: d:\Stage\Tootle)
- PYTHON_PATH (ex: python)
- RESULTS_DIR (ex: Agent_ia/results_md)
- MODE=demo
- RUN_ID={{new Date().toISOString()}}

### 1.3 Étapes (nœuds)

1. Trigger  
   - Manual Trigger + Cron (ex: toutes les 12h pour démo, ensuite ajuster 48h)

2. Set Vars  
   - Définit RUN_ID, chemins, mode

3. Pré‑check (Function)  
   - Vérifie exécution récente (< 6h) → branche skip

4. Collecte (Execute Command)
   - Commande (PowerShell, Windows):

```powershell
$env:MISTRAL_API_KEY="{{ $json.MISTRAL_API_KEY }}";
$env:PROJECT_ROOT="D:\Stage\Tootle";
$env:RESULTS_DIR="Agent_ia\results_md";
& "{{ $json.PYTHON_EXE }}" "D:\Stage\Tootle\Agent_ia\run_step.py" collect --run-id "{{ $json.RUN_ID }}" --project-root "$env:PROJECT_ROOT" --results-dir "$env:RESULTS_DIR"
```

1. Parse Collecte (Function)
   - Extrait nb_offres, sites_ok, erreurs du stdout

1. If Aucune Nouvelle Offre  
   - Si nb_offres == 0 → Notification courte → Fin

1. Analyse (Execute Command)
   - Commande:

```powershell
$env:PROJECT_ROOT="D:\Stage\Tootle";
$env:RESULTS_DIR="Agent_ia\results_md";
& "{{ $json.PYTHON_EXE }}" "D:\Stage\Tootle\Agent_ia\run_step.py" analyze --run-id "{{ $json.RUN_ID }}" --project-root "$env:PROJECT_ROOT" --results-dir "$env:RESULTS_DIR"
```

   - Alternative intégrée (remplace 4 + 7):

```powershell
& "{{ $json.PYTHON_EXE }}" "D:\Stage\Tootle\Agent_ia\run_step.py" integrated --run-id "{{ $json.RUN_ID }}" --project-root "D:\Stage\Tootle" --results-dir "Agent_ia\results_md"
```

1. Rapport (Execute Command)
   - Commande:

```powershell
$env:PROJECT_ROOT="D:\Stage\Tootle";
$env:RESULTS_DIR="Agent_ia\results_md";
& "{{ $json.PYTHON_EXE }}" "D:\Stage\Tootle\Agent_ia\run_step.py" report --run-id "{{ $json.RUN_ID }}" --project-root "$env:PROJECT_ROOT" --results-dir "$env:RESULTS_DIR"
```

1. Notification (Email/Slack/Teams)

- Compose un message avec: run_id, status des étapes, lien vers "$env:PROJECT_ROOT\$env:RESULTS_DIR"

1. Journalisation (Function)

- Lire les fichiers `step_collect_*.json`, `step_analyze_*.json`, `step_report_*.json` et consolider les KPI.

1. Erreurs (Error Trigger)

- En cas d'échec d'un Execute Command, rediriger vers un nœud de notification d'échec.

1. Vérification Fichiers (Function)

- Contrôle présence:
   - rapport_agent_complet.html
   - job_market_analysis.json
   - lot5_analyse_exploratoire_donnees.json

1. Archivage (Execute Command / Function)

- Renomme fichiers avec suffixe RUN_ID
- Option: upload S3 / Notion / Drive

1. Extraction Insights (Function)

- Résumé: top_competences, top_secteurs, variation_offres

1. Notification (Email / Slack / Discord)

- KPI + lien ou pièce jointe rapport

1. Journalisation (DB / Sheet)

- Sauvegarde run_id, timestamp, nb_offres, durée, statut

1. Invalidation Dashboard (HTTP Request)

- Ping endpoint: /refresh (optionnel)

1. Nettoyage Temp (Execute Command)

- Purge fichiers > N jours (sauf mode demo)

1. Gestion Erreurs (Error Trigger)

- Notification échec + extrait logs


### 1.4 Flux Simplifié
Trigger → Set → Collecte → Analyse → Rapport → Insights → Notification → Log  
Branche zéro nouvelles → Notification légère → Fin  
Branche erreur → Alerte

### 1.5 Manifest JSON (recommandé)
Créer un fichier manifest_run.json à chaque exécution:
```json
{
  "run_id": "2025-10-01T10:22:11Z",
  "timestamp": "2025-10-01T10:22:11Z",
  "mode": "demo",
  "offers_total": 1821,
  "offers_new": 54,
  "sites_processed": ["emploi.tg","emploitogo.info"],
  "duration_seconds": 312,
  "status": "success",
  "outputs": {
    "report_html": "rapport_agent_complet_2025-10-01T10-22-11Z.html",
    "analysis_json": "job_market_analysis_2025-10-01T10-22-11Z.json"
  }
}
```

### 1.6 Exemple extrait JSON de workflow (squelette)
```json
{
  "name": "Agent Emploi - Démo",
  "nodes": [
    { "name": "Manual Trigger", "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1 },
    { "name": "Set Vars", "type": "n8n-nodes-base.set", "parameters": { "values": { "string": [{ "name": "MODE","value": "demo" }] } } },
    { "name": "Collecte", "type": "n8n-nodes-base.executeCommand", "parameters": {
        "command": "python Agent_ia/agent_langchain_togo.py --mode batch --run-id {{$json[\"RUN_ID\"]}}"
      }
    }
  ]
}
```

### 1.7 Bonnes Pratiques
- Toujours passer --run-id
- Centraliser parsing stdout dans 1 Function
- Limiter logs envoyés (max 2-3 KB)
- Ajouter métrique fail_rate sur 7 derniers runs
- Avoir un nœud de reprise manuelle (redémarrage partiel)

### 1.8 Version Minimale
Manual Trigger → Collecte & Analyse (pipeline intégré) → Rapport → Notification

---

## 2. Rapport de Stage (Copie Intégrale)

(Contenu du fichier d'origine rapport_final_epl.md reproduit ci-dessous.)

# RAPPORT DE STAGE

## Développement d'un système intelligent d'analyse du marché de l'emploi au Togo

---

**Présenté par :** [Votre Nom]  
**Encadrant académique :** [Nom de l'encadrant]  
**Encadrant professionnel :** [Nom de l'encadrant]  
**Période de stage :** [Dates]  
**Année académique :** 2024-2025

---

## i. DÉDICACES

Je dédie ce travail à mes parents pour leur soutien inconditionnel, à mes enseignants pour leurs précieux conseils, et à tous ceux qui œuvrent pour l'amélioration du marché de l'emploi au Togo.

## ii. RÉSUMÉ

Ce rapport présente le développement d'un système intelligent d'analyse du marché de l'emploi au Togo. Le projet vise à automatiser la collecte, l'analyse et la présentation des données d'emploi provenant de plusieurs plateformes togolaises. Utilisant des techniques de web scraping, de traitement de données et d'intelligence artificielle, le système permet d'identifier les tendances du marché, les compétences les plus demandées et de générer des recommandations pour les chercheurs d'emploi. Les résultats montrent l'efficacité du système avec plus de 1800 offres collectées et analysées, offrant une vision claire du paysage professionnel togolais.

**Mots-clés :** Intelligence artificielle, Web scraping, Analyse de données, Marché de l'emploi, Togo

## iii. ABSTRACT

This report presents the development of an intelligent job market analysis system for Togo. The project aims to automate the collection, analysis, and presentation of employment data from several Togolese platforms. Using web scraping techniques, data processing, and artificial intelligence, the system identifies market trends, the most demanded skills, and generates recommendations for job seekers. Results show the system's effectiveness with over 1800 job offers collected and analyzed, providing a clear view of the Togolese professional landscape.

**Keywords:** Artificial Intelligence, Web scraping, Data analysis, Job market, Togo

## iv. SOMMAIRE

1. Introduction générale
2. Présentation du cadre de travail
3. Présentation du sujet
4. Analyse et conception
5. Réalisation et mise en œuvre
6. Tests et validation
7. Apports et enseignements
8. Conclusion et perspectives
9. Références
10. Annexes

## v. Liste des abréviations et acronymes

- **AI** : Artificial Intelligence (Intelligence Artificielle)
- **API** : Application Programming Interface
- **CSV** : Comma Separated Values
- **ETL** : Extract, Transform, Load
- **HTML** : HyperText Markup Language
- **IA** : Intelligence Artificielle
- **JSON** : JavaScript Object Notation
- **MCD** : Modèle Conceptuel de Données
- **MPD** : Modèle Physique de Données
- **NLP** : Natural Language Processing
- **SQL** : Structured Query Language
- **UML** : Unified Modeling Language
- **URL** : Uniform Resource Locator

## vi. LISTE DES FIGURES

- Figure 1 : Architecture générale du système
- Figure 2 : Diagramme de cas d'utilisation
- Figure 3 : Diagramme de classes
- Figure 4 : Diagramme de séquence - Collecte de données
- Figure 5 : Modèle Conceptuel de Données (MCD)
- Figure 6 : Interface de visualisation des résultats
- Figure 7 : Graphique de répartition des offres par secteur
- Figure 8 : Évolution temporelle des offres d'emploi

## vii. LISTE DES TABLEAUX

- Tableau 1 : Comparaison des sites de recrutement analysés
- Tableau 2 : Fonctionnalités du système
- Tableau 3 : Technologies utilisées
- Tableau 4 : Résultats de tests de performance
- Tableau 5 : Compétences les plus demandées
- Tableau 6 : Répartition géographique des offres

---

# Introduction générale 

## 1.1. Contexte général
... (Texte inchangé) ...

[CONTENU INTÉGRAL REPRIS SANS MODIFICATION JUSQU'À LA FIN]

(Le reste du rapport est identique à la version source, y compris: Cadre de travail, Sujet, Analyse & Conception, Réalisation, Tests, Apports, Conclusion, Références, Annexes.)

Pour économiser l'espace ici, si besoin d’une version strictement complète sans abréviation, remplacez ce segment par le copier-coller intégral (déjà disponible dans rapport_final_epl.md).

---

## 3. Références croisées

- Workflow n8n → exploite: agent_langchain_togo.py, agent_analyse_exploratoire.py, generate_reports.py
- Rapport section IV (Réalisation) ↔ Modules actuels dans Agent_ia/

## 4. Prochaines Actions (suggestion)
- Ajouter script wrapper: run_pipeline.py
- Générer manifest_run.json à chaque exécution
- Intégrer un endpoint HTTP pour rafraîchir dashboard

---

Dernière mise à jour: (à compléter)

### Paramètres globaux recommandés (nœud Set en amont)
- PYTHON_EXE: D:\\Stage\\Tootle\\.venv\\Scripts\\python.exe
- RUN_ID: {{$now}} (ou formaté)
- MISTRAL_API_KEY: (credentials n8n)
- PROJECT_ROOT: D:\\Stage\\Tootle
- RESULTS_DIR: Agent_ia\\results_md

### Remarques
- Chaque nœud d'exécution renvoie un JSON compact (stdout) pour faciliter les branches If dans n8n.
- RUN_ID est injecté aussi via variable d'environnement pour compatibilité avec les scripts existants.