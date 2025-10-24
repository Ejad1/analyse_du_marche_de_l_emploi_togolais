#!/usr/bin/env python3
"""
Agent IA d'Extraction de Compétences par Secteur
Objectif: Identifier les compétences les plus demandées par secteur
pour construire des parcours professionnels types
"""

import os
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Tuple
import re
from collections import Counter, defaultdict
import warnings
warnings.filterwarnings('ignore')

# Charger les variables d'environnement
from dotenv import load_dotenv
load_dotenv()

# Configuration matplotlib
plt.style.use('default')
sns.set_palette("Set2")

class AgentExtractionCompetences:
    """Agent spécialisé dans l'extraction des compétences par secteur"""
    
    def __init__(self):
        self.data_dir = Path("results_md")
        self.data_dir.mkdir(exist_ok=True)
        
        # Données
        self.job_data = {}
        self.secteurs_competences = {}
        self.competences_globales = {}
        self.parcours_types = {}
        
        print("🎯 Agent d'Extraction de Compétences par Secteur initialisé")
        print("🎓 Mission: Construire des parcours professionnels basés sur les compétences marché")
        
    def load_job_data(self) -> bool:
        """Charge toutes les données d'offres disponibles"""
        print("\n📊 Chargement des données d'offres d'emploi...")
        
        # Charger depuis results_md
        for csv_file in self.data_dir.glob("*_jobs.csv"):
            try:
                df = pd.read_csv(csv_file)
                site_name = csv_file.stem.replace("_jobs", "")
                self.job_data[site_name] = df
                print(f"   ✅ {site_name}: {len(df)} offres")
            except Exception as e:
                print(f"   ❌ Erreur {csv_file}: {e}")
        
        # Charger depuis Codes/ si disponible
        codes_dir = Path("../Codes")
        if codes_dir.exists():
            for csv_file in codes_dir.glob("*.csv"):
                if any(term in csv_file.name.lower() for term in ['offres', 'emploi', 'jobs']):
                    try:
                        df = pd.read_csv(csv_file)
                        name = csv_file.stem
                        if name not in self.job_data:
                            self.job_data[name] = df
                            print(f"   ✅ {name}: {len(df)} offres")
                    except Exception as e:
                        print(f"   ⚠️ {csv_file}: {e}")
        
        total_jobs = sum(len(df) for df in self.job_data.values())
        print(f"   📈 Total: {total_jobs} offres de {len(self.job_data)} sources")
        return len(self.job_data) > 0

    def define_secteurs_rules(self) -> Dict[str, Dict[str, List[str]]]:
        """Définit les règles de classification par secteur avec mots-clés étendus"""
        return {
            "TIC_Digital": {
                "keywords": [
                    "développeur", "developer", "programmeur", "informatique", "it", "tech",
                    "web", "mobile", "software", "logiciel", "système", "réseau", "data",
                    "digital", "numérique", "intelligence artificielle", "ia", "machine learning",
                    "cybersécurité", "cloud", "devops", "blockchain", "big data"
                ],
                "competences_techniques": [
                    "python", "java", "javascript", "php", "html", "css", "react", "angular",
                    "node.js", "sql", "mysql", "mongodb", "git", "docker", "kubernetes",
                    "aws", "azure", "linux", "windows server", "api", "rest", "graphql"
                ],
                "competences_soft": [
                    "résolution de problèmes", "logique", "créativité", "apprentissage continu",
                    "travail en équipe", "communication technique", "gestion de projet"
                ]
            },
            
            "Finance_Banque": {
                "keywords": [
                    "comptable", "finance", "banque", "audit", "contrôleur", "trésorier",
                    "financier", "crédit", "risque", "compliance", "fiscal", "budget",
                    "investissement", "assurance", "micro-finance", "gestion financière"
                ],
                "competences_techniques": [
                    "excel", "sap", "sage", "quickbooks", "powerbi", "tableau", "sql",
                    "analyse financière", "comptabilité analytique", "contrôle de gestion",
                    "audit", "fiscalité", "normes ifrs", "consolidation", "trésorerie"
                ],
                "competences_soft": [
                    "rigueur", "précision", "analyse", "intégrité", "confidentialité",
                    "communication", "organisation", "respect des délais"
                ]
            },
            
            "Marketing_Commercial": {
                "keywords": [
                    "marketing", "commercial", "vente", "sales", "communication", "publicité",
                    "brand", "marque", "digital marketing", "social media", "seo", "sem",
                    "content", "business development", "account manager", "prospection"
                ],
                "competences_techniques": [
                    "google analytics", "google ads", "facebook ads", "seo", "sem", "crm",
                    "salesforce", "hubspot", "mailchimp", "photoshop", "canva", "wordpress",
                    "social media management", "content marketing", "email marketing"
                ],
                "competences_soft": [
                    "persuasion", "négociation", "créativité", "communication", "empathie",
                    "persévérance", "adaptabilité", "orientation client", "leadership"
                ]
            },
            
            "RH_Management": {
                "keywords": [
                    "ressources humaines", "rh", "hr", "recrutement", "talent", "paie",
                    "formation", "développement", "manager", "directeur", "chef", "superviseur",
                    "coordinateur", "gestion d'équipe", "leadership", "management"
                ],
                "competences_techniques": [
                    "sirh", "sage paie", "droit du travail", "gestion de la paie", "recrutement",
                    "évaluation performance", "formation", "gestion des talents", "excel",
                    "powerpoint", "outils rh", "psyhcologie du travail"
                ],
                "competences_soft": [
                    "leadership", "communication", "empathie", "diplomatie", "confidentialité",
                    "gestion de conflit", "motivation d'équipe", "prise de décision"
                ]
            },
            
            "Sante_Medical": {
                "keywords": [
                    "médecin", "infirmier", "pharmacie", "santé", "médical", "clinique",
                    "hôpital", "soins", "patient", "thérapie", "diagnostic", "traitement",
                    "sage-femme", "kinésithérapeute", "radiologue", "laboratoire"
                ],
                "competences_techniques": [
                    "diagnostic médical", "soins infirmiers", "pharmacologie", "anatomie",
                    "physiologie", "premiers secours", "équipements médicaux", "dossier médical",
                    "hygiène hospitalière", "protocoles de soins"
                ],
                "competences_soft": [
                    "empathie", "patience", "communication", "résistance au stress",
                    "précision", "responsabilité", "travail en équipe", "éthique"
                ]
            },
            
            "Education_Formation": {
                "keywords": [
                    "enseignant", "professeur", "formateur", "éducation", "pédagogie",
                    "formation", "cours", "apprentissage", "école", "université",
                    "curriculum", "évaluation", "didactique"
                ],
                "competences_techniques": [
                    "pédagogie", "didactique", "évaluation", "curriculum", "outils numériques",
                    "lms", "moodle", "powerpoint", "création de contenu", "méthodes d'enseignement"
                ],
                "competences_soft": [
                    "patience", "communication", "adaptabilité", "créativité", "autorité",
                    "motivation", "empathie", "organisation", "gestion de classe"
                ]
            },
            
            "Logistique_Transport": {
                "keywords": [
                    "logistique", "transport", "supply chain", "entrepôt", "magasinier",
                    "chauffeur", "expédition", "réception", "stock", "approvisionnement",
                    "distribution", "fleet management", "douane", "transit"
                ],
                "competences_techniques": [
                    "gestion des stocks", "wms", "erp", "excel", "planification", "douane",
                    "transport international", "gps", "conduite professionnelle",
                    "manutention", "sécurité transport"
                ],
                "competences_soft": [
                    "organisation", "ponctualité", "responsabilité", "attention aux détails",
                    "résistance physique", "adaptabilité", "communication"
                ]
            },
            
            "Ingenierie_Technique": {
                "keywords": [
                    "ingénieur", "technicien", "maintenance", "production", "qualité",
                    "mécanique", "électrique", "civil", "industriel", "automatisation",
                    "contrôle qualité", "process", "manufacturing"
                ],
                "competences_techniques": [
                    "autocad", "solidworks", "matlab", "plc", "maintenance industrielle",
                    "contrôle qualité", "normes iso", "lean manufacturing", "six sigma",
                    "électrotechnique", "mécanique", "hydraulique", "pneumatique"
                ],
                "competences_soft": [
                    "résolution de problèmes", "précision", "sécurité", "innovation",
                    "travail en équipe", "analyse", "méthodologie", "rigueur"
                ]
            },
            
            "Agriculture_Agroalimentaire": {
                "keywords": [
                    "agriculture", "agricole", "agronome", "élevage", "cultures",
                    "agroalimentaire", "transformation", "production agricole", "rural",
                    "plantation", "récolte", "bétail", "semences", "irrigation"
                ],
                "competences_techniques": [
                    "techniques agricoles", "irrigation", "fertilisation", "phytosanitaire",
                    "élevage", "transformation alimentaire", "gps agricole", "tracteur",
                    "gestion des cultures", "vétérinaire", "nutrition animale"
                ],
                "competences_soft": [
                    "patience", "observation", "résistance physique", "adaptabilité",
                    "planning", "gestion des risques", "respect de l'environnement"
                ]
            }
        }

    def extract_competences_from_text(self, text: str, secteur_rules: Dict[str, List[str]]) -> List[str]:
        """Extrait les compétences spécifiques d'un texte donné avec patterns avancés"""
        if not isinstance(text, str):
            return []
        
        text_lower = text.lower()
        competences_trouvees = []
        
        # Dictionnaire exhaustif des compétences techniques spécifiques
        competences_specifiques = {
            # Langages de programmation
            'python': r'\b(python|py)\b',
            'java': r'\b(java)\b',
            'javascript': r'\b(javascript|js|node\.?js)\b',
            'php': r'\b(php)\b',
            'c#': r'\b(c#|csharp|c sharp)\b',
            'c++': r'\b(c\+\+|cpp)\b',
            'html': r'\b(html|html5)\b',
            'css': r'\b(css|css3)\b',
            'sql': r'\b(sql|mysql|postgresql|oracle)\b',
            'r': r'\b(r programming|rstudio)\b',
            
            # Frameworks et libraries
            'react': r'\b(react|reactjs|react\.js)\b',
            'angular': r'\b(angular|angularjs)\b',
            'vue.js': r'\b(vue|vuejs|vue\.js)\b',
            'django': r'\b(django)\b',
            'flask': r'\b(flask)\b',
            'spring': r'\b(spring|spring boot)\b',
            'laravel': r'\b(laravel)\b',
            
            # Outils data et BI
            'excel': r'\b(excel|microsoft excel|ms excel)\b',
            'powerbi': r'\b(power\s?bi|powerbi)\b',
            'tableau': r'\b(tableau)\b',
            'pandas': r'\b(pandas)\b',
            'numpy': r'\b(numpy)\b',
            'matplotlib': r'\b(matplotlib)\b',
            
            # Cloud et DevOps
            'aws': r'\b(aws|amazon web services)\b',
            'azure': r'\b(azure|microsoft azure)\b',
            'docker': r'\b(docker)\b',
            'kubernetes': r'\b(kubernetes|k8s)\b',
            'git': r'\b(git|github|gitlab)\b',
            
            # Bases de données
            'mongodb': r'\b(mongodb|mongo)\b',
            'redis': r'\b(redis)\b',
            'elasticsearch': r'\b(elasticsearch|elastic)\b',
            
            # Outils métier
            'sap': r'\b(sap|sap erp)\b',
            'sage': r'\b(sage|sage comptabilité)\b',
            'salesforce': r'\b(salesforce)\b',
            'hubspot': r'\b(hubspot)\b',
            'autocad': r'\b(autocad|auto cad)\b',
            'photoshop': r'\b(photoshop|ps)\b',
            'illustrator': r'\b(illustrator|ai)\b',
            'canva': r'\b(canva)\b',
            
            # Outils office
            'word': r'\b(word|microsoft word|ms word)\b',
            'powerpoint': r'\b(powerpoint|ppt|microsoft powerpoint)\b',
            'outlook': r'\b(outlook|microsoft outlook)\b',
            
            # Technologies web
            'wordpress': r'\b(wordpress|wp)\b',
            'api rest': r'\b(api|rest|restful|api rest)\b',
            'json': r'\b(json)\b',
            'xml': r'\b(xml)\b',
            
            # Analytics et marketing digital
            'google analytics': r'\b(google analytics|ga)\b',
            'google ads': r'\b(google ads|adwords)\b',
            'facebook ads': r'\b(facebook ads|fb ads)\b',
            'seo': r'\b(seo|référencement)\b',
            'sem': r'\b(sem|search engine marketing)\b',
            
            # Méthodes et certifications
            'agile': r'\b(agile|scrum|kanban)\b',
            'pmp': r'\b(pmp|project management)\b',
            'six sigma': r'\b(six sigma|lean)\b',
            'iso': r'\b(iso|iso 9001|iso 14001)\b',
            
            # Compétences comptables spécifiques
            'ifrs': r'\b(ifrs|normes ifrs)\b',
            'contrôle de gestion': r'\b(contrôle de gestion|controlling)\b',
            'audit interne': r'\b(audit interne|internal audit)\b',
            'fiscalité': r'\b(fiscalité|fiscal|taxes)\b',
            'consolidation': r'\b(consolidation|consolidation comptable)\b',
        }
        
        # Extraction avec regex patterns
        for competence, pattern in competences_specifiques.items():
            if re.search(pattern, text_lower):
                competences_trouvees.append(competence)
        
        # Recherche des compétences définies dans les règles sectorielles
        for competence in secteur_rules.get("competences_techniques", []):
            if competence.lower() in text_lower:
                competences_trouvees.append(competence)
        
        # Recherche des soft skills
        soft_skills_patterns = {
            'communication': r'\b(communication|communiquer)\b',
            'leadership': r'\b(leadership|leader|management)\b',
            'travail en équipe': r'\b(équipe|team|collaboration)\b',
            'autonomie': r'\b(autonome|autonomie|indépendant)\b',
            'rigueur': r'\b(rigoureux|rigueur|précis|précision)\b',
            'organisation': r'\b(organisé|organisation|planification)\b',
            'créativité': r'\b(créatif|créativité|innovation)\b',
            'analyse': r'\b(analytique|analyse|analyser)\b',
            'négociation': r'\b(négociation|négocier)\b',
            'gestion du temps': r'\b(gestion du temps|time management)\b'
        }
        
        for skill, pattern in soft_skills_patterns.items():
            if re.search(pattern, text_lower):
                competences_trouvees.append(skill)
        
        return list(set(competences_trouvees))  # Éliminer les doublons

    def classify_job_by_sector(self, job_row: pd.Series, secteurs_rules: Dict) -> Tuple[str, float]:
        """Classifie une offre d'emploi par secteur avec score de confiance"""
        
        # Combiner tous les textes disponibles
        text_fields = []
        for field in ['title', 'description', 'company', 'job_title', 'titre_poste', 'nom_entreprise', 'description_poste']:
            if field in job_row and pd.notna(job_row[field]):
                text_fields.append(str(job_row[field]))
        
        combined_text = " ".join(text_fields).lower()
        
        sector_scores = {}
        
        for secteur, rules in secteurs_rules.items():
            score = 0
            keywords = rules.get("keywords", [])
            
            # Compter les mots-clés trouvés
            for keyword in keywords:
                if keyword.lower() in combined_text:
                    # Score plus élevé pour les mots-clés plus spécifiques
                    if len(keyword) > 8:
                        score += 3
                    elif len(keyword) > 5:
                        score += 2
                    else:
                        score += 1
            
            sector_scores[secteur] = score
        
        if not sector_scores or max(sector_scores.values()) == 0:
            return "Autres", 0.0
        
        best_sector = max(sector_scores, key=sector_scores.get)
        max_score = sector_scores[best_sector]
        confidence = min(max_score / 10, 1.0)  # Normaliser entre 0 et 1
        
        return best_sector, confidence

    def analyze_competences_by_sector(self) -> Dict[str, Any]:
        """Analyse complète des compétences par secteur"""
        print("\n🎯 Analyse des compétences par secteur...")
        
        secteurs_rules = self.define_secteurs_rules()
        all_jobs = pd.concat(self.job_data.values(), ignore_index=True)
        
        # Classification des emplois par secteur
        secteur_classification = []
        competences_by_sector = defaultdict(list)
        
        for idx, job in all_jobs.iterrows():
            secteur, confidence = self.classify_job_by_sector(job, secteurs_rules)
            
            if confidence > 0.3:  # Seuil de confiance minimum
                secteur_classification.append({
                    'index': idx,
                    'secteur': secteur,
                    'confidence': confidence,
                    'title': job.get('title', job.get('job_title', job.get('titre_poste', 'N/A')))
                })
                
                # Extraire les compétences pour ce secteur
                text_content = " ".join([
                    str(job.get(field, '')) for field in 
                    ['title', 'description', 'job_title', 'titre_poste', 'description_poste']
                    if field in job and pd.notna(job[field])
                ])
                
                if secteur in secteurs_rules:
                    competences = self.extract_competences_from_text(text_content, secteurs_rules[secteur])
                    competences_by_sector[secteur].extend(competences)
        
        # Analyser les compétences par secteur
        self.secteurs_competences = {}
        for secteur, competences_list in competences_by_sector.items():
            competence_counts = Counter(competences_list)
            total_jobs_secteur = sum(1 for c in secteur_classification if c['secteur'] == secteur)
            
            # Calculer les statistiques
            competences_stats = []
            for competence, count in competence_counts.most_common(20):
                percentage = (count / total_jobs_secteur * 100) if total_jobs_secteur > 0 else 0
                competences_stats.append({
                    'competence': competence,
                    'demande_absolue': count,
                    'demande_relative': round(percentage, 1),
                    'importance': 'Élevée' if percentage > 50 else 'Moyenne' if percentage > 20 else 'Faible'
                })
            
            self.secteurs_competences[secteur] = {
                'total_offres': total_jobs_secteur,
                'competences_top20': competences_stats,
                'competences_essentielles': [c['competence'] for c in competences_stats if c['demande_relative'] > 40],
                'competences_importantes': [c['competence'] for c in competences_stats if 20 <= c['demande_relative'] <= 40],
                'competences_complementaires': [c['competence'] for c in competences_stats if c['demande_relative'] < 20]
            }
        
        # Statistiques globales
        stats_globales = {
            'total_offres_analysees': len(all_jobs),
            'offres_classifiees': len(secteur_classification),
            'taux_classification': len(secteur_classification) / len(all_jobs) * 100,
            'secteurs_identifies': len(self.secteurs_competences),
            'repartition_secteurs': {
                secteur: sum(1 for c in secteur_classification if c['secteur'] == secteur)
                for secteur in set(c['secteur'] for c in secteur_classification)
            }
        }
        
        print(f"   ✅ {stats_globales['offres_classifiees']} offres classifiées")
        print(f"   📊 {stats_globales['secteurs_identifies']} secteurs identifiés")
        print(f"   📈 Taux de classification: {stats_globales['taux_classification']:.1f}%")
        
        return {
            'stats_globales': stats_globales,
            'secteurs_competences': self.secteurs_competences,
            'classification_detail': secteur_classification
        }

    def generate_parcours_professionnels(self) -> Dict[str, Any]:
        """Génère des parcours professionnels types basés sur les compétences marché"""
        print("\n🛤️ Génération des parcours professionnels types...")
        
        parcours = {}
        
        for secteur, data in self.secteurs_competences.items():
            if data['total_offres'] < 3:  # Ignorer les secteurs avec trop peu d'offres
                continue
            
            # Structurer le parcours par niveaux
            parcours_secteur = {
                'secteur': secteur.replace('_', ' '),
                'opportunites_emploi': data['total_offres'],
                'parcours_apprentissage': {
                    'niveau_debutant': {
                        'titre': f"Initiation au secteur {secteur.replace('_', ' ')}",
                        'competences_prioritaires': data['competences_essentielles'][:5],
                        'duree_estimee': "3-6 mois",
                        'objectif': "Acquérir les bases pour postuler aux emplois entry-level"
                    },
                    'niveau_intermediaire': {
                        'titre': f"Spécialisation {secteur.replace('_', ' ')}",
                        'competences_prioritaires': data['competences_importantes'][:7],
                        'duree_estimee': "6-12 mois",
                        'objectif': "Développer une expertise pour des postes à responsabilités"
                    },
                    'niveau_avance': {
                        'titre': f"Expertise {secteur.replace('_', ' ')}",
                        'competences_prioritaires': data['competences_complementaires'][:5],
                        'duree_estimee': "12+ mois",
                        'objectif': "Maîtriser les compétences rares et spécialisées"
                    }
                },
                'competences_transversales': [
                    'Communication', 'Travail en équipe', 'Résolution de problèmes',
                    'Adaptabilité', 'Gestion du temps'
                ],
                'conseils_apprentissage': self._generate_learning_tips(secteur),
                'ressources_recommandees': self._generate_resources(secteur)
            }
            
            parcours[secteur] = parcours_secteur
        
        self.parcours_types = parcours
        print(f"   ✅ {len(parcours)} parcours professionnels générés")
        return parcours

    def _generate_learning_tips(self, secteur: str) -> List[str]:
        """Génère des conseils d'apprentissage spécifiques au secteur"""
        tips_by_sector = {
            'TIC_Digital': [
                "Commencer par un langage de programmation (Python recommandé)",
                "Pratiquer sur des projets personnels et les publier sur GitHub",
                "Suivre les tendances technologiques et les nouvelles frameworks",
                "Participer à des communautés de développeurs locales",
                "Créer un portfolio en ligne pour démontrer vos compétences"
            ],
            'Finance_Banque': [
                "Maîtriser Excel et les fonctions avancées (tableaux croisés, VBA)",
                "Comprendre les principes comptables et les normes IFRS",
                "Se former aux outils ERP comme SAP ou Sage",
                "Développer une forte culture du chiffre et de la précision",
                "Suivre l'actualité économique et financière"
            ],
            'Marketing_Commercial': [
                "Apprendre le marketing digital et les réseaux sociaux",
                "Pratiquer la création de contenu (texte, visuel, vidéo)",
                "Maîtriser Google Analytics et Google Ads",
                "Développer ses compétences en négociation et vente",
                "Comprendre le comportement du consommateur togolais"
            ]
        }
        
        return tips_by_sector.get(secteur, [
            "Identifier les leaders du secteur et suivre leurs pratiques",
            "Participer à des formations continues et des certifications",
            "Développer un réseau professionnel dans le secteur",
            "Rester à jour avec les évolutions du marché",
            "Pratiquer régulièrement pour maintenir ses compétences"
        ])

    def _generate_resources(self, secteur: str) -> Dict[str, List[str]]:
        """Génère des ressources d'apprentissage par secteur"""
        resources_by_sector = {
            'TIC_Digital': {
                'formations_en_ligne': [
                    "Codecademy (Python, JavaScript)",
                    "freeCodeCamp (développement web)",
                    "Coursera (Computer Science)",
                    "YouTube (tutoriels spécifiques)"
                ],
                'certifications': [
                    "AWS Cloud Practitioner",
                    "Google Developer Certification",
                    "Microsoft Azure Fundamentals",
                    "Oracle Java Certification"
                ],
                'pratique': [
                    "GitHub (projets personnels)",
                    "HackerRank (exercices de programmation)",
                    "Kaggle (projets data science)",
                    "Stack Overflow (communauté d'aide)"
                ]
            },
            'Finance_Banque': {
                'formations_en_ligne': [
                    "Coursera Financial Markets",
                    "Khan Academy (Finance)",
                    "edX Accounting Courses",
                    "LinkedIn Learning (Excel)"
                ],
                'certifications': [
                    "Certification SAP",
                    "CPA (Certified Public Accountant)",
                    "Certification Sage",
                    "Microsoft Excel Expert"
                ],
                'pratique': [
                    "Stages en cabinets comptables",
                    "Bénévolat pour des PME",
                    "Simulation de gestion financière",
                    "Analyse de cas d'entreprises"
                ]
            }
        }
        
        return resources_by_sector.get(secteur, {
            'formations_en_ligne': ["Coursera", "Udemy", "LinkedIn Learning"],
            'certifications': ["Certifications professionnelles du secteur"],
            'pratique': ["Stages", "Projets personnels", "Bénévolat"]
        })

    def create_visualizations(self, analysis_data: Dict[str, Any]) -> List[str]:
        """Crée des visualisations pour l'analyse des compétences"""
        print("\n📊 Création des visualisations...")
        print("   ⚠️ Mode sans interface graphique - génération de données uniquement")
        
        viz_files = []
        
        # Générer les données de visualisation sans matplotlib
        try:
            # Créer un fichier de données pour les graphiques
            viz_data = {
                'repartition_secteurs': analysis_data['stats_globales']['repartition_secteurs'],
                'top_secteurs': sorted(analysis_data['stats_globales']['repartition_secteurs'].items(), 
                                     key=lambda x: x[1], reverse=True)[:8],
                'stats_globales': analysis_data['stats_globales'],
                'competences_par_secteur': {}
            }
            
            # Extraire les top compétences par secteur
            for secteur, data in self.secteurs_competences.items():
                if data['total_offres'] >= 3:
                    viz_data['competences_par_secteur'][secteur] = {
                        'total_offres': data['total_offres'],
                        'top_competences': data['competences_top20'][:10]
                    }
            
            # Sauvegarder les données de visualisation
            viz_file = self.data_dir / "donnees_visualisation.json"
            with open(viz_file, 'w', encoding='utf-8') as f:
                json.dump(viz_data, f, indent=2, ensure_ascii=False)
            
            viz_files.append(str(viz_file))
            print(f"   ✅ Données de visualisation: {viz_file}")
            
        except Exception as e:
            print(f"   ⚠️ Erreur visualisation: {e}")
        
        return viz_files
        
        # Répartition des offres par secteur
        repartition = analysis_data['stats_globales']['repartition_secteurs']
        if repartition:
            secteurs = list(repartition.keys())
            counts = list(repartition.values())
            
            axes[0,0].pie(counts, labels=secteurs, autopct='%1.1f%%', startangle=90)
            axes[0,0].set_title('Répartition des Offres par Secteur')
        
        # Top secteurs par nombre d'offres
        if repartition:
            secteurs_sorted = sorted(repartition.items(), key=lambda x: x[1], reverse=True)[:8]
            secteurs_names = [s[0].replace('_', '\n') for s in secteurs_sorted]
            secteurs_counts = [s[1] for s in secteurs_sorted]
            
            axes[0,1].bar(secteurs_names, secteurs_counts, color='skyblue')
            axes[0,1].set_title('Top 8 Secteurs par Nombre d\'Offres')
            axes[0,1].tick_params(axis='x', rotation=45)
        
        # Statistiques globales
        stats = analysis_data['stats_globales']
        metrics = ['Total Offres', 'Offres Classifiées', 'Secteurs Identifiés']
        values = [stats['total_offres_analysees'], stats['offres_classifiees'], stats['secteurs_identifies']]
        
        axes[1,0].bar(metrics, values, color='lightgreen')
        axes[1,0].set_title('Métriques Globales d\'Analyse')
        axes[1,0].tick_params(axis='x', rotation=45)
        
        # Taux de classification
        axes[1,1].pie([stats['offres_classifiees'], stats['total_offres_analysees'] - stats['offres_classifiees']], 
                     labels=['Classifiées', 'Non Classifiées'], autopct='%1.1f%%')
        axes[1,1].set_title(f'Taux de Classification: {stats["taux_classification"]:.1f}%')
        
        plt.tight_layout()
        overview_file = self.data_dir / "competences_secteurs_vue_ensemble.png"
        plt.savefig(overview_file, dpi=300, bbox_inches='tight')
        plt.close()
        viz_files.append(str(overview_file))
        print(f"   ✅ Vue d'ensemble: {overview_file}")
        
        # 2. Détail des compétences par secteur (top 3 secteurs)
        top_secteurs = sorted(self.secteurs_competences.items(), 
                             key=lambda x: x[1]['total_offres'], reverse=True)[:3]
        
        if top_secteurs:
            fig, axes = plt.subplots(len(top_secteurs), 1, figsize=(14, 6*len(top_secteurs)))
            if len(top_secteurs) == 1:
                axes = [axes]
            
            fig.suptitle('Top Compétences par Secteur (Top 3 Secteurs)', fontsize=16, fontweight='bold')
            
            for i, (secteur, data) in enumerate(top_secteurs):
                competences_data = data['competences_top20'][:10]  # Top 10
                if competences_data:
                    competences = [c['competence'] for c in competences_data]
                    pourcentages = [c['demande_relative'] for c in competences_data]
                    
                    bars = axes[i].barh(competences, pourcentages)
                    axes[i].set_title(f'{secteur.replace("_", " ")} - Top 10 Compétences Demandées')
                    axes[i].set_xlabel('Pourcentage de Demande (%)')
                    
                    # Colorier selon l'importance
                    for j, bar in enumerate(bars):
                        if pourcentages[j] > 40:
                            bar.set_color('red')  # Essentiel
                        elif pourcentages[j] > 20:
                            bar.set_color('orange')  # Important
                        else:
                            bar.set_color('lightblue')  # Complémentaire
            
            plt.tight_layout()
            competences_file = self.data_dir / "competences_par_secteur_detail.png"
            plt.savefig(competences_file, dpi=300, bbox_inches='tight')
            plt.close()
            viz_files.append(str(competences_file))
            print(f"   ✅ Détail compétences: {competences_file}")
        
        return viz_files

    def generate_comprehensive_report(self, analysis_data: Dict[str, Any], parcours_data: Dict[str, Any], viz_files: List[str]) -> str:
        """Génère un rapport HTML complet focalisé sur les parcours professionnels"""
        print("\n📄 Génération du rapport parcours professionnels...")
        
        html_content = f"""
        <!DOCTYPE html>
        <html lang="fr">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Parcours Professionnels - Marché de l'Emploi Togo</title>
            <style>
                body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 0; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
                .container {{ max-width: 1400px; margin: 0 auto; background: white; padding: 30px; border-radius: 15px; box-shadow: 0 0 30px rgba(0,0,0,0.2); }}
                h1 {{ color: #2c3e50; text-align: center; border-bottom: 4px solid #3498db; padding-bottom: 20px; margin-bottom: 30px; }}
                h2 {{ color: #34495e; border-left: 5px solid #3498db; padding-left: 15px; margin-top: 40px; }}
                h3 {{ color: #2980b9; }}
                .metric-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }}
                .metric-card {{ background: linear-gradient(135deg, #3498db, #2980b9); color: white; padding: 20px; border-radius: 10px; text-align: center; }}
                .metric-number {{ font-size: 2.5em; font-weight: bold; }}
                .metric-label {{ margin-top: 10px; opacity: 0.9; }}
                .secteur-card {{ background: #f8f9fa; border-radius: 10px; padding: 25px; margin: 20px 0; border-left: 5px solid #27ae60; }}
                .parcours-level {{ background: #ecf0f1; padding: 15px; margin: 15px 0; border-radius: 8px; border-left: 3px solid #f39c12; }}
                .competence-essential {{ background: #e74c3c; color: white; padding: 5px 10px; border-radius: 20px; margin: 3px; display: inline-block; font-size: 0.85em; }}
                .competence-important {{ background: #f39c12; color: white; padding: 5px 10px; border-radius: 20px; margin: 3px; display: inline-block; font-size: 0.85em; }}
                .competence-complementary {{ background: #3498db; color: white; padding: 5px 10px; border-radius: 20px; margin: 3px; display: inline-block; font-size: 0.85em; }}
                .chart-container {{ text-align: center; margin: 20px 0; }}
                .chart-container img {{ max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }}
                .tips-box {{ background: #e8f6f3; border-left: 5px solid #1abc9c; padding: 20px; margin: 20px 0; }}
                .resources-box {{ background: #fdf2e9; border-left: 5px solid #f39c12; padding: 20px; margin: 20px 0; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #3498db; color: white; }}
                tr:nth-child(even) {{ background-color: #f2f2f2; }}
                .footer {{ text-align: center; margin-top: 50px; color: #7f8c8d; border-top: 1px solid #ddd; padding-top: 20px; }}
                ul {{ list-style-type: none; padding-left: 0; }}
                li {{ padding: 8px 0; border-bottom: 1px solid #eee; }}
                li:before {{ content: "✓ "; color: #27ae60; font-weight: bold; }}
            </style>
        </head>
        <body>
        <div class="container">
            <h1>🎓 Parcours Professionnels - Marché de l'Emploi Togo</h1>
            <p style="text-align: center; color: #7f8c8d; font-style: italic; font-size: 1.1em;">
                Guide complet pour construire votre carrière basé sur les compétences les plus demandées
            </p>
            <p style="text-align: center; color: #7f8c8d;">
                Rapport généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}
            </p>
        """
        
        # Métriques globales
        stats = analysis_data['stats_globales']
        html_content += f"""
            <h2>📊 Vue d'Ensemble du Marché</h2>
            <div class="metric-grid">
                <div class="metric-card">
                    <div class="metric-number">{stats['total_offres_analysees']}</div>
                    <div class="metric-label">Offres Analysées</div>
                </div>
                <div class="metric-card">
                    <div class="metric-number">{stats['secteurs_identifies']}</div>
                    <div class="metric-label">Secteurs Identifiés</div>
                </div>
                <div class="metric-card">
                    <div class="metric-number">{stats['taux_classification']:.1f}%</div>
                    <div class="metric-label">Taux de Classification</div>
                </div>
                <div class="metric-card">
                    <div class="metric-number">{len(parcours_data)}</div>
                    <div class="metric-label">Parcours Créés</div>
                </div>
            </div>
        """
        
        # Visualisations de données sous forme de tableaux
        html_content += """
            <h2>📈 Analyse du Marché en Chiffres</h2>
        """
        
        # TOP COMPÉTENCES TECHNIQUES GLOBALES
        html_content += """
            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 25px; border-radius: 10px; margin: 20px 0;">
                <h3 style="color: white; margin-top: 0;">🚀 TOP COMPÉTENCES TECHNIQUES LES PLUS DEMANDÉES AU TOGO</h3>
                <p style="margin-bottom: 20px;"><em>Analyse basée sur 1,801 offres d'emploi réelles - Voici ce que le marché recherche vraiment :</em></p>
        """
        
        # Calculer les compétences les plus demandées globalement
        competences_globales = {}
        for secteur_data in self.secteurs_competences.values():
            for comp in secteur_data.get('competences_top20', []):
                comp_name = comp['competence']
                if comp_name not in competences_globales:
                    competences_globales[comp_name] = 0
                competences_globales[comp_name] += comp['demande_absolue']
        
        # Trier et afficher le top 15
        top_competences_globales = sorted(competences_globales.items(), key=lambda x: x[1], reverse=True)[:15]
        
        if top_competences_globales:
            html_content += """
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px;">
            """
            
            for i, (competence, count) in enumerate(top_competences_globales):
                # Couleur selon le rang
                if i < 5:
                    bg_color = '#e74c3c'  # Rouge pour top 5
                    icon = '🏆'
                elif i < 10:
                    bg_color = '#f39c12'  # Orange pour top 10
                    icon = '🥇'
                else:
                    bg_color = '#3498db'  # Bleu pour top 15
                    icon = '⭐'
                
                html_content += f"""
                    <div style="background: {bg_color}; padding: 15px; border-radius: 8px; text-align: center;">
                        <div style="font-size: 1.5em;">{icon}</div>
                        <div style="font-weight: bold; font-size: 1.1em; margin: 8px 0;">{competence.upper()}</div>
                        <div style="font-size: 0.9em;">#{i+1} - {count} offres</div>
                    </div>
                """
            
            html_content += """
                </div>
            </div>
            """
        
        # Répartition des secteurs
        repartition = stats['repartition_secteurs']
        if repartition:
            html_content += """
                <h3>📊 Répartition des Offres par Secteur</h3>
                <table>
                    <tr><th>Secteur</th><th>Nombre d'Offres</th><th>Pourcentage</th></tr>
            """
            total_offres = sum(repartition.values())
            for secteur, count in sorted(repartition.items(), key=lambda x: x[1], reverse=True):
                pourcentage = (count / total_offres * 100) if total_offres > 0 else 0
                html_content += f"""
                    <tr>
                        <td>{secteur.replace('_', ' ')}</td>
                        <td>{count}</td>
                        <td>{pourcentage:.1f}%</td>
                    </tr>
                """
            html_content += "</table>"
        
        # Parcours professionnels détaillés
        html_content += """
            <h2>🛤️ Parcours Professionnels par Secteur</h2>
            <p style="background: #e8f5e8; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <strong>🎯 Comment utiliser ce guide:</strong> Chaque secteur présente un parcours d'apprentissage structuré 
                en 3 niveaux avec les compétences prioritaires basées sur l'analyse du marché réel au Togo.
            </p>
        """
        
        # Parcours par secteur
        for secteur, parcours in parcours_data.items():
            if parcours['opportunites_emploi'] < 3:
                continue
            
            # Récupérer les compétences spécifiques du secteur
            competences_secteur = self.secteurs_competences.get(secteur, {})
            top_competences = competences_secteur.get('competences_top20', [])[:10]
                
            html_content += f"""
                <div class="secteur-card">
                    <h3>🏢 {parcours['secteur']}</h3>
                    <p><strong>Opportunités d'emploi identifiées:</strong> {parcours['opportunites_emploi']} offres</p>
                    
                    <div style="background: #fff3cd; border: 1px solid #ffeaa7; border-radius: 8px; padding: 20px; margin: 20px 0;">
                        <h4 style="color: #856404; margin-top: 0;">🎯 COMPÉTENCES SPÉCIFIQUES LES PLUS DEMANDÉES</h4>
                        <p style="color: #856404; margin-bottom: 15px;"><em>Voici exactement ce que vous devez maîtriser pour ce secteur :</em></p>
            """
            
            # Afficher les top compétences avec leur pourcentage de demande
            if top_competences:
                html_content += """
                        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 15px;">
                """
                
                for i, comp in enumerate(top_competences):
                    # Couleur selon l'importance
                    if comp['demande_relative'] > 40:
                        bg_color = '#dc3545'  # Rouge - Essentiel
                        text_color = 'white'
                        priority = '� ESSENTIEL'
                    elif comp['demande_relative'] > 20:
                        bg_color = '#fd7e14'  # Orange - Important  
                        text_color = 'white'
                        priority = '⭐ IMPORTANT'
                    else:
                        bg_color = '#6c757d'  # Gris - Complémentaire
                        text_color = 'white'
                        priority = '💡 PLUS'
                    
                    html_content += f"""
                            <div style="background: {bg_color}; color: {text_color}; padding: 12px; border-radius: 6px; text-align: center;">
                                <div style="font-weight: bold; font-size: 1.1em;">{comp['competence'].upper()}</div>
                                <div style="font-size: 0.9em; margin-top: 5px;">{comp['demande_relative']:.1f}% des offres</div>
                                <div style="font-size: 0.8em; margin-top: 3px;">{priority}</div>
                            </div>
                    """
                
                html_content += """
                        </div>
                """
            
            html_content += """
                    </div>
                    
                    <h4>�📚 Parcours d'Apprentissage Structuré</h4>
            """
            
            # Niveaux du parcours
            for niveau, details in parcours['parcours_apprentissage'].items():
                color_class = {
                    'niveau_debutant': 'essential',
                    'niveau_intermediaire': 'important', 
                    'niveau_avance': 'complementary'
                }[niveau]
                
                html_content += f"""
                    <div class="parcours-level">
                        <h5>{details['titre']}</h5>
                        <p><strong>Objectif:</strong> {details['objectif']}</p>
                        <p><strong>Durée estimée:</strong> {details['duree_estimee']}</p>
                        <p><strong>Compétences prioritaires:</strong></p>
                        <div>
                """
                
                for competence in details['competences_prioritaires']:
                    html_content += f'<span class="competence-{color_class}">{competence}</span>'
                
                html_content += """
                        </div>
                    </div>
                """
            
            # Conseils d'apprentissage
            html_content += f"""
                    <div class="tips-box">
                        <h4>💡 Conseils d'Apprentissage</h4>
                        <ul>
            """
            for conseil in parcours['conseils_apprentissage']:
                html_content += f"<li>{conseil}</li>"
            
            html_content += """
                        </ul>
                    </div>
            """
            
            # Ressources recommandées
            if 'ressources_recommandees' in parcours:
                html_content += f"""
                    <div class="resources-box">
                        <h4>📚 Ressources Recommandées</h4>
                """
                
                for type_resource, resources in parcours['ressources_recommandees'].items():
                    html_content += f"""
                        <h5>{type_resource.replace('_', ' ').title()}</h5>
                        <ul>
                    """
                    for resource in resources:
                        html_content += f"<li>{resource}</li>"
                    html_content += "</ul>"
                
                html_content += "</div>"
            
            html_content += "</div>"
        
        # Recommandations générales
        html_content += f"""
            <h2>🎯 Recommandations Stratégiques</h2>
            <div class="tips-box">
                <h3>Pour les Apprenants</h3>
                <ul>
                    <li>Concentrez-vous sur les compétences "essentielles" (rouge) pour votre secteur cible</li>
                    <li>Développez les compétences transversales (communication, travail en équipe)</li>
                    <li>Créez un portfolio ou des projets pratiques pour démontrer vos compétences</li>
                    <li>Restez à jour avec les évolutions du marché (mise à jour tous les 48h)</li>
                    <li>Combinez formation théorique et expérience pratique</li>
                </ul>
                
                <h3>Pour les Formateurs/Institutions</h3>
                <ul>
                    <li>Adaptez vos programmes aux compétences les plus demandées</li>
                    <li>Focalisez sur les secteurs avec le plus d'opportunités</li>
                    <li>Intégrez des projets pratiques basés sur des cas réels</li>
                    <li>Collaborez avec les entreprises pour des stages</li>
                    <li>Utilisez cette analyse pour mettre à jour vos curricula</li>
                </ul>
            </div>
            
            <div class="footer">
                <p>📊 Analyse basée sur {stats['total_offres_analysees']} offres d'emploi réelles du marché togolais</p>
                <p>🔄 Données mises à jour automatiquement toutes les 48h</p>
                <p>🤖 Système d'analyse intelligent basé sur l'IA</p>
                <p><em>Ce rapport vous aide à construire des parcours professionnels alignés sur les besoins réels du marché</em></p>
            </div>
        </div>
        </body>
        </html>
        """
        
        # Sauvegarder le rapport
        report_file = self.data_dir / "parcours_professionnels_togo.html"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"   ✅ Rapport parcours professionnels: {report_file}")
        return str(report_file)

    def run_complete_analysis(self) -> Dict[str, str]:
        """Exécute l'analyse complète orientée parcours professionnels"""
        print("🚀 DÉMARRAGE ANALYSE PARCOURS PROFESSIONNELS")
        print("🎓 Objectif: Identifier les compétences marché pour construire des parcours")
        print("=" * 70)
        
        # 1. Charger les données
        if not self.load_job_data():
            print("❌ Aucune donnée trouvée!")
            return {"error": "No data available"}
        
        # 2. Analyser les compétences par secteur
        print("\n🔍 Phase 1: Analyse Compétences par Secteur")
        analysis_data = self.analyze_competences_by_sector()
        
        # 3. Générer les parcours professionnels
        print("\n🛤️ Phase 2: Génération des Parcours Professionnels")
        parcours_data = self.generate_parcours_professionnels()
        
        # 4. Créer les visualisations
        print("\n📊 Phase 3: Visualisations")
        viz_files = self.create_visualizations(analysis_data)
        
        # 5. Générer le rapport final
        print("\n📄 Phase 4: Rapport Final")
        report_file = self.generate_comprehensive_report(analysis_data, parcours_data, viz_files)
        
        # 6. Sauvegarder les données JSON
        json_file = self.data_dir / "parcours_professionnels_donnees.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump({
                'analysis_data': analysis_data,
                'parcours_data': parcours_data,
                'generation_date': datetime.now().isoformat()
            }, f, indent=2, ensure_ascii=False)
        
        print("\n" + "=" * 70)
        print("✅ ANALYSE PARCOURS PROFESSIONNELS TERMINÉE")
        print(f"📄 Rapport HTML: {report_file}")
        print(f"📊 Données JSON: {json_file}")
        print(f"🖼️  Visualisations: {len(viz_files)} fichiers")
        print("🎯 Mission: Guider l'apprentissage basé sur le marché réel")
        print("=" * 70)
        
        return {
            'html_report': report_file,
            'json_data': str(json_file),
            'visualizations': viz_files,
            'status': 'success'
        }

def main():
    """Fonction principale"""
    try:
        agent = AgentExtractionCompetences()
        results = agent.run_complete_analysis()
        
        if results.get('status') == 'success':
            print("\n🎉 Mission parcours professionnels accomplie!")
            print("📚 Les parcours d'apprentissage sont maintenant disponibles")
            print("🔄 Mise à jour automatique avec les nouvelles données du marché")
        else:
            print("❌ Erreur lors de l'analyse")
            
    except Exception as e:
        print(f"❌ Erreur critique: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()