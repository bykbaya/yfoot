import duckdb
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from boruta import BorutaPy
import matplotlib.pyplot as plt

def run_boruta_validation():
    print("--- Starting Boruta Feature Selection Validation ---")
    
    # 1. Connect to Advanced DB
    con = duckdb.connect('football_advanced.db')
    
    # 2. Extract Data
    query = """
    SELECT 
        *
    FROM mart_experimental_features
    WHERE home_score IS NOT NULL AND away_score IS NOT NULL
    """
    df = con.execute(query).df()
    
    if df.empty:
        print("[ERROR] No data found for validation.")
        return

    # 3. Create Target (1X2)
    def determine_result(row):
        if row['home_score'] > row['away_score']: return 0 # Home Win
        if row['home_score'] < row['away_score']: return 1 # Away Win
        return 2 # Draw
    
    y = df.apply(determine_result, axis=1).values
    
    # 4. Select Features to Test
    # Excluding metadata and target columns
    exclude_cols = [
        'match_id', 'date_id', 'home_name', 'away_name', 
        'home_score', 'away_score', 'implied_prob_home', 
        'implied_prob_draw', 'implied_prob_away', 'bookmaker_margin'
    ]
    
    X_df = df.drop(columns=[c for c in exclude_cols if c in df.columns])
    
    # Handle non-numeric (if any) and NaNs
    X_df = X_df.select_dtypes(include=[np.number])
    X_df = X_df.fillna(0)
    
    feature_names = X_df.columns.tolist()
    X = X_df.values
    
    print(f"Testing {len(feature_names)} features on {len(X)} matches...")
    print(f"Features list: {feature_names}")

    # 5. Initialize RandomForest and Boruta
    rf = RandomForestClassifier(n_jobs=-1, class_weight='balanced', max_depth=5)
    
    # feat_selector = BorutaPy(rf, n_estimators='auto', verbose=2, random_state=42)
    # Using a fixed number of estimators for faster execution in this environment
    feat_selector = BorutaPy(rf, n_estimators=100, verbose=2, random_state=42, max_iter=50)

    # 6. Run Selection
    feat_selector.fit(X, y)

    # 7. Results
    confirmed = X_df.columns[feat_selector.support_].tolist()
    tentative = X_df.columns[feat_selector.support_weak_].tolist()
    rejected = [f for f in feature_names if f not in confirmed and f not in tentative]

    print("\n" + "="*30)
    print("BORUTA SELECTION RESULTS")
    print("="*30)
    print(f"CONFIRMED ({len(confirmed)}): {confirmed}")
    print(f"TENTATIVE ({len(tentative)}): {tentative}")
    print(f"REJECTED ({len(rejected)}): {rejected[:10]} ... (total {len(rejected)})")
    
    # 8. Plot Ranking (Optional but good for report)
    rankings = feat_selector.ranking_
    results_df = pd.DataFrame({'Feature': feature_names, 'Rank': rankings})
    results_df = results_df.sort_values('Rank')
    
    print("\nTop 10 Ranked Features:")
    print(results_df.head(10))

    return results_df

if __name__ == "__main__":
    run_boruta_validation()
