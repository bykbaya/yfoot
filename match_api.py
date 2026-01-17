import duckdb
import pandas as pd
from datetime import datetime

DB_PATH = "football.db"

class MatchRetriever:
    def __init__(self, db_path=DB_PATH):
        self.con = duckdb.connect(db_path)

    def get_match_by_id(self, match_id):
        """
        Retrieves full details for a single match by its unique ID.
        Returns a dictionary with match info and stats.
        """
        # 1. Get Basic Match Info
        query_info = """
            SELECT 
                m.match_id,
                d.full_date,
                c.competition_name,
                ht.team_name as home_team,
                away_t.team_name as away_team,
                m.home_score,
                m.away_score,
                m.result,
                m.home_elo,
                m.away_elo
            FROM fact_match m
            JOIN dim_date d ON m.date_id = d.date_id
            JOIN dim_competition c ON m.competition_id = c.competition_id
            JOIN dim_team ht ON m.home_team_id = ht.team_id
            JOIN dim_team away_t ON m.away_team_id = away_t.team_id
            WHERE m.match_id = ?
        """
        result = self.con.execute(query_info, [match_id]).fetchone()
        
        if not result:
            return None
            
        match_data = {
            "match_id": result[0],
            "date": result[1],
            "competition": result[2],
            "home_team": result[3],
            "away_team": result[4],
            "score": f"{result[5]} - {result[6]}",
            "result": result[7],
            "elo": {"home": result[8], "away": result[9]}
        }
        
        # 2. Get Detailed Stats (if available)
        query_stats = """
            SELECT 
                t.team_name,
                s.is_home,
                s.goals,
                s.shots,
                s.shots_on_target,
                s.corners,
                s.fouls,
                s.yellow_cards,
                s.red_cards,
                s.odds_win
            FROM fact_team_match_stats s
            JOIN dim_team t ON s.team_id = t.team_id
            WHERE s.match_id = ?
        """
        stats_rows = self.con.execute(query_stats, [match_id]).fetchall()
        
        stats = []
        for row in stats_rows:
            stats.append({
                "team": row[0],
                "side": "Home" if row[1] else "Away",
                "goals": row[2],
                "shots": row[3],
                "sot": row[4],
                "corners": row[5],
                "fouls": row[6],
                "cards": f"Y:{row[7]} R:{row[8]}",
                "odds": row[9]
            })
            
        match_data["stats"] = stats
        return match_data

    def search_matches(self, team_name=None, date_str=None, limit=5):
        """
        Search for matches by team name (partial match) or date.
        """
        query = """
            SELECT 
                m.match_id,
                d.full_date,
                ht.team_name || ' vs ' || away_t.team_name as fixture,
                m.home_score || '-' || m.away_score as score
            FROM fact_match m
            JOIN dim_date d ON m.date_id = d.date_id
            JOIN dim_team ht ON m.home_team_id = ht.team_id
            JOIN dim_team away_t ON m.away_team_id = away_t.team_id
            WHERE 1=1
        """
        params = []
        
        if team_name:
            query += " AND (ht.team_name ILIKE ? OR away_t.team_name ILIKE ?)"
            pattern = f"%{team_name}%"
            params.extend([pattern, pattern])
            
        if date_str:
            # Assumes YYYY-MM-DD input
            query += " AND d.full_date = CAST(? AS DATE)"
            params.append(date_str)
            
        query += " ORDER BY d.date_id DESC LIMIT ?"
        params.append(limit)
        
        results = self.con.execute(query, params).fetchall()
        return [{"id": r[0], "date": r[1], "fixture": r[2], "score": r[3]} for r in results]

    def close(self):
        self.con.close()

# Example Usage CLI
if __name__ == "__main__":
    import sys
    api = MatchRetriever()
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        
        if cmd == "search" and len(sys.argv) > 2:
            term = sys.argv[2]
            limit = 5
            if len(sys.argv) > 3:
                try:
                    limit = int(sys.argv[3])
                except ValueError:
                    print("Invalid limit. Using default 5.")
            
            print(f"Searching for '{term}' (Limit: {limit})...")
            matches = api.search_matches(team_name=term, limit=limit)
            for m in matches:
                print(f"[{m['id']}] {m['date']} | {m['fixture']} ({m['score']})")
                
        elif cmd == "get" and len(sys.argv) > 2:
            mid = sys.argv[2]
            data = api.get_match_by_id(mid)
            if data:
                print(f"\nMatch: {data['home_team']} vs {data['away_team']}")
                print(f"Date: {data['date']} ({data['competition']})")
                print(f"Result: {data['score']}")
                print("-" * 30)
                for s in data['stats']:
                    print(f"{s['team']} ({s['side']}): {s['goals']} goals, {s['shots']} shots, Odds: {s['odds']}")
            else:
                print("Match not found.")
        else:
            print("Usage: python match_api.py search <team_name> OR python match_api.py get <match_id>")
    else:
        print("Usage: python match_api.py search <team_name> OR python match_api.py get <match_id>")
    
    api.close()
