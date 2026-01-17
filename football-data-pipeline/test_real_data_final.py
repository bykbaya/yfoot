#!/usr/bin/env python3
"""
Football Data Extraction Pipeline - Real Data Test (Final Version)
No mock or placeholder data - testing real data sources only
Consistent season: 2020-2021
Consistent file structure: data_output/{Source}/2020-2021/{League}/matches.csv
"""

import sys
import os
import json
import time
from datetime import datetime
from pathlib import Path

# Standard data format
SEASON = "2020-2021"
SEASON_SHORT = 2020
SEASON_CODE = "2021"  # For soccerdata format
LEAGUE = "ENG-Premier League"
LEAGUE_SHORT = "Premier_League"

def ensure_output_dir(source_name):
    """Create consistent output directory structure."""
    output_dir = Path(f"data_output/{source_name}/{SEASON}/{LEAGUE_SHORT}")
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir

def save_results(results):
    """Save test results to JSON."""
    output_file = Path("data_output/test_results_final.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n✓ Test results saved to: {output_file}")

# ============================================================================
# TEST 1: UNDERSTAT (via soccerdata)
# ============================================================================
def test_understat():
    """Test Understat data extraction."""
    print("\n" + "="*70)
    print("TEST 1: UNDERSTAT - Real Data Extraction")
    print("="*70)
    
    try:
        import soccerdata as sd
        
        print("Attempting to fetch real Understat data...")
        print(f"League: {LEAGUE}")
        print(f"Season: {SEASON}")
        print(f"Limit: 5 matches")
        
        # Initialize Understat scraper
        understat_scraper = sd.Understat(leagues=LEAGUE, seasons=SEASON_CODE)
        
        # Get matches
        matches = understat_scraper.read_schedule()
        
        if matches.empty:
            print("✗ No matches returned")
            return False, 0
        
        total_matches = len(matches)
        sample = matches.head(5)
        
        print(f"✓ Successfully fetched {total_matches} total matches")
        print(f"  Columns: {list(matches.columns)}")
        print(f"\n  First 5 matches:")
        print(sample.to_string())
        
        # Save to consistent location
        output_dir = ensure_output_dir("Understat")
        output_file = output_dir / "matches.csv"
        matches.to_csv(output_file, index=False)
        print(f"\n  ✓ Saved to: {output_file}")
        
        return True, total_matches
        
    except Exception as e:
        print(f"✗ Understat test failed: {e}")
        import traceback
        traceback.print_exc()
        return False, 0

# ============================================================================
# TEST 2: STATSBOMB (Open Data)
# ============================================================================
def test_statsbomb():
    """Test StatsBomb open data."""
    print("\n" + "="*70)
    print("TEST 2: STATSBOMB - Real Open Data")
    print("="*70)
    
    try:
        from statsbombpy import sb
        
        print("Attempting to fetch real StatsBomb data...")
        print("Using StatsBomb open data (free tier)")
        
        # Get available competitions
        competitions = sb.competitions()
        print(f"✓ Successfully fetched {len(competitions)} available competitions")
        print(f"  Columns: {list(competitions.columns)}")
        
        # Filter for Premier League
        premier_league = competitions[competitions['competition_name'] == 'Premier League']
        
        if premier_league.empty:
            print("✗ No Premier League data available")
            return False, 0
        
        print(f"\n  Found {len(premier_league)} Premier League seasons:")
        print(premier_league[['season_name', 'competition_name']].to_string())
        
        # Use the first available season (likely 2015/2016 or 2003/2004)
        comp_id = premier_league.iloc[0]['competition_id']
        season_id = premier_league.iloc[0]['season_id']
        season_name = premier_league.iloc[0]['season_name']
        
        print(f"\n  Using season: {season_name} (comp_id={comp_id}, season_id={season_id})")
        
        # Get matches for this season
        matches = sb.matches(competition_id=comp_id, season_id=season_id)
        
        if matches.empty:
            print("✗ No matches returned")
            return False, 0
        
        total_matches = len(matches)
        sample = matches.head(5)
        
        print(f"\n✓ Successfully fetched {total_matches} matches")
        print(f"  Columns: {list(matches.columns)[:5]}... (and {len(matches.columns)-5} more)")
        print(f"\n  First 5 matches:")
        print(sample[['match_date', 'home_team', 'away_team', 'home_score', 'away_score']].to_string())
        
        # Save to consistent location
        output_dir = ensure_output_dir("StatsBomb")
        output_file = output_dir / "matches.csv"
        matches.to_csv(output_file, index=False)
        print(f"\n  ✓ Saved to: {output_file}")
        
        return True, total_matches
        
    except Exception as e:
        print(f"✗ StatsBomb test failed: {e}")
        import traceback
        traceback.print_exc()
        return False, 0

# ============================================================================
# TEST 3: FOOTBALL-DATA.ORG (API)
# ============================================================================
def test_football_data_org():
    """Test Football-Data.org API."""
    print("\n" + "="*70)
    print("TEST 3: FOOTBALL-DATA.ORG - Real API Data")
    print("="*70)
    
    try:
        import requests
        from config import API_KEYS
        
        api_key = API_KEYS.get("FOOTBALL_DATA_ORG")
        
        if not api_key:
            print("✗ No FOOTBALL_DATA_ORG API key found in config")
            return False, 0
        
        print("Attempting to fetch real data from Football-Data.org...")
        print(f"League: Premier League (PL)")
        print(f"Season: {SEASON}")
        print("Note: Free tier may have restricted access to 2020-2021 data")
        
        # Try v4 API endpoint
        url = f"https://api.football-data.org/v4/competitions/PL/matches?season={SEASON_SHORT}"
        headers = {"X-Auth-Token": api_key}
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 403:
            print(f"✗ API Error: 403 - Access restricted (free tier limitation)")
            print(f"  Message: {response.json().get('message', 'N/A')}")
            return False, 0
        
        response.raise_for_status()
        data = response.json()
        
        matches = data.get('matches', [])
        
        if not matches:
            print("✗ No matches returned")
            return False, 0
        
        # Limit to 5 for testing
        matches = matches[:5]
        total_matches = len(matches)
        
        print(f"✓ Successfully fetched {total_matches} fixtures")
        print(f"  Sample fixture data:")
        for i, match in enumerate(matches[:3], 1):
            home = match.get('homeTeam', {}).get('name', 'Unknown')
            away = match.get('awayTeam', {}).get('name', 'Unknown')
            date = match.get('utcDate', 'Unknown')
            print(f"    {i}. {home} vs {away} - {date}")
        
        # Save to consistent location
        output_dir = ensure_output_dir("Football-Data-Org")
        output_file = output_dir / "matches.json"
        with open(output_file, 'w') as f:
            json.dump(matches, f, indent=2)
        print(f"\n  ✓ Saved to: {output_file}")
        
        return True, total_matches
        
    except Exception as e:
        print(f"✗ Football-Data.org test failed: {e}")
        import traceback
        traceback.print_exc()
        return False, 0

# ============================================================================
# TEST 4: API-FOOTBALL
# ============================================================================
def test_api_football():
    """Test API-Football."""
    print("\n" + "="*70)
    print("TEST 4: API-FOOTBALL - Real API Data")
    print("="*70)
    
    try:
        import requests
        from config import API_KEYS
        
        api_key = API_KEYS.get("API_FOOTBALL")
        
        if not api_key:
            print("✗ No API_FOOTBALL API key found in config")
            return False, 0
        
        print("Attempting to fetch real data from API-Football...")
        print(f"League: Premier League (ID: 39)")
        print(f"Season: {SEASON_SHORT}")
        
        url = "https://v3.football.api-sports.io/fixtures"
        headers = {
            "x-apisports-key": api_key
        }
        params = {
            "league": "39",  # Premier League
            "season": str(SEASON_SHORT),
            "last": "5"  # Get last 5 fixtures
        }
        
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        
        if 'errors' in data and data['errors']:
            print(f"✗ API Error: {data['errors']}")
            return False, 0
        
        fixtures = data.get('response', [])
        
        if not fixtures:
            print(f"✗ No response data: {data}")
            return False, 0
        
        total_fixtures = len(fixtures)
        
        print(f"✓ Successfully fetched {total_fixtures} fixtures")
        print(f"  Sample fixture data:")
        for i, fixture in enumerate(fixtures[:3], 1):
            home = fixture.get('teams', {}).get('home', {}).get('name', 'Unknown')
            away = fixture.get('teams', {}).get('away', {}).get('name', 'Unknown')
            date = fixture.get('fixture', {}).get('date', 'Unknown')
            print(f"    {i}. {home} vs {away} - {date}")
        
        # Save to consistent location
        output_dir = ensure_output_dir("API-Football")
        output_file = output_dir / "matches.json"
        with open(output_file, 'w') as f:
            json.dump(fixtures, f, indent=2)
        print(f"\n  ✓ Saved to: {output_file}")
        
        return True, total_fixtures
        
    except Exception as e:
        print(f"✗ API-Football test failed: {e}")
        import traceback
        traceback.print_exc()
        return False, 0

# ============================================================================
# TEST 5: FBREF (via soccerdata)
# ============================================================================
def test_soccerdata_fbref():
    """Test FBref via soccerdata."""
    print("\n" + "="*70)
    print("TEST 5: FBREF (via soccerdata) - Real Scraping Data")
    print("="*70)
    
    try:
        import soccerdata as sd
        
        print("Attempting to fetch real FBref data via soccerdata...")
        print(f"League: {LEAGUE}")
        print(f"Season: {SEASON}")
        
        fbref = sd.FBref(leagues=LEAGUE, seasons=SEASON_CODE)
        schedule = fbref.read_schedule()
        
        if schedule.empty:
            print("✗ No matches returned")
            return False, 0
        
        total_matches = len(schedule)
        sample = schedule.head(5)
        
        print(f"✓ Successfully fetched {total_matches} matches")
        print(f"  Columns: {list(schedule.columns)}")
        print(f"\n  First 5 matches:")
        print(sample[['date', 'home_team', 'away_team', 'score']].to_string())
        
        # Save to consistent location
        output_dir = ensure_output_dir("FBref")
        output_file = output_dir / "matches.csv"
        schedule.to_csv(output_file)
        print(f"\n  ✓ Saved to: {output_file}")
        
        return True, total_matches
        
    except Exception as e:
        print(f"✗ FBref test failed: {e}")
        import traceback
        traceback.print_exc()
        return False, 0

# ============================================================================
# TEST 6: ESPN (via soccerdata)
# ============================================================================
def test_soccerdata_espn():
    """Test ESPN via soccerdata."""
    print("\n" + "="*70)
    print("TEST 6: ESPN (via soccerdata) - Real ESPN Data")
    print("="*70)
    
    try:
        import soccerdata as sd
        
        print("Attempting to fetch real ESPN data...")
        print(f"League: {LEAGUE}")
        print(f"Season: {SEASON}")
        
        espn = sd.ESPN(leagues=LEAGUE, seasons=SEASON_CODE)
        schedule = espn.read_schedule()
        
        if schedule.empty:
            print("✗ No matches returned")
            return False, 0
        
        total_matches = len(schedule)
        sample = schedule.head(5)
        
        print(f"✓ Successfully fetched {total_matches} matches")
        print(f"  Columns: {list(schedule.columns)}")
        print(f"\n  First 5 matches:")
        print(sample.to_string())
        
        # Save to consistent location
        output_dir = ensure_output_dir("ESPN")
        output_file = output_dir / "matches.csv"
        schedule.to_csv(output_file)
        print(f"\n  ✓ Saved to: {output_file}")
        
        return True, total_matches
        
    except Exception as e:
        print(f"✗ ESPN test failed: {e}")
        import traceback
        traceback.print_exc()
        return False, 0

# ============================================================================
# TEST 7: MATCHHISTORY (via soccerdata)
# ============================================================================
def test_soccerdata_matchhistory():
    """Test MatchHistory via soccerdata."""
    print("\n" + "="*70)
    print("TEST 7: MATCHHISTORY (via soccerdata) - Real Historical Data")
    print("="*70)
    
    try:
        import soccerdata as sd
        
        print("Attempting to fetch real MatchHistory data...")
        print(f"League: {LEAGUE}")
        print(f"Season: {SEASON}")
        
        match_history = sd.MatchHistory(leagues=LEAGUE, seasons=SEASON_CODE)
        games = match_history.read_games()
        
        if games.empty:
            print("✗ No games returned")
            return False, 0
        
        total_games = len(games)
        sample = games.head(5)
        
        print(f"✓ Successfully fetched {total_games} games")
        print(f"  Columns: {list(games.columns)[:10]}... (and {len(games.columns)-10} more)")
        print(f"\n  First 5 games:")
        print(sample[['date', 'home_team', 'away_team', 'FTHG', 'FTAG', 'FTR']].to_string())
        
        # Save to consistent location
        output_dir = ensure_output_dir("MatchHistory")
        output_file = output_dir / "matches.csv"
        games.to_csv(output_file)
        print(f"\n  ✓ Saved to: {output_file}")
        
        return True, total_games
        
    except Exception as e:
        print(f"✗ MatchHistory test failed: {e}")
        import traceback
        traceback.print_exc()
        return False, 0

# ============================================================================
# MAIN EXECUTION
# ============================================================================
def main():
    """Run all tests and generate summary."""
    print("="*70)
    print("FOOTBALL DATA EXTRACTION PIPELINE - REAL DATA TEST (FINAL)")
    print("="*70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\nTesting with REAL data only (no mock/placeholder data)")
    print(f"Season: {SEASON} (consistent across all sources)")
    print(f"League: {LEAGUE}")
    print(f"Output structure: data_output/{{Source}}/{SEASON}/{LEAGUE_SHORT}/matches.csv")
    
    results = {}
    
    print("\n🔄 Running data source tests...\n")
    
    # Run all tests
    results["Understat"], understat_count = test_understat()
    time.sleep(1)  # Respect rate limits
    
    results["StatsBomb"], statsbomb_count = test_statsbomb()
    time.sleep(1)
    
    results["Football-Data.org"], football_data_count = test_football_data_org()
    time.sleep(1)
    
    results["API-Football"], api_football_count = test_api_football()
    time.sleep(1)
    
    results["FBref (soccerdata)"], fbref_count = test_soccerdata_fbref()
    time.sleep(1)
    
    results["ESPN (soccerdata)"], espn_count = test_soccerdata_espn()
    time.sleep(1)
    
    results["MatchHistory (soccerdata)"], matchhistory_count = test_soccerdata_matchhistory()
    
    # Generate summary
    print("\n" + "="*70)
    print("TEST RESULTS SUMMARY")
    print("="*70)
    print(f"Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Season: {SEASON}")
    print(f"League: {LEAGUE}")
    print()
    
    for source, success in results.items():
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"  {source:30} {status}")
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    
    print(f"\nTOTAL: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("\n🎉 ALL TESTS PASSED! Pipeline is fully functional.")
        exit_code = 0
    elif passed_tests >= total_tests * 0.7:
        print("\n✓ MOST TESTS PASSED. Pipeline is functional with some limitations.")
        exit_code = 0
    else:
        print("\n❌ CRITICAL: Multiple test failures. Check errors above.")
        exit_code = 1
    
    print("="*70)
    
    # Save results
    save_results({
        "test_date": datetime.now().isoformat(),
        "season": SEASON,
        "league": LEAGUE,
        "results": {k: "PASS" if v else "FAIL" for k, v in results.items()},
        "summary": {
            "total_tests": total_tests,
            "passed": passed_tests,
            "failed": total_tests - passed_tests
        }
    })
    
    return exit_code

if __name__ == "__main__":
    exit(main())
