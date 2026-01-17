"""
YFoot SOTA Modeling - Stacking Ensemble with Time-Decay Weighting
=================================================================
Ce script implémente les techniques de pointe pour la prédiction 1X2 :
1. Time-Decay Weighting : Pondère les matchs récents plus fortement
2. Stacking Ensemble Manuel : Combine LightGBM, XGBoost, RandomForest via un Meta-Learner
"""

import duckdb
import pandas as pd
import numpy as np
from datetime import datetime
from sklearn.model_selection import train_test_split, KFold
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
import lightgbm as lgb
import xgboost as xgb
import joblib
import warnings

warnings.filterwarnings('ignore')

# ============================================
# 1. TIME-DECAY SAMPLE WEIGHTING
# ============================================
def calculate_time_decay_weights(dates, decay_rate=0.001):
    """Calcule les poids basés sur l'ancienneté des matchs."""
    reference_date = int(datetime.now().strftime('%Y%m%d'))
    dates_dt = pd.to_datetime(dates.astype(str), format='%Y%m%d', errors='coerce')
    ref_dt = pd.to_datetime(str(reference_date), format='%Y%m%d')
    days_since = (ref_dt - dates_dt).dt.days.fillna(0)
    weights = np.exp(-decay_rate * days_since)
    return (weights / weights.mean()).values


# ============================================
# 2. STACKING MANUEL (Robuste)
# ============================================
class ManualStackingClassifier:
    """
    Stacking à 2 niveaux implémenté manuellement pour la compatibilité.
    """
    def __init__(self):
        self.base_models = {
            'lgbm': lgb.LGBMClassifier(n_estimators=150, learning_rate=0.05, num_leaves=25, verbose=-1),
            'xgb': xgb.XGBClassifier(n_estimators=150, learning_rate=0.05, max_depth=6, verbosity=0, eval_metric='mlogloss'),
            'rf': RandomForestClassifier(n_estimators=150, max_depth=10, class_weight='balanced', random_state=42)
        }
        self.meta_model = LogisticRegression(multi_class='multinomial', solver='lbfgs', max_iter=500)
        self.n_classes = 3
        
    def fit(self, X, y, sample_weight=None):
        """Entraîne le stacking en 2 phases."""
        print("  [Phase 1] Training base models...")
        
        # Générer les OOF (Out-Of-Fold) predictions pour le Meta-Learner
        kf = KFold(n_splits=5, shuffle=True, random_state=42)
        oof_preds = np.zeros((len(X), self.n_classes * len(self.base_models)))
        
        X_arr = X.values if hasattr(X, 'values') else X
        
        for fold_idx, (train_idx, val_idx) in enumerate(kf.split(X_arr)):
            X_tr, X_val = X_arr[train_idx], X_arr[val_idx]
            y_tr, y_val = y[train_idx], y[val_idx]
            w_tr = sample_weight[train_idx] if sample_weight is not None else None
            
            col_offset = 0
            for name, model in self.base_models.items():
                # Cloner le modèle pour chaque fold
                model_clone = model.__class__(**model.get_params())
                if w_tr is not None and name != 'xgb':
                    model_clone.fit(X_tr, y_tr, sample_weight=w_tr)
                else:
                    model_clone.fit(X_tr, y_tr)
                
                proba = model_clone.predict_proba(X_val)
                oof_preds[val_idx, col_offset:col_offset+self.n_classes] = proba
                col_offset += self.n_classes
        
        # Entraîner les modèles de base sur toutes les données
        print("  [Phase 2] Training meta-learner...")
        for name, model in self.base_models.items():
            if sample_weight is not None and name != 'xgb':
                model.fit(X_arr, y, sample_weight=sample_weight)
            else:
                model.fit(X_arr, y)
        
        # Entraîner le Meta-Learner sur les OOF predictions
        self.meta_model.fit(oof_preds, y)
        
        return self
    
    def predict(self, X):
        X_arr = X.values if hasattr(X, 'values') else X
        meta_features = self._get_meta_features(X_arr)
        return self.meta_model.predict(meta_features)
    
    def predict_proba(self, X):
        X_arr = X.values if hasattr(X, 'values') else X
        meta_features = self._get_meta_features(X_arr)
        return self.meta_model.predict_proba(meta_features)
    
    def _get_meta_features(self, X):
        """Génère les features pour le Meta-Learner."""
        meta_features = []
        for name, model in self.base_models.items():
            proba = model.predict_proba(X)
            meta_features.append(proba)
        return np.hstack(meta_features)


# ============================================
# 3. PIPELINE COMPLET
# ============================================
def run_sota_training(use_time_decay=True, decay_rate=0.0008):
    print("=" * 60)
    print("YFOOT SOTA MODELING - Manual Stacking + Time-Decay")
    print("=" * 60)
    
    con = duckdb.connect('football_advanced.db')
    query = """
    SELECT f.*, n.sentiment_score, hr.overall_rating as home_rating, ar.overall_rating as away_rating,
           hr.atk_rating as home_atk, ar.atk_rating as away_atk, hr.def_rating as home_def, ar.def_rating as away_def
    FROM mart_experimental_features f
    LEFT JOIN adv_raw_text_data n ON f.match_id = n.match_id
    LEFT JOIN adv_team_ratings hr ON f.home_team_id = hr.team_id
    LEFT JOIN adv_team_ratings ar ON f.away_team_id = ar.team_id
    WHERE f.home_score IS NOT NULL AND f.away_score IS NOT NULL
    """
    df = con.execute(query).df()
    con.close()
    print(f"Dataset Size: {len(df)} matches")
    
    df['rating_diff'] = df['home_rating'] - df['away_rating']
    df['atk_vs_def_home'] = df['home_atk'] - df['away_def']
    df['atk_vs_def_away'] = df['away_atk'] - df['home_def']
    df['rpe_diff'] = df['home_rpe'] - df['away_rpe']
    df['xg_diff'] = df['home_xg'] - df['away_xg']
    
    features = ['elo_difference', 'form_3_diff', 'form_5_diff', 'gdi_rolling', 'sentiment_score',
                'rating_diff', 'atk_vs_def_home', 'atk_vs_def_away', 'rpe_diff', 'xg_diff',
                'home_fortress_index', 'away_fatigue_index']
    
    X = df[features].fillna(0)
    y = df.apply(lambda r: 0 if r['home_score'] > r['away_score'] else (1 if r['home_score'] < r['away_score'] else 2), axis=1).values
    
    if use_time_decay:
        print(f"\n[TIME-DECAY] decay_rate={decay_rate}")
        sample_weights = calculate_time_decay_weights(df['date_id'], decay_rate=decay_rate)
    else:
        sample_weights = np.ones(len(y))
    
    X_train, X_test, y_train, y_test, w_train, _ = train_test_split(X, y, sample_weights, test_size=0.2, random_state=42, stratify=y)
    
    print("\n[STACKING] Building ensemble...")
    stacker = ManualStackingClassifier()
    stacker.fit(X_train, y_train, sample_weight=w_train)
    
    y_pred = stacker.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    
    print(f"\n{'='*60}")
    print(f"SOTA MODEL PERFORMANCE: {acc:.2%}")
    print(f"{'='*60}")
    print(classification_report(y_test, y_pred, target_names=['Home Win', 'Away Win', 'Draw']))
    
    joblib.dump(stacker, 'best_model_sota.pkl')
    joblib.dump(features, 'model_features_sota.pkl')
    print("✅ Model saved: best_model_sota.pkl")
    
    return acc, stacker


def benchmark_sota_vs_baseline():
    print("\n" + "=" * 60)
    print("BENCHMARK: SOTA vs SYSTEM A")
    print("=" * 60)
    
    try:
        sota_model = joblib.load('best_model_sota.pkl')
        baseline_model = joblib.load('best_model_multi.pkl')
        features = joblib.load('model_features_sota.pkl')
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        return
    
    con = duckdb.connect('football_advanced.db')
    query = """
    SELECT f.*, hr.overall_rating as home_rating, ar.overall_rating as away_rating,
           hr.atk_rating as home_atk, ar.atk_rating as away_atk, hr.def_rating as home_def, ar.def_rating as away_def
    FROM mart_experimental_features f
    LEFT JOIN adv_team_ratings hr ON f.home_team_id = hr.team_id
    LEFT JOIN adv_team_ratings ar ON f.away_team_id = ar.team_id
    WHERE f.home_score IS NOT NULL ORDER BY RANDOM() LIMIT 300
    """
    df = con.execute(query).df()
    con.close()
    
    df['rating_diff'] = df['home_rating'] - df['away_rating']
    df['atk_vs_def_home'] = df['home_atk'] - df['away_def']
    df['atk_vs_def_away'] = df['away_atk'] - df['home_def']
    df['rpe_diff'] = df['home_rpe'] - df['away_rpe']
    df['xg_diff'] = df['home_xg'] - df['away_xg']
    
    X = df[features].fillna(0)
    y_true = df.apply(lambda r: 0 if r['home_score'] > r['away_score'] else (1 if r['home_score'] < r['away_score'] else 2), axis=1).values
    
    acc_sota = accuracy_score(y_true, sota_model.predict(X))
    acc_baseline = accuracy_score(y_true, baseline_model.predict(X))
    
    print(f"System A (LightGBM)    : {acc_baseline:.2%}")
    print(f"System D (SOTA Stacked): {acc_sota:.2%}")
    print(f"Improvement            : {(acc_sota - acc_baseline)*100:+.2f} points")
    
    if acc_sota > acc_baseline:
        print("\n🏆 SOTA WINS!")
    else:
        print("\n⚠️ Baseline still leads.")


if __name__ == "__main__":
    run_sota_training(use_time_decay=True, decay_rate=0.0008)
    benchmark_sota_vs_baseline()

