import pandas as pd
import numpy as np

class PlayerRatingService:
    """Service to handle team and player ratings (FIFA/SoFifa)."""
    
    def get_mock_team_ratings(self, team_names):
        """Generates realistic mock ratings for a list of teams."""
        # Top teams get higher base, others random 75-82
        top_teams = {
            "Manchester City": 85,
            "Arsenal": 84,
            "Liverpool": 83,
            "Manchester United": 82,
            "Chelsea": 82,
            "Tottenham Hotspur": 81,
            "Aston Villa": 80,
            "Newcastle United": 80
        }
        
        results = []
        for name in team_names:
            base = top_teams.get(name, np.random.randint(75, 80))
            results.append({
                "team_name": name,
                "atk_rating": base + np.random.randint(-2, 3),
                "mid_rating": base + np.random.randint(-2, 3),
                "def_rating": base + np.random.randint(-2, 3),
                "overall_rating": base
            })
            
        return pd.DataFrame(results)
