"""
Football Data Extraction Pipeline

A comprehensive data extraction pipeline designed to fetch match and player statistics
from 15 different football data sources. The goal is to collect this data, standardize it,
and save it into a hierarchical CSV structure for loading into a data warehouse.

Project Structure:
- extractors/: Contains modules for different data sources
- config.py: Configuration file with API keys and settings
- data_saver.py: Utility for saving data to CSV files
- main.py: Main orchestrator script
- requirements.txt: Project dependencies
"""

__version__ = "1.0.0"
__author__ = "Football Data Pipeline Team"