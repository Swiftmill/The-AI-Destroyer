# My Local AI Assistant

Ce projet fournit une IA locale qui apprend uniquement à partir de vos instructions et de recherches web déclenchées manuellement.

## Installation rapide

```bash
python -m venv .venv && .venv/\Scripts/activate  # Windows
# ou
python -m venv .venv && source .venv/bin/activate  # Linux/macOS
pip install -r ai-local/requirements.txt
uvicorn ai-local.app:app --reload
```

Ensuite, ouvrez `ai-local/ui/index.html` dans votre navigateur pour accéder à l'interface sombre.

## Fonctionnalités principales

- Règles personnalisées persistantes (`POST /rules`).
- Gestion d'alias linguistiques (`POST /aliases`).
- Apprentissage de faits via recherches web contrôlées (`POST /chat` avec `allow_web=true`).
- Mémoire locale éditable (`GET/POST /memory`).
- Stockage 100% fichier, sans base de données.
- Script de packaging Windows (`tools/pack_win.bat`).

## Structure

La racine `ai-local/` contient l'API FastAPI, le coeur logique (`core/`), l'interface (`ui/`) et les données persistantes (`data/`).
