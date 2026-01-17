# Proposition d'Architecture : Entrepôt "Feature Store"

## 1. Concept : Le Match comme Dimension
Dans cette nouvelle architecture, nous passons d'une approche "Transactionnelle" (qui a joué ?) à une approche "Analytique" (quelles étaient les conditions ?).

*   **Dimension (`dim_match_context`)** : Contient le contexte immuable ou descriptif (Qui, Quand, Où, Météo, Arbitre).
*   **Table de Faits (`fact_analytics_vectors`)** : Contient les vecteurs de performance calculés. C'est ici que résident les "Deep Stats" (Spatio-Temporel, Dynamique, Jeu, Contexte).

### Diagramme Entité-Relation (ERD)

```mermaid
erDiagram
    dim_match_context ||--|| fact_analytics_vectors : "décrit"
    dim_team ||--|{ fact_analytics_vectors : "concerne"
    
    dim_match_context {
        int match_id PK
        string home_team_name
        string away_team_name
        date match_date
        string stadium_name
        string weather_summary
        int attendance
    }

    fact_analytics_vectors {
        int match_id FK
        int team_id FK
        string metric_type "Dynamique/Spatio/Jeu"
        
        %% Spatio-Temporel
        float travel_distance_km
        int rest_days
        float fatigue_index
        float home_fortress_index
        
        %% Dynamique (Momentum)
        float momentum_score
        float form_3_diff
        float form_5_diff
        float elo_rating
        
        %% Jeu (Game)
        float gdi_index
        float xg_proxy
        float rpe_index
        float shot_accuracy
        
        %% Contexte
        float implied_probability
        float market_uncertainty
    }
```

## 2. Visualisation de l'Entrepôt : "The Match DNA"
Pour visualiser cet entrepôt, imaginez une **"Carte d'Identité du Match" (Match DNA)** plutôt qu'un tableau de scores.

*   **Axe Radar** : Chaque catégorie (Spatio, Dynamique, Jeu) forme un axe.
*   **Heatmap Temporelle** : Visualiser l'évolution de ces métriques sur la saison pour une équipe.

### Exemple de Dashboard "Feature Store"
*   **Entrée** : Un Match ID.
*   **Sortie** : Un vecteur de 50 features normalisées (entre 0 et 1) prêtes pour le ML.
*   **Visuel** : Un "Code Barre" coloré où chaque barre est une feature (Rouge = Faible, Vert = Fort).

## 3. Comparaison des Entrepôts

| Caractéristique | Entrepôt 1 (Actuel) | Entrepôt 2 (Proposé - Feature Store) |
| :--- | :--- | :--- |
| **Modèle** | **Star Schema Classique** (Kimball) | **Feature Store / Wide Table** |
| **Grain** | Événement (Match / Stats Brutes) | Vecteur Analytique (Features Calculées) |
| **Rôle de "Match"** | Table de Fait (Ce qui s'est passé) | Dimension (Le conteneur du contexte) |
| **Contenu** | Buts, Tirs, Corners (Raw) | Momentum, GDI, Fatigue, Elo (Derived) |
| **Flexibilité** | Haute pour le Reporting BI (SQL) | Haute pour la Data Science (Python/ML) |
| **Latence** | Faible (Données brutes) | Moyenne (Nécessite calcul/ELT) |

## 4. Lequel est le mieux pour le Machine Learning ?

**Verdict : L'Entrepôt 2 (Feature Store) est largement supérieur pour le ML.**

### Pourquoi ?
1.  **Pré-calcul & Consistance** : Le ML a besoin de *features* (ex: "Moyenne des tirs sur 5 matchs"), pas de *raw data* (ex: "Tirs au match J"). L'Entrepôt 2 stocke directement ce que le modèle consomme. Cela évite le "Training-Serving Skew" (différence de calcul entre l'entraînement et la prédiction).
2.  **Normalisation** : Dans l'Entrepôt 2, les métriques comme le `Fatigue Index` ou le `Momentum` sont déjà standardisées, ce qui aide les algorithmes (comme les Réseaux de Neurones ou XGBoost) à converger plus vite.
3.  **Contextualisation** : En traitant le Match comme une dimension, on peut facilement enrichir le contexte (ajouter la météo ou la distance sans changer la structure des faits).

**Recommandation :** Gardez l'Entrepôt 1 pour le **Dashboard BI** (pour les humains) et construisez l'Entrepôt 2 pour entraîner vos **Modèles IA** (pour les machines).
