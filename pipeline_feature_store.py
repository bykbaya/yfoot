import duckdb
import os
import pandas as pd
import numpy as np

# Configuration
DB_PATH = "football.db"
EXPORT_DIR = "/Users/yabsaka/Desktop/yfoot/football-data-pipeline/data_output/feature_store"

def get_connection():
    """Establishes a connection to the DuckDB database."""
    return duckdb.connect(DB_PATH)

def build_feature_store(con):
    """Builds the Feature Store (Warehouse 2) from existing Experimental Marts."""
    print("--- Starting Feature Store Build (Warehouse 2) ---")
    
    # Ensure output directory exists
    if not os.path.exists(EXPORT_DIR):
        os.makedirs(EXPORT_DIR)

    # 1. Create Dimension: dim_match_context
    # This table holds the immutable context of the match.
    print("Creating dim_match_context...")
    con.execute("""
        CREATE OR REPLACE TABLE dim_match_context AS
        SELECT 
            match_id,
            date_id,
            home_name as home_team_name,
            away_name as away_team_name,
            home_score,
            away_score,
            temperature_c,
            precipitation_mm,
            is_raining,
            home_capacity as stadium_capacity,
            travel_distance_km
        FROM mart_experimental_features
    """)
    
    # 2. Create Fact: fact_analytics_vectors
    # This table holds the calculated features in a "Long" format (Team-Match grain).
    # We unpivot the Home and Away stats from mart_experimental_features.
    print("Creating fact_analytics_vectors...")
    
    # We need to join back to get team_ids if needed, but names are fine for now.
    # We will create two SELECTs (one for Home, one for Away) and UNION them.
    
    con.execute("""
        CREATE OR REPLACE TABLE fact_analytics_vectors AS
        
        -- Home Team Vector
        SELECT
            match_id,
            home_team_id as team_id,
            home_name as team_name,
            'Home' as venue,
            
            -- Spatio-Temporal
            0 as travel_distance_km, -- Home team doesn't travel
            home_rest_days as rest_days,
            0 as fatigue_index, -- Home team has 0 fatigue from travel
            home_fortress_index as fortress_index,
            
            -- Dynamique (Momentum)
            home_momentum as momentum_score,
            form_3_diff as form_3_diff_vs_opponent, -- This is relative
            
            -- Jeu (Game)
            gdi_rolling as gdi_index, -- Positive for Home
            home_xg as xg_proxy,
            home_rpe as rpe_index,
            home_shot_accuracy as shot_accuracy,
            
            -- Contexte
            implied_prob_home as implied_probability,
            bookmaker_margin as market_uncertainty,
            
            -- Outcome (Target for ML)
            CASE 
                WHEN home_score > away_score THEN 1 
                WHEN home_score = away_score THEN 0.5 
                ELSE 0 
            END as result_points
            
        FROM mart_experimental_features
        
        UNION ALL
        
        -- Away Team Vector
        SELECT
            match_id,
            away_team_id as team_id,
            away_name as team_name,
            'Away' as venue,
            
            -- Spatio-Temporal
            travel_distance_km,
            away_rest_days as rest_days,
            away_fatigue_index as fatigue_index,
            0 as fortress_index, -- Away team has no fortress advantage here
            
            -- Dynamique (Momentum)
            away_momentum as momentum_score,
            -form_3_diff as form_3_diff_vs_opponent, -- Invert for Away
            
            -- Jeu (Game)
            -gdi_rolling as gdi_index, -- Invert for Away
            away_xg as xg_proxy,
            away_rpe as rpe_index,
            away_shot_accuracy as shot_accuracy,
            
            -- Contexte
            implied_prob_away as implied_probability,
            bookmaker_margin as market_uncertainty,
            
            -- Outcome (Target for ML)
            CASE 
                WHEN away_score > home_score THEN 1 
                WHEN away_score = home_score THEN 0.5 
                ELSE 0 
            END as result_points
            
        FROM mart_experimental_features
    """)
    
    # Export
    print("Exporting Feature Store Tables...")
    con.execute(f"COPY dim_match_context TO '{EXPORT_DIR}/dim_match_context.csv' (HEADER, DELIMITER ',')")
    con.execute(f"COPY fact_analytics_vectors TO '{EXPORT_DIR}/fact_analytics_vectors.csv' (HEADER, DELIMITER ',')")
    
    print("--- Feature Store Build Complete ---")

def main():
    con = get_connection()
    try:
        build_feature_store(con)
    except Exception as e:
        print(f"Error: {e}")
    finally:
        con.close()

if __name__ == "__main__":
    main()
