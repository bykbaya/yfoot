import duckdb
import os
import glob
import pandas as pd
import numpy as np
import math
from weather_service import WeatherService
from nlp_service import GuardianNLPService
from rating_service import PlayerRatingService

# Configuration
DB_PATH = "football_advanced.db"
# Using absolute paths as per user environment
CSV_PATH_CLUB = "/Users/yabsaka/Desktop/yfoot/Club Football Match Data 2000-2025 (1).csv"
CSV_PATH_PL = "/Users/yabsaka/Desktop/yfoot/Premier League Matches 2018-2019 Stats.csv"
DATA_OUTPUT_DIR = "/Users/yabsaka/Desktop/yfoot/football-data-pipeline/data_output"
EXPORT_DIR = "/Users/yabsaka/Desktop/yfoot/football-data-pipeline/data_output/gold_marts"

def get_connection():
    """Establishes a connection to the DuckDB database."""
    return duckdb.connect(DB_PATH)

def create_normalization_macro(con):
    """Creates a SQL Macro or Table for normalization."""
    # Let's create a persistent mapping table for better manageability
    con.execute("CREATE OR REPLACE TABLE dim_team_mapping (original_name VARCHAR, normalized_name VARCHAR)")
    
    # Populate it
    clean_mapping = {
        "Man Utd": "Manchester United",
        "Man United": "Manchester United",
        "Manchester Utd": "Manchester United",
        "Utd": "United",
        "Nott'm Forest": "Nottingham Forest",
        "Nottm Forest": "Nottingham Forest",
        "Sheff Utd": "Sheffield United",
        "Sheffield Utd": "Sheffield United",
        "Wolves": "Wolverhampton Wanderers",
        "Wolverhampton": "Wolverhampton Wanderers",
        "Spurs": "Tottenham Hotspur",
        "Tottenham": "Tottenham Hotspur",
        "West Ham": "West Ham United",
        "Brighton": "Brighton & Hove Albion",
        "Leeds": "Leeds United",
        "Leicester": "Leicester City",
        "Newcastle": "Newcastle United",
        "Norwich": "Norwich City",
        "QPR": "Queens Park Rangers",
        "Blackburn": "Blackburn Rovers",
        "Bolton": "Bolton Wanderers",
        "Cardiff": "Cardiff City",
        "Huddersfield": "Huddersfield Town",
        "Swansea": "Swansea City",
        "Wigan": "Wigan Athletic",
        "Hull": "Hull City",
        "Stoke": "Stoke City",
        "West Brom": "West Bromwich Albion",
        "Birmingham": "Birmingham City",
        "Derby": "Derby County",
        "Portsmouth": "Portsmouth FC",
        "Reading": "Reading FC",
        "Watford": "Watford FC",
        "Middlesbrough": "Middlesbrough FC",
        "Sunderland": "Sunderland AFC",
        "Charlton": "Charlton Athletic",
        "Fulham": "Fulham FC",
        "Bournemouth": "AFC Bournemouth"
    }
    
    # Insert
    for k, v in clean_mapping.items():
        con.execute("INSERT INTO dim_team_mapping VALUES (?, ?)", [k, v])

def ingest_raw_layer(con):
    """Ingests raw CSV files into the Bronze layer."""
    print("--- Starting Raw Layer Ingestion ---")
    
    # Ingest Club Football Data
    if os.path.exists(CSV_PATH_CLUB):
        print(f"Ingesting: {os.path.basename(CSV_PATH_CLUB)}")
        con.execute(f"CREATE OR REPLACE TABLE raw_club_matches AS SELECT * FROM read_csv_auto('{CSV_PATH_CLUB}', ignore_errors=True)")
        count = con.execute("SELECT COUNT(*) FROM raw_club_matches").fetchone()[0]
        print(f"  -> Loaded {count} rows into 'raw_club_matches'")
    else:
        print(f"ERROR: File not found at {CSV_PATH_CLUB}")

    # Ingest PL 18/19 Data
    if os.path.exists(CSV_PATH_PL):
        print(f"Ingesting: {os.path.basename(CSV_PATH_PL)}")
        con.execute(f"CREATE OR REPLACE TABLE raw_pl_1819 AS SELECT * FROM read_csv_auto('{CSV_PATH_PL}', ignore_errors=True)")
        count = con.execute("SELECT COUNT(*) FROM raw_pl_1819").fetchone()[0]
        print(f"  -> Loaded {count} rows into 'raw_pl_1819'")
    else:
        print(f"ERROR: File not found at {CSV_PATH_PL}")
        
    print("--- Raw Layer Ingestion Complete ---\n")

def ingest_scraped_data(con):
    """Ingests scraped data from data_output directory."""
    print("--- Starting Scraped Data Ingestion ---")
    
    # 1. FBref
    print("Ingesting FBref data...")
    fbref_files = glob.glob(os.path.join(DATA_OUTPUT_DIR, "FBref", "**", "match_stats.csv"), recursive=True)
    if fbref_files:
        try:
            files_str = "', '".join(fbref_files)
            query = f"CREATE OR REPLACE TABLE raw_fbref_matches AS SELECT * FROM read_csv_auto(['{files_str}'], union_by_name=True, filename=True)"
            con.execute(query)
            count = con.execute("SELECT COUNT(*) FROM raw_fbref_matches").fetchone()[0]
            print(f"  -> Loaded {count} rows from {len(fbref_files)} FBref files")
        except Exception as e:
            print(f"  [ERROR] Failed to ingest FBref: {e}")
    else:
        print("  No FBref files found.")

    # 2. Understat
    print("Ingesting Understat data...")
    understat_files = glob.glob(os.path.join(DATA_OUTPUT_DIR, "Understat", "**", "match_stats.csv"), recursive=True)
    if understat_files:
        try:
            files_str = "', '".join(understat_files)
            query = f"CREATE OR REPLACE TABLE raw_understat_matches AS SELECT * FROM read_csv_auto(['{files_str}'], union_by_name=True, filename=True)"
            con.execute(query)
            count = con.execute("SELECT COUNT(*) FROM raw_understat_matches").fetchone()[0]
            print(f"  -> Loaded {count} rows from {len(understat_files)} Understat files")
        except Exception as e:
            print(f"  [ERROR] Failed to ingest Understat: {e}")
    else:
        print("  No Understat files found.")
        
    print("--- Scraped Data Ingestion Complete ---\n")

def create_competition_mapping(con):
    """Creates a mapping table for competition names."""
    con.execute("CREATE OR REPLACE TABLE dim_competition_mapping (original_code VARCHAR, normalized_name VARCHAR)")
    
    # Mapping based on standard football data codes
    comp_mapping = {
        "E0": "Premier League",
        "E1": "Championship",
        "E2": "League One",
        "E3": "League Two",
        "EC": "Conference",
        "F1": "Ligue 1",
        "F2": "Ligue 2",
        "D1": "Bundesliga",
        "D2": "2. Bundesliga",
        "I1": "Serie A",
        "I2": "Serie B",
        "SP1": "La Liga",
        "SP2": "Segunda Division",
        "N1": "Eredivisie",
        "P1": "Primeira Liga",
        "B1": "Belgian Pro League",
        "T1": "Super Lig",
        "G1": "Super League (Greece)",
        "SC0": "Scottish Premiership",
        "SC1": "Scottish Championship",
        "SC2": "Scottish League One",
        "SC3": "Scottish League Two"
    }
    
    for k, v in comp_mapping.items():
        con.execute("INSERT INTO dim_competition_mapping VALUES (?, ?)", [k, v])

def transform_silver_layer(con):
    """Transforms raw data into Silver layer (Dimensions and Facts)."""
    print("--- Starting Silver Layer Transformation ---")
    
    # 0. Create Normalization Mappings
    create_normalization_macro(con)
    create_competition_mapping(con)
    
    # 1. DimTeam
    print("Creating DimTeam...")
    con.execute("""
        CREATE OR REPLACE TABLE dim_team AS
        WITH all_raw_teams AS (
            SELECT DISTINCT HomeTeam as team_name FROM raw_club_matches
            UNION
            SELECT DISTINCT AwayTeam as team_name FROM raw_club_matches
            UNION
            SELECT DISTINCT home_team_name as team_name FROM raw_pl_1819
            UNION
            SELECT DISTINCT away_team_name as team_name FROM raw_pl_1819
        ),
        normalized_teams AS (
            SELECT 
                team_name as original_name,
                COALESCE(m.normalized_name, team_name) as final_name
            FROM all_raw_teams t
            LEFT JOIN dim_team_mapping m ON t.team_name = m.original_name
        )
        SELECT DISTINCT
            md5(final_name) as team_id,
            final_name as team_name
        FROM normalized_teams
        WHERE final_name IS NOT NULL
    """)
    
    # 2. DimCompetition
    print("Creating DimCompetition...")
    con.execute("""
        CREATE OR REPLACE TABLE dim_competition AS
        WITH raw_comps AS (
            SELECT DISTINCT Division as code FROM raw_club_matches WHERE Division IS NOT NULL
            UNION
            SELECT 'E0'
        )
        SELECT 
            md5(code) as competition_id,
            COALESCE(m.normalized_name, code) as competition_name
        FROM raw_comps c
        LEFT JOIN dim_competition_mapping m ON c.code = m.original_code
    """)
    
    # 3. DimDate
    print("Creating DimDate...")
    con.execute("""
        CREATE OR REPLACE TABLE dim_date AS
        WITH distinct_dates AS (
            SELECT DISTINCT MatchDate as date_val FROM raw_club_matches WHERE MatchDate IS NOT NULL
            UNION
            -- PL Data format: "Aug 10 2018 - 7:00pm"
            -- We extract the date part "Aug 10 2018" and parse it.
            -- DuckDB's strptime can handle this. %b %d %Y
            SELECT DISTINCT CAST(strptime(split_part(date_GMT, ' - ', 1), '%b %d %Y') AS DATE) 
            FROM raw_pl_1819 WHERE date_GMT IS NOT NULL
        )
        SELECT
            CAST(strftime(date_val, '%Y%m%d') AS INTEGER) as date_id,
            date_val as full_date,
            day(date_val) as day,
            month(date_val) as month,
            year(date_val) as year,
            CASE 
                WHEN month(date_val) >= 8 THEN year(date_val) || '-' || (year(date_val) + 1)
                ELSE (year(date_val) - 1) || '-' || year(date_val)
            END as season
        FROM distinct_dates
    """)

    # 4. FactMatch
    print("Creating FactMatch...")
    con.execute("""
        CREATE OR REPLACE TABLE fact_match AS
        WITH normalized_source AS (
            SELECT
                MatchDate,
                COALESCE(hm.normalized_name, HomeTeam) as home_team_norm,
                COALESCE(am.normalized_name, AwayTeam) as away_team_norm,
                Division,
                FTHome, FTAway, FTResult, HomeElo, AwayElo, OddHome, OddDraw, OddAway
            FROM raw_club_matches r
            LEFT JOIN dim_team_mapping hm ON r.HomeTeam = hm.original_name
            LEFT JOIN dim_team_mapping am ON r.AwayTeam = am.original_name
            WHERE MatchDate IS NOT NULL
        )
        SELECT
            md5(CAST(MatchDate AS VARCHAR) || home_team_norm || away_team_norm) as match_id,
            CAST(strftime(MatchDate, '%Y%m%d') AS INTEGER) as date_id,
            md5(Division) as competition_id,
            md5(home_team_norm) as home_team_id,
            md5(away_team_norm) as away_team_id,
            FTHome as home_score,
            FTAway as away_score,
            FTResult as result,
            HomeElo as home_elo,
            AwayElo as away_elo,
            OddHome as odd_home,
            OddDraw as odd_draw,
            OddAway as odd_away
        FROM normalized_source
    """)

    # 5. FactTeamMatchStats
    print("Creating FactTeamMatchStats...")
    con.execute("""
        CREATE OR REPLACE TABLE fact_team_match_stats AS
        WITH normalized_source AS (
            SELECT
                MatchDate,
                COALESCE(hm.normalized_name, HomeTeam) as home_team_norm,
                COALESCE(am.normalized_name, AwayTeam) as away_team_norm,
                *
            FROM raw_club_matches r
            LEFT JOIN dim_team_mapping hm ON r.HomeTeam = hm.original_name
            LEFT JOIN dim_team_mapping am ON r.AwayTeam = am.original_name
            WHERE MatchDate IS NOT NULL
        )
        -- Home Team Stats
        SELECT
            md5(CAST(MatchDate AS VARCHAR) || home_team_norm || away_team_norm) as match_id,
            md5(home_team_norm) as team_id,
            md5(away_team_norm) as opponent_id,
            TRUE as is_home,
            FTHome as goals,
            FTAway as opponent_goals,
            HomeShots as shots,
            HomeTarget as shots_on_target,
            HomeCorners as corners,
            HomeFouls as fouls,
            HomeYellow as yellow_cards,
            HomeRed as red_cards,
            HomeElo as elo,
            OddHome as odds_win,
            OddDraw as odds_draw,
            OddAway as odds_loss
        FROM normalized_source
        
        UNION ALL
        
        -- Away Team Stats
        SELECT
            md5(CAST(MatchDate AS VARCHAR) || home_team_norm || away_team_norm) as match_id,
            md5(away_team_norm) as team_id,
            md5(home_team_norm) as opponent_id,
            FALSE as is_home,
            FTAway as goals,
            FTHome as opponent_goals,
            AwayShots as shots,
            AwayTarget as shots_on_target,
            AwayCorners as corners,
            AwayFouls as fouls,
            AwayYellow as yellow_cards,
            AwayRed as red_cards,
            AwayElo as elo,
            OddAway as odds_win,
            OddDraw as odds_draw,
            OddHome as odds_loss
        FROM normalized_source
    """)
    
    print("--- Silver Layer Transformation Complete ---\n")

def build_gold_layer(con):
    """Builds Gold Layer Marts (Views/Tables for Analysis)."""
    print("--- Starting Gold Layer Build ---")
    
    # 1. Mart: Premier League Matches (Last 5 Seasons)
    print("Creating Mart: mart_premier_league_recent...")
    con.execute("""
        CREATE OR REPLACE TABLE mart_premier_league_recent AS
        SELECT 
            m.match_id,
            d.full_date,
            d.season,
            ht.team_name as home_team,
            away_t.team_name as away_team,
            m.home_score,
            m.away_score,
            m.result,
            m.home_elo,
            m.away_elo,
            m.odd_home,
            m.odd_draw,
            m.odd_away
        FROM fact_match m
        JOIN dim_date d ON m.date_id = d.date_id
        JOIN dim_competition c ON m.competition_id = c.competition_id
        JOIN dim_team ht ON m.home_team_id = ht.team_id
        JOIN dim_team away_t ON m.away_team_id = away_t.team_id
        WHERE c.competition_name = 'Premier League'
          AND d.year >= 2019
        ORDER BY d.date_id DESC
    """)
    
    # 2. Mart: ML Features (Team Performance Rolling Stats)
    print("Creating Mart: mart_ml_features...")
    con.execute("""
        CREATE OR REPLACE TABLE mart_ml_features AS
        WITH team_stats AS (
            SELECT 
                t.match_id,
                t.team_id,
                d.date_id,
                t.is_home,
                t.goals,
                t.opponent_goals,
                t.shots,
                t.shots_on_target,
                t.corners,
                t.elo,
                t.odds_win
            FROM fact_team_match_stats t
            JOIN fact_match m ON t.match_id = m.match_id
            JOIN dim_date d ON m.date_id = d.date_id
            JOIN dim_competition c ON m.competition_id = c.competition_id
            WHERE c.competition_name = 'Premier League'
        )
        SELECT
            match_id,
            team_id,
            date_id,
            is_home,
            goals,
            AVG(goals) OVER (
                PARTITION BY team_id 
                ORDER BY date_id 
                ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING
            ) as avg_goals_last_5,
            AVG(shots) OVER (
                PARTITION BY team_id 
                ORDER BY date_id 
                ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING
            ) as avg_shots_last_5,
            AVG(shots_on_target) OVER (
                PARTITION BY team_id 
                ORDER BY date_id 
                ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING
            ) as avg_sot_last_5,
            AVG(corners) OVER (
                PARTITION BY team_id 
                ORDER BY date_id 
                ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING
            ) as avg_corners_last_5,
             AVG(opponent_goals) OVER (
                PARTITION BY team_id 
                ORDER BY date_id 
                ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING
            ) as avg_goals_conceded_last_5,
            elo as current_elo,
            odds_win
        FROM team_stats
        ORDER BY team_id, date_id
    """)
    
    print("--- Gold Layer Build Complete ---\n")

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculates distance in km between two lat/lon points."""
    try:
        if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
            return 0.0
        R = 6371  # Earth radius in km
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        
        a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2) * math.sin(dlambda/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return R * c
    except:
        return 0.0

def build_advanced_nlp_layer(con):
    """Fetches news and performs NLP analysis for the advanced layer."""
    print("--- Starting Advanced NLP Layer Build ---")
    
    # Create table for raw text data
    con.execute("""
        CREATE OR REPLACE TABLE adv_raw_text_data (
            match_id VARCHAR,
            headline VARCHAR,
            content TEXT,
            source VARCHAR,
            sentiment_score DOUBLE,
            status VARCHAR
        )
    """)
    
    # Selection of recent matches to analyze (to avoid long processing)
    matches_to_analyze = con.execute("""
        SELECT match_id, date_id, home_name, away_name
        FROM fact_features_experimental
        ORDER BY date_id DESC
        LIMIT 50
    """).df()
    
    nlp = GuardianNLPService()
    
    results = []
    for _, row in matches_to_analyze.iterrows():
        print(f"  Analyzing: {row['home_name']} vs {row['away_name']} ({row['date_id']})")
        news = nlp.fetch_match_news(row['home_name'], row['away_name'], row['date_id'])
        
        sentiment = nlp.analyze_sentiment(news.get("text", ""))
        
        results.append({
            "match_id": row['match_id'],
            "headline": news.get("headline", ""),
            "content": news.get("text", ""),
            "source": news.get("source", ""),
            "sentiment_score": sentiment,
            "status": news.get("status", "")
        })
    
    if results:
        results_df = pd.DataFrame(results)
        con.execute("INSERT INTO adv_raw_text_data SELECT * FROM results_df")
        print(f"  -> Processed {len(results)} matches with NLP.")
    else:
        print("  [NOTIFY] No news data available or processed.")
        
    print("--- Advanced NLP Layer Build Complete ---\n")

def build_advanced_ratings_layer(con):
    """Integrates player and team ratings for the advanced layer."""
    print("--- Starting Advanced Ratings Layer Build ---")
    
    # Get all normalized teams
    team_names = con.execute("SELECT team_name FROM dim_team").df()["team_name"].tolist()
    
    rs = PlayerRatingService()
    ratings_df = rs.get_mock_team_ratings(team_names)
    
    # Create table for team ratings
    con.execute("""
        CREATE OR REPLACE TABLE adv_team_ratings AS
        SELECT 
            md5(team_name) as team_id,
            team_name,
            atk_rating,
            mid_rating,
            def_rating,
            overall_rating
        FROM ratings_df
    """)
    
    count = con.execute("SELECT COUNT(*) FROM adv_team_ratings").fetchone()[0]
    print(f"  -> Processed {count} team ratings.")
    
    print("--- Advanced Ratings Layer Build Complete ---\n")

def build_experimental_layer(con):
    """Builds the Experimental Layer with advanced metrics."""
    print("--- Starting Experimental Layer Build ---")
    
    # 1. Load Stadiums
    print("Loading Stadiums...")
    stadiums_path = "/Users/yabsaka/Desktop/yfoot/data/stadiums.csv"
    if os.path.exists(stadiums_path):
        con.execute(f"CREATE OR REPLACE TABLE dim_stadium AS SELECT * FROM read_csv_auto('{stadiums_path}')")
    else:
        print(f"[WARNING] Stadiums file not found at {stadiums_path}. Skipping experimental layer.")
        return

    # 2. Load/Fetch Weather (This would ideally be cached/stored, doing on-the-fly for demo)
    print("Processing Weather Data...")
    # Get matches to fetch weather for
    try:
        matches_df = con.execute("""
            SELECT m.match_id, m.date_id, t.team_name as home_team
            FROM fact_match m
            JOIN dim_team t ON m.home_team_id = t.team_id
            JOIN dim_competition c ON m.competition_id = c.competition_id
            WHERE c.competition_name = 'Premier League' AND m.date_id > 20230801
        """).df()
        
        stadiums_df = con.execute("SELECT team_name, stadium_name, latitude, longitude FROM dim_stadium").df()
        
        ws = WeatherService()
        weather_df = ws.fetch_match_weather(matches_df, stadiums_df)
        
        if not weather_df.empty:
            con.execute("CREATE OR REPLACE TABLE dim_weather AS SELECT * FROM weather_df")
        else:
            print("[WARNING] No weather data fetched.")
            con.execute("CREATE OR REPLACE TABLE dim_weather (date_id INTEGER, stadium_name VARCHAR, temperature_c DOUBLE, precipitation_mm DOUBLE, wind_speed_kmh DOUBLE, weather_code INTEGER)")
    except Exception as e:
        print(f"[WARNING] Weather fetch failed: {e}")
        con.execute("CREATE OR REPLACE TABLE dim_weather (date_id INTEGER, stadium_name VARCHAR, temperature_c DOUBLE, precipitation_mm DOUBLE, wind_speed_kmh DOUBLE, weather_code INTEGER)")

    # 3. Create Fact Features Experimental
    print("Creating FactFeaturesExperimental...")
    
    # Register Haversine function as SQL Macro (More robust)
    con.execute("""
        CREATE OR REPLACE MACRO haversine(lat1, lon1, lat2, lon2) AS
        (6371 * 2 * atan2(
            sqrt(sin(radians(lat2 - lat1)/2)^2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lon2 - lon1)/2)^2),
            sqrt(1 - (sin(radians(lat2 - lat1)/2)^2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lon2 - lon1)/2)^2))
        ))
    """)
    
    con.execute("""
        CREATE OR REPLACE TABLE fact_features_experimental AS
        WITH match_context AS (
            SELECT 
                m.match_id,
                m.home_score,
                m.away_score,
                m.date_id,
                m.home_team_id,
                m.away_team_id,
                ht.team_name as home_name,
                away_t.team_name as away_name,
                hs.latitude as home_lat,
                hs.longitude as home_lon,
                as_stadium.latitude as away_lat,
                as_stadium.longitude as away_lon,
                hs.capacity as home_capacity,
                w.temperature_c,
                w.precipitation_mm,
                w.wind_speed_kmh,
                m.home_elo,
                m.away_elo,
                m.odd_home,
                m.odd_draw,
                m.odd_away
            FROM fact_match m
            JOIN dim_team ht ON m.home_team_id = ht.team_id
            JOIN dim_team away_t ON m.away_team_id = away_t.team_id
            LEFT JOIN dim_stadium hs ON ht.team_name = hs.team_name
            LEFT JOIN dim_stadium as_stadium ON away_t.team_name = as_stadium.team_name
            LEFT JOIN dim_weather w ON m.date_id = w.date_id AND hs.stadium_name = w.stadium_name
            JOIN dim_competition c ON m.competition_id = c.competition_id
            WHERE c.competition_name = 'Premier League'
        ),
        base_stats AS (
            SELECT
                t.match_id,
                t.team_id,
                m.date_id,
                t.is_home,
                t.goals,
                t.opponent_goals,
                t.shots,
                t.shots_on_target,
                t.corners,
                CASE 
                    WHEN t.goals > t.opponent_goals THEN 3
                    WHEN t.goals = t.opponent_goals THEN 1
                    ELSE 0
                END as points,
                CASE 
                    WHEN t.goals > t.opponent_goals THEN 'W'
                    WHEN t.goals = t.opponent_goals THEN 'D'
                    ELSE 'L'
                END as result_char
            FROM fact_team_match_stats t
            JOIN fact_match m ON t.match_id = m.match_id
        ),
        rolling_stats AS (
             SELECT 
                match_id,
                team_id,
                -- Form 3 Matches
                SUM(points) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) as points_last_3,
                SUM(goals) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) as gf_last_3,
                SUM(opponent_goals) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) as ga_last_3,
                
                -- Form 5 Matches
                SUM(points) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING) as points_last_5,
                SUM(goals) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING) as gf_last_5,
                SUM(opponent_goals) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING) as ga_last_5,
                
                -- Long Term (20 Matches)
                SUM(points) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) as points_last_20,
                SUM(CASE WHEN is_home = TRUE THEN 3 ELSE 0 END) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) as home_points_20,
                
                -- Stats for GDI etc
                AVG(shots) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING) as avg_shots_last_5,
                AVG(corners) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING) as avg_corners_last_5,
                AVG(CAST(shots_on_target AS FLOAT) / NULLIF(shots, 0)) OVER (PARTITION BY team_id ORDER BY date_id ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING) as avg_accuracy_last_5,
                
                -- Rest Days
                date_id - LAG(date_id) OVER (PARTITION BY team_id ORDER BY date_id) as rest_days_raw
            FROM base_stats
        ),
        -- Streak Calculation (Simplified for SQL: counting consecutive wins/losses is complex without recursive CTEs or specific window tricks. 
        -- We will use a simplified proxy: Points in last 5 as a proxy for streakiness)
        advanced_calc AS (
            SELECT
                r.*,
                -- Momentum: Acceleration of form (Last 3 vs Previous 2)
                -- Approx: PointsLast3 - (PointsLast5 - PointsLast3)
                (COALESCE(points_last_3, 0) - (COALESCE(points_last_5, 0) - COALESCE(points_last_3, 0))) as form_momentum,
                
                -- RPE (Recent Points Efficiency)
                -- ((GF3 + GF5 - GA3 - GA5)/8 * 3) / NULLIF(Points3 + Points5, 0)
                ((COALESCE(gf_last_3,0) + COALESCE(gf_last_5,0) - COALESCE(ga_last_3,0) - COALESCE(ga_last_5,0)) / 8.0 * 3.0) / NULLIF(COALESCE(points_last_3,0) + COALESCE(points_last_5,0), 0) as rpe,
                
                -- xG Proxy (Heuristic)
                (COALESCE(avg_accuracy_last_5, 0) * COALESCE(avg_shots_last_5, 0) * 0.3) + (COALESCE(avg_shots_last_5, 0) * 0.07) as xg_proxy
            FROM rolling_stats r
        )
        SELECT
            mc.match_id,
            mc.date_id,
            mc.home_score,
            mc.away_score,
            mc.home_team_id,
            mc.away_team_id,
            mc.home_name,
            mc.away_name,
            mc.home_capacity,
            mc.home_elo,
            mc.away_elo,
            
            -- 1. Elo Metrics
            ABS(mc.home_elo - mc.away_elo) as elo_difference,
            
            -- 2. Form & Momentum
            (COALESCE(rh.points_last_3, 0) - COALESCE(ra.points_last_3, 0)) as form_3_diff,
            (COALESCE(rh.points_last_5, 0) - COALESCE(ra.points_last_5, 0)) as form_5_diff,
            rh.form_momentum as home_momentum,
            ra.form_momentum as away_momentum,
            
            -- 3. Implied Probabilities & Market
            (1.0 / NULLIF(mc.odd_home, 0)) as implied_prob_home,
            (1.0 / NULLIF(mc.odd_draw, 0)) as implied_prob_draw,
            (1.0 / NULLIF(mc.odd_away, 0)) as implied_prob_away,
            ((1.0/mc.odd_home) + (1.0/mc.odd_draw) + (1.0/mc.odd_away)) - 1.0 as bookmaker_margin,
            
            -- 4. Game Dominance Index (GDI) Proxy
            -- Using rolling averages difference
            ((rh.avg_shots_last_5 - ra.avg_shots_last_5) + (rh.avg_corners_last_5 - ra.avg_corners_last_5)) / 2.0 as gdi_rolling,
            
            -- 5. Efficiency (FED)
            -- ((GF3H - GA3A) - (GF3A - GA3H)) simplified
            ((COALESCE(rh.gf_last_3,0) - COALESCE(ra.ga_last_3,0)) - (COALESCE(ra.gf_last_3,0) - COALESCE(rh.ga_last_3,0))) as fed_index,
            
            -- 6. Spatio-Temporal
            haversine(mc.home_lat, mc.home_lon, mc.away_lat, mc.away_lon) as travel_distance_km,
            COALESCE(rh.rest_days_raw, 7) as home_rest_days,
            COALESCE(ra.rest_days_raw, 7) as away_rest_days,
            
            -- 7. Weather
            mc.temperature_c,
            
            -- 9. New Super Metrics (RPE, xG, Accuracy)
            rh.rpe as home_rpe,
            ra.rpe as away_rpe,
            rh.xg_proxy as home_xg,
            ra.xg_proxy as away_xg,
            rh.avg_accuracy_last_5 as home_shot_accuracy,
            ra.avg_accuracy_last_5 as away_shot_accuracy,
            mc.precipitation_mm,
            CASE WHEN mc.precipitation_mm > 3 THEN TRUE ELSE FALSE END as is_raining,
            
            -- 8. Advanced Composites
            -- Fatigue Index
            (1.0 / ln(COALESCE(ra.rest_days_raw, 7) + 1)) * (1 + (haversine(mc.home_lat, mc.home_lon, mc.away_lat, mc.away_lon) / 500.0)) as away_fatigue_index,
            
            -- Home Fortress
            (COALESCE(rh.home_points_20, 0) / 60.0) * ln(COALESCE(mc.home_capacity, 10000)) as home_fortress_index,
            
            -- Scoring Sustainability (Proxy)
            (COALESCE(rh.gf_last_5, 0) / NULLIF(rh.ga_last_5, 0)) as home_ssi
            
        FROM match_context mc
        LEFT JOIN advanced_calc rh ON mc.match_id = rh.match_id AND mc.home_team_id = rh.team_id
        LEFT JOIN advanced_calc ra ON mc.match_id = ra.match_id AND mc.away_team_id = ra.team_id
    """)
    
    # Export Experimental Mart
    print("Exporting Mart: mart_experimental_features...")
    con.execute("""
        CREATE OR REPLACE TABLE mart_experimental_features AS
        SELECT * FROM fact_features_experimental
    """)
    output_path = os.path.join(EXPORT_DIR, "mart_experimental_features.csv")
    con.execute(f"COPY mart_experimental_features TO '{output_path}' (HEADER, DELIMITER ',')")
    
    print("--- Experimental Layer Build Complete ---\n")

def export_gold_layer(con):
    """Exports Gold Layer Marts to CSV."""
    print("--- Starting Data Export ---")
    
    if not os.path.exists(EXPORT_DIR):
        os.makedirs(EXPORT_DIR)
        
    marts = ["mart_premier_league_recent", "mart_ml_features"]
    
    for mart in marts:
        print(f"Exporting {mart}...")
        output_path = os.path.join(EXPORT_DIR, f"{mart}.csv")
        con.execute(f"COPY {mart} TO '{output_path}' (HEADER, DELIMITER ',')")
        print(f"  -> Saved to {output_path}")
        
    print("--- Data Export Complete ---\n")

def main():
    con = get_connection()
    try:
        ingest_raw_layer(con)
        ingest_scraped_data(con)
        transform_silver_layer(con)
        build_gold_layer(con)
        
        # NEW: Experimental Layer
        build_experimental_layer(con)
        
        # NEW: Advanced NLP Layer
        build_advanced_nlp_layer(con)
        
        # NEW: Advanced Ratings Layer
        build_advanced_ratings_layer(con)
        
        export_gold_layer(con)
        
        tables = con.execute("SHOW TABLES").fetchall()
        print("Current Tables in DB:")
        for table in tables:
            print(f"- {table[0]}")
            
    except Exception as e:
        print(f"Pipeline Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        con.close()

if __name__ == "__main__":
    main()
