# Documentation Technique : Data Warehouse Football & Pipeline ML

Ce document détaille l'architecture, les choix techniques et l'utilisation du Data Warehouse pour le Machine Learning.

## 1. Architecture de Données (Pipeline)

Le projet suit une architecture **ELT (Extract, Load, Transform)** moderne divisée en trois couches :

### A. Couche Bronze (Raw Layer)
**Objectif** : Ingérer les données brutes sans modification.
*   **Sources** :
    *   Fichiers CSV historiques (2000-2025).
    *   Données détaillées Premier League (2018-2019).
    *   **Données Scrapées** : Ingestion automatique des fichiers `match_stats.csv` provenant de FBref et Understat.
*   **Stockage** : Tables `raw_club_matches`, `raw_fbref_matches`, etc. dans DuckDB.

### B. Couche Silver (Staging Layer)
**Objectif** : Nettoyage, normalisation et structuration.
*   **Normalisation** :
    *   **Équipes** : Mapping des noms hétérogènes (ex: "Man Utd", "Manchester Utd" ➔ "Manchester United").
    *   **Compétitions** : Mapping des codes (ex: "E0" ➔ "Premier League").
*   **Identifiants Uniques** : Génération de `match_id` via hash MD5 (Date + Équipe Domicile + Équipe Extérieur) pour dédoublonner les matchs entre les sources.
*   **Modélisation** : Création des tables de faits et dimensions (voir section Data Warehouse).

### C. Couche Gold (Marts Layer)
**Objectif** : Vues analytiques prêtes à l'emploi.
*   **`mart_premier_league_recent`** : Vue filtrée pour l'analyse humaine.
*   **`mart_ml_features`** : Vue optimisée pour l'entraînement de modèles IA.

---

## 2. Décisions MVP (Minimum Viable Product)

Pour cette première version, plusieurs choix stratégiques ont été faits :

1.  **Moteur DuckDB** : Choisi pour sa performance analytique (OLAP), son exécution "in-process" (pas de serveur à gérer) et son intégration native avec Python et Pandas.
2.  **Focus Premier League** : Limitation initiale aux données de la Premier League et aux 5 dernières saisons pour valider le pipeline rapidement avant d'étendre aux autres ligues.
3.  **Normalisation Stricte** : Priorité donnée à la qualité de la donnée (noms d'équipes unifiés) plutôt qu'à la quantité, pour garantir des jointures fiables.

---

## 3. Le Data Warehouse (Star Schema)

L'entrepôt de données est structuré selon un **Schéma en Étoile**, idéal pour les requêtes analytiques rapides.

### Tables de Faits (Le "Quoi")
*   **`fact_match`** : Informations au niveau du match (Date, Équipes, Scores, Résultat, Cotes).
*   **`fact_team_match_stats`** : Statistiques détaillées par équipe et par match (Tirs, Corners, xG, Fautes). C'est la table la plus riche pour le ML.

### Tables de Dimensions (Le "Qui", "Où", "Quand")
*   **`dim_team`** : Référentiel unique des équipes.
*   **`dim_competition`** : Référentiel des ligues.
*   **`dim_date`** : Calendrier, saisons, jours de la semaine.

---

## 4. Utilisation pour le Machine Learning (ML)

Le Data Warehouse a été conçu pour alimenter directement des pipelines de Machine Learning grâce au Mart **`mart_ml_features`**.

### Comment l'utiliser ?
Ce Mart pré-calcule des "features" (variables explicatives) complexes pour éviter aux Data Scientists de le faire manuellement.

**Contenu du Dataset ML :**
1.  **Target (Cible)** :
    *   `goals`, `opponent_goals` (pour prédire le score).
    *   `result` (Victoire/Nul/Défaite - dérivable).
2.  **Features Temporelles (Rolling Windows)** :
    *   Moyenne des buts marqués sur les 5 derniers matchs (`avg_goals_last_5`).
    *   Moyenne des tirs / tirs cadrés sur les 5 derniers matchs.
    *   Moyenne des buts encaissés (force défensive).
3.  **Features de Contexte** :
    *   `is_home` : Avantage du terrain.
    *   `elo` : Force relative de l'équipe au moment du match.
    *   `odds_win` : Probabilité implicite du marché (bookmakers).

### Exemple de Pipeline ML
```python
import pandas as pd
import duckdb
from sklearn.ensemble import RandomForestClassifier

# 1. Chargement des données préparées
con = duckdb.connect("football.db")
df = con.execute("SELECT * FROM mart_ml_features WHERE date_id > 20200101").df()

# 2. Préparation
X = df[['avg_goals_last_5', 'avg_shots_last_5', 'current_elo', 'is_home']]
y = (df['goals'] > df['opponent_goals']).astype(int) # 1 si Victoire, 0 sinon

# 3. Entraînement
model = RandomForestClassifier()
model.fit(X, y)
```

Cette architecture permet d'itérer très vite sur les modèles car **80% du travail de Data Engineering est déjà automatisé** dans le Data Warehouse.
