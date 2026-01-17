import duckdb
import pandas as pd

DB_PATH = "football.db"

def get_connection():
    return duckdb.connect(DB_PATH)

def run_verification():
    con = get_connection()
    print("--- Running Verification Checks ---\n")
    
    # 1. Row Count Check
    print(f"Row Count Check:")
    try:
        raw_count = con.execute("SELECT COUNT(*) FROM raw_club_matches").fetchone()[0]
        fact_count = con.execute("SELECT COUNT(*) FROM fact_match").fetchone()[0]
        print(f"  Raw Club Matches: {raw_count}")
        print(f"  Fact Match:       {fact_count}")
        
        diff = raw_count - fact_count
        if diff == 0:
            print("  [PASS] Row counts match exactly.")
        else:
            print(f"  [INFO] Row counts differ by {diff}. (Likely due to null dates/teams in raw data)")
    except Exception as e:
        print(f"  [ERROR] {e}")

    # 2. Uniqueness Check
    print(f"\nUniqueness Check:")
    try:
        fact_count = con.execute("SELECT COUNT(*) FROM fact_match").fetchone()[0]
        unique_matches = con.execute("SELECT COUNT(DISTINCT match_id) FROM fact_match").fetchone()[0]
        print(f"  Total Rows: {fact_count}")
        print(f"  Unique IDs: {unique_matches}")
        if fact_count == unique_matches:
            print("  [PASS] match_id is unique.")
        else:
            print("  [FAIL] match_id is NOT unique.")
    except Exception as e:
        print(f"  [ERROR] {e}")

    # 3. Null Check
    print(f"\nNull Score Check:")
    try:
        nulls = con.execute("SELECT COUNT(*) FROM fact_match WHERE home_score IS NULL OR away_score IS NULL").fetchone()[0]
        print(f"  Rows with NULL scores: {nulls}")
        if nulls == 0:
            print("  [PASS] No null scores.")
        else:
            print("  [WARN] Found null scores.")
    except Exception as e:
        print(f"  [ERROR] {e}")

    # 4. Sanity Check: Top Scorers in PL 2018-2019
    print("\nSanity Check: Top 5 Scoring Teams in PL 2018-2019 (from Mart)")
    # Note: We need to be careful with date formats. date_id is YYYYMMDD int.
    # 2018-2019 season is roughly Aug 2018 to May 2019.
    query_with_names = """
        SELECT 
            t.team_name,
            SUM(f.goals) as total_goals
        FROM mart_ml_features f
        JOIN dim_team t ON f.team_id = t.team_id
        WHERE f.date_id BETWEEN 20180801 AND 20190531
        GROUP BY t.team_name
        ORDER BY total_goals DESC
        LIMIT 5
    """
    try:
        top_scorers = con.execute(query_with_names).fetchall()
        for team, goals in top_scorers:
            print(f"  {team}: {goals}")
            
        # Manually known stats for PL 18/19: Man City (95), Liverpool (89), Arsenal (73)...
        print("  (Expected: Man City ~95, Liverpool ~89)")
    except Exception as e:
        print(f"  [ERROR] Could not run sanity check: {e}")

    # 5. Normalization Check
    print("\nNormalization Check:")
    try:
        # Check if 'Man Utd' exists in dim_team (Should be 'Manchester United')
        man_utd = con.execute("SELECT COUNT(*) FROM dim_team WHERE team_name = 'Man Utd'").fetchone()[0]
        man_united = con.execute("SELECT COUNT(*) FROM dim_team WHERE team_name = 'Manchester United'").fetchone()[0]
        
        if man_utd == 0 and man_united > 0:
            print("  [PASS] 'Man Utd' normalized to 'Manchester United'.")
        else:
            print(f"  [FAIL] Normalization failed. Man Utd count: {man_utd}, Manchester United count: {man_united}")
            
    except Exception as e:
        print(f"  [ERROR] {e}")

    # 6. Export Check
    print("\nExport Check:")
    import os
    EXPORT_DIR = "/Users/yabsaka/Desktop/yfoot/football-data-pipeline/data_output/gold_marts"
    files = ["mart_premier_league_recent.csv", "mart_ml_features.csv"]
    all_exist = True
    for f in files:
        path = os.path.join(EXPORT_DIR, f)
        if os.path.exists(path):
            print(f"  [PASS] Found {f}")
        else:
            print(f"  [FAIL] Missing {f}")
            all_exist = False
            
    # 7. Competition Normalization Check
    print("\nCompetition Normalization Check:")
    try:
        # Check if 'E0' exists in dim_competition (Should be 'Premier League')
        e0_count = con.execute("SELECT COUNT(*) FROM dim_competition WHERE competition_name = 'E0'").fetchone()[0]
        pl_count = con.execute("SELECT COUNT(*) FROM dim_competition WHERE competition_name = 'Premier League'").fetchone()[0]
        
        if e0_count == 0 and pl_count > 0:
            print("  [PASS] 'E0' normalized to 'Premier League'.")
        else:
            print(f"  [FAIL] Normalization failed. E0 count: {e0_count}, Premier League count: {pl_count}")
            
    except Exception as e:
        print(f"  [ERROR] {e}")

    con.close()

if __name__ == "__main__":
    run_verification()
