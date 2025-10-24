#!/usr/bin/env python3
"""
Planificateur automatique pour l'agent IA d'offres d'emploi Togo
Exécute l'agent toutes les 48 heures (2 jours)
"""

import schedule
import time
import subprocess
import os
import logging
from datetime import datetime
import sys

# Configuration du logging (sans emojis pour éviter les erreurs d'encodage Windows)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scheduler_agent.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

def run_agent():
    """Exécute l'agent IA d'offres d'emploi"""
    try:
        logging.info("DEMARRAGE de l'agent IA - Collecte d'offres d'emploi")
        
        # Changer vers le répertoire de l'agent
        agent_dir = os.path.dirname(os.path.abspath(__file__))
        os.chdir(agent_dir)
        
        # Exécuter l'agent avec l'environnement virtuel
        if os.name == 'nt':  # Windows
            python_cmd = os.path.join('.venv', 'Scripts', 'python.exe')
        else:  # Linux/Mac
            python_cmd = os.path.join('.venv', 'bin', 'python')
        
        # Vérifier si l'environnement virtuel existe
        if not os.path.exists(python_cmd):
            python_cmd = 'python'  # Fallback au Python système
            logging.warning("⚠️ Environnement virtuel non trouvé, utilisation du Python système")
        
        # Exécuter l'agent
        result = subprocess.run(
            [python_cmd, 'agent_langchain_togo.py'],
            capture_output=True,
            text=True,
            timeout=1800  # 30 minutes timeout
        )
        
        if result.returncode == 0:
            logging.info("✅ Agent exécuté avec succès")
            logging.info(f"📊 Sortie: {result.stdout[-500:]}")  # Dernières 500 chars
        else:
            logging.error(f"❌ Erreur lors de l'exécution de l'agent: {result.stderr}")
            
    except subprocess.TimeoutExpired:
        logging.error("⏰ Timeout: L'agent a pris plus de 30 minutes")
    except Exception as e:
        logging.error(f"💥 Erreur inattendue: {str(e)}")

def check_system_status():
    """Vérifie l'état du système avant l'exécution"""
    try:
        # Vérifier l'espace disque
        import shutil
        total, used, free = shutil.disk_usage(".")
        free_gb = free // (1024**3)
        
        if free_gb < 1:  # Moins de 1GB libre
            logging.warning(f"⚠️ Espace disque faible: {free_gb}GB libres")
        
        # Vérifier la connectivité internet
        import urllib.request
        try:
            urllib.request.urlopen('https://www.google.com', timeout=10)
            logging.info("🌐 Connexion internet OK")
            return True
        except:
            logging.error("❌ Pas de connexion internet")
            return False
            
    except Exception as e:
        logging.error(f"❌ Erreur vérification système: {e}")
        return False

def scheduled_job():
    """Job planifié qui vérifie le système puis exécute l'agent"""
    logging.info("=" * 60)
    logging.info(f"🕐 EXÉCUTION PLANIFIÉE - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logging.info("=" * 60)
    
    if check_system_status():
        run_agent()
    else:
        logging.error("❌ Vérifications système échouées, exécution annulée")
    
    logging.info("🏁 Fin de l'exécution planifiée")
    logging.info("⏰ Prochaine exécution dans 48 heures")

def main():
    """Fonction principale du planificateur"""
    logging.info("🤖 PLANIFICATEUR AGENT IA TOGO - DÉMARRAGE")
    logging.info("⏰ Planification: Toutes les 48 heures")
    logging.info("📂 Répertoire: " + os.getcwd())
    
    # Planifier l'exécution toutes les 48 heures
    schedule.every(2).days.do(scheduled_job)
    
    # Optionnel: Exécution immédiate au démarrage
    execute_now = input("Exécuter l'agent maintenant ? (o/n): ").lower().strip()
    if execute_now in ['o', 'oui', 'y', 'yes']:
        scheduled_job()
    
    logging.info("⏳ En attente de la prochaine exécution planifiée...")
    
    # Boucle principale
    try:
        while True:
            schedule.run_pending()
            time.sleep(3600)  # Vérifier toutes les heures
    except KeyboardInterrupt:
        logging.info("🛑 Arrêt du planificateur demandé par l'utilisateur")
    except Exception as e:
        logging.error(f"💥 Erreur dans la boucle principale: {e}")

if __name__ == "__main__":
    main()