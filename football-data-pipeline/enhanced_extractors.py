#!/usr/bin/env python3
"""
Enhanced Extractors with Player Stats and Data Lake Integration

These extractors:
1. Extract match-level AND player-level statistics
2. Register matches in the Data Lake with unique UUIDs
3. Save data in the standardized hierarchical structure
4. Support cross-source data enrichment
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import pandas as pd
from datetime import datetime

# Import data lake manager
from data_lake import DataLakeManager

# Import soccerdata
import soccerdata as sd


class EnhancedUnderstatExtractor:
    """
    Extract match and player stats from Understat with Data Lake integration.
    """
    
    def __init__(self, data_lake: DataLakeManager):
        self.data_lake = data_lake
        self.source_name = "Understat"
        
    def extract_matches_with_player_stats(
        self,
        league: str = "ENG-Premier League",
        season: str = "2021",
        limit: Optional[int] = None
    ) -> Tuple[int, int]:
        """
        Extract matches and player statistics from Understat.
        
        Returns:
            Tuple[int, int]: (num_matches, num_player_records)
        """
        print(f"\n{'='*70}")
        print(f"EXTRACTING FROM {self.source_name}")
        print(f"{'='*70}")
        print(f"League: {league}")
        print(f"Season: {season}")
        
        try:
            # Initialize Understat reader
            understat = sd.Understat(leagues=league, seasons=season)
            
            # 1. Get schedule (match list)
            print("\n📅 Fetching match schedule...")
            schedule = understat.read_schedule()
            
            if limit:
                schedule = schedule.head(limit)
                
            print(f"✓ Found {len(schedule)} matches")
            
            # 2. Get player match stats
            print("\n⚽ Fetching player statistics...")
            player_stats = understat.read_player_match_stats()
            
            print(f"✓ Found {len(player_stats)} player records")
            
            # 3. Process each match and register in Data Lake
            matches_processed = 0
            player_records = 0
            
            for idx, match in schedule.iterrows():
                try:
                    # Extract match info
                    match_date = pd.to_datetime(match['date']).strftime('%Y-%m-%d')
                    home_team = match['home_team']
                    away_team = match['away_team']
                    home_score = match['home_goals']
                    away_score = match['away_goals']
                    source_match_id = match['game_id']
                    
                    # Register match in Data Lake and get UUID
                    match_uuid = self.data_lake.match_bridge.find_match_uuid(
                        match_date=match_date,
                        home_team=home_team,
                        away_team=away_team,
                        competition="Premier League",
                        season=f"{season}-{int(season)+1}",
                        source_name=self.source_name,
                        source_match_id=str(source_match_id)
                    )
                    
                    # Update score
                    self.data_lake.match_bridge.update_match_score(
                        match_uuid, home_score, away_score
                    )
                    
                    # Get player stats for this match
                    match_player_stats = player_stats[player_stats['game_id'] == source_match_id]
                    
                    # Separate home and away players
                    home_players = match_player_stats[match_player_stats['team'] == home_team]
                    away_players = match_player_stats[match_player_stats['team'] == away_team]
                    
                    # Save to Data Lake structure
                    self._save_match_data(
                        match_uuid=match_uuid,
                        season=f"{season}-{int(season)+1}",
                        match_info=match,
                        home_player_stats=home_players,
                        away_player_stats=away_players
                    )
                    
                    matches_processed += 1
                    player_records += len(match_player_stats)
                    
                    if matches_processed % 10 == 0:
                        print(f"  Processed {matches_processed} matches...")
                        
                except Exception as e:
                    print(f"  ✗ Error processing match {source_match_id}: {e}")
                    continue
            
            # Save bridge tables
            self.data_lake.save_all_bridges()
            
            print(f"\n✓ Extraction complete:")
            print(f"  - {matches_processed} matches processed")
            print(f"  - {player_records} player records extracted")
            
            return matches_processed, player_records
            
        except Exception as e:
            print(f"✗ Extraction failed: {e}")
            import traceback
            traceback.print_exc()
            return 0, 0
    
    def _save_match_data(
        self,
        match_uuid: str,
        season: str,
        match_info: pd.Series,
        home_player_stats: pd.DataFrame,
        away_player_stats: pd.DataFrame
    ):
        """Save match data in the Data Lake structure."""
        # Create directory structure
        output_dir = Path("data_lake/raw") / self.source_name / season / "Premier_League" / f"Match_{match_uuid[:8]}"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save match stats
        match_stats = pd.DataFrame([{
            'match_uuid': match_uuid,
            'source': self.source_name,
            'date': match_info['date'],
            'home_team': match_info['home_team'],
            'away_team': match_info['away_team'],
            'home_score': match_info['home_goals'],
            'away_score': match_info['away_goals'],
            'home_xg': match_info.get('home_xg', None),
            'away_xg': match_info.get('away_xg', None),
        }])
        match_stats.to_csv(output_dir / "match_stats.csv", index=False)
        
        # Save player stats
        if not home_player_stats.empty:
            home_player_stats.to_csv(output_dir / "home_player_stats.csv", index=False)
        
        if not away_player_stats.empty:
            away_player_stats.to_csv(output_dir / "away_player_stats.csv", index=False)


class EnhancedFBrefExtractor:
    """
    Extract match and player stats from FBref with Data Lake integration.
    """
    
    def __init__(self, data_lake: DataLakeManager):
        self.data_lake = data_lake
        self.source_name = "FBref"
        
    def extract_matches_with_player_stats(
        self,
        league: str = "ENG-Premier League",
        season: str = "2021",
        limit: Optional[int] = None
    ) -> Tuple[int, int]:
        """
        Extract matches and player statistics from FBref.
        
        Returns:
            Tuple[int, int]: (num_matches, num_player_records)
        """
        print(f"\n{'='*70}")
        print(f"EXTRACTING FROM {self.source_name}")
        print(f"{'='*70}")
        print(f"League: {league}")
        print(f"Season: {season}")
        
        try:
            # Initialize FBref reader
            fbref = sd.FBref(leagues=league, seasons=season)
            
            # 1. Get schedule
            print("\n📅 Fetching match schedule...")
            schedule = fbref.read_schedule()
            
            if limit:
                schedule = schedule.head(limit)
                
            print(f"✓ Found {len(schedule)} matches")
            
            # 2. Get player match stats
            print("\n⚽ Fetching player statistics...")
            player_stats = fbref.read_player_match_stats(stat_type="standard")
            
            print(f"✓ Found {len(player_stats)} player records")
            
            # 3. Process each match
            matches_processed = 0
            player_records = 0
            
            for idx, match in schedule.iterrows():
                try:
                    # Extract match info
                    match_date = pd.to_datetime(match['date']).strftime('%Y-%m-%d')
                    home_team = match['home_team']
                    away_team = match['away_team']
                    score_parts = match['score'].split('–') if '–' in str(match['score']) else ['0', '0']
                    home_score = int(score_parts[0])
                    away_score = int(score_parts[1])
                    source_match_id = match['game_id']
                    
                    # Register match in Data Lake
                    match_uuid = self.data_lake.match_bridge.find_match_uuid(
                        match_date=match_date,
                        home_team=home_team,
                        away_team=away_team,
                        competition="Premier League",
                        season=f"{season}-{int(season)+1}",
                        source_name=self.source_name,
                        source_match_id=str(source_match_id)
                    )
                    
                    # Update score
                    self.data_lake.match_bridge.update_match_score(
                        match_uuid, home_score, away_score
                    )
                    
                    # Get player stats for this match
                    match_player_stats = player_stats[player_stats['game'] == source_match_id]
                    
                    # Separate home and away players
                    home_players = match_player_stats[match_player_stats['team'] == home_team]
                    away_players = match_player_stats[match_player_stats['team'] == away_team]
                    
                    # Save to Data Lake structure
                    self._save_match_data(
                        match_uuid=match_uuid,
                        season=f"{season}-{int(season)+1}",
                        match_info=match,
                        home_player_stats=home_players,
                        away_player_stats=away_players
                    )
                    
                    matches_processed += 1
                    player_records += len(match_player_stats)
                    
                    if matches_processed % 10 == 0:
                        print(f"  Processed {matches_processed} matches...")
                        
                except Exception as e:
                    print(f"  ✗ Error processing match {source_match_id}: {e}")
                    continue
            
            # Save bridge tables
            self.data_lake.save_all_bridges()
            
            print(f"\n✓ Extraction complete:")
            print(f"  - {matches_processed} matches processed")
            print(f"  - {player_records} player records extracted")
            
            return matches_processed, player_records
            
        except Exception as e:
            print(f"✗ Extraction failed: {e}")
            import traceback
            traceback.print_exc()
            return 0, 0
    
    def _save_match_data(
        self,
        match_uuid: str,
        season: str,
        match_info: pd.Series,
        home_player_stats: pd.DataFrame,
        away_player_stats: pd.DataFrame
    ):
        """Save match data in the Data Lake structure."""
        output_dir = Path("data_lake/raw") / self.source_name / season / "Premier_League" / f"Match_{match_uuid[:8]}"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save match stats
        match_stats = pd.DataFrame([{
            'match_uuid': match_uuid,
            'source': self.source_name,
            'date': match_info['date'],
            'home_team': match_info['home_team'],
            'away_team': match_info['away_team'],
            'score': match_info['score'],
            'home_xg': match_info.get('home_xg', None),
            'away_xg': match_info.get('away_xg', None),
            'venue': match_info.get('venue', None),
            'referee': match_info.get('referee', None),
        }])
        match_stats.to_csv(output_dir / "match_stats.csv", index=False)
        
        # Save player stats
        if not home_player_stats.empty:
            home_player_stats.to_csv(output_dir / "home_player_stats.csv", index=False)
        
        if not away_player_stats.empty:
            away_player_stats.to_csv(output_dir / "away_player_stats.csv", index=False)


if __name__ == "__main__":
    print("="*70)
    print("ENHANCED DATA EXTRACTION WITH DATA LAKE INTEGRATION")
    print("="*70)
    
    # Initialize Data Lake
    dl = DataLakeManager()
    
    # Extract from Understat
    understat_extractor = EnhancedUnderstatExtractor(dl)
    matches, players = understat_extractor.extract_matches_with_player_stats(
        league="ENG-Premier League",
        season="2020",
        limit=5
    )
    
    # Extract from FBref
    fbref_extractor = EnhancedFBrefExtractor(dl)
    matches2, players2 = fbref_extractor.extract_matches_with_player_stats(
        league="ENG-Premier League",
        season="2020",
        limit=5
    )
    
    # Print Data Lake summary
    dl.print_summary()
    
    print("\n✓ Enhanced extraction complete!")
    print(f"  Total matches: {matches + matches2}")
    print(f"  Total player records: {players + players2}")
