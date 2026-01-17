# Brouillon d'Essai : Architecture Systémique pour la Prédiction de Résultats Sportifs

## Introduction : Au-delà du Score
La prédiction de l'issue d'une rencontre de football (Victoire, Nul, Défaite) est un défi stochastique où le bruit statistique occulte souvent le signal. L'approche YFoot repose sur l'intégration de dimensions "extra-sportives" :
*   **Contextualisation Physique** : Impact de la météo (pluie, vent) sur la qualité technique.
*   **Domination Territoriale** : Utilisation du GDI (Game Dominance Index) comme proxy de pression.
*   **Dynamique Temporelle** : Momentum et efficacité de forme.

L'objectif est de créer une version "Base" robuste (Data Warehouse classique), puis d'évoluer vers une version "Advanced" intégrant un Agent intelligent (Grounded in Search). Cet agent comparera les prédictions du modèle avec les réalités de terrain collectées en temps réel pour affiner les probabilités.

---

## I. Architecture du Système : Du Data Lake à l'Entrepôt

### 1. Diagramme du Pipeline (Vision Globale)

```mermaid
graph TD
    subgraph "Sources"
        S1[CSV Historiques]
        S2[Scraping FBref/Understat]
        S3[API Météo/Guardian]
    end

    subgraph "Data Lake (Bronze)"
        DL[Stockage Brut - Par Source]
    end

    subgraph "Processing (Silver)"
        N[Normalisation des Entités]
        J[Jointures & Agrégations]
    end

    subgraph "Data Warehouse (Gold)"
        direction LR
        W1[BI Warehouse - Star Schema]
        W2[ML Warehouse - Feature Store]
    end

    subgraph "Application"
        D[Dashboard Streamlit]
        A[Agent Search/ML]
    end

    S1 & S2 & S3 --> DL
    DL --> N --> J
    J --> W1 & W2
    W1 & W2 --> D & A
```

### 2. Schéma en Étoile (BI Warehouse)
Le schéma en étoile est optimisé pour l'analyse descriptive humaine :
*   **Fait** : `fact_match` (scores, stats de base).
*   **Dimensions** : `dim_team`, `dim_stadium`, `dim_date`, `dim_competition`.
Ce choix permet une granularité par équipe ou par stade tout en minimisant la complexité des requêtes SQL.

---

## II. Ingénierie des Données (ETL/ELT)

### 1. Stratégie du Data Lake "By Analysis"
Plutôt que d'ingérer directement dans l'entrepôt, nous privilégions un **Data Lake avant ETL** (Couche Bronze).
*   **Pourquoi ?** Garantir la qualité. En stockant une table brute *par source*, nous pouvons auditer les erreurs de scraping sans polluer la base de production.
*   **Croisement** : Le croisement s'effectue dans la couche Silver après normalisation des noms d'équipes (Entity Resolution).

### 2. Spécialisation des Sorties
Nous distinguons deux entrepôts par objectif analytique :
1.  **Entrepôt SQL (DuckDB)** : Pour le reporting et les agrégats rapides de fenêtres glissantes (Rolling Stats).
2.  **Entrepôt NoSQL (Feature Store)** : Pour le ML, où chaque ligne est un vecteur indépendant prêt pour l'entraînement (Vecteur Équipe-Match).

---

## III. Processus de Collecte : Stratégies de Sourcing

### 1. Accès aux Données Gratuites vs Payantes
*   **Gratuit** : Kaggle (Historique), The Guardian Open Platform (News textuelles), Football-Data.io (Cotes/Résultats).
*   **Payant (Enterprise)** : Sportradar ou Opta pour des données de tracking (x,y) en haute fréquence.
*   **Exemple API (Guardian)** : Utilisation d'un header `api-key` pour récupérer les métadonnées de match via REST.

### 2. Stratégies de Scraping et Consolidation
*   **Scripts** : Utilisation de `Playwright` ou `BeautifulSoup` pour capturer la structure des tables FBref.
*   **Consolidation** : Utilisation du partitionnement par date pour éviter de re-scrapper des données historiques déjà validées.
*   **Intégration DSG (Data Strategy Global)** : Alignement des données sur un "Standard de Vérité" unique, où chaque donnée textuelle (NLP) est rattachée à un ID match unique.

---

## IV. Recommandations et Questions pour Affinage

### Recommandations :
1.  **Hybridité** : Ne vous contentez pas d'un modèle ML pur ; utilisez le tableau de bord pour une validation "Humaine" des outliers.
2.  **Sécurité** : Implémenter un système de hashage des IDs pour garantir que les données expérimentales puissent être comparées sans risque de collision.

### Questions pour l'Utilisateur :
1.  **Agent Search** : Souhaitez-vous que l'agent recherche des informations spécifiques comme les compositions d'équipe probables (Line-ups) juste avant le match ?
2.  **NoSQL** : Pour l'entrepôt spécialisé, préférez-vous rester sous DuckDB (colonnaire) ou explorer une base de données de graphes pour les relations entre joueurs ?
3.  **DSG** : Doit-on inclure un volet sur la gouvernance des données (RGPD/Protection des données sportives) ?
