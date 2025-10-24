@echo off
REM Script batch pour exécuter l'agent IA d'offres d'emploi
REM À utiliser avec le Planificateur de tâches Windows

echo ========================================
echo AGENT IA TOGO - EXECUTION AUTOMATIQUE
echo Date: %date% %time%
echo ========================================

REM Changer vers le répertoire de l'agent
cd /d "D:\Stage\Tootle\Agent_ia"

REM Activer l'environnement virtuel
if exist ".venv\Scripts\activate.bat" (
    echo Activation de l'environnement virtuel...
    call .venv\Scripts\activate.bat
    echo Environnement virtuel active
) else (
    echo ATTENTION: Environnement virtuel non trouve
)

REM Exécuter l'agent
echo Execution de l'agent IA...
python agent_langchain_togo.py

REM Afficher le code de sortie
if %ERRORLEVEL% equ 0 (
    echo SUCCESS: Agent execute avec succes
) else (
    echo ERREUR: Code de sortie %ERRORLEVEL%
)

echo ========================================
echo Execution terminee: %date% %time%
echo ========================================

REM Pause pour voir les résultats si exécuté manuellement
if /i "%1" neq "auto" pause