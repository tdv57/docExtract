# JobLens

[![CI](https://github.com/tdv57/docExtract/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tdv57/docExtract/actions/workflows/ci.yml)

JobLens est un assistant conversationnel qui aide à analyser des offres d'emploi.

## Architecture

```mermaid
flowchart LR
    subgraph Front["Front (React + Vite)"]
        UI["Interface de chat<br>Chat, Stop, Nouvelle conversation"]
        API["Fetch-event-source pour le SSE et fetch sinon"]
        UI --> API
    end

    subgraph Infra["Docker (deploy/)"]
        T["Traefik<br/>point d'entrée"]
        N["nginx<br/>sert le front, proxy /api"]
        T --> N
    end

    subgraph Back["Back (FastAPI)"]
        E["api/endpoints<br/>SSE + endpoints classiques"]
        L["llm/ OpenAIProvider<br/>interface LLMProvider<br/> utilise OpenRouter"]
        E --> L
    end

    O["OpenRouter<br>fournisseur LLM"]

    API -->|"POST /api/chat"| T
    N -->|"/api"| E
    L -->|"SDK OpenAI"| O
```

Le point d'entrée est exposé par Traefik, qui route vers nginx, lequel sert le front.
Le port public (8080 par défaut) se règle avec `FRONTEND_PORT` dans `./deploy/.env`.
Le back utilise fastapi et utilise actuellement OpenRouter via le SDK de openAI qui est abstrait par l'interface LLMProvider.

## Prérequis

- [Python 3.12](https://www.python.org/) et [uv 0.12](https://docs.astral.sh/uv/)
- [Node.js 22](https://nodejs.org/) (npm inclus)
- [Docker](https://docs.docker.com/get-docker/) avec Compose (pour le lancement Docker)
- Une clé API [OpenRouter](https://openrouter.ai/keys)

## Configuration

### Configuration docker
pour chaque .env.example présent il faut créer son propre .env 

Le ./deploy/backend/.env.example indique toutes les variables obligatoires, les variables optionnelles et remplies par défaut à mettre dans ./deploy/backend/.env sont :
- LLM__MODEL (par défaut "openai/gpt-6-luna") (modèle utilisé)
- LLM__TYPE_SAFE_MODEL (par défaut "typesafe/jev-1.13") (actuellement non utilisé, représente un modèle de décision)
- LLM__MAX_CONTEXT_TOKENS (par défaut 1000) (représente le nombre maximum de tokens autorisés dans une conversation)
- LLM__THRESHOLD_MAX_CONTEXT_TOKENS (par défaut 0.6) (lorsqu'on enlève le contexte on revient à 0.6*LLM__MAX_CONTEXT_TOKENS tokens)
- DEBUG__ENABLED (par défaut false) (enregistre les échanges avec le LLM et les expose sur `GET /api/chat/{conversation_id}/debug`. Ces données contiennent les conversations et le system prompt : ne pas activer en production)
- DEBUG__JOURNAL_TTL_MINUTES (par défaut 60) (durée sans activité après laquelle les échanges enregistrés d'une conversation sont supprimés)
- LOGGING__LOG_LEVEL (par défaut INFO) (avec DEBUG__ENABLED=true, INFO écrit une ligne de résumé par échange et DEBUG l'échange complet)

dans ./deploy/.env il n'y a que FRONTEND_PORT à configurer (par défaut 8080) indique le port sur lequel sera publié le front 

### Configuration local
Si vous voulez lancer en local il faut configurer ./.env pour le backend

## Lancement local

Lancer le backend en premier.

### Back (port 8000)

```bash
uv run fastapi dev
```

ou, avec uvicorn directement :

```bash
uv run uvicorn docextract.main:app --reload
```

### Front (port 5173)

```bash
cd frontend
npm ci
npm run dev
```

Panneau debug (échanges avec le LLM de la conversation) : copier `frontend/.env.example` en `frontend/.env.local` et passer `VITE_DEBUG_ENABLED=true`, avec `DEBUG__ENABLED=true` côté back. Le bouton « Debug » n'apparaît qu'avec `npm run dev` : un `npm run build` (dont l'image Docker) le désactive quelle que soit la variable.

## Lancement Docker

```bash
cd deploy
./launch.sh
```

Pour arrêter (depuis `./deploy`) :

```bash
docker compose down
```

## Tests

### Front (depuis `./frontend`)

```bash
npm run lint && npm run format:check && npm run test && npx tsc -b
```

### Back

```bash
uv run ruff check && uv run ruff format --check && uv run mypy && uv run pytest
```

Il y a également des tests qui n'utilisent pas un `LLMProvider` mocké mais un vrai LLM, consommant du crédit :

```bash
uv run pytest -m llm -s
```
