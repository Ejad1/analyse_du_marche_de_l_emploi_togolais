#!/usr/bin/env python3
"""
Planificateur simple pour l'agent IA d'offres d'emploi Togo
Exécute l'agent toutes les 48 heures (2 jours)
Version simple sans emojis pour compatibilité Windows
"""

import schedule
import time
import subprocess
import os
import logging
from datetime import datetime
import sys

# Configuration du logging simple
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
        python_cmd = os.path.join('.venv', 'Scripts', 'python.exe')
        
        # Vérifier si l'environnement virtuel existe
        if not os.path.exists(python_cmd):
            python_cmd = 'python'  # Fallback au Python système
            logging.warning("Environnement virtuel non trouve, utilisation du Python systeme")
        
        # Exécuter l'agent
        result = subprocess.run(
            [python_cmd, 'agent_langchain_togo.py'],
            capture_output=True,
            text=True,
            timeout=1800  # 30 minutes timeout
        )
        
        if result.returncode == 0:
            logging.info("SUCCESS: Agent execute avec succes")
            # Log les dernières lignes de sortie
            output_lines = result.stdout.split('\n')[-10:]  # 10 dernières lignes
            for line in output_lines:
                if line.strip():
                    logging.info(f"Output: {line.strip()}")
        else:
            logging.error(f"ERREUR lors de l'execution de l'agent: {result.stderr}")
            
    except subprocess.TimeoutExpired:
        logging.error("TIMEOUT: L'agent a pris plus de 30 minutes")
    except Exception as e:
        logging.error(f"ERREUR inattendue: {str(e)}")

def check_internet():
    """Vérifie la connexion internet"""
    try:
        import urllib.request
        urllib.request.urlopen('https://www.google.com', timeout=10)
        logging.info("Connexion internet OK")
        return True
    except:
        logging.error("Pas de connexion internet")
        return False

def scheduled_job():
    """Job planifié qui vérifie le système puis exécute l'agent"""
    logging.info("=" * 60)
    logging.info(f"EXECUTION PLANIFIEE - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logging.info("=" * 60)
    
    if check_internet():
        run_agent()
    else:
        logging.error("Verifications systeme echouees, execution annulee")
    
    logging.info("Fin de l'execution planifiee")
    logging.info("Prochaine execution dans 48 heures")

def main():
    """Fonction principale du planificateur"""
    print("PLANIFICATEUR AGENT IA TOGO - DEMARRAGE")
    print("Planification: Toutes les 48 heures")
    print("Repertoire:", os.getcwd())
    
    # Planifier l'exécution toutes les 48 heures
    schedule.every(2).days.do(scheduled_job)
    
    # Optionnel: Exécution immédiate au démarrage
    execute_now = input("Executer l'agent maintenant ? (o/n): ").lower().strip()
    if execute_now in ['o', 'oui', 'y', 'yes']:
        scheduled_job()
    
    print("En attente de la prochaine execution planifiee...")
    print("Appuyez sur Ctrl+C pour arreter")
    
    # Boucle principale
    try:
        while True:
            schedule.run_pending()
            time.sleep(3600)  # Vérifier toutes les heures
    except KeyboardInterrupt:
        print("Arret du planificateur demande par l'utilisateur")
        logging.info("Arret du planificateur demande par l'utilisateur")
    except Exception as e:
        logging.error(f"Erreur dans la boucle principale: {e}")

if __name__ == "__main__":
    main()