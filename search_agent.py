import joblib
import duckdb
import pandas as pd
import numpy as np
import os
import google.generativeai as genai
from datetime import datetime, timedelta

class FootballAgentML:
    """Agent using trained ML models (Multiclass and Binary)."""
    
    def __init__(self, db_path='football_advanced.db'):
        self.db_path = db_path
        # Support both old and new pkl names for robustness
        try:
            self.model_multi = joblib.load('best_model_multi.pkl')
            self.model_bin = joblib.load('best_model_bin.pkl')
        except:
            self.model_multi = joblib.load('best_model.pkl')
            self.model_bin = joblib.load('best_model.pkl')
            
        self.features = joblib.load('model_features.pkl')
        
    def predict(self, home_team, away_team, match_date=None):
        con = duckdb.connect(self.db_path)
        date_filter = ""
        if match_date:
            date_filter = f"AND f.date_id = {match_date}"
            
        query = f"""
        SELECT f.*, n.sentiment_score, hr.overall_rating as home_rating, ar.overall_rating as away_rating
        FROM mart_experimental_features f
        LEFT JOIN adv_raw_text_data n ON f.match_id = n.match_id
        LEFT JOIN adv_team_ratings hr ON f.home_team_id = hr.team_id
        LEFT JOIN adv_team_ratings ar ON f.away_team_id = ar.team_id
        WHERE f.home_name = '{home_team}' AND f.away_name = '{away_team}'
        {date_filter}
        ORDER BY f.date_id DESC LIMIT 1
        """
        df = con.execute(query).df()
        con.close()
        
        if df.empty:
            return None
            
        df['rating_diff'] = df['home_rating'] - df['away_rating']
        df['rpe_diff'] = df['home_rpe'] - df['away_rpe']
        df['xg_diff'] = df['home_xg'] - df['away_xg']
        df['atk_vs_def_home'] = 0 
        df['atk_vs_def_away'] = 0
        
        X = df[self.features].fillna(0)
        
        probs_multi = self.model_multi.predict_proba(X)[0]
        res_map = {0: "Home Win", 1: "Away Win", 2: "Draw"}
        pred_multi = res_map[np.argmax(probs_multi)]
        
        probs_bin = self.model_bin.predict_proba(X)[0]
        pred_bin = "Home Win" if np.argmax(probs_bin) == 1 else "Not Home Win"
        
        return {
            "multiclass": {"result": pred_multi, "confidence": float(np.max(probs_multi)), "probs": probs_multi},
            "binary": {"result": pred_bin, "confidence": float(np.max(probs_bin))},
            "actual_outcome": df['home_score'].values[0] > df['away_score'].values[0] if 'home_score' in df else None, # Simplified for eval
            "stats": df.to_dict(orient='records')[0]
        }

class FootballAgentGemini:
    """Agent using LLM (Gemini Flash) with Grounding reasoning and Anti-Leakage."""
    
    def __init__(self, api_key=None):
        api_key = api_key or os.environ.get("GEMINI_API_KEY")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        
    def reason(self, home_team, away_team, stats, search_results):
        # Explicit Anti-Leakage Instruction
        prompt = f"""
        Analyze the upcoming football match: {home_team} vs {away_team}.
        
        STRICT RULES:
        1. DO NOT mention the final score or the actual result if you find it.
        2. Focus ONLY on pre-match factors (injuries, tactics, morale, line-ups).
        3. If search data contains a match report, IGNORE the outcome and focus on 'how' they played.
        
        Context (Statistics):
        {stats}
        
        Search Intelligence (Grounded Data):
        {search_results}
        
        Task:
        - Predict 1X2 outcome.
        - Justify based on pre-match evidence.
        - Confidence level (percentage).
        
        Format: JSON {{ "prediction": "Home Win", "reasoning": "...", "confidence": 0.8 }}
        """
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Error: {e}"

class GroundedAgent:
    """Orchestrator for Bi-Approach Analysis and Performance Evaluation."""
    
    def __init__(self):
        self.ml_agent = FootballAgentML()
        self.gemini_agent = FootballAgentGemini()
        
    def generate_safe_search_query(self, home_team, away_team, match_date):
        """Generates a search query that explicitly avoids scores/results."""
        return f"football preview {home_team} vs {away_team} injuries lineups date:{match_date} -result -score -'final score'"

    def evaluate_batch(self, match_count=5):
        """Evaluates agent performance on historical matches."""
        con = duckdb.connect('football_advanced.db')
        # Get random historical matches with scores
        matches = con.execute(f"SELECT home_name, away_name, date_id, home_score, away_score FROM mart_experimental_features LIMIT {match_count}").df()
        con.close()
        
        eval_results = []
        for _, m in matches.iterrows():
            print(f"  Evaluating: {m['home_name']} vs {m['away_name']} ({m['date_id']})")
            ml_pred = self.ml_agent.predict(m['home_name'], m['away_name'], m['date_id'])
            
            actual = "Home Win" if m['home_score'] > m['away_score'] else ("Away Win" if m['home_score'] < m['away_score'] else "Draw")
            
            is_correct = ml_pred['multiclass']['result'] == actual if ml_pred else False
            
            eval_results.append({
                "match": f"{m['home_name']} vs {m['away_name']}",
                "pred": ml_pred['multiclass']['result'] if ml_pred else "N/A",
                "actual": actual,
                "correct": is_correct
            })
            
        acc = sum(1 for e in eval_results if e['correct']) / len(eval_results)
        return {"accuracy": acc, "details": eval_results}

if __name__ == "__main__":
    agent = GroundedAgent()
    print("Testing Evaluate Batch (Historical Validation):")
    report = agent.evaluate_batch(3)
    print(f"Batch Accuracy: {report['accuracy']:.2%}")
    for d in report['details']:
        print(f" - {d['match']}: Pred={d['pred']}, Actual={d['actual']} -> {'✅' if d['correct'] else '❌'}")
