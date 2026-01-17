import requests
import pandas as pd
import time
from datetime import datetime, timedelta

class WeatherService:
    """
    Service to fetch historical weather data using Open-Meteo Archive API.
    Free for non-commercial use, no API key required.
    """
    BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

    def __init__(self):
        self.cache = {}

    def get_weather_batch(self, lat, lon, start_date, end_date):
        """
        Fetches weather for a location over a date range.
        Returns a DataFrame with date, temp_max, precipitation, wind_speed.
        """
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date,
            "end_date": end_date,
            "daily": "temperature_2m_max,precipitation_sum,wind_speed_10m_max,weather_code",
            "timezone": "auto"
        }
        
        try:
            response = requests.get(self.BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()
            
            daily = data.get("daily", {})
            if not daily:
                return pd.DataFrame()
            
            df = pd.DataFrame({
                "date": daily["time"],
                "temperature_c": daily["temperature_2m_max"],
                "precipitation_mm": daily["precipitation_sum"],
                "wind_speed_kmh": daily["wind_speed_10m_max"],
                "weather_code": daily["weather_code"]
            })
            return df
            
        except Exception as e:
            print(f"Error fetching weather for {lat}, {lon}: {e}")
            return pd.DataFrame()

    def fetch_match_weather(self, matches_df, stadiums_df):
        """
        Enriches matches DataFrame with weather data.
        matches_df must have: 'match_id', 'date_id' (YYYYMMDD), 'home_team'
        stadiums_df must have: 'team_name', 'latitude', 'longitude'
        """
        print("--- Fetching Historical Weather Data (Open-Meteo) ---")
        
        # Merge matches with stadium location (Home Team Stadium)
        # Note: We assume match is played at home team's stadium for league matches
        merged = matches_df.merge(stadiums_df, left_on='home_team', right_on='team_name', how='left')
        
        # Group by stadium to minimize API calls (fetch full range for each stadium)
        weather_records = []
        
        unique_stadiums = merged[['stadium_name', 'latitude', 'longitude']].drop_duplicates().dropna()
        
        total_stadiums = len(unique_stadiums)
        print(f"Fetching weather for {total_stadiums} stadiums...")
        
        for i, row in unique_stadiums.iterrows():
            lat, lon = row['latitude'], row['longitude']
            stadium = row['stadium_name']
            
            # Find date range for this stadium's matches
            stadium_matches = merged[merged['stadium_name'] == stadium]
            if stadium_matches.empty:
                continue
                
            dates = pd.to_datetime(stadium_matches['date_id'].astype(str), format='%Y%m%d')
            start_date = dates.min().strftime('%Y-%m-%d')
            end_date = dates.max().strftime('%Y-%m-%d')
            
            print(f"  [{i+1}/{total_stadiums}] {stadium}: {start_date} to {end_date}")
            
            df_weather = self.get_weather_batch(lat, lon, start_date, end_date)
            
            if not df_weather.empty:
                df_weather['stadium_name'] = stadium
                weather_records.append(df_weather)
            
            # Respect API rate limits (though Open-Meteo is generous)
            time.sleep(0.5) 
            
        if not weather_records:
            return pd.DataFrame()
            
        all_weather = pd.concat(weather_records, ignore_index=True)
        
        # Convert date format to match date_id
        all_weather['date_id'] = all_weather['date'].str.replace('-', '').astype(int)
        
        return all_weather

if __name__ == "__main__":
    # Test
    ws = WeatherService()
    df = ws.get_weather_batch(51.5549, -0.1084, "2023-01-01", "2023-01-10")
    print(df.head())
