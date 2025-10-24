# Guide d'Automatisation - Agent IA Togo Jobs

## 🎯 Objectif
Automatiser l'exécution de l'agent IA pour collecter les offres d'emploi toutes les 48 heures.

## 📋 Options d'automatisation

### Option 1: Planificateur de tâches Windows (RECOMMANDÉ)
Le plus robuste et professionnel pour Windows :

```powershell
# Installer la tâche planifiée
.\schedule_agent.ps1 -Install

# Vérifier l'état
.\schedule_agent.ps1 -Status

# Exécuter maintenant
.\schedule_agent.ps1 -RunNow

# Désinstaller
.\schedule_agent.ps1 -Uninstall
```

**Avantages :**
- ✅ Fonctionne même si l'utilisateur n'est pas connecté
- ✅ Gestion native Windows
- ✅ Logs automatiques
- ✅ Redémarrage automatique en cas d'erreur

### Option 2: Script Batch simple
Pour les utilisations ponctuelles :

```batch
# Exécuter une fois
run_agent.bat

# Ou via le planificateur Windows manuellement
```

### Option 3: Planificateur Python
Pour garder le contrôle total :

```bash
# Lancer le planificateur (reste actif)
python scheduler_simple.py
```

## 🛠️ Configuration recommandée

### Étape 1: Installer la tâche Windows
```powershell
cd "d:\Stage\Tootle\Agent_ia"
.\schedule_agent.ps1 -Install
```

### Étape 2: Vérifier l'installation
```powershell
.\schedule_agent.ps1 -Status
```

### Étape 3: Test initial
```powershell
.\schedule_agent.ps1 -RunNow
```

## 📊 Surveillance

### Logs d'exécution
- `scheduler_agent.log` : Logs du planificateur
- `results_md\*.csv` : Fichiers de données générés
- Planificateur de tâches Windows : Historique des exécutions

### Vérification périodique
```powershell
# État de la tâche
.\schedule_agent.ps1 -Status

# Dernières exécutions
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TaskScheduler/Operational'}
```

## ⚙️ Paramètres

### Fréquence d'exécution
- **Défaut** : Toutes les 48 heures à 09:00
- **Modifiable** dans le script PowerShell

### Timeout
- **Défaut** : 30 minutes par exécution
- **Configurable** dans scheduler_simple.py

### Environnement
- Utilise automatiquement l'environnement virtuel `.venv`
- Fallback vers Python système si nécessaire

## 🔧 Dépannage

### Problème : Tâche ne s'exécute pas
```powershell
# Vérifier les permissions
Get-ScheduledTask -TaskName "AgentIA_TogoJobs"

# Relancer manuellement
.\schedule_agent.ps1 -RunNow
```

### Problème : Erreurs d'encodage
- Les emojis peuvent causer des problèmes sur certains systèmes Windows
- Version corrigée sans emojis disponible dans `scheduler_simple.py`

### Problème : Environnement virtuel
```bash
# Réactiver l'environnement si nécessaire
.venv\Scripts\activate
pip install -r requirements.txt
```

## 📈 Monitoring des résultats

### Fichiers générés automatiquement
```
results_md/
├── www.emploi.tg_jobs.csv        # ~115 offres
├── www.emploitogo.info_jobs.csv  # ~3 offres
├── job_market_analysis.json      # Analyse IA
└── Rapport_Agent_IA_Togo_Jobs.md # Rapport final
```

### Indicateurs de succès
- Fichiers CSV mis à jour toutes les 48h
- Logs sans erreurs critiques
- Nombre d'offres stable ou croissant

## 🎉 Résultat final

Votre agent s'exécute automatiquement :
- **Lundi 09:00** → Collecte d'offres
- **Mercredi 09:00** → Collecte d'offres  
- **Vendredi 09:00** → Collecte d'offres
- **Dimanche 09:00** → Collecte d'offres
- etc.

Les données sont automatiquement sauvegardées et disponibles pour analyse !