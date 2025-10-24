#!/usr/bin/env python3
"""
Agent Principal Intégré - Collecte + Analyse
Orchestre la collecte des données ET l'analyse exploratoire automatiquement
"""

import subprocess
import sys
from pathlib import Path
from datetime import datetime
import json

class AgentPrincipal:
    """Agent principal qui coordonne collecte et analyse"""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent
        print("🤖 Agent Principal Intégré initialisé")
        
    def run_data_collection(self) -> bool:
        """Lance la collecte de données"""
        print("\n🕷️ PHASE 1: COLLECTE DES DONNÉES")
        print("=" * 50)
        
        try:
            # Lancer l'agent de collecte
            result = subprocess.run([
                sys.executable, "agent_langchain_togo.py"
            ], cwd=self.base_dir, capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ Collecte des données terminée avec succès")
                return True
            else:
                print(f"❌ Erreur lors de la collecte: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"❌ Erreur collecte: {e}")
            return False
    
    def run_exploratory_analysis(self) -> bool:
        """Lance l'analyse exploratoire"""
        print("\n📊 PHASE 2: ANALYSE EXPLORATOIRE")
        print("=" * 50)
        
        try:
            # Lancer l'agent d'analyse
            result = subprocess.run([
                sys.executable, "agent_analyse_exploratoire.py"
            ], cwd=self.base_dir, capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ Analyse exploratoire terminée avec succès")
                return True
            else:
                print(f"❌ Erreur lors de l'analyse: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"❌ Erreur analyse: {e}")
            return False
    
    def generate_integrated_report(self) -> str:
        """Génère un rapport intégré combinant collecte et analyse"""
        print("\n📄 PHASE 3: RAPPORT INTÉGRÉ")
        print("=" * 50)
        
        results_dir = self.base_dir / "results_md"
        
        # Charger les résultats de collecte
        collection_data = {}
        for csv_file in results_dir.glob("*_jobs.csv"):
            try:
                import pandas as pd
                df = pd.read_csv(csv_file)
                site_name = csv_file.stem.replace("_jobs", "")
                collection_data[site_name] = len(df)
            except:
                pass
        
        # Charger les résultats d'analyse
        analysis_file = results_dir / "lot5_analyse_exploratoire_donnees.json"
        analysis_data = {}
        if analysis_file.exists():
            try:
                with open(analysis_file, 'r', encoding='utf-8') as f:
                    analysis_data = json.load(f)
            except:
                pass
        
        # Générer le rapport intégré
        html_content = f"""
        <!DOCTYPE html>
        <html lang="fr">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Rapport Intégré - Agent IA Togo Jobs</title>
            <style>
                body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 0; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }}
                .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 15px; box-shadow: 0 0 30px rgba(0,0,0,0.2); }}
                h1 {{ color: #2c3e50; text-align: center; border-bottom: 4px solid #3498db; padding-bottom: 20px; margin-bottom: 30px; }}
                .phase-section {{ background: #f8f9fa; padding: 25px; margin: 20px 0; border-radius: 10px; border-left: 5px solid #3498db; }}
                .phase-title {{ color: #2980b9; font-size: 1.4em; margin-bottom: 15px; }}
                .metric-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }}
                .metric-card {{ background: linear-gradient(135deg, #3498db, #2980b9); color: white; padding: 20px; border-radius: 10px; text-align: center; }}
                .metric-number {{ font-size: 2.5em; font-weight: bold; }}
                .metric-label {{ margin-top: 10px; opacity: 0.9; }}
                .status-success {{ color: #27ae60; font-weight: bold; }}
                .status-error {{ color: #e74c3c; font-weight: bold; }}
                .timestamp {{ text-align: center; color: #7f8c8d; font-style: italic; margin: 20px 0; }}
                .links-section {{ background: #ecf0f1; padding: 20px; border-radius: 10px; margin: 20px 0; }}
                .link-button {{ display: inline-block; background: #3498db; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; margin: 5px; }}
                .link-button:hover {{ background: #2980b9; }}
            </style>
        </head>
        <body>
        <div class="container">
            <h1>🚀 Rapport Intégré - Agent IA Togo Jobs</h1>
            <div class="timestamp">
                Exécution complète du {datetime.now().strftime('%d/%m/%Y à %H:%M:%S')}
            </div>
        
            <div class="phase-section">
                <div class="phase-title">🕷️ Phase 1: Collecte des Données</div>
        """
        
        if collection_data:
            total_jobs = sum(collection_data.values())
            html_content += f"""
                <div class="status-success">✅ Collecte réussie</div>
                <div class="metric-grid">
                    <div class="metric-card">
                        <div class="metric-number">{total_jobs}</div>
                        <div class="metric-label">Offres Collectées</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-number">{len(collection_data)}</div>
                        <div class="metric-label">Sites Scrapés</div>
                    </div>
                </div>
                <h4>Détail par site:</h4>
                <ul>
            """
            for site, count in collection_data.items():
                html_content += f"<li><strong>{site}</strong>: {count} offres</li>"
            html_content += "</ul>"
        else:
            html_content += '<div class="status-error">❌ Aucune donnée collectée</div>'
        
        html_content += """
            </div>
            
            <div class="phase-section">
                <div class="phase-title">📊 Phase 2: Analyse Exploratoire</div>
        """
        
        if analysis_data:
            html_content += f"""
                <div class="status-success">✅ Analyse réussie</div>
                <div class="metric-grid">
                    <div class="metric-card">
                        <div class="metric-number">{len(analysis_data.get('competencies', {}).get('technical_skills', {}))}</div>
                        <div class="metric-label">Compétences Tech</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-number">{len(analysis_data.get('trends', {}).get('growing_sectors', {}))}</div>
                        <div class="metric-label">Secteurs Analysés</div>
                    </div>
                </div>
            """
            
            # Insights IA
            if 'insights' in analysis_data and analysis_data['insights']:
                insights = analysis_data['insights']
                html_content += """
                    <h4>🧠 Insights Clés:</h4>
                    <ul>
                """
                for opportunity in insights.get('opportunities', [])[:3]:
                    html_content += f"<li>{opportunity}</li>"
                html_content += "</ul>"
        else:
            html_content += '<div class="status-error">❌ Analyse non disponible</div>'
        
        html_content += """
            </div>
            
            <div class="links-section">
                <h3>📋 Accès aux Rapports Détaillés</h3>
                <a href="lot5_analyse_exploratoire_rapport.html" class="link-button">📊 Rapport Analyse Complète</a>
                <a href="rapport_agent_complet.html" class="link-button">🤖 Rapport Agent Collecte</a>
                <a href="../dashboard_web.py" class="link-button">🌐 Dashboard Interactif</a>
            </div>
            
            <div class="timestamp">
                🔄 Prochaine exécution automatique dans 48h<br>
                🤖 Système entièrement automatisé et intelligent
            </div>
        </div>
        </body>
        </html>
        """
        
        # Sauvegarder le rapport intégré
        report_file = results_dir / "rapport_integre_complet.html"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"✅ Rapport intégré généré: {report_file}")
        return str(report_file)
    
    def run_complete_pipeline(self) -> bool:
        """Lance le pipeline complet collecte + analyse"""
        print("🚀 DÉMARRAGE PIPELINE COMPLET")
        print("=" * 60)
        
        # Phase 1: Collecte
        collection_success = self.run_data_collection()
        
        # Phase 2: Analyse (même si collecte échoue, on peut analyser les données existantes)
        analysis_success = self.run_exploratory_analysis()
        
        # Phase 3: Rapport intégré
        report_file = self.generate_integrated_report()
        
        print("\n" + "=" * 60)
        if collection_success and analysis_success:
            print("✅ PIPELINE COMPLET RÉUSSI")
            print(f"📄 Rapport intégré: {report_file}")
            print("🤖 Tous les agents ont fonctionné parfaitement")
        elif analysis_success:
            print("⚠️ PIPELINE PARTIELLEMENT RÉUSSI")
            print("✅ Analyse OK, ⚠️ Collecte avec problèmes")
        else:
            print("❌ PIPELINE EN ÉCHEC")
        
        print("=" * 60)
        return collection_success and analysis_success

def main():
    """Fonction principale"""
    try:
        agent = AgentPrincipal()
        success = agent.run_complete_pipeline()
        
        if success:
            print("\n🎉 Mission accomplie! Pipeline intégré opérationnel.")
        else:
            print("\n⚠️ Pipeline terminé avec des problèmes.")
            
    except Exception as e:
        print(f"❌ Erreur critique: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()