#!/usr/bin/env python3
"""
Test script for the Football Data Extraction Pipeline

This script tests the basic functionality of the pipeline
without making actual API calls to avoid rate limits.
"""

import sys
import os

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all modules can be imported successfully."""
    print("Testing imports...")
    
    try:
        import config
        print("✓ config.py imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import config.py: {e}")
        return False
    
    try:
        import data_saver
        print("✓ data_saver.py imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import data_saver.py: {e}")
        return False
    
    try:
        from extractors import (
            thesportsdb,
            api_football,
            football_data,
            statsbomb,
            understat,
            footystats
        )
        print("✓ Core extractor modules imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import core extractors: {e}")
        return False
    
    # Test soccerdata separately since it might not be available
    try:
        from extractors import soccerdata_sources
        print("✓ Soccerdata extractor imported successfully")
    except ImportError as e:
        print(f"⚠ Soccerdata extractor not available: {e}")
        print("  This is expected if lxml is not installed")
    
    return True

def test_configuration():
    """Test that configuration is properly set up."""
    print("\nTesting configuration...")
    
    try:
        import config
        
        # Check if required configuration variables exist
        required_vars = ['API_KEYS', 'TARGET_SEASON', 'COMPETITION_IDS', 'OUTPUT_ROOT_DIR']
        for var in required_vars:
            if hasattr(config, var):
                print(f"✓ {var} is defined")
            else:
                print(f"✗ {var} is missing")
                return False
        
        # Check if API_KEYS has the expected structure
        if 'THE_SPORTS_DB' in config.API_KEYS:
            print("✓ THE_SPORTS_DB API key placeholder exists")
        else:
            print("✗ THE_SPORTS_DB API key missing")
            return False
        
        # Check if COMPETITION_IDS has the expected structure
        if 'THE_SPORTS_DB' in config.COMPETITION_IDS:
            print("✓ THE_SPORTS_DB competition ID exists")
        else:
            print("✗ THE_SPORTS_DB competition ID missing")
            return False
        
        print("✓ Configuration structure is correct")
        return True
        
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

def test_data_saver():
    """Test the data saver functionality."""
    print("\nTesting data saver...")
    
    try:
        import pandas as pd
        from data_saver import process_and_save_match
        
        # Create test data
        test_match_stats = {
            'match_id': 'test_123',
            'home_team': 'Test Home',
            'away_team': 'Test Away',
            'home_score': 2,
            'away_score': 1,
            'date': '2021-08-15'
        }
        
        test_home_players = [
            {'player_name': 'Player 1', 'position': 'GK'},
            {'player_name': 'Player 2', 'position': 'DEF'}
        ]
        
        test_away_players = [
            {'player_name': 'Player 3', 'position': 'GK'},
            {'player_name': 'Player 4', 'position': 'MID'}
        ]
        
        # Test the function (this will create test files)
        process_and_save_match(
            source_name='TEST_SOURCE',
            season='2021-2022',
            competition_name='Test League',
            match_id='test_123',
            match_stats_dict=test_match_stats,
            home_players_list=test_home_players,
            away_players_list=test_away_players
        )
        
        print("✓ Data saver test completed (check data_output/TEST_SOURCE/2021-2022/Test_League/Match_test_123/)")
        return True
        
    except Exception as e:
        print(f"✗ Data saver test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("===== Football Data Extraction Pipeline Test =====")
    
    tests = [
        ("Import Test", test_imports),
        ("Configuration Test", test_configuration),
        ("Data Saver Test", test_data_saver)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n--- Running {test_name} ---")
        if test_func():
            passed += 1
            print(f"✓ {test_name} PASSED")
        else:
            print(f"✗ {test_name} FAILED")
    
    print(f"\n===== Test Results: {passed}/{total} tests passed =====")
    
    if passed == total:
        print("🎉 All tests passed! The pipeline is ready to use.")
        print("\nNext steps:")
        print("1. Add your API keys to config.py")
        print("2. Run: python main.py")
        print("3. Check the data_output/ directory for results")
    else:
        print("❌ Some tests failed. Please check the error messages above.")
        sys.exit(1)

if __name__ == "__main__":
    main()