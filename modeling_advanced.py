import duckdb
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import lightgbm as lgb
import joblib
import warnings

warnings.filterwarnings('ignore')

def train_and_eval(name, model, X_train, X_test, y_train, y_test, is_binary=False):
    print(f"  Training {name} ({'Binary' if is_binary else 'Multiclass'})...")
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"    - Accuracy: {acc:.4f}")
    return acc, model

def run_advanced_modeling():
    print("--- Starting Advanced Multi-Algorithm Modeling ---")
    
    con = duckdb.connect('football_advanced.db')
    
    query = """
    SELECT 
        f.*,
        n.sentiment_score,
        hr.overall_rating as home_rating,
        ar.overall_rating as away_rating,
        hr.atk_rating as home_atk,
        ar.atk_rating as away_atk,
        hr.def_rating as home_def,
        ar.def_rating as away_def
    FROM mart_experimental_features f
    LEFT JOIN adv_raw_text_data n ON f.match_id = n.match_id
    LEFT JOIN adv_team_ratings hr ON f.home_team_id = hr.team_id
    LEFT JOIN adv_team_ratings ar ON f.away_team_id = ar.team_id
    WHERE f.home_score IS NOT NULL AND f.away_score IS NOT NULL
    """
    
    df = con.execute(query).df()
    print(f"Dataset Size: {len(df)} matches.")

    # Feature Engineering
    df['rating_diff'] = df['home_rating'] - df['away_rating']
    df['atk_vs_def_home'] = df['home_atk'] - df['away_def']
    df['atk_vs_def_away'] = df['away_atk'] - df['home_def']
    df['rpe_diff'] = df['home_rpe'] - df['away_rpe']
    df['xg_diff'] = df['home_xg'] - df['away_xg']
    
    features = [
        'elo_difference', 'form_3_diff', 'form_5_diff', 'gdi_rolling',
        'sentiment_score', 'rating_diff', 'atk_vs_def_home', 'atk_vs_def_away',
        'rpe_diff', 'xg_diff', 'home_fortress_index', 'away_fatigue_index'
    ]
    
    X = df[features].fillna(0)
    
    # Target 1: Multiclass (0=H, 1=A, 2=D)
    y_multi = df.apply(lambda r: 0 if r['home_score'] > r['away_score'] else (1 if r['home_score'] < r['away_score'] else 2), axis=1).values
    
    # Target 2: Binary (1=Home Win, 0=Not Home Win)
    y_bin = (y_multi == 0).astype(int)

    # Split
    X_train_m, X_test_m, y_train_m, y_test_m = train_test_split(X, y_multi, test_size=0.2, random_state=42)
    X_train_b, X_test_b, y_train_b, y_test_b = train_test_split(X, y_bin, test_size=0.2, random_state=42)

    print("\n[STEP 1] MULTICLASS PERFORMANCE (3 Classes: 1X2)")
    models_multi = {
        "LightGBM": lgb.LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=20, verbose=-1),
        "RandomForest": RandomForestClassifier(n_estimators=200, max_depth=10, min_samples_leaf=5, random_state=42, class_weight='balanced')
    }
    
    best_multi_acc = 0
    best_multi_model = None
    for name, model in models_multi.items():
        acc, trained = train_and_eval(name, model, X_train_m, X_test_m, y_train_m, y_test_m)
        if acc > best_multi_acc:
            best_multi_acc = acc
            best_multi_model = trained

    print("\n[STEP 2] BINARY PERFORMANCE (2 Classes: Home Win vs All)")
    models_bin = {
        "LightGBM": lgb.LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=20, verbose=-1),
        "RandomForest": RandomForestClassifier(n_estimators=200, max_depth=10, min_samples_leaf=5, random_state=42, class_weight='balanced')
    }
    
    best_bin_acc = 0
    best_bin_model = None
    for name, model in models_bin.items():
        acc, trained = train_and_eval(name, model, X_train_b, X_test_b, y_train_b, y_test_b, is_binary=True)
        if acc > best_bin_acc:
            best_bin_acc = acc
            best_bin_model = trained

    # Save both models for the Agent
    print(f"\nSaving Multiclass model (Accuracy: {best_multi_acc:.4f})")
    joblib.dump(best_multi_model, 'best_model_multi.pkl')
    
    print(f"Saving Binary model (Accuracy: {best_bin_acc:.4f})")
    joblib.dump(best_bin_model, 'best_model_bin.pkl')
    
    joblib.dump(features, 'model_features.pkl')

    con.close()
    print("--- Advanced Modeling Complete ---")

if __name__ == "__main__":
    run_advanced_modeling()

if __name__ == "__main__":
    run_advanced_modeling()
