import requests
import os
import json
from datetime import datetime

class GuardianNLPService:
    """Service to fetch and analyze football news from The Guardian."""
    def __init__(self, api_key=None):
        self.api_key = api_key or os.environ.get("GUARDIAN_API_KEY")
        self.base_url = "https://content.theguardian.com/search"
    
    def fetch_match_news(self, home_team, away_team, date_id):
        """Fetches match report or news for a specific match."""
        if not self.api_key:
            return self._mock_news(home_team, away_team)
            
        # Format date for Guardian API: YYYY-MM-DD
        date_str = str(date_id)
        formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
        
        params = {
            "api-key": self.api_key,
            "q": f"football {home_team} {away_team}",
            "from-date": formatted_date,
            "to-date": formatted_date,
            "show-fields": "bodyText,headline",
            "section": "football"
        }
        
        try:
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()
            
            results = data.get("response", {}).get("results", [])
            if results:
                # Taking the first relevant article
                article = results[0]
                text = article.get("fields", {}).get("bodyText", "")
                headline = article.get("fields", {}).get("headline", "")
                return {
                    "headline": headline,
                    "text": text,
                    "source": "The Guardian",
                    "status": "success"
                }
            return {"status": "no_results", "text": ""}
        except Exception as e:
            print(f"[NLP ERROR] Failed to fetch news: {e}")
            return {"status": "error", "error": str(e), "text": ""}

    def _mock_news(self, home_team, away_team):
        """Returns mock news if no API key is present."""
        # Simple logical mock based on team names to simulate NLP variety
        text = f"The clash between {home_team} and {away_team} was highly anticipated. Critics noted {home_team}'s strong defense but questioned their scoring ability lately."
        return {
            "headline": f"Preview: {home_team} vs {away_team}",
            "text": text,
            "source": "The Guardian (Mock)",
            "status": "mocked"
        }

    def analyze_sentiment(self, text):
        """Performs a basic heuristic sentiment analysis."""
        if not text:
            return 0.0
            
        positive_words = ['strong', 'win', 'excellent', 'great', 'dominant', 'advantage', 'favorite', 'clinical', 'solid']
        negative_words = ['weak', 'loss', 'poor', 'deficiency', 'crisis', 'injury', 'struggle', 'pressure', 'concern']
        
        text_lower = text.lower()
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)
        
        if pos_count == 0 and neg_count == 0:
            return 0.5 # Neutral
            
        score = (pos_count - neg_count) / max(pos_count + neg_count, 1)
        # Normalize to 0-1 range
        return (score + 1) / 2
