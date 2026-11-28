# Schéma de la base de données

```mermaid
erDiagram
    ROLES ||--o{ COLLABORATORS : "role_id"
    COLLABORATORS ||--o{ CLIENTS : "commercial_contact_id"
    CLIENTS ||--o{ CONTRACTS : "client_id"
    CONTRACTS ||--o| EVENTS : "contract_id (unique)"
    COLLABORATORS |o--o{ EVENTS : "support_contact_id (facultatif)"

    ROLES {
        int id PK
        varchar name UK "gestion, commercial ou support"
        varchar description
    }

    COLLABORATORS {
        int id PK
        varchar employee_number UK
        varchar full_name
        varchar email UK
        varchar password_hash "jamais le mot de passe en clair"
        int role_id FK "NOT NULL, ON DELETE RESTRICT"
        boolean is_active "désactivé plutôt que supprimé"
    }

    CLIENTS {
        int id PK
        varchar full_name
        varchar email UK
        varchar phone
        varchar company_name
        datetime created_at "premier contact"
        datetime updated_at "dernière mise à jour"
        int commercial_contact_id FK "NOT NULL, ON DELETE RESTRICT"
    }

    CONTRACTS {
        int id PK
        int client_id FK "NOT NULL, ON DELETE RESTRICT"
        numeric total_amount "Numeric(10, 2), CHECK >= 0"
        numeric remaining_amount "CHECK >= 0 et <= total_amount"
        boolean is_signed "faux par défaut"
        datetime created_at
    }

    EVENTS {
        int id PK
        varchar name
        int contract_id FK "UNIQUE, NOT NULL, ON DELETE RESTRICT"
        int support_contact_id FK "NULL tant que non attribué, ON DELETE SET NULL"
        datetime start_date
        datetime end_date "CHECK > start_date"
        varchar location
        int attendees "CHECK >= 0"
        text notes
    }
```

Le commercial d'un contrat et le client d'un événement n'ont pas de colonne : on les retrouve en remontant les liens (`contract → client → commercial_contact`, `event → contract → client`).
