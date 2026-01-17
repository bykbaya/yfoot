#!/usr/bin/env python3
"""
Debug script to identify specific API errors
"""

import requests
import json
import os
from config import API_KEYS

def debug_thesportsdb():
    """Debug TheSportsDB API"""
    print("=== DEBUGGING THESPORTSDB ===")
    api_key = API_KEYS.get("THESPORTSDB", "test_key")
    base_url = "https://www.thesportsdb.com/api/v1/json/"
    
    # Test 1: Basic API call
    test_url = f"{base_url}{api_key}/eventsseason.php?id=4328&s=2023-2024"
    print(f"Testing URL: {test_url}")
    
    try:
        response = requests.get(test_url)
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        print(f"Response Content (first 200 chars): {response.text[:200]}")
        
        # Try to parse JSON
        try:
            data = response.json()
            print(f"JSON parsed successfully. Keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
        except json.JSONDecodeError as e:
            print(f"JSON Decode Error: {e}")
            
    except Exception as e:
        print(f"Request failed: {e}")

def debug_football_data():
    """Debug Football-Data.org API"""
    print("\n=== DEBUGGING FOOTBALL-DATA.ORG ===")
    api_key = API_KEYS.get("FOOTBALL_DATA", "test_key")
    base_url = "https://api.football-data.org/v4/"
    
    # Test 1: Basic API call
    test_url = f"{base_url}competitions/PL/matches"
    headers = {'X-Auth-Token': api_key}
    print(f"Testing URL: {test_url}")
    print(f"Headers: {headers}")
    
    try:
        response = requests.get(test_url, headers=headers)
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        print(f"Response Content (first 200 chars): {response.text[:200]}")
        
        # Try to parse JSON
        try:
            data = response.json()
            print(f"JSON parsed successfully. Keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
        except json.JSONDecodeError as e:
            print(f"JSON Decode Error: {e}")
            
    except Exception as e:
        print(f"Request failed: {e}")

def debug_api_football():
    """Debug API-Football"""
    print("\n=== DEBUGGING API-FOOTBALL ===")
    api_key = API_KEYS.get("API_FOOTBALL", "test_key")
    base_url = "https://v3.football.api-sports.io/"
    
    # Test 1: Basic API call
    test_url = f"{base_url}fixtures"
    headers = {
        'x-rapidapi-host': "v3.football.api-sports.io",
        'x-rapidapi-key': api_key
    }
    params = {'league': '39', 'season': '2023'}
    print(f"Testing URL: {test_url}")
    print(f"Headers: {headers}")
    print(f"Params: {params}")
    
    try:
        response = requests.get(test_url, headers=headers, params=params)
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        print(f"Response Content (first 200 chars): {response.text[:200]}")
        
        # Try to parse JSON
        try:
            data = response.json()
            print(f"JSON parsed successfully. Keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
        except json.JSONDecodeError as e:
            print(f"JSON Decode Error: {e}")
            
    except Exception as e:
        print(f"Request failed: {e}")

def debug_statsbomb():
    """Debug StatsBomb"""
    print("\n=== DEBUGGING STATSBOMB ===")
    
    try:
        import soccerdata as sd
        
        # Test basic connection
        print("Testing StatsBomb connection...")
        
        # Try to get competitions
        try:
            comps = sd.StatsBomb()
            competitions = comps.competitions()
            print(f"Found {len(competitions)} competitions")
            print(f"First few competitions: {competitions.head()}")
        except Exception as e:
            print(f"Failed to get competitions: {e}")
            
    except ImportError as e:
        print(f"soccerdata not installed: {e}")

if __name__ == "__main__":
    debug_thesportsdb()
    debug_football_data()
    debug_api_football()
    debug_statsbomb()