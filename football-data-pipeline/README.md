# Football Data Extraction Pipeline

This project is a comprehensive data extraction pipeline designed to fetch match and player statistics from 15 different football data sources. The goal is to collect this data, standardize it, and save it into a hierarchical CSV structure for loading into a data warehouse.

## Project Structure

```
football-data-pipeline/
├── extractors/
│   ├── __init__.py
│   ├── api_football.py
│   ├── football_data.py
│   ├── soccerdata_sources.py  (Handles 10 sources: FBref, ESPN, etc.)
│   ├── statsbomb.py
│   ├── thesportsdb.py
│   ├── understat.py
│   └── footystats.py
├── config.py                (<- ADD YOUR API KEYS HERE)
├── data_saver.py            (Handles saving files to CSV)
├── main.py                  (<- RUN THIS FILE)
├── requirements.txt         (Project dependencies)
└── README.md               (This file)
```

## Setup & Installation

1. **Create a virtual environment (Recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Add API Keys:**
   Open `config.py` and fill in the placeholder API keys for each service you have access to.

4. **Run the Pipeline:**
   You can run the entire pipeline by executing `main.py`.
   ```bash
   python main.py
   ```

   **Note:** It is highly recommended to run one source at a time by commenting out others in `main.py` for testing.

## Data Output Structure

Data will be saved in the `data_output/` directory (it will be created if it doesn't exist) following the hierarchical structure:

```
data_output/
└── {Source_Name}/
    └── {Season}/
        └── {Competition_Name}/
            └── Match_{Match_ID}/
                ├── match_stats.csv
                ├── home_player_stats.csv
                └── away_player_stats.csv
```

## Supported Data Sources

The pipeline supports the following 15 football data sources:

1. **TheSportsDB** - Free API with basic match data
2. **API-Football** - Comprehensive football API
3. **Football-Data.org** - Historical football data
4. **StatsBomb** - Advanced football analytics (open data)
5. **Understat** - Expected goals and advanced stats
6. **FBref** - Comprehensive football statistics (via soccerdata)
7. **WhoScored** - Match ratings and statistics (via soccerdata)
8. **ESPN** - Sports data (via soccerdata)
9. **ClubElo** - Elo ratings (via soccerdata)
10. **FotMob** - Live scores and stats (via soccerdata)
11. **MatchHistory** - Historical match data (via soccerdata)
12. **Sofascore** - Live scores and statistics (via soccerdata)
13. **SoFIFA** - FIFA ratings and data (via soccerdata)
14. **Understat** - Alternative scraper (via soccerdata)
15. **FootyStats** - Football statistics platform

## Configuration

The `config.py` file contains all the configuration settings:

- **API_KEYS**: Dictionary of API keys for each service
- **TARGET_SEASON**: The season you want to fetch data for
- **COMPETITION_IDS**: Competition identifiers for each API
- **OUTPUT_ROOT_DIR**: Base directory for all output data

## Usage Examples

### Running Individual Extractors

To run only specific extractors, modify the `main.py` file and comment out the extractors you don't want to run:

```python
# Only run TheSportsDB and API-Football
# thesportsdb.fetch_thesportsdb(...)
# api_football.fetch_api_football(...)
# Comment out the rest...
```

### Testing with Limited Data

Each extractor has a `limit` parameter that controls how many matches to fetch. Set this to a small number (e.g., 5) for testing:

```python
thesportsdb.fetch_thesportsdb(..., limit=5)
```

## Error Handling

The pipeline includes comprehensive error handling:
- API request failures are caught and logged
- Missing data is handled gracefully
- Empty player lists are converted to proper DataFrames
- Directory creation errors are handled

## Data Standardization

Each extractor converts raw API data into standardized formats:
- Match statistics are normalized to common fields
- Player data is structured consistently
- Team names are standardized where possible
- Season formats are normalized

## Contributing

To add a new data source:
1. Create a new extractor module in the `extractors/` directory
2. Implement the fetch function following the existing patterns
3. Add the API key to `config.py` if needed
4. Import and call the new extractor in `main.py`
5. Update this README with the new data source

## License

This project is open source and available under the MIT License.

## Support

For issues and questions:
1. Check the existing documentation
2. Review the error messages in the console output
3. Ensure all API keys are correctly configured
4. Verify your internet connection and API access