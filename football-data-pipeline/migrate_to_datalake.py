#!/usr/bin/env python3
"""
Migration Script: data_output → Data Lake
Migrates existing extracted data from data_output/ to the new Data Lake structure
"""

import os
import json
import pandas as pd
from pathlib import Path
from datetime import datetime

from data_lake import DataLake
from sqlite_store import MatchStatsSQLiteStore

def find_all_match_data(data_output_dir='data_output'):
    """
    Scan data_output directory and find all match data files.
    Returns a list of match data dictionaries.
    """
    matches_found = []
    data_output_path = Path(data_output_dir)
    
    if not data_output_path.exists():
        print(f"⚠️  Directory {data_output_dir} does not exist")
        return matches_found
    
    print(f"\n🔍 Scanning {data_output_dir} for match data...")
    
    # Iterate through all subdirectories
    for source_dir in data_output_path.iterdir():
        if not source_dir.is_dir():
            continue
            
        source_name = source_dir.name
        print(f"\n  📁 Source: {source_name}")
        
        for season_dir in source_dir.iterdir():
            if not season_dir.is_dir():
                continue
                
            season = season_dir.name
            
            for competition_dir in season_dir.iterdir():
                if not competition_dir.is_dir():
                    continue
                    
                competition = competition_dir.name
                
                for match_dir in competition_dir.iterdir():
                    if not match_dir.is_dir():
                        continue
                    
                    # Extract match info from directory name
                    match_folder_name = match_dir.name
                    
                    # Try to find match_stats.csv
                    match_stats_file = match_dir / 'match_stats.csv'
                    
                    if match_stats_file.exists():
                        try:
                            match_data = {
                                'source': source_name,
                                'season': season,
                                'competition': competition,
                                'match_folder': match_folder_name,
                                'match_stats_file': match_stats_file,
                                'home_player_stats_file': match_dir / 'home_player_stats.csv',
                                'away_player_stats_file': match_dir / 'away_player_stats.csv',
                            }
                            matches_found.append(match_data)
                        except Exception as e:
                            print(f"    ⚠️  Error reading {match_stats_file}: {e}")
    
    print(f"\n✓ Found {len(matches_found)} matches across all sources")
    return matches_found


def extract_match_info_from_stats(match_stats_file, source=None, match_folder=None):
    """
    Extract match information from match_stats.csv file.
    
    Args:
        match_stats_file: Path to the match stats CSV file
        source: Source name to determine ID column name
        
    Returns:
        dict: Match information or None if error
    """
    try:
        df = pd.read_csv(match_stats_file)

        # If file is empty or has no rows, try to infer id/info from folder name
        if df.empty:
            # Try to extract ID from match folder name
            folder = match_folder or match_stats_file.parent.name
            match_id = None
            if folder.startswith('Match_'):
                match_id = folder.split('Match_', 1)[1]
            else:
                # fallback: sanitize folder name
                match_id = ''.join(c if c.isalnum() else '_' for c in folder)

            # Return minimal info so migration can continue
            return {
                'match_id': str(match_id),
                'match_date': None,
                'home_team': None,
                'away_team': None,
                'home_score': None,
                'away_score': None,
                'source': source,
            }

        # Get first row (match-level data)
        row = df.iloc[0]
        
        # Determine match ID column based on source
        match_id = None
        if source == 'StatsBomb':
            match_id = row.get('match_id')
        elif source == 'FBref':
            match_id = row.get('game_id')
        elif source == 'Understat':
            match_id = row.get('game_id')
        elif source == 'ESPN':
            match_id = row.get('game_id')
        elif source == 'MatchHistory':
            # MatchHistory doesn't have unique ID, create one from date+teams
            date = row.get('date', '')
            home = row.get('home_team', '')
            away = row.get('away_team', '')
            match_id = f"{date}_{home}_{away}".replace(' ', '_').replace('-', '_')
        else:
            # Try common ID columns
            for col in ['match_id', 'game_id', 'fixture_id', 'id']:
                if col in row.index:
                    match_id = row.get(col)
                    break
        
        if match_id is None:
            print(f"    ⚠️  No match ID found for source {source}")
            return None
        
        # Extract basic match info
        match_info = {
            'match_id': str(match_id),
            'match_date': row.get('date', row.get('match_date', None)),
            'home_team': row.get('home_team', None),
            'away_team': row.get('away_team', None),
            'home_score': row.get('home_score', row.get('home_goals', row.get('FTHG', None))),
            'away_score': row.get('away_score', row.get('away_goals', row.get('FTAG', None))),
            'source': source,
        }
        
        # Add all available stats
        for col in df.columns:
            if col not in match_info:
                match_info[col] = row.get(col, None)
        
        return match_info
        
    except Exception as e:
        print(f"    ⚠️  Error extracting match info: {e}")
        return None


def migrate_matches_to_datalake(matches_data, dl, store=None):
    """
    Migrate match data from data_output to Data Lake.
    
    Args:
        matches_data: List of match data dictionaries
        dl: DataLake instance
        
    Returns:
        tuple: (migrated_count, skipped_count, error_count)
    """
    print("\n" + "="*70)
    print("MIGRATING MATCHES TO DATA LAKE")
    print("="*70)
    
    migrated_count = 0
    skipped_count = 0
    error_count = 0
    
    source_stats = {}
    
    for match_data in matches_data:
        source = match_data['source']
        season = match_data['season']
        competition = match_data['competition']
        
        # Track by source
        if source not in source_stats:
            source_stats[source] = 0
        
        try:
            # Extract match information
            match_info = extract_match_info_from_stats(match_data['match_stats_file'], source, match_folder=match_data.get('match_folder'))
            
            if not match_info:
                skipped_count += 1
                continue
            
            # Parse date
            match_date = match_info.get('match_date')
            if match_date:
                if isinstance(match_date, str):
                    try:
                        match_date = pd.to_datetime(match_date)
                    except:
                        match_date = None
            
            # Get or create match UUID
            match_uuid = dl.match_bridge.get_or_create_match(
                date=match_date.strftime('%Y-%m-%d') if match_date else None,
                home_team=match_info.get('home_team'),
                away_team=match_info.get('away_team'),
                competition=competition,
                season=season,
                source_id=str(match_info.get('match_id')) if match_info.get('match_id') is not None else None,
                source_name=source
            )

            # Add source mapping: ensure the mapping exists in the bridge
            source_match_id = f"{source}_{match_data['match_folder']}"
            try:
                dl.match_bridge.add_match(
                    match_uuid=match_uuid,
                    source_name=source,
                    source_match_id=source_match_id,
                    match_date=match_info.get('match_date') or '',
                    home_team=match_info.get('home_team') or '',
                    away_team=match_info.get('away_team') or '',
                    competition=competition,
                    season=season,
                )
            except Exception:
                # If mapping already exists or other issue, continue
                pass
            
            # Read and save match stats to Fact table
            try:
                match_stats_df = pd.read_csv(match_data['match_stats_file'])
                if match_stats_df.empty:
                    match_stats_df = pd.DataFrame([{'match_uuid': match_uuid, 'source': source, 'ingestion_date': datetime.now()}])
            except Exception:
                # Could not read CSV (empty or encoding issue) -> create minimal record
                match_stats_df = pd.DataFrame([{'match_uuid': match_uuid, 'source': source, 'ingestion_date': datetime.now()}])

            match_stats_df['match_uuid'] = match_uuid
            match_stats_df['source'] = source
            match_stats_df['ingestion_date'] = datetime.now()
            
            # Save to Data Lake
            dl.save_fact_match_stats(match_stats_df, match_uuid)

            if store is not None:
                try:
                    store.upsert_dataframe(
                        match_uuid=match_uuid,
                        source_name=source,
                        source_match_id=match_info.get('match_id', source_match_id),
                        df=match_stats_df,
                    )
                except Exception as store_error:
                    print(f"    ⚠️  Failed to write SQLite record for {source}: {store_error}")
            
            migrated_count += 1
            source_stats[source] += 1
            
            if migrated_count % 10 == 0:
                print(f"  ✓ Migrated {migrated_count} matches...")
            
        except Exception as e:
            error_count += 1
            print(f"  ✗ Error migrating match from {source}: {e}")
    
    print("\n" + "="*70)
    print("MIGRATION SUMMARY")
    print("="*70)
    print(f"✓ Successfully migrated: {migrated_count} matches")
    print(f"⚠️  Skipped: {skipped_count} matches")
    print(f"✗ Errors: {error_count} matches")
    
    print("\n📊 Matches by Source:")
    for source, count in sorted(source_stats.items()):
        print(f"  {source:30} {count:4} matches")
    
    return migrated_count, skipped_count, error_count


def main():
    """
    Main migration process.
    """
    print("="*70)
    print("DATA LAKE MIGRATION TOOL")
    print("="*70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialize Data Lake
    print("🔧 Initializing Data Lake...")
    dl = DataLake('data_lake')
    store = MatchStatsSQLiteStore('data_lake/data_lake.sqlite')
    
    # Find all match data in data_output
    matches_data = find_all_match_data('data_output')
    
    if not matches_data:
        print("\n⚠️  No match data found in data_output/")
        print("   Run the extraction pipeline first to populate data_output/")
        return
    
    # Migrate matches
    migrated, skipped, errors = migrate_matches_to_datalake(matches_data, dl, store)
    
    # Save all bridge tables
    print("\n💾 Saving bridge tables...")
    dl.save_all_bridges()
    print("✓ Bridge tables saved")
    
    # Display Data Lake statistics
    print("\n" + "="*70)
    print("DATA LAKE STATISTICS")
    print("="*70)
    
    stats = dl.get_statistics()
    
    print(f"\n📊 Bridge Tables:")
    print(f"  Unique Matches: {stats['bridge_tables']['matches']}")
    print(f"  Unique Teams: {stats['bridge_tables']['teams']}")
    print(f"  Unique Players: {stats['bridge_tables']['players']}")
    
    print(f"\n📦 Fact Tables:")
    print(f"  Match Stats Records: {stats['fact_tables']['match_stats']}")
    print(f"  Player Stats Records: 0 (not implemented yet)")
    print(f"  Events Records: {stats['fact_tables']['events']}")
    
    print(f"\n📁 Dimension Tables:")
    print(f"  Competitions: {stats['dimension_tables']['competitions']}")
    print(f"  Seasons: {stats['dimension_tables']['seasons']}")
    print(f"  Venues: {stats['dimension_tables']['venues']}")
    
    print("\n" + "="*70)
    print("✅ MIGRATION COMPLETED SUCCESSFULLY")
    print("="*70)
    print(f"Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\n💡 Next Steps:")
    print("  1. Verify data in data_lake/ directory")
    print("  2. Query bridge tables to find matches across sources")
    print("  3. Run analytics on standardized data")
    print("  4. Set up automated pipeline for new data")


if __name__ == "__main__":
    main()
