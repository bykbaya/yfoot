# Rapport Technique : Architecture et Implémentation du Système Prédictif YFoot

Ce document détaille les choix techniques, l'architecture des données et les méthodologies d'ingénierie mises en œuvre dans le cadre du projet YFoot. Il présente une analyse factuelle de la chaîne de traitement, de la collecte des données à la visualisation pré-analytique.

---

## 1. Stratégie d'Acquisition et de Normalisation des Données

### Architecture d'Acquisition Hybride
Le pipeline d'ingestion ("Bronze Layer") orchestre la collecte de trois typologies de données distinctes pour construire une vue à 360° du match :

1.  **Données Structurelles (Base de Référence)** :
    *   **Source** : Fichiers CSV statiques (ex: `Premier League Matches 2018-2019 Stats.csv`, `Club Football Match Data 2000-2025.csv`).
    *   **Technologie** : Chargement via `duckdb.read_csv_auto()` avec inférence de type automatique.
    *   **Rôle** : Fournir le squelette historique fiable (résultats officiels, dates) et servir de "Truth Source" pour les clés primaires.

2.  **Données Détaillées (Scraping)** :
    *   **Source** : Logs de scraping massif issus de FBref et Understat (stockés sous forme de partitionnement hiérarchique `DATA_OUTPUT_DIR/{Source}/**/*.csv`).
    *   **Technologie** : Ingestion par pattern matching (`glob`) et union automatique (`union_by_name=True`) pour gérer l'évolution des schémas de données scrapés dans le temps.
    *   **Rôle** : Apporter la granularité fine (xG, tirs, possession, stats joueurs) absente des résumés de matchs classiques.

3.  **Données Contextuelles Exogènes** :
    *   **Géospatial** : Fichier `stadiums.csv` contenant les coordonnées Lat/Lon précises pour le calcul de distances géodésiques.
    *   **Météorologique** : Service API (`WeatherService`) injectant les conditions historiques (température, précipitations) basées sur le timestamp et la géolocalisation du stade.

### Protocole de Normalisation des Entités (Entity Solution)
La fragmentation des dénominations d'équipes est le principal obstacle à l'intégrité des données dans l'analyse sportive multi-sources. Pour résoudre ce problème, une couche de normalisation déterministe a été implémentée dans la "Silver Layer".

*   **Mécanisme Technique** : Création d'une table de mapping persistante `dim_team_mapping` au sein de DuckDB.
*   **Algorithme** :
    *   Utilisation d'un dictionnaire de correspondance strict (`clean_mapping`) au lieu de la distance de Levenshtein (trop risquée pour des entités proches comme "Man Utd" vs "Man City").
    *   **Exemples de Résolution** :
        *   `Man Utd`, `Manchester Utd`, `Man United` → **Manchester United** (Forme Canonique)
        *   `Spurs`, `Tottenham` → **Tottenham Hotspur**
        *   `Wolves` → **Wolverhampton Wanderers**
*   **Application SQL** : Cette table de dimension est jointe (`LEFT JOIN`) à chaque source brute lors de la création des tables de faits, garantissant que toutes les clés étrangères `team_name` sont alignées sur un référentiel unique avant toute agrégation. Sans cette étape rigoureuse, les calculs de fenêtre glissante (ex: forme sur 5 matchs) seraient mathématiquement faux.
---

## 2. Infrastructure de Stockage : Choix de DuckDB

L'infrastructure repose sur **DuckDB**, un système de gestion de base de données SQL OLAP (Online Analytical Processing) "in-process".

### Justification Technique
1.  **Exécution Vectorisée** : Contrairement aux bases de données orientées lignes (SQLite, PostgreSQL), DuckDB utilise un stockage colonnaire et un moteur d'exécution vectorisé. Cela permet de traiter des agrégations complexes (fenêtres glissantes) sur des millions de lignes avec une latence minimale.
2.  **Architecture "In-Process"** : L'absence de serveur dédié simplifie le déploiement. La base de données réside dans un fichier unique, facile à versionner et à transporter, ce qui est optimal pour un environnement de R&D et de prototypage rapide.
3.  **Support SQL Analytique** : DuckDB offre un support natif avancé pour les fonctions de fenêtrage (`WINDOW functions`), essentielles pour le calcul des métriques temporelles (forme, momentum).

---

## 3. Architecture des Données : Du Star Schema au Feature Store

Le projet a fait évoluer son modèle de données d'une approche BI traditionnelle vers une architecture orientée Machine Learning.

### Étape 1 : Entrepôt BI (Schéma en Étoile)
Initialement, un schéma de type Kimball a été mis en place pour le reporting :
*   **Table de Faits** : `fact_match` (grain : le match).
*   **Dimensions** : `dim_team`, `dim_date`, `dim_stadium`, `dim_competition`.
*   **Usage** : Permet des requêtes SQL standards pour l'analyse descriptive (ex: "Nombre de buts par équipe par saison").

### Étape 2 : Feature Store (Entrepôt ML)
Pour répondre aux besoins prédictifs, une seconde structure a été implémentée :
*   **Table de Faits** : `fact_analytics_vectors` (grain : vecteur équipe-match).
*   **Dimension Contextuelle** : `dim_match_context`.
*   **Justification** : Les modèles de ML nécessitent des données dénormalisées ("platemap"). Cette structure pré-calcule les vecteurs de caractéristiques (features) pour chaque observation, éliminant le besoin de calculs complexes au moment de l'inférence (réduction du *Training-Serving Skew*).

---

## 4. Ingénierie des Caractéristiques (Feature Engineering)

Le pipeline transforme les données brutes en indicateurs prédictifs (Features) basés sur des concepts statistiques.

### Métriques de Dynamique
*   **Momentum** : Calculé comme la dérivée de la forme récente (différence entre la moyenne de points à court terme et à moyen terme). Il capture la tendance non-linéaire de la performance.
*   **RPE (Recent Points Efficiency)** : Ratio entre les points obtenus et la domination statistique réelle (différentiel de buts/tirs). Sert à identifier les sur-performances statistiques (chance) susceptibles de subir une régression vers la moyenne.

### Métriques de Domination
*   **GDI (Game Dominance Index)** : Agrégation normalisée des différentiels de tirs et de corners. Ce proxy continu offre un signal plus dense et moins bruité que le score binaire (Victoire/Défaite) pour évaluer la force d'une équipe.

### Métriques Contextuelles
*   **Indice de Fatigue** : Modèle linéaire combinant la distance de voyage (formule de Haversine) et le nombre de jours de repos.
*   **Probabilité Implicite** : Inverse des cotes du marché ($1/Cote$). Utilisée comme *baseline* (apriori bayésien) pour le modèle.

---

## 5. Visualisation et Validation Pré-Analytique

Avant toute modélisation, une interface de visualisation (Dashboard Streamlit) a été développée pour l'Analyse Exploratoire des Données (EDA).

### Rôle Factuel de la Visualisation
1.  **Validation de l'Ingénierie** : Les graphiques (ex: trajectoires de Momentum) permettent de vérifier visuellement la cohérence des calculs algorithmiques par rapport à la réalité historique connue.
2.  **Détection de Biais** : La visualisation des distributions permet d'identifier les outliers ou les biais de données (ex: erreur de scraping) avant qu'ils ne polluent l'entraînement du modèle.
3.  **Interprétabilité** : Fournir une représentation graphique des vecteurs complexes (Radars de performance) aide à l'explicabilité des décisions futures du modèle (XAI - Explainable AI).

---

## Conclusion
L'architecture YFoot combine la rigueur d'un entrepôt de données SQL optimisé (DuckDB) avec des pratiques modernes de MLOps (Feature Store). L'approche privilégie la création de métriques dérivées robustes (GDI, Momentum) plutôt que l'utilisation de données brutes bruitées, augmentant ainsi théoriquement la capacité prédictive des modèles de Machine Learning en aval.
