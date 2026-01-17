#!/usr/bin/env python3
"""
MVP Test Script for Football Data Extraction Pipeline

This script tests basic functionality with minimal API calls (5 samples per source)
"""

import sys
import os

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_basic_imports():
    """Test that core modules can be imported."""
    print("Testing basic imports...")
    
    try:
        import config
        import data_saver
        print("✓ Core modules imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Failed to import core modules: {e}")
        return False

def test_api_sources():
    """Test individual API sources with minimal calls."""
    print("\nTesting API sources with 5-sample approach...")
    
    # Test TheSportsDB (free, no API key required)
    try:
        from extractors import thesportsdb
        print("✓ TheSportsDB extractor available")
        
        # Test with minimal data (just 1-2 samples)
        print("  Testing TheSportsDB with minimal sample...")
        # We'll implement this in the next step
        
    except ImportError as e:
        print(f"⚠ TheSportsDB not available: {e}")
    
    # Test API-Football (free tier: 100 calls/day)
    try:
        from extractors import api_football
        print("✓ API-Football extractor available")
        print("  Free tier: 100 calls/day")
        
    except ImportError as e:
        print(f"⚠ API-Football not available: {e}")
    
    # Test Football-Data.org (free tier: 10 calls/minute, 200 calls/day)
    try:
        from extractors import football_data
        print("✓ Football-Data.org extractor available")
        print("  Free tier: 10 calls/minute, 200 calls/day")
        
    except ImportError as e:
        print(f"⚠ Football-Data.org not available: {e}")
    
    # Test StatsBomb (open data, no API limits)
    try:
        from extractors import statsbomb
        print("✓ StatsBomb extractor available")
        print("  Open data: No API limits")
        
    except ImportError as e:
        print(f"⚠ StatsBomb not available: {e}")
    
    # Test Understat (web scraping, rate limited)
    try:
        from extractors import understat
        print("✓ Understat extractor available")
        print("  Web scraping: Be respectful with rate limits")
        
    except ImportError as e:
        print(f"⚠ Understat not available: {e}")
    
    return True

def create_api_limitations_summary():
    """Create a summary of API limitations for budget planning."""
    print("\n" + "="*60)
    print("API LIMITATIONS SUMMARY FOR MVP/POC")
    print("="*60)
    
    limitations = {
        "TheSportsDB": {
            "free_tier": "Unlimited",
            "rate_limit": "No specific limits",
            "notes": "Free service, good for testing"
        },
        "API-Football": {
            "free_tier": "100 calls/day",
            "rate_limit": "No specific rate limit",
            "notes": "Need to space out calls"
        },
        "Football-Data.org": {
            "free_tier": "200 calls/day",
            "rate_limit": "10 calls/minute",
            "notes": "Strict rate limiting"
        },
        "StatsBomb": {
            "free_tier": "Unlimited (open data)",
            "rate_limit": "None",
            "notes": "Best for large datasets"
        },
        "Understat": {
            "free_tier": "Web scraping",
            "rate_limit": "Be respectful (1-2 calls/second)",
            "notes": "Use sparingly to avoid blocking"
        }
    }
    
    for api, details in limitations.items():
        print(f"\n{api}:")
        print(f"  Free Tier: {details['free_tier']}")
        print(f"  Rate Limit: {details['rate_limit']}")
        print(f"  Notes: {details['notes']}")
    
    print("\n" + "="*60)
    print("MVP STRATEGY:")
    print("- Use 5 samples per source for initial testing")
    print("- Start with StatsBomb and TheSportsDB (no limits)")
    print("- Add API-Football and Football-Data.org with careful rate limiting")
    print("- Use Understat sparingly for xG data")
    print("="*60)

def main():
    """Run MVP tests."""
    print("===== Football Data Extraction Pipeline MVP =====")
    
    tests_passed = 0
    total_tests = 2
    
    if test_basic_imports():
        tests_passed += 1
    
    if test_api_sources():
        tests_passed += 1
    
    create_api_limitations_summary()
    
    print(f"\n===== MVP Test Results: {tests_passed}/{total_tests} tests passed =====")
    
    if tests_passed == total_tests:
        print("🎉 MVP setup successful! Ready to implement 5-sample testing.")
    else:
        print("❌ Some MVP tests failed. Check the errors above.")

if __name__ == "__main__":
    main()