# 🔑 Configuration Mistral AI

## Obtenir votre clé API Mistral

1. **Créer un compte** sur [console.mistral.ai](https://console.mistral.ai)
2. **Naviguer** vers la section "API Keys"
3. **Créer** une nouvelle clé API
4. **Copier** la clé générée

## Configuration

1. **Ouvrir** le fichier `.env` dans ce dossier
2. **Remplacer** `your_mistral_api_key_here` par votre vraie clé API :
   ```
   MISTRAL_API_KEY=votre_vraie_cle_api_ici
   ```

## Modèles recommandés

- **`mistral-large-latest`** : Performance maximale pour l'analyse complexe d'emplois
- **`mistral-medium-latest`** : Bon équilibre pour usage général  
- **`mistral-small-latest`** : Plus économique, suffisant pour tâches simples
- **`codestral-latest`** : Spécialisé pour l'analyse de code/structure web

## Tarification approximative

- **Small** : ~$0.2/1M tokens
- **Medium** : ~$2.7/1M tokens  
- **Large** : ~$8/1M tokens

Pour ce projet d'analyse d'emplois, **mistral-large-latest** est recommandé pour la qualité d'analyse des offres d'emploi.

## Test de la configuration

Après avoir configuré votre clé, testez avec :
```python
python agent_langchain_togo.py
```

Si vous voyez "⚠️ Aucune clé API trouvée", vérifiez votre fichier `.env`.