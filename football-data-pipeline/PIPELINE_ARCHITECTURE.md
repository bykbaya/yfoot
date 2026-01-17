# Football Data Pipeline Architecture - Wave 1 Implementation

## Objectif Global
Pipeline d'extraction de données destiné au ML et IA pour l'analyse footballistique avancée.

## Wave 1 - Index & Stats (Fondation) ✅ EN COURS

### 1.1 Sources de Données Actuelles

#### ✅ Sources Opérationnelles
1. **Understat** - Stats avancées (xG, xA, tirs)
2. **StatsBomb** - Données événementielles détaillées
3. **FBref** - Stats complètes par match/joueur
4. **ESPN** - Calendrier et résultats
5. **MatchHistory** - Historique et cotes
6. **API-Football** - Données en temps réel

#### ⚠️ Sources avec Limitations
- **Football-Data.org** - API v4 nécessite abonnement
- **FotMob** - Blocage anti-scraping
- **Sofascore** - Blocage 403

### 1.2 Architecture du Data Lake

```
data_lake/
├── raw/                          # Données brutes (non modifiées)
│   ├── understat/
│   ├── statsbomb/
│   ├── fbref/
│   └── api_football/
│
├── bridge/                       # Tables de pont (ID mapping)
│   ├── bridge_match.parquet     # Mapping entre IDs de différentes sources
│   ├── bridge_team.parquet      # Mapping des équipes
│   └── bridge_player.parquet    # Mapping des joueurs
│
├── standardized/                 # Données standardisées
│   ├── dim_competition/
│   ├── dim_season/
│   ├── dim_team/
│   ├── dim_player/
│   ├── dim_referee/
│   └── dim_venue/
│
├── facts/                        # Tables de faits
│   ├── fact_match_stats/        # Stats agrégées par match
│   ├── fact_player_match_stats/ # Stats joueur par match
│   ├── fact_events/             # Événements (buts, passes, etc.)
│   └── fact_timeline/           # Timeline minute par minute
│
└── ml_features/                  # Features pour ML
    ├── team_form/               # Forme des équipes
    ├── player_form/             # Forme des joueurs
    └── match_context/           # Contexte du match
```

### 1.3 Schéma de la Bridge Table (Unique Match ID)

```python
BridgeMatch:
  - match_uuid: UUID (PK)           # ID universel unique
  - source_name: str                # Nom de la source
  - source_match_id: str            # ID dans la source
  - competition_name: str           # Compétition standardisée
  - season: str                     # Saison (format: 2020-2021)
  - match_date: datetime            # Date du match
  - home_team: str                  # Équipe domicile (standardisé)
  - away_team: str                  # Équipe extérieur (standardisé)
  - home_score: int                 # Score domicile
  - away_score: int                 # Score extérieur
  - match_hash: str                 # Hash(date + teams) pour déduplication
  - created_at: datetime
  - updated_at: datetime
```

## 1.4 Prochaines Étapes - Wave 1

### Phase 1A: Infrastructure du Data Lake ✅ PRIORITÉ
- [ ] Créer le module `data_lake.py` pour gérer la structure
- [ ] Implémenter `BridgeMatchManager` pour créer/gérer les UUIDs
- [ ] Implémenter `BridgeTeamManager` pour normaliser les noms d'équipes
- [ ] Implémenter `BridgePlayerManager` pour mapper les joueurs
- [ ] Créer un système de hashing pour identifier les doublons

### Phase 1B: Extraction avec Stats Joueurs ⏭️ SUIVANT
- [ ] Modifier extracteurs pour inclure player stats par match
- [ ] Understat: `read_player_match_stats()` déjà disponible
- [ ] FBref: `read_player_match_stats()` déjà disponible
- [ ] StatsBomb: Événements → Agrégation stats joueurs
- [ ] Standardiser les colonnes de stats joueurs

### Phase 1C: Standardisation des Données
- [ ] Créer des schémas Pydantic pour validation
- [ ] Normaliser les noms d'équipes (mapping dictionary)
- [ ] Normaliser les noms de joueurs (fuzzy matching)
- [ ] Créer les tables de dimensions (Dim*)
- [ ] Peupler FactMatchStats

### Phase 1D: Qualité des Données
- [ ] Validation automatique des données extraites
- [ ] Détection de doublons via match_hash
- [ ] Enrichissement croisé (merger plusieurs sources)
- [ ] Tests de cohérence (scores, dates, équipes)

## Wave 2 - Médias & Social (Futur)

### 2.1 Sources Média
- RSS feeds (L'Équipe, ESPN, Kicker, etc.)
- API Twitter/X pour sentiments
- Articles pré/post match

### 2.2 NLP Pipeline
- Named Entity Recognition (joueurs, équipes)
- Analyse de sentiment
- Topic modeling
- → FactEngagement

## Wave 3 - IA/ML (Futur)

### 3.1 Modèles ML
- Résumés automatiques post-match
- Player form & fatigue prediction
- Match storyline generation

### 3.2 Features Engineering
- Forme récente (5/10 derniers matchs)
- Head-to-head historique
- Calendrier (congestion)
- Contexte (classement, enjeux)

## Technologies Recommandées

### Stack Actuel
- Python 3.12
- pandas (manipulation données)
- requests (API calls)
- soccerdata (sources multiples)

### Stack à Ajouter (Phase 1)
- **DuckDB** ou **SQLite**: Data Lake léger (SQL sur Parquet)
- **Pydantic**: Validation et schémas de données
- **fastparquet** ou **pyarrow**: Format Parquet efficace
- **fuzzywuzzy**: Matching de noms d'équipes/joueurs
- **UUID**: Génération d'identifiants uniques

### Stack Future (Waves 2-3)
- **spaCy** ou **transformers**: NLP
- **scikit-learn** / **XGBoost**: ML classique
- **PyTorch** / **HuggingFace**: Deep Learning
- **MLflow**: Tracking des expériences ML
- **Airflow** ou **Dagster**: Orchestration

## Métriques de Succès - Wave 1

1. **Couverture**: 5+ sources de données intégrées ✅
2. **Historique**: Données depuis 2018 (3-5 saisons) ⏳
3. **Qualité**: <5% de doublons, >95% de matches avec stats
4. **Standardisation**: Format unifié pour toutes les sources
5. **Performance**: Pipeline complet en <30min pour 1 saison
6. **Identifiants**: 100% des matches ont un UUID unique

## Prochaine Action Immédiate

**Créer le système de Data Lake avec Bridge Tables** pour:
1. Générer des UUIDs uniques pour chaque match
2. Mapper les IDs entre sources
3. Détecter et gérer les doublons
4. Extraire les stats joueurs par match
5. Standardiser tous les formats

Cela posera les fondations solides pour les Waves 2 et 3.
