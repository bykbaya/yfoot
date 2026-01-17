import duckdb

DB_PATH = "football.db"

def explore_db():
    con = duckdb.connect(DB_PATH)
    print("=== Football Database Exploration ===\n")

    # 1. Total Matches
    try:
        total_matches = con.execute("SELECT COUNT(*) FROM fact_match").fetchone()[0]
        print(f"Total Matches: {total_matches}")
    except Exception as e:
        print(f"Error counting matches: {e}")

    # 2. Matches per Competition
    print("\nMatches per Competition:")
    try:
        query = """
            SELECT 
                c.competition_name,
                COUNT(*) as match_count
            FROM fact_match m
            JOIN dim_competition c ON m.competition_id = c.competition_id
            GROUP BY c.competition_name
            ORDER BY match_count DESC
        """
        results = con.execute(query).fetchall()
        for row in results:
            print(f"  - {row[0]}: {row[1]}")
    except Exception as e:
        print(f"Error querying competitions: {e}")

    # 3. Matches per Season (Top 10)
    print("\nMatches per Season (Top 10):")
    try:
        query = """
            SELECT 
                d.season,
                COUNT(*) as match_count
            FROM fact_match m
            JOIN dim_date d ON m.date_id = d.date_id
            GROUP BY d.season
            ORDER BY d.season DESC
            LIMIT 10
        """
        results = con.execute(query).fetchall()
        for row in results:
            print(f"  - {row[0]}: {row[1]}")
    except Exception as e:
        print(f"Error querying seasons: {e}")

    # 4. Total Teams
    try:
        total_teams = con.execute("SELECT COUNT(*) FROM dim_team").fetchone()[0]
        print(f"\nTotal Teams: {total_teams}")
    except Exception as e:
        print(f"Error counting teams: {e}")

    con.close()

if __name__ == "__main__":
    explore_db()
