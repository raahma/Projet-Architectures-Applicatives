# Système de Réservation d'Espaces de Co-working

**Cours** : Architectures Applicatives — EPSI M1 EISI  
**Sujet** : B — Système de Réservation d'Espaces de Co-working  
**Auteur** : Rahma El Jelassi

---

## Contexte métier

Une plateforme permettant de réserver des **bureaux nomades**, des **salles de réunion** et du **matériel audiovisuel** via un système de **crédits mensuels**, avec :

- **Tarification dynamique** : les salles de réunion coûtent ×1,5 aux heures de pointe (lun–ven 9h–12h et 14h–18h).
- **Politique d'annulation** : > 48h → remboursement 100 % · entre 24h et 48h → 50 % · < 24h → 0 %.
- **Dépendance de réservation** : le matériel AV ne peut être réservé que si une salle de réunion est déjà réservée sur le même créneau.

---

## Contraintes appliquées

| Contrainte | Implémentation |
|---|---|
| ≥ 3 Entités | `User`, `Space`, `Reservation` |
| ≥ 2 Value Objects | `TimeSlot`, `CreditAmount` (+ `SpaceType` enum-VO) |
| ≥ 2 Design Patterns (hors MVC) | **Strategy** (tarification), **Factory** (création de réservations) |
| Test avec Stub | `StubSpaceRepository` dans `tests/test_pricing_strategy.py` |
| Test avec Mock | `MagicMock` sur les dépôts dans `tests/test_reservation_service.py` |
| Base de données interchangeable | SQLite (fichier `coworking.db`) via interfaces abstraites |
| Séparation contrôleurs / logique métier | Couches `api` → `application` → `domain` → `infrastructure` |
| Domain Driven Design | Entités, Value Objects, Repositories, Domain Services |

---

## Diagramme de classes UML

```mermaid
classDiagram
    direction TB

    %% ── Value Objects ─────────────────────────────────────────
    class TimeSlot {
        <<Value Object>>
        +start : datetime
        +end : datetime
        +overlaps(other TimeSlot) bool
        +duration_hours() float
        +hours_until_start(now datetime) float
    }

    class CreditAmount {
        <<Value Object>>
        +value : Decimal
        +__add__(other) CreditAmount
        +__sub__(other) CreditAmount
        +__mul__(factor) CreditAmount
        +zero()$ CreditAmount
        +of(value)$ CreditAmount
    }

    class SpaceType {
        <<Value Object / Enum>>
        NOMADIC_DESK
        MEETING_ROOM
        AV_EQUIPMENT
        +requires_meeting_room() bool
        +label : str
    }

    %% ── Entities ──────────────────────────────────────────────
    class User {
        <<Entity>>
        +id : str
        +name : str
        +email : str
        -_credits_balance : CreditAmount
        +credits_balance : CreditAmount
        +add_credits(amount CreditAmount)
        +deduct_credits(amount CreditAmount)
        +has_enough_credits(amount CreditAmount) bool
    }

    class Space {
        <<Entity>>
        +id : str
        +name : str
        +space_type : SpaceType
        +base_credit_cost_per_hour : CreditAmount
        +description : str
    }

    class Reservation {
        <<Entity>>
        +id : str
        +user_id : str
        +space_id : str
        +time_slot : TimeSlot
        +credits_paid : CreditAmount
        +status : ReservationStatus
        +is_active() bool
        +calculate_refund(now datetime) CreditAmount
        +cancel(now datetime) CreditAmount
    }

    class ReservationStatus {
        <<Enum>>
        CONFIRMED
        CANCELLED
    }

    %% ── Domain Services ───────────────────────────────────────
    class PricingStrategy {
        <<Interface / Strategy>>
        +calculate(base_cost CreditAmount, slot TimeSlot) CreditAmount
        +name : str
    }

    class StandardPricingStrategy {
        +calculate(base_cost, slot) CreditAmount
        +name : str
    }

    class DynamicPricingStrategy {
        +PEAK_MULTIPLIER : Decimal
        +PEAK_RANGES : list
        +calculate(base_cost, slot) CreditAmount
        -_split_minutes(slot) tuple
        -_is_peak(dt datetime) bool
        +name : str
    }

    class ReservationDomainService {
        +validate_reservation(space, user, slot, cost, conflicts, user_reservations)
        -_check_space_availability(...)
        -_check_av_equipment_dependency(...)
        -_check_sufficient_credits(...)
    }

    %% ── Factory ───────────────────────────────────────────────
    class ReservationFactory {
        <<Factory>>
        -_pricing : PricingStrategy
        +create(user_id, space, slot) Reservation
        +calculate_cost(space, slot) CreditAmount
    }

    %% ── Repository Interfaces ─────────────────────────────────
    class UserRepository {
        <<Interface>>
        +find_by_id(id) User
        +find_by_email(email) User
        +find_all() List~User~
        +save(user)
        +delete(id)
    }

    class SpaceRepository {
        <<Interface>>
        +find_by_id(id) Space
        +find_all() List~Space~
        +find_by_type(type) List~Space~
        +save(space)
        +delete(id)
    }

    class ReservationRepository {
        <<Interface>>
        +find_by_id(id) Reservation
        +find_by_user_id(user_id) List~Reservation~
        +find_active_by_space_and_slot(space_id, slot) List~Reservation~
        +find_active_by_user_and_slot(user_id, slot) List~Reservation~
        +find_all() List~Reservation~
        +save(reservation)
    }

    %% ── Application Service ───────────────────────────────────
    class ReservationApplicationService {
        -_users : UserRepository
        -_spaces : SpaceRepository
        -_reservations : ReservationRepository
        -_domain_service : ReservationDomainService
        -_factory : ReservationFactory
        +create_reservation(user_id, space_id, start, end) Reservation
        +cancel_reservation(reservation_id, now) CreditAmount
        +get_reservation(id) Reservation
        +get_user_reservations(user_id) List~Reservation~
        +estimate_cost(space_id, start, end) CreditAmount
    }

    %% ── Relations ─────────────────────────────────────────────
    User "1" --> "1" CreditAmount : credits_balance
    Space "1" --> "1" SpaceType : space_type
    Space "1" --> "1" CreditAmount : base_credit_cost_per_hour
    Reservation "1" --> "1" TimeSlot : time_slot
    Reservation "1" --> "1" CreditAmount : credits_paid
    Reservation "1" --> "1" ReservationStatus : status

    PricingStrategy <|-- StandardPricingStrategy : implémente
    PricingStrategy <|-- DynamicPricingStrategy : implémente

    ReservationFactory --> PricingStrategy : utilise
    ReservationFactory ..> Reservation : crée

    ReservationApplicationService --> UserRepository : dépend
    ReservationApplicationService --> SpaceRepository : dépend
    ReservationApplicationService --> ReservationRepository : dépend
    ReservationApplicationService --> ReservationDomainService : dépend
    ReservationApplicationService --> ReservationFactory : dépend
```

---

## Architecture

L'application respecte une architecture en couches inspirée du **Domain Driven Design** :

```
src/
├── domain/                  # Cœur métier — aucune dépendance externe
│   ├── entities/            # User, Space, Reservation
│   ├── value_objects/       # TimeSlot, CreditAmount, SpaceType
│   ├── repositories/        # Interfaces abstraites (contrats)
│   ├── services/            # PricingStrategy (Strategy), ReservationDomainService
│   └── exceptions.py        # Exceptions métier
│
├── application/             # Orchestration des cas d'usage
│   ├── factories/           # ReservationFactory (Factory Pattern)
│   └── services/            # ReservationApplicationService
│
├── infrastructure/          # Implémentations techniques
│   ├── database.py          # Initialisation SQLite
│   └── repositories/        # SQLiteUserRepository, SQLiteSpaceRepository, SQLiteReservationRepository
│
└── api/                     # Contrôleurs HTTP (FastAPI)
    ├── routes/              # users.py, spaces.py, reservations.py
    ├── schemas.py           # Modèles Pydantic (requêtes / réponses)
    └── dependencies.py      # Injection de dépendances
```

### Design Patterns

**Strategy** — `PricingStrategy` définit l'interface de calcul tarifaire. `DynamicPricingStrategy` applique ×1,5 aux heures de pointe ; `StandardPricingStrategy` applique le tarif fixe. La stratégie est injectée dans `ReservationFactory`, ce qui permet de changer le mode de tarification sans toucher au reste du code.

**Factory** — `ReservationFactory` centralise la création des objets `Reservation` : génération de l'UUID, calcul du coût et statut initial.

---

## Installation et lancement

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

L'API est ensuite accessible sur `http://localhost:8000`.  
La documentation interactive Swagger est disponible sur `http://localhost:8000/docs`.

### Variable d'environnement

| Variable | Valeur par défaut | Description |
|---|---|---|
| `DATABASE_URL` | `coworking.db` | Chemin vers la base SQLite (`:memory:` pour les tests en mémoire) |

---

## Tests

```bash
python3 -m pytest tests/ -v
python3 -m pytest tests/ -v --cov=src
```

**28 tests** — tous passent ✓

| Fichier | Type | Ce qui est testé |
|---|---|---|
| `tests/test_pricing_strategy.py` | **Stub** | `StubSpaceRepository` alimente les calculs tarifaires sans BD |
| `tests/test_reservation_service.py` | **Mock** | `MagicMock` vérifie les interactions entre le service et les dépôts |

---

## Endpoints REST

### Utilisateurs

| Méthode | URL | Description |
|---|---|---|
| `GET` | `/users/` | Lister tous les utilisateurs |
| `POST` | `/users/` | Créer un utilisateur |
| `GET` | `/users/{id}` | Obtenir un utilisateur |
| `POST` | `/users/{id}/credits` | Ajouter des crédits |

### Espaces

| Méthode | URL | Description |
|---|---|---|
| `GET` | `/spaces/` | Lister les espaces (filtre `?space_type=`) |
| `POST` | `/spaces/` | Créer un espace |
| `GET` | `/spaces/{id}` | Obtenir un espace |

### Réservations

| Méthode | URL | Description |
|---|---|---|
| `GET` | `/reservations/` | Lister toutes les réservations |
| `POST` | `/reservations/` | Créer une réservation |
| `GET` | `/reservations/{id}` | Obtenir une réservation |
| `DELETE` | `/reservations/{id}` | Annuler une réservation |
| `GET` | `/reservations/users/{user_id}` | Réservations d'un utilisateur |
| `POST` | `/reservations/estimate` | Estimer le coût d'un créneau |

### Types d'espaces disponibles

| Valeur | Label |
|---|---|
| `nomadic_desk` | Bureau Nomade |
| `meeting_room` | Salle de Réunion |
| `av_equipment` | Matériel Audiovisuel |
