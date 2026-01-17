import duckdb
import pandas as pd
import numpy as np
from search_agent import FootballAgentML
import joblib

class StatisticalBaseline:
    """Modèle 'Purement Statistique' basé sur le classement Elo standard."""
    def predict(self, row):
        elo_diff = row['elo_difference']
        if elo_diff > 150: return "Home Win"
        elif elo_diff < -150: return "Away Win"
        else: return "Draw" 

class PhysicalFactorsBaseline:
    """Système C: Combinaison GDI + Météo + Fatigue."""
    def predict(self, row):
        # 1. Base : Game Dominance Index (Différentiel de Tirs/Opportunités)
        # On suppose que GDI positif = Domination Domicile
        score = row.get('gdi_rolling', 0)
        
        # 2. Facteur Fatigue (Away Fatigue Index)
        # Si l'équipe à l'extérieur est fatiguée (Index élevé > 1.5), avantage domicile
        fatigue = row.get('away_fatigue_index', 0)
        if fatigue > 1.5:
            score += 0.2 # Boost pour domicile
            
        # 3. Facteur Météo (Pluie)
        # La pluie a tendance à niveler les valeurs (rend le jeu plus aléatoire -> Nul)
        precip = row.get('precipitation_mm', 0)
        if precip > 2.0:
            # On rapproche le score de 0 (Zone de Nul)
            score = score * 0.8
            
        # Seuils Heuristiques pour le GDI
        if score > 0.4: return "Home Win"
        elif score < -0.4: return "Away Win"
        else: return "Draw"

def run_comparison(sample_size=500):
    print(f"--- Starting Tri-System Benchmark: Advanced (A) vs Elo (B) vs GDI-Physio (C) ---")
    print(f"Sample Size: {sample_size} matches")
    
    con = duckdb.connect('football_advanced.db')
    
    # Fetch Data with necessary columns using *
    query = f"""
    SELECT f.*, hr.overall_rating as home_rating, ar.overall_rating as away_rating
    FROM mart_experimental_features f
    LEFT JOIN adv_team_ratings hr ON f.home_team_id = hr.team_id
    LEFT JOIN adv_team_ratings ar ON f.away_team_id = ar.team_id
    WHERE f.home_score IS NOT NULL 
    ORDER BY RANDOM() 
    LIMIT {sample_size}
    """
    matches = con.execute(query).df()
    con.close()
    
    # Initialize Systems
    advanced_system = FootballAgentML()
    baseline_stats = StatisticalBaseline()
    baseline_physio = PhysicalFactorsBaseline() # System C
    
    results = []
    
    for idx, row in matches.iterrows():
        if row['home_score'] > row['away_score']: actual = "Home Win"
        elif row['home_score'] < row['away_score']: actual = "Away Win"
        else: actual = "Draw"
        
        try:
            # A: Advanced ML
            pred_a_packet = advanced_system.predict(row['home_name'], row['away_name'], row['date_id'])
            pred_a = pred_a_packet['multiclass']['result'] if pred_a_packet else "N/A"
            
            # B: Pure Stats (Elo)
            pred_b = baseline_stats.predict(row)
            
            # C: GDI + Physio
            pred_c = baseline_physio.predict(row)
            
            results.append({
                "match": f"{row['home_name']} vs {row['away_name']}",
                "actual": actual,
                "A_Advanced": pred_a,
                "B_Elo": pred_b,
                "C_GDI_Physio": pred_c,
                "correct_A": pred_a == actual,
                "correct_B": pred_b == actual,
                "correct_C": pred_c == actual
            })
        except Exception as e:
            continue

    # Analysis
    df_res = pd.DataFrame(results)
    
    acc_a = df_res['correct_A'].mean()
    acc_b = df_res['correct_B'].mean()
    acc_c = df_res['correct_C'].mean()
    
    print("\n" + "="*60)
    print("TRI-SYSTEM BENCHMARK RESULTS")
    print("="*60)
    print(f"Total Matches : {len(df_res)}")
    print(f"System A (ML Advanced)   : {acc_a:.2%}  (Winner if > others)")
    print(f"System B (Elo Baseline)  : {acc_b:.2%}")
    print(f"System C (GDI + Météo)   : {acc_c:.2%}")
    print("="*60)
    
    # Winner
    winner = max([("A", acc_a), ("B", acc_b), ("C", acc_c)], key=lambda x: x[1])
    print(f"🏆 CHAMPION : System {winner[0]} with {winner[1]:.2%}")
        
    df_res.to_csv("benchmark_tri_system.csv", index=False)
    print("\nSaved to 'benchmark_tri_system.csv'")

if __name__ == "__main__":
    run_comparison(500)
