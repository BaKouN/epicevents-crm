# Epic Events CRM

CRM interne en ligne de commande pour Epic Events (Python, SQLAlchemy, JWT, Sentry).

## Prérequis

- Python 3.11 à 3.13

## Installation

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Base de données

```bash
python -m scripts.init_db
```

Crée les tables et les trois départements. Relançable sans risque.

## Tests et qualité

```bash
pytest
flake8
```
