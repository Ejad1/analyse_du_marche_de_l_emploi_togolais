# Script PowerShell pour automatiser l'agent IA toutes les 48 heures
# Utilise les tâches planifiées Windows de manière moderne

param(
    [switch]$Install,
    [switch]$Uninstall,
    [switch]$Status,
    [switch]$RunNow
)

$TaskName = "AgentIA_TogoJobs"
$ScriptPath = $PSScriptRoot
$BatchFile = Join-Path $ScriptPath "run_agent.bat"

function Install-ScheduledTask {
    Write-Host "🔧 Installation de la tâche planifiée..." -ForegroundColor Yellow
    
    # Créer l'action (ce qui sera exécuté)
    $Action = New-ScheduledTaskAction -Execute $BatchFile -Argument "auto"
    
    # Créer le déclencheur (toutes les 48 heures)
    $Trigger = New-ScheduledTaskTrigger -Daily -DaysInterval 2 -At "09:00"
    
    # Créer les paramètres
    $Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
    
    # Enregistrer la tâche
    try {
        Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Description "Agent IA pour collecter les offres d'emploi au Togo toutes les 48 heures" -Force
        Write-Host "✅ Tâche planifiée '$TaskName' installée avec succès" -ForegroundColor Green
        Write-Host "⏰ Programmée pour s'exécuter toutes les 48 heures à 09:00" -ForegroundColor Cyan
    }
    catch {
        Write-Host "❌ Erreur lors de l'installation: $($_.Exception.Message)" -ForegroundColor Red
    }
}

function Uninstall-ScheduledTask {
    Write-Host "🗑️ Suppression de la tâche planifiée..." -ForegroundColor Yellow
    
    try {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "✅ Tâche planifiée '$TaskName' supprimée" -ForegroundColor Green
    }
    catch {
        Write-Host "❌ Erreur lors de la suppression: $($_.Exception.Message)" -ForegroundColor Red
    }
}

function Get-TaskStatus {
    Write-Host "📊 État de la tâche planifiée '$TaskName':" -ForegroundColor Cyan
    
    try {
        $Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
        $TaskInfo = Get-ScheduledTaskInfo -TaskName $TaskName
        
        Write-Host "  État: $($Task.State)" -ForegroundColor $(if($Task.State -eq "Ready") {"Green"} else {"Yellow"})
        Write-Host "  Dernière exécution: $($TaskInfo.LastRunTime)" -ForegroundColor White
        Write-Host "  Prochaine exécution: $($TaskInfo.NextRunTime)" -ForegroundColor White
        Write-Host "  Résultat dernière exécution: $($TaskInfo.LastTaskResult)" -ForegroundColor $(if($TaskInfo.LastTaskResult -eq 0) {"Green"} else {"Red"})
    }
    catch {
        Write-Host "❌ Tâche non trouvée. Utilisez -Install pour l'installer." -ForegroundColor Red
    }
}

function Start-AgentNow {
    Write-Host "🚀 Exécution immédiate de l'agent..." -ForegroundColor Yellow
    
    try {
        Start-ScheduledTask -TaskName $TaskName
        Write-Host "✅ Agent démarré" -ForegroundColor Green
        Write-Host "📝 Consultez les logs pour suivre le progrès" -ForegroundColor Cyan
    }
    catch {
        Write-Host "❌ Erreur lors du démarrage: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Menu principal
Write-Host "🤖 GESTIONNAIRE DE PLANIFICATION - AGENT IA TOGO" -ForegroundColor Magenta
Write-Host "=" * 50 -ForegroundColor Magenta

if ($Install) {
    Install-ScheduledTask
}
elseif ($Uninstall) {
    Uninstall-ScheduledTask
}
elseif ($Status) {
    Get-TaskStatus
}
elseif ($RunNow) {
    Start-AgentNow
}
else {
    Write-Host "Usage:" -ForegroundColor Yellow
    Write-Host "  .\schedule_agent.ps1 -Install     # Installer la tâche planifiée" -ForegroundColor White
    Write-Host "  .\schedule_agent.ps1 -Status      # Voir l'état de la tâche" -ForegroundColor White
    Write-Host "  .\schedule_agent.ps1 -RunNow      # Exécuter maintenant" -ForegroundColor White
    Write-Host "  .\schedule_agent.ps1 -Uninstall   # Désinstaller la tâche" -ForegroundColor White
    Write-Host ""
    Write-Host "La tâche s'exécutera automatiquement toutes les 48 heures à 09:00" -ForegroundColor Cyan
}