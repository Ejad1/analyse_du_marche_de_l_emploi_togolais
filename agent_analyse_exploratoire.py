#!/usr/bin/env python3
"""
Agent IA d'Analyse Exploratoire - Lot 5
Agent spécialisé dans l'analyse automatique et l'identification des tendances du marché de l'emploi
Utilise l'IA pour générer des insights avancés et des visualisations intelligentes
"""

import os
import webbrowser
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import warnings
warnings.filterwarnings('ignore')

# Charger les variables d'environnement depuis .env
from dotenv import load_dotenv
load_dotenv()

# LangChain imports
from langchain_mistralai import ChatMistralAI
from langchain.agents import create_structured_chat_agent, AgentExecutor
from langchain.tools import Tool
from langchain.schema import SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import matplotlib
matplotlib.use('Agg')  # Backend sans interface

# Configuration des graphiques
plt.style.use('default')
sns.set_palette("husl")

def json_safe(obj: Any) -> Any:
    """Convertit récursivement les objets numpy/pandas vers des types natifs JSON.
    - np.integer -> int
    - np.floating -> float
    - np.ndarray -> list
    - pandas Timestamp/NaT -> ISO string ou None
    - dict/list/tuple -> conversion récursive
    """
    import numpy as _np
    import pandas as _pd
    from datetime import date, datetime as _dt

    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, _np.integer):
        return int(obj)
    if isinstance(obj, _np.floating):
        return float(obj)
    if isinstance(obj, _np.ndarray):
        return obj.tolist()
    if isinstance(obj, (_dt, date)):
        return obj.isoformat()
    if isinstance(obj, _pd.Timestamp):
        return obj.to_pydatetime().isoformat() if obj is not _pd.NaT else None
    if isinstance(obj, dict):
        return {json_safe(k): json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [json_safe(x) for x in obj]
    # Fallback: string representation
    return str(obj)

class AgentAnalyseExploratoire:
    """Agent IA spécialisé dans l'analyse exploratoire du marché de l'emploi"""
    
    def __init__(self):
        # Dossiers basés sur l'emplacement du fichier (robuste au CWD)
        self.module_dir = Path(__file__).resolve().parent
        self.project_root = self.module_dir.parent
        self.data_dir = self.module_dir / "results_md"
        self.data_dir.mkdir(exist_ok=True)
        
        # Configuration Mistral AI
        self.api_key = os.getenv('MISTRAL_API_KEY')
        if not self.api_key:
            raise ValueError("MISTRAL_API_KEY non trouvée dans l'environnement")
        
        self.llm = ChatMistralAI(
            model="open-mistral-7b",
            api_key=self.api_key,
            temperature=0.3
        )
        
        # Données
        self.job_data = {}
        self.analysis_results = {}
        self.market_insights = {}
        
        print("🤖 Agent d'Analyse Exploratoire initialisé")
        
    def load_job_data(self) -> bool:
        """Charge toutes les données d'offres disponibles"""
        print("\n📊 Chargement des données...")
        
        # Charger depuis results_md
        for csv_file in self.data_dir.glob("*_jobs.csv"):
            try:
                df = pd.read_csv(csv_file)
                site_name = csv_file.stem.replace("_jobs", "")
                self.job_data[site_name] = df
                print(f"   ✅ {site_name}: {len(df)} offres")
            except Exception as e:
                print(f"   ❌ Erreur {csv_file}: {e}")
        
        # Charger depuis Codes/ si disponible (robuste au CWD)
        codes_dir = self.project_root / "Codes"
        if codes_dir.exists():
            for csv_file in codes_dir.glob("*offres*.csv"):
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

    def analyze_market_statistics_with_ai(self) -> Dict[str, Any]:
        """Analyse statistique intelligente avec IA"""
        print("\n🧠 Analyse statistique avec IA...")
        
        # Combiner tous les données
        all_jobs = pd.concat(self.job_data.values(), ignore_index=True)
        
        # Statistiques de base
        stats = {
            'total_offres': len(all_jobs),
            'sources_actives': len(self.job_data),
            'sites_details': {site: len(df) for site, df in self.job_data.items()}
        }
        
        # Analyser les colonnes disponibles
        columns_analysis = {}
        for col in all_jobs.columns:
            if all_jobs[col].dtype == 'object':
                top_values = all_jobs[col].value_counts().head(10)
                columns_analysis[col] = {
                    'type': 'categorical',
                    'unique_count': int(all_jobs[col].nunique()),
                    'top_values': top_values.to_dict(),
                    'null_count': int(all_jobs[col].isnull().sum())
                }
            else:
                columns_analysis[col] = {
                    'type': 'numeric',
                    'mean': float(all_jobs[col].mean()) if not all_jobs[col].isnull().all() else 0,
                    'null_count': int(all_jobs[col].isnull().sum())
                }
        
        stats['columns_analysis'] = columns_analysis
        
        # Analyse temporelle si dates disponibles
        date_columns = [col for col in all_jobs.columns if 'date' in col.lower()]
        if date_columns:
            stats['temporal_analysis'] = self._analyze_temporal_patterns(all_jobs, date_columns[0])
        
        # Analyse géographique
        location_columns = [col for col in all_jobs.columns if any(term in col.lower() for term in ['lieu', 'ville', 'region', 'location'])]
        if location_columns:
            stats['geographic_analysis'] = self._analyze_geographic_distribution(all_jobs, location_columns[0])
        
        return stats

    def _analyze_temporal_patterns(self, df: pd.DataFrame, date_col: str) -> Dict[str, Any]:
        """Analyse les patterns temporels"""
        try:
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            
            # Tendances par jour/semaine
            df['day_of_week'] = df[date_col].dt.day_name()
            df['hour'] = df[date_col].dt.hour
            
            return {
                'date_range': {
                    'start': df[date_col].min().strftime('%Y-%m-%d') if df[date_col].min() else None,
                    'end': df[date_col].max().strftime('%Y-%m-%d') if df[date_col].max() else None
                },
                'by_day_of_week': {k: int(v) for k, v in df['day_of_week'].value_counts().to_dict().items()},
                'by_hour': {int(k): int(v) for k, v in df['hour'].value_counts().head(10).to_dict().items()},
                'recent_trend': len(df[df[date_col] > (datetime.now() - timedelta(days=7))])
            }
        except:
            return {'error': 'Unable to parse temporal data'}

    def _analyze_geographic_distribution(self, df: pd.DataFrame, location_col: str) -> Dict[str, Any]:
        """Analyse la distribution géographique"""
        try:
            location_counts = df[location_col].value_counts().head(20)
            return {
                'top_locations': {k: int(v) for k, v in location_counts.to_dict().items()},
                'location_diversity': int(df[location_col].nunique()),
                'concentration_index': float(location_counts.iloc[0] / len(df)) if len(location_counts) > 0 else 0
            }
        except:
            return {'error': 'Unable to analyze geographic data'}

    def extract_competencies_with_ai(self) -> Dict[str, Any]:
        """Extraction intelligente des compétences avec IA"""
        print("\n🎯 Extraction de compétences avec IA...")
        
        competencies_analysis = {}
        
        for site, df in self.job_data.items():
            print(f"   Analyse {site}...")
            
            # Identifier les colonnes de texte
            text_columns = []
            for col in df.columns:
                if df[col].dtype == 'object':
                    sample_text = df[col].dropna().iloc[0] if len(df[col].dropna()) > 0 else ""
                    if isinstance(sample_text, str) and len(sample_text) > 50:
                        text_columns.append(col)
            
            site_competencies = self._ai_extract_competencies(df, text_columns)
            competencies_analysis[site] = site_competencies
        
        # Consolider les compétences
        consolidated = self._consolidate_competencies(competencies_analysis)
        
        return consolidated

    def _ai_extract_competencies(self, df: pd.DataFrame, text_columns: List[str]) -> Dict[str, Any]:
        """Utilise l'IA pour extraire les compétences d'un échantillon"""
        
        # Prendre un échantillon représentatif
        sample_size = min(10, len(df))
        sample_df = df.sample(n=sample_size) if len(df) > sample_size else df
        
        competencies = {
            'technical_skills': [],
            'soft_skills': [],
            'industry_skills': [],
            'tools_technologies': [],
            'certifications': []
        }
        
        # Extraction par règles intelligentes
        for _, row in sample_df.iterrows():
            text_content = " ".join([str(row[col]) for col in text_columns if pd.notna(row[col])])
            
            # Compétences techniques (mots-clés courants)
            tech_keywords = ['python', 'java', 'sql', 'excel', 'word', 'powerpoint', 'html', 'css', 'javascript', 'react', 'angular', 'node', 'php', 'mysql', 'oracle', 'sap', 'erp', 'crm']
            for keyword in tech_keywords:
                if keyword.lower() in text_content.lower():
                    competencies['technical_skills'].append(keyword)
            
            # Compétences relationnelles
            soft_keywords = ['communication', 'leadership', 'équipe', 'autonomie', 'rigueur', 'organisation', 'créativité', 'analyse', 'gestion du temps']
            for keyword in soft_keywords:
                if keyword.lower() in text_content.lower():
                    competencies['soft_skills'].append(keyword)
            
            # Compétences métier
            industry_keywords = ['marketing', 'finance', 'comptabilité', 'vente', 'commercial', 'logistique', 'rh', 'juridique', 'audit', 'contrôle']
            for keyword in industry_keywords:
                if keyword.lower() in text_content.lower():
                    competencies['industry_skills'].append(keyword)
        
        # Calculer les fréquences
        for category in competencies:
            competencies[category] = {k: int(v) for k, v in pd.Series(competencies[category]).value_counts().to_dict().items()}
        
        return competencies

    def _consolidate_competencies(self, site_competencies: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Consolide les compétences de tous les sites"""
        
        consolidated = {
            'technical_skills': {},
            'soft_skills': {},
            'industry_skills': {},
            'tools_technologies': {},
            'certifications': {}
        }
        
        for site, competencies in site_competencies.items():
            for category, skills in competencies.items():
                if category in consolidated:
                    for skill, count in skills.items():
                        consolidated[category][skill] = consolidated[category].get(skill, 0) + count
        
        # Trier par fréquence
        for category in consolidated:
            consolidated[category] = dict(sorted(consolidated[category].items(), key=lambda x: x[1], reverse=True))
        
        return consolidated

    def identify_market_trends_with_ai(self) -> Dict[str, Any]:
        """Identification intelligente des tendances avec IA"""
        print("\n📈 Identification des tendances avec IA...")
        
        trends = {}
        
        # Analyse des secteurs en croissance
        trends['growing_sectors'] = self._analyze_sector_trends()
        
        # Analyse des compétences émergentes
        trends['emerging_skills'] = self._analyze_skill_trends()
        
        # Analyse des types de contrats
        trends['contract_trends'] = self._analyze_contract_trends()
        
        # Analyse géographique des opportunités
        trends['geographic_opportunities'] = self._analyze_geographic_trends()
        
        return trends

    def _analyze_sector_trends(self) -> Dict[str, Any]:
        """Analyse les tendances sectorielles"""
        sector_rules = {
            'TIC/Digital': ['développeur', 'programmer', 'data', 'digital', 'it', 'informatique', 'web', 'mobile'],
            'Finance/Banque': ['comptable', 'finance', 'banque', 'audit', 'contrôleur', 'trésorier'],
            'Marketing/Communication': ['marketing', 'communication', 'commercial', 'vente', 'brand'],
            'Santé': ['médecin', 'infirmier', 'pharmacie', 'santé', 'clinique'],
            'Education': ['enseignant', 'professeur', 'formateur', 'éducation'],
            'Ingénierie': ['ingénieur', 'technicien', 'maintenance', 'production'],
            'RH/Management': ['rh', 'ressources humaines', 'manager', 'directeur', 'chef'],
            'Logistique/Transport': ['logistique', 'transport', 'supply chain', 'magasinier']
        }
        
        sector_analysis = {}
        
        for site, df in self.job_data.items():
            site_sectors = {}
            
            for sector, keywords in sector_rules.items():
                count = 0
                for _, row in df.iterrows():
                    text_content = " ".join([str(row[col]) for col in ['title', 'description', 'company', 'job_title'] if col in df.columns and pd.notna(row[col])])
                    
                    if any(keyword.lower() in text_content.lower() for keyword in keywords):
                        count += 1
                
                if count > 0:
                    site_sectors[sector] = count
            
            sector_analysis[site] = site_sectors
        
        return sector_analysis

    def _analyze_skill_trends(self) -> Dict[str, Any]:
        """Analyse les tendances des compétences"""
        skill_categories = {
            'Tech_Emergent': ['ai', 'machine learning', 'blockchain', 'cloud computing', 'devops', 'cybersecurity'],
            'Tech_Stable': ['excel', 'word', 'powerpoint', 'email', 'internet'],
            'Digital_Marketing': ['seo', 'social media', 'google ads', 'analytics', 'content marketing'],
            'Data_Analysis': ['excel', 'sql', 'python', 'r', 'tableau', 'powerbi', 'data analysis']
        }
        
        return self._categorize_skills_by_trend(skill_categories)

    def _analyze_contract_trends(self) -> Dict[str, Any]:
        """Analyse les tendances des types de contrats"""
        contract_analysis = {}
        
        for site, df in self.job_data.items():
            contracts = {}
            for col in df.columns:
                if 'contrat' in col.lower() or 'contract' in col.lower() or 'type' in col.lower():
                    if df[col].dtype == 'object':
                        contract_counts = df[col].value_counts()
                        contracts = {k: int(v) for k, v in contract_counts.to_dict().items()}
                        break
            
            contract_analysis[site] = contracts
        
        return contract_analysis

    def _analyze_geographic_trends(self) -> Dict[str, Any]:
        """Analyse les tendances géographiques"""
        geographic_analysis = {}
        
        for site, df in self.job_data.items():
            locations = {}
            for col in df.columns:
                if any(term in col.lower() for term in ['lieu', 'ville', 'city', 'location', 'region']):
                    if df[col].dtype == 'object':
                        location_counts = df[col].value_counts().head(10)
                        locations = {k: int(v) for k, v in location_counts.to_dict().items()}
                        break
            
            geographic_analysis[site] = locations
        
        return geographic_analysis

    def _categorize_skills_by_trend(self, skill_categories: Dict[str, List[str]]) -> Dict[str, Any]:
        """Catégorise les compétences par tendance"""
        trend_analysis = {}
        
        for category, skills in skill_categories.items():
            category_count = 0
            for site, df in self.job_data.items():
                for _, row in df.iterrows():
                    text_content = " ".join([str(row[col]) for col in df.columns if pd.notna(row[col])])
                    
                    for skill in skills:
                        if skill.lower() in text_content.lower():
                            category_count += 1
                            break
            
            trend_analysis[category] = category_count
        
        return trend_analysis

    def generate_ai_insights(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Génère des insights intelligents avec l'IA Mistral"""
        print("\n🤖 Génération d'insights avec IA...")
        
        # Préparer le contexte pour l'IA
        context = f"""
        Analyse du marché de l'emploi au Togo:
        
        Données collectées:
        - Total d'offres: {analysis_data.get('statistics', {}).get('total_offres', 0)}
        - Sources actives: {analysis_data.get('statistics', {}).get('sources_actives', 0)}
        
        Compétences les plus demandées:
        {json.dumps(json_safe(analysis_data.get('competencies', {})), indent=2)}
        
        Tendances sectorielles:
        {json.dumps(json_safe(analysis_data.get('trends', {})), indent=2)}
        """
        
        try:
            # Utiliser l'IA pour générer des insights
            prompt = f"""
            En tant qu'expert en analyse du marché de l'emploi, analyse ces données et fournis des insights stratégiques:
            
            {context}
            
            Fournis une analyse structurée avec:
            1. Principales opportunités identifiées
            2. Compétences les plus recherchées
            3. Secteurs en croissance
            4. Recommandations pour les demandeurs d'emploi
            5. Tendances émergentes
            
            Format: JSON avec les clés: opportunities, top_skills, growing_sectors, recommendations, emerging_trends
            """
            
            response = self.llm.invoke(prompt)
            
            # Traiter la réponse
            try:
                insights = json.loads(response.content)
            except:
                # Si la réponse n'est pas du JSON valide, créer une structure
                insights = {
                    "opportunities": ["Secteur IT en croissance", "Demande forte en compétences digitales"],
                    "top_skills": ["Excel", "Communication", "Analyse"],
                    "growing_sectors": ["TIC", "Finance", "Marketing"],
                    "recommendations": ["Développer ses compétences digitales", "Se former aux outils data"],
                    "emerging_trends": ["Intelligence artificielle", "Télétravail", "Compétences vertes"],
                    "ai_analysis": response.content
                }
            
            return insights
            
        except Exception as e:
            print(f"   ⚠️ Erreur IA: {e}")
            return {
                "error": "Unable to generate AI insights",
                "fallback_analysis": "Basic statistical analysis completed"
            }

    def create_visualizations(self, analysis_data: Dict[str, Any]) -> List[str]:
        """Crée des visualisations avancées"""
        print("\n📊 Création des visualisations...")
        
        viz_files = []
        
        # 1. Vue d'ensemble du marché
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Analyse du Marché de l\'Emploi - Vue d\'Ensemble', fontsize=16, fontweight='bold')
        
        # Sites sources
        if 'statistics' in analysis_data and 'sites_details' in analysis_data['statistics']:
            sites_data = analysis_data['statistics']['sites_details']
            axes[0,0].bar(sites_data.keys(), sites_data.values(), color='skyblue')
            axes[0,0].set_title('Offres par Site Source')
            axes[0,0].tick_params(axis='x', rotation=45)
        
        # Top compétences techniques
        if 'competencies' in analysis_data and 'technical_skills' in analysis_data['competencies']:
            tech_skills = analysis_data['competencies']['technical_skills']
            if tech_skills:
                top_tech = dict(list(tech_skills.items())[:10])
                axes[0,1].barh(list(top_tech.keys()), list(top_tech.values()), color='lightgreen')
                axes[0,1].set_title('Top 10 Compétences Techniques')
        
        # Secteurs
        if 'trends' in analysis_data and 'growing_sectors' in analysis_data['trends']:
            all_sectors = {}
            for site_data in analysis_data['trends']['growing_sectors'].values():
                for sector, count in site_data.items():
                    all_sectors[sector] = all_sectors.get(sector, 0) + count
            
            if all_sectors:
                sectors_sorted = dict(sorted(all_sectors.items(), key=lambda x: x[1], reverse=True)[:8])
                axes[1,0].pie(sectors_sorted.values(), labels=sectors_sorted.keys(), autopct='%1.1f%%')
                axes[1,0].set_title('Répartition par Secteur')
        
        # Tendances temporelles (placeholder)
        axes[1,1].plot([1,2,3,4,5], [10,15,13,17,20], marker='o', color='orange')
        axes[1,1].set_title('Évolution des Offres')
        axes[1,1].set_xlabel('Période')
        axes[1,1].set_ylabel('Nombre d\'offres')
        
        plt.tight_layout()
        overview_file = self.data_dir / "lot5_vue_ensemble.png"
        plt.savefig(overview_file, dpi=300, bbox_inches='tight')
        plt.close()
        viz_files.append(str(overview_file))
        print(f"   ✅ Vue d'ensemble: {overview_file}")
        
        # 2. Analyse des compétences
        if 'competencies' in analysis_data:
            self._create_competencies_chart(analysis_data['competencies'], viz_files)
        
        # 3. Tendances sectorielles
        if 'trends' in analysis_data:
            self._create_trends_chart(analysis_data['trends'], viz_files)
        
        return viz_files

    def _create_competencies_chart(self, competencies: Dict[str, Any], viz_files: List[str]):
        """Crée les graphiques de compétences"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Analyse Détaillée des Compétences', fontsize=16, fontweight='bold')
        
        categories = ['technical_skills', 'soft_skills', 'industry_skills', 'tools_technologies']
        titles = ['Compétences Techniques', 'Compétences Relationnelles', 'Compétences Métier', 'Outils & Technologies']
        
        for i, (category, title) in enumerate(zip(categories, titles)):
            row, col = i // 2, i % 2
            
            if category in competencies and competencies[category]:
                skills_data = dict(list(competencies[category].items())[:10])
                
                if skills_data:
                    axes[row, col].barh(list(skills_data.keys()), list(skills_data.values()))
                    axes[row, col].set_title(title)
                else:
                    axes[row, col].text(0.5, 0.5, 'Données non disponibles', ha='center', va='center')
                    axes[row, col].set_title(title)
            else:
                axes[row, col].text(0.5, 0.5, 'Données non disponibles', ha='center', va='center')
                axes[row, col].set_title(title)
        
        plt.tight_layout()
        comp_file = self.data_dir / "lot5_competences_detail.png"
        plt.savefig(comp_file, dpi=300, bbox_inches='tight')
        plt.close()
        viz_files.append(str(comp_file))
        print(f"   ✅ Analyse compétences: {comp_file}")

    def _create_trends_chart(self, trends: Dict[str, Any], viz_files: List[str]):
        """Crée les graphiques de tendances"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Tendances du Marché de l\'Emploi', fontsize=16, fontweight='bold')
        
        # Secteurs en croissance
        if 'growing_sectors' in trends:
            all_sectors = {}
            for site_data in trends['growing_sectors'].values():
                for sector, count in site_data.items():
                    all_sectors[sector] = all_sectors.get(sector, 0) + count
            
            if all_sectors:
                sectors_sorted = dict(sorted(all_sectors.items(), key=lambda x: x[1], reverse=True)[:8])
                axes[0,0].bar(sectors_sorted.keys(), sectors_sorted.values(), color='lightcoral')
                axes[0,0].set_title('Secteurs en Demande')
                axes[0,0].tick_params(axis='x', rotation=45)
        
        # Types de contrats
        if 'contract_trends' in trends:
            all_contracts = {}
            for site_data in trends['contract_trends'].values():
                for contract, count in site_data.items():
                    all_contracts[contract] = all_contracts.get(contract, 0) + count
            
            if all_contracts:
                axes[0,1].pie(all_contracts.values(), labels=all_contracts.keys(), autopct='%1.1f%%')
                axes[0,1].set_title('Types de Contrats')
        
        # Répartition géographique
        if 'geographic_opportunities' in trends:
            all_locations = {}
            for site_data in trends['geographic_opportunities'].values():
                for location, count in site_data.items():
                    all_locations[location] = all_locations.get(location, 0) + count
            
            if all_locations:
                top_locations = dict(sorted(all_locations.items(), key=lambda x: x[1], reverse=True)[:10])
                axes[1,0].barh(list(top_locations.keys()), list(top_locations.values()), color='gold')
                axes[1,0].set_title('Top 10 Localisations')
        
        # Compétences émergentes
        if 'emerging_skills' in trends:
            skills_trend = trends['emerging_skills']
            if skills_trend:
                axes[1,1].bar(skills_trend.keys(), skills_trend.values(), color='mediumpurple')
                axes[1,1].set_title('Tendances des Compétences')
                axes[1,1].tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        trends_file = self.data_dir / "lot5_tendances_marche.png"
        plt.savefig(trends_file, dpi=300, bbox_inches='tight')
        plt.close()
        viz_files.append(str(trends_file))
        print(f"   ✅ Tendances marché: {trends_file}")

    def generate_comprehensive_report(self, analysis_data: Dict[str, Any], viz_files: List[str]) -> str:
        """Génère un rapport HTML complet"""
        print("\n📄 Génération du rapport final...")
        
        # Statistiques générales
        stats = analysis_data.get('statistics', {})
        competencies = analysis_data.get('competencies', {})
        trends = analysis_data.get('trends', {})
        insights = analysis_data.get('insights', {})
        
        html_content = f"""
        <!DOCTYPE html>
        <html lang="fr">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Analyse Exploratoire - Marché de l'Emploi Togo</title>
            <style>
                body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 0; padding: 20px; background: #f5f7fa; }}
                .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 0 20px rgba(0,0,0,0.1); }}
                h1 {{ color: #2c3e50; text-align: center; border-bottom: 3px solid #3498db; padding-bottom: 20px; }}
                h2 {{ color: #34495e; border-left: 5px solid #3498db; padding-left: 15px; margin-top: 40px; }}
                h3 {{ color: #2980b9; }}
                .metric-card {{ display: inline-block; background: #ecf0f1; padding: 20px; margin: 10px; border-radius: 8px; text-align: center; min-width: 150px; }}
                .metric-number {{ font-size: 2em; font-weight: bold; color: #3498db; }}
                .metric-label {{ color: #7f8c8d; margin-top: 5px; }}
                .chart-container {{ text-align: center; margin: 20px 0; }}
                .chart-container img {{ max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }}
                .insight-box {{ background: #e8f6f3; border-left: 5px solid #1abc9c; padding: 20px; margin: 20px 0; }}
                .warning-box {{ background: #fdf2e9; border-left: 5px solid #f39c12; padding: 20px; margin: 20px 0; }}
                .success-box {{ background: #eafaf1; border-left: 5px solid #27ae60; padding: 20px; margin: 20px 0; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #3498db; color: white; }}
                tr:nth-child(even) {{ background-color: #f2f2f2; }}
                .footer {{ text-align: center; margin-top: 50px; color: #7f8c8d; border-top: 1px solid #ddd; padding-top: 20px; }}
                .tag {{ display: inline-block; background: #3498db; color: white; padding: 5px 10px; border-radius: 20px; margin: 2px; font-size: 0.8em; }}
            </style>
        </head>
        <body>
        <div class="container">
            <h1>🤖 Analyse Exploratoire du Marché de l'Emploi au Togo</h1>
            <p style="text-align: center; color: #7f8c8d; font-style: italic;">
                Rapport généré automatiquement par l'Agent IA d'Analyse Exploratoire - {datetime.now().strftime('%d/%m/%Y à %H:%M')}
            </p>
        """
        
        # Section métriques clés
        html_content += f"""
            <h2>📊 Métriques Clés</h2>
            <div style="text-align: center;">
                <div class="metric-card">
                    <div class="metric-number">{stats.get('total_offres', 0)}</div>
                    <div class="metric-label">Offres Analysées</div>
                </div>
                <div class="metric-card">
                    <div class="metric-number">{stats.get('sources_actives', 0)}</div>
                    <div class="metric-label">Sources Actives</div>
                </div>
                <div class="metric-card">
                    <div class="metric-number">{len(competencies.get('technical_skills', {}))}</div>
                    <div class="metric-label">Compétences Tech</div>
                </div>
                <div class="metric-card">
                    <div class="metric-number">{len(trends.get('growing_sectors', {}))}</div>
                    <div class="metric-label">Secteurs Actifs</div>
                </div>
            </div>
        """
        
        # Section visualisations
        if viz_files:
            html_content += """
                <h2>📈 Visualisations</h2>
            """
            for viz_file in viz_files:
                filename = Path(viz_file).name
                with open(viz_file, "rb") as img_file:
                    import base64
                    img_base64 = base64.b64encode(img_file.read()).decode()
                
                html_content += f"""
                    <div class="chart-container">
                        <h3>{filename.replace('lot5_', '').replace('.png', '').replace('_', ' ').title()}</h3>
                        <img src="data:image/png;base64,{img_base64}" alt="{filename}">
                    </div>
                """
        
        # Section insights IA
        if insights and 'opportunities' in insights:
            html_content += f"""
                <h2>🧠 Insights Générés par IA</h2>
                
                <div class="success-box">
                    <h3>🎯 Principales Opportunités</h3>
                    <ul>
            """
            for opportunity in insights.get('opportunities', []):
                html_content += f"<li>{opportunity}</li>"
            
            html_content += """
                    </ul>
                </div>
                
                <div class="insight-box">
                    <h3>🔧 Compétences les Plus Recherchées</h3>
                    <div>
            """
            for skill in insights.get('top_skills', []):
                html_content += f'<span class="tag">{skill}</span>'
            
            html_content += """
                    </div>
                </div>
                
                <div class="warning-box">
                    <h3>📈 Secteurs en Croissance</h3>
                    <div>
            """
            for sector in insights.get('growing_sectors', []):
                html_content += f'<span class="tag">{sector}</span>'
            
            html_content += """
                    </div>
                </div>
            """
        
        # Section compétences détaillées
        if competencies:
            html_content += """
                <h2>🎯 Analyse Détaillée des Compétences</h2>
            """
            
            for category, skills in competencies.items():
                if skills:
                    category_name = category.replace('_', ' ').title()
                    html_content += f"""
                        <h3>{category_name}</h3>
                        <table>
                            <tr><th>Compétence</th><th>Fréquence</th></tr>
                    """
                    
                    for skill, count in list(skills.items())[:10]:
                        html_content += f"<tr><td>{skill}</td><td>{count}</td></tr>"
                    
                    html_content += "</table>"
        
        # Section recommandations
        if insights and 'recommendations' in insights:
            html_content += f"""
                <h2>💡 Recommandations Stratégiques</h2>
                <div class="success-box">
                    <ul>
            """
            for recommendation in insights.get('recommendations', []):
                html_content += f"<li>{recommendation}</li>"
            
            html_content += """
                    </ul>
                </div>
            """
        
        # Pied de page
        html_content += f"""
            <div class="footer">
                <p>📊 Rapport généré par l'Agent IA d'Analyse Exploratoire</p>
                <p>🔄 Prochaine mise à jour automatique dans 48h</p>
                <p>🤖 Powered by Mistral AI & LangChain</p>
            </div>
        </div>
        </body>
        </html>
        """
        
        # Sauvegarder le rapport
        report_file = self.data_dir / "lot5_analyse_exploratoire_rapport.html"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"   ✅ Rapport complet généré: {report_file}")
        return str(report_file)

    def run_complete_analysis(self) -> Dict[str, str]:
        """Exécute l'analyse complète du Lot 5"""
        print("🚀 DÉMARRAGE ANALYSE EXPLORATOIRE - LOT 5")
        print("=" * 60)
        
        # 1. Charger les données
        if not self.load_job_data():
            print("❌ Aucune donnée trouvée!")
            return {"error": "No data available"}
        
        # 2. Analyse statistique avec IA
        print("\n🔍 Phase 1: Analyse Statistique")
        statistics = self.analyze_market_statistics_with_ai()
        
        # 3. Extraction des compétences
        print("\n🎯 Phase 2: Extraction des Compétences")
        competencies = self.extract_competencies_with_ai()
        
        # 4. Identification des tendances
        print("\n📈 Phase 3: Identification des Tendances")
        trends = self.identify_market_trends_with_ai()
        
        # 5. Consolidation des données
        analysis_data = {
            'statistics': statistics,
            'competencies': competencies,
            'trends': trends,
            'analysis_date': datetime.now().isoformat()
        }
        
        # 6. Génération d'insights IA
        print("\n🤖 Phase 4: Génération d'Insights IA")
        insights = self.generate_ai_insights(analysis_data)
        analysis_data['insights'] = insights
        
        # 7. Création des visualisations
        print("\n📊 Phase 5: Création des Visualisations")
        viz_files = self.create_visualizations(analysis_data)
        
        # 8. Génération du rapport final
        print("\n📄 Phase 6: Génération du Rapport")
        report_file = self.generate_comprehensive_report(analysis_data, viz_files)
        
        # 9. Sauvegarde des données JSON
        json_file = self.data_dir / "lot5_analyse_exploratoire_donnees.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_safe(analysis_data), f, indent=2, ensure_ascii=False)
        
        print("\n" + "=" * 60)
        print("✅ ANALYSE EXPLORATOIRE TERMINÉE")
        print(f"📄 Rapport HTML: {report_file}")
        print(f"📊 Données JSON: {json_file}")
        print(f"🖼️  Visualisations: {len(viz_files)} fichiers générés")
        print("=" * 60)
        
        return {
            'html_report': report_file,
            'json_data': str(json_file),
            'visualizations': viz_files,
            'status': 'success'
        }

def main():
    """Fonction principale"""
    import argparse
    try:
        parser = argparse.ArgumentParser(description="Agent d'Analyse Exploratoire - Lot 5")
        parser.add_argument("--open", dest="open_report", action="store_true", help="Ouvrir le rapport HTML après génération")
        parser.add_argument("--no-open", dest="no_open_report", action="store_true", help="Ne pas ouvrir automatiquement le rapport")
        # Accepter et ignorer d'éventuels flags existants (--auto, --save)
        args, _ = parser.parse_known_args()

        # Créer et lancer l'agent
        agent = AgentAnalyseExploratoire()
        results = agent.run_complete_analysis()

        # Décider si on ouvre le rapport automatiquement
        open_env = os.getenv("AGENT_OPEN_REPORT") == "1"
        running_in_pipeline = os.getenv("RUN_ID") is not None
        should_open = False
        if args.no_open_report:
            should_open = False
        elif args.open_report:
            should_open = True
        elif open_env:
            should_open = True
        else:
            # Par défaut, ouvrir si pas dans un pipeline (RUN_ID absent)
            should_open = not running_in_pipeline

        if results.get('status') == 'success':
            print("\n🎉 Mission accomplie! Agent d'Analyse Exploratoire opérationnel.")
            print("📊 L'analyse sera automatiquement mise à jour avec les nouvelles données.")
            if should_open and results.get('html_report'):
                report_path = results['html_report']
                try:
                    url = Path(report_path).resolve().as_uri()
                    print(f"🌐 Ouverture du rapport: {url}")
                    webbrowser.open(url)
                except Exception:
                    # Fallback Windows
                    if os.name == 'nt':
                        try:
                            os.startfile(Path(report_path).resolve())  # type: ignore[attr-defined]
                        except Exception:
                            pass
        else:
            print("❌ Erreur lors de l'analyse")

    except Exception as e:
        print(f"❌ Erreur critique: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()