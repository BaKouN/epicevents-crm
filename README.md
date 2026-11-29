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

Dans `.env`, remplacer `EPIC_JWT_SECRET` par un secret généré (32 caractères minimum) :

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Base de données

```bash
python -m scripts.init_db
```

Crée les tables et les trois départements. Relançable sans risque.

```bash
python -m scripts.create_manager
```

Crée le premier compte du département gestion. Le mot de passe (15 caractères minimum, NIST SP 800-63B-4) est saisi à une invite masquée, jamais en argument.

Schéma complet : [`docs/ERD.md`](docs/ERD.md).

### Production : PostgreSQL

SQLite suffit pour évaluer et développer : aucun serveur à installer. En production, la base passe sur PostgreSQL, qui apporte de vrais types `numeric` (montants exacts) et `timestamp with time zone`, et plusieurs utilisateurs simultanés. Seule `DATABASE_URL` change, aucune ligne de code :

```bash
docker compose up -d      # PostgreSQL 17, écoute seulement sur 127.0.0.1, mot de passe POSTGRES_PASSWORD (.env)
# dans .env :
# DATABASE_URL=postgresql+psycopg://epicevents:<POSTGRES_PASSWORD>@localhost:5432/epicevents
python -m scripts.init_db
make test-postgres        # toute la suite de tests sur PostgreSQL
```

### Choix de conception

1. **Départements dans leur propre table.** Ajouter un département ne demande aucune migration, et la base refuse un département qui n'existe pas.
2. **Collaborateurs désactivés, pas supprimés** (`is_active`). Les clients, contrats et événements gardent leur collaborateur et l'historique reste consultable. En cas de demande d'effacement, on anonymise le nom et l'email au lieu de supprimer la ligne.
3. **Chaque information stockée une seule fois (3e forme normale).** Le commercial d'un contrat est celui du client, le client d'un événement est celui du contrat. Réattribuer un client ne laisse aucun contrat pointer vers l'ancien commercial.
4. **Montants en `Numeric(10, 2)`, lus en `Decimal`.** Calcul exact au centime, là où un `float` donne `0.1 + 0.2 = 0.30000000000000004`.
5. **Un seul événement par contrat** (`contract_id` unique) : la base bloque les doublons.
6. **Suppressions maîtrisées.**
   - `ON DELETE RESTRICT` : impossible de supprimer un département, un commercial, un client ou un contrat encore utilisé.
   - `ON DELETE SET NULL` sur le support d'un événement : l'événement reste et redevient « à attribuer ».
   - `passive_deletes` côté SQLAlchemy : c'est la base qui applique ces règles, l'ORM ne vide pas les clés étrangères avant le `DELETE`.
7. **Règles métier aussi garanties par la base (`CHECK`).** Montants positifs, reste à payer inférieur ou égal au total, fin d’événement après le début, nombre de participants jamais négatif. Même un bug de l'application ne peut pas enregistrer ces valeurs.

## Connexion

```bash
python epicevents.py login     # email puis mot de passe (invite masquée)
python epicevents.py whoami    # collaborateur connecté et son département
python epicevents.py logout    # supprime le jeton de la machine
```

Le jeton JWT (valable 8 h) est gardé dans `~/.epicevents/token`, lisible par son seul propriétaire (0600). Il ne contient que l'identifiant du collaborateur : le département et le statut actif sont relus en base à chaque commande.

## Collaborateurs (département gestion)

```bash
python epicevents.py collaborators list
python epicevents.py collaborators create              # mot de passe à une invite masquée, confirmé
python epicevents.py collaborators update <id> --role support
python epicevents.py collaborators deactivate <id>     # départ : réversible, l'historique reste lisible
python epicevents.py collaborators reactivate <id>     # annule une désactivation (pas une anonymisation)
python epicevents.py collaborators anonymize <id>      # demande d'effacement : irréversible
```

`anonymize` ne s'applique qu'à un compte déjà désactivé et demande de retaper son numéro d'employé, comme la suppression d'un dépôt GitHub.

## Clients

```bash
python epicevents.py clients list [--mine]             # tous les clients, ou seulement les miens
python epicevents.py clients create                    # commerciaux : le client leur est associé
python epicevents.py clients update <id> --phone "+33 6 00 00 00 00"   # seulement ses propres clients
python epicevents.py clients reassign <id> <commercial_id>             # gestion : confier à un autre commercial actif
```

## Contrats

```bash
python epicevents.py contracts list [--mine] [--unsigned] [--unpaid]   # filtres combinables
python epicevents.py contracts create --client-id 1 --total 1500,50   # gestion ; naît non signé
python epicevents.py contracts update <id> --remaining 500            # gestion, ou commercial du client
python epicevents.py contracts sign <id>                              # définitif : jamais annulé
```

## Événements

```bash
python epicevents.py events list [--mine] [--unassigned]   # support : les miens ; gestion : sans support
python epicevents.py events create --contract-id 1         # commercial du client, contrat signé
python epicevents.py events assign <id> <support_id>       # gestion
python epicevents.py events update <id> --attendees 80     # support attribué
```

Les dates se saisissent et s'affichent dans le fuseau `EPIC_TIMEZONE` (Europe/Paris par défaut) et sont stockées en UTC.

## Journalisation (Sentry)

Renseigner `SENTRY_DSN` dans `.env` (vide = désactivé). Sont envoyés :

- les exceptions inattendues (l'utilisateur voit seulement « Erreur inattendue ») ;
- la création, la modification, la désactivation, la réactivation et l'anonymisation d'un collaborateur ;
- la signature d'un contrat ;
- les permissions refusées, en avertissement (signal de sécurité).

Aucune donnée personnelle ne part : seulement des identifiants, des départements et des actions. Les variables locales des erreurs et les paramètres des requêtes SQL sont retirés, et des tests le vérifient.

## Tests et qualité

```bash
pytest                    # toute la suite
pytest tests/unit         # unitaires : une fonction seule, sans base (le plus rapide)
pytest tests/integration  # intégration : modèles, contrôleurs et permissions sur une vraie base SQLite en mémoire
pytest tests/functional   # fonctionnels : une commande CLI complète, comme un utilisateur
pytest tests/e2e          # bout en bout : les vraies commandes dans de vrais processus
flake8
make check                # flake8, toute la suite avec couverture, puis le cœur de sécurité à 100 %
```

### Couverture : le seuil suit le risque

- **Cœur de sécurité à 100 %** : `auth/` (mots de passe, jetons, permissions), `controllers/` (règles du cahier des charges), `validators.py` et `monitoring.py`. Une ligne non testée ici peut être une faille ou une règle non vérifiée.
- **Tout le code à 80 % minimum**, comme garde-fou (`.coveragerc`).
- Les lignes non couvertes restantes sont des `__repr__` de débogage, des messages « rien à modifier » et les `main()` interactifs des scripts, exécutés par les tests de bout en bout (dans d'autres processus, donc non mesurés).
- Un futur script ponctuel (import de données…) peut être exclu dans `.coveragerc`, avec la raison écrite à côté.
