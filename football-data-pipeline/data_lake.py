#!/usr/bin/env python3
"""
Data Lake Management Module

Handles the creation and management of the football data lake structure,
including Bridge Tables for unique match identification and cross-source mapping.

Architecture:
    - raw/: Raw data from sources (unchanged)
    - bridge/: ID mapping tables (BridgeMatch, BridgeTeam, BridgePlayer)
    - standardized/: Normalized dimensions and facts
    - ml_features/: Feature engineering for ML
"""

import os
import json
import hashlib
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd


class DataLakeConfig:
    """Configuration for Data Lake paths and settings."""
    
    def __init__(self, root_dir: str = "data_lake"):
        self.root_dir = Path(root_dir)
        
        # Main directories
        self.raw_dir = self.root_dir / "raw"
        self.bridge_dir = self.root_dir / "bridge"
        self.standardized_dir = self.root_dir / "standardized"
        self.facts_dir = self.root_dir / "facts"
        self.ml_features_dir = self.root_dir / "ml_features"
        
        # Bridge table paths
        self.bridge_match_path = self.bridge_dir / "bridge_match.parquet"
        self.bridge_team_path = self.bridge_dir / "bridge_team.parquet"
        self.bridge_player_path = self.bridge_dir / "bridge_player.parquet"
        
        # Standardized dimension paths
        self.dim_competition_dir = self.standardized_dir / "dim_competition"
        self.dim_season_dir = self.standardized_dir / "dim_season"
        self.dim_team_dir = self.standardized_dir / "dim_team"
        self.dim_player_dir = self.standardized_dir / "dim_player"
        self.dim_venue_dir = self.standardized_dir / "dim_venue"
        
        # Fact table paths
        self.fact_match_stats_dir = self.facts_dir / "fact_match_stats"
        self.fact_player_match_stats_dir = self.facts_dir / "fact_player_match_stats"
        self.fact_events_dir = self.facts_dir / "fact_events"
        
    def create_structure(self):
        """Create the data lake directory structure."""
        directories = [
            self.raw_dir,
            self.bridge_dir,
            self.standardized_dir,
            self.facts_dir,
            self.ml_features_dir,
            self.dim_competition_dir,
            self.dim_season_dir,
            self.dim_team_dir,
            self.dim_player_dir,
            self.dim_venue_dir,
            self.fact_match_stats_dir,
            self.fact_player_match_stats_dir,
            self.fact_events_dir,
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            
        print(f"✓ Data Lake structure created at: {self.root_dir}")


class BridgeMatchManager:
    """
    Manages the BridgeMatch table for unique match identification.
    
    Each match gets a unique UUID that maps to all source-specific IDs.
    This allows cross-source data enrichment and deduplication.
    """
    
    def __init__(self, config: DataLakeConfig):
        self.config = config
        self.bridge_path = config.bridge_match_path
        self._load_bridge()
        
    def _load_bridge(self):
        """Load existing bridge table or create new one."""
        if self.bridge_path.exists():
            self.bridge_df = pd.read_parquet(self.bridge_path)
            print(f"✓ Loaded {len(self.bridge_df)} existing matches from bridge table")
        else:
            self.bridge_df = pd.DataFrame(columns=[
                'match_uuid',
                'source_name',
                'source_match_id',
                'competition_name',
                'season',
                'match_date',
                'home_team',
                'away_team',
                'home_score',
                'away_score',
                'match_hash',
                'created_at',
                'updated_at'
            ])
            print("✓ Created new bridge_match table")
    
    def _generate_match_hash(
        self,
        match_date: str,
        home_team: str,
        away_team: str,
        competition: str,
        season: str
    ) -> str:
        """
        Generate a deterministic hash for match identification.
        
        This hash is used to detect duplicate matches across sources.
        Format: MD5(date + competition + season + home + away)
        """
        # Normalize team names (lowercase, strip whitespace)
        home_norm = home_team.lower().strip()
        away_norm = away_team.lower().strip()
        comp_norm = competition.lower().strip()
        
        # Create string to hash
        match_string = f"{match_date}|{comp_norm}|{season}|{home_norm}|{away_norm}"
        
        # Generate MD5 hash
        return hashlib.md5(match_string.encode()).hexdigest()

    # Backwards-compatible alias used by other parts of the codebase
    def _create_match_hash(
        self,
        match_date: str,
        home_team: str,
        away_team: str,
        competition: str,
        season: Optional[str] = None,
    ) -> str:
        """Compatibility wrapper for older callers that used `_create_match_hash`.

        Accepts the same inputs as `_generate_match_hash` and returns the MD5 hash.
        """
        # season may be unused by `_generate_match_hash` but keep signature compatible
        return self._generate_match_hash(match_date, home_team, away_team, competition, season)
    
    def find_match_uuid(
        self,
        match_date: str,
        home_team: str,
        away_team: str,
        competition: str,
        season: str,
        source_name: str,
        source_match_id: str
    ) -> str:
        """
        Find or create a UUID for a match.
        
        Returns:
            str: UUID for the match (existing or newly created)
        """
        # Generate match hash for lookup
        match_hash = self._generate_match_hash(
            match_date, home_team, away_team, competition, season
        )
        
        # Check if this exact source + match_id already exists
        existing = self.bridge_df[
            (self.bridge_df['source_name'] == source_name) &
            (self.bridge_df['source_match_id'] == str(source_match_id))
        ]
        
        if not existing.empty:
            return existing.iloc[0]['match_uuid']
        
        # Check if match exists from another source (same hash)
        existing_by_hash = self.bridge_df[
            self.bridge_df['match_hash'] == match_hash
        ]
        
        if not existing_by_hash.empty:
            # Match exists from another source - reuse UUID
            match_uuid = existing_by_hash.iloc[0]['match_uuid']
            print(f"  → Match found from another source: {match_uuid}")
        else:
            # New match - create UUID
            match_uuid = str(uuid.uuid4())
            print(f"  → New match created: {match_uuid}")
        
        # Add this source's reference
        new_entry = pd.DataFrame([{
            'match_uuid': match_uuid,
            'source_name': source_name,
            'source_match_id': str(source_match_id),
            'competition_name': competition,
            'season': season,
            'match_date': match_date,
            'home_team': home_team,
            'away_team': away_team,
            'home_score': None,  # Will be updated later
            'away_score': None,  # Will be updated later
            'match_hash': match_hash,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }])
        
        self.bridge_df = pd.concat([self.bridge_df, new_entry], ignore_index=True)
        
        return match_uuid
    
    def add_match(
        self,
        match_uuid: str,
        source_name: str,
        source_match_id: str,
        match_date: str,
        home_team: str,
        away_team: str,
        competition: str,
        season: str,
    ) -> None:
        """Add a mapping entry for a match into the bridge table.

        This is factored out so callers (including migration scripts) can
        add a new source reference without duplicating logic.
        """
        existing = self.bridge_df[
            (self.bridge_df['match_uuid'] == match_uuid)
            & (self.bridge_df['source_name'] == source_name)
            & (self.bridge_df['source_match_id'] == str(source_match_id))
        ]
        if not existing.empty:
            return

        match_hash = self._generate_match_hash(match_date, home_team, away_team, competition, season)
        new_entry = pd.DataFrame([{
            'match_uuid': match_uuid,
            'source_name': source_name,
            'source_match_id': str(source_match_id),
            'competition_name': competition,
            'season': season,
            'match_date': match_date,
            'home_team': home_team,
            'away_team': away_team,
            'home_score': None,
            'away_score': None,
            'match_hash': match_hash,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }])
        self.bridge_df = pd.concat([self.bridge_df, new_entry], ignore_index=True)


    def get_or_create_match(
        self,
        date: Optional[str] = None,
        match_date: Optional[str] = None,
        home_team: Optional[str] = None,
        away_team: Optional[str] = None,
        competition: Optional[str] = None,
        season: Optional[str] = None,
        source_id: Optional[str] = None,
        source_match_id: Optional[str] = None,
        source_name: Optional[str] = None,
        source: Optional[str] = None,
    ) -> str:
        """
        Get existing match UUID or create new one.
        
        Args:
            date: Match date (YYYY-MM-DD format)
            home_team: Home team name
            away_team: Away team name
            competition: Competition name
            season: Season (YYYY-YYYY format)
            source_id: Source-specific match ID
            source_name: Name of the data source
            
        Returns:
            str: Match UUID
        """
        # Normalize name fields / aliases
        if match_date is None and date is not None:
            match_date = date

        if source_name is None and source is not None:
            source_name = source

        # prefer source_match_id over source_id
        if source_match_id is None and source_id is not None:
            source_match_id = source_id

        if source_name is None or source_match_id is None:
            raise ValueError("get_or_create_match requires at minimum source_name and source_match_id")

        # Check if match already exists from this source
        existing = self.bridge_df[
            (self.bridge_df['source_name'] == source_name) &
            (self.bridge_df['source_match_id'] == str(source_match_id))
        ]

        if not existing.empty:
            return existing.iloc[0]['match_uuid']

        # Generate hash and check by hash
        match_hash = self._generate_match_hash(match_date, home_team or "", away_team or "", competition or "", season or "")
        existing_by_hash = self.bridge_df[self.bridge_df['match_hash'] == match_hash]

        if not existing_by_hash.empty:
            match_uuid = existing_by_hash.iloc[0]['match_uuid']
        else:
            match_uuid = str(uuid.uuid4())

        # Add mapping
        self.add_match(
            match_uuid=match_uuid,
            source_name=source_name,
            source_match_id=source_match_id,
            match_date=match_date,
            home_team=home_team or "",
            away_team=away_team or "",
            competition=competition or "",
            season=season or "",
        )

        return match_uuid
    
    def update_match_score(
        self,
        match_uuid: str,
        home_score: int,
        away_score: int
    ):
        """Update match score in bridge table."""
        mask = self.bridge_df['match_uuid'] == match_uuid
        self.bridge_df.loc[mask, 'home_score'] = home_score
        self.bridge_df.loc[mask, 'away_score'] = away_score
        self.bridge_df.loc[mask, 'updated_at'] = datetime.now().isoformat()
    
    def save_bridge(self):
        """Save bridge table to disk."""
        self.bridge_df.to_parquet(self.bridge_path, index=False)
        print(f"✓ Saved bridge_match table: {len(self.bridge_df)} entries")
    
    def get_match_by_uuid(self, match_uuid: str) -> pd.DataFrame:
        """Get all source references for a match UUID."""
        return self.bridge_df[self.bridge_df['match_uuid'] == match_uuid]
    
    def get_matches_by_source(self, source_name: str) -> pd.DataFrame:
        """Get all matches from a specific source."""
        return self.bridge_df[self.bridge_df['source_name'] == source_name]
    
    def get_match_statistics(self) -> Dict[str, Any]:
        """Get statistics about the bridge table."""
        total_entries = len(self.bridge_df)
        unique_matches = self.bridge_df['match_uuid'].nunique()
        sources = self.bridge_df['source_name'].unique().tolist()
        
        # Count by source
        source_counts = self.bridge_df['source_name'].value_counts().to_dict()
        
        # Duplicates (same match from multiple sources)
        duplicates = self.bridge_df.groupby('match_uuid').size()
        multi_source_matches = (duplicates > 1).sum()
        
        return {
            'total_entries': total_entries,
            'unique_matches': unique_matches,
            'sources': sources,
            'source_counts': source_counts,
            'multi_source_matches': multi_source_matches,
            'coverage_ratio': multi_source_matches / unique_matches if unique_matches > 0 else 0
        }


class BridgeTeamManager:
    """
    Manages the BridgeTeam table for team name standardization.
    
    Maps various team name representations to a canonical name.
    """
    
    def __init__(self, config: DataLakeConfig):
        self.config = config
        self.bridge_path = config.bridge_team_path
        self._load_bridge()
        
    def _load_bridge(self):
        """Load existing bridge table or create new one."""
        if self.bridge_path.exists():
            self.bridge_df = pd.read_parquet(self.bridge_path)
        else:
            self.bridge_df = pd.DataFrame(columns=[
                'team_uuid',
                'canonical_name',
                'source_name',
                'source_team_name',
                'country',
                'created_at',
                'updated_at'
            ])
            
    def get_or_create_team_uuid(
        self,
        source_name: str,
        source_team_name: str,
        canonical_name: Optional[str] = None
    ) -> Tuple[str, str]:
        """
        Get or create a UUID for a team.
        
        Returns:
            Tuple[str, str]: (team_uuid, canonical_name)
        """
        # Check if this source + name already exists
        existing = self.bridge_df[
            (self.bridge_df['source_name'] == source_name) &
            (self.bridge_df['source_team_name'] == source_team_name)
        ]
        
        if not existing.empty:
            row = existing.iloc[0]
            return row['team_uuid'], row['canonical_name']
        
        # New team entry
        if canonical_name is None:
            canonical_name = source_team_name
        
        # Check if canonical name exists from another source
        canonical_exists = self.bridge_df[
            self.bridge_df['canonical_name'] == canonical_name
        ]
        
        if not canonical_exists.empty:
            team_uuid = canonical_exists.iloc[0]['team_uuid']
        else:
            team_uuid = str(uuid.uuid4())
        
        # Add new entry
        new_entry = pd.DataFrame([{
            'team_uuid': team_uuid,
            'canonical_name': canonical_name,
            'source_name': source_name,
            'source_team_name': source_team_name,
            'country': None,  # Will be enriched later
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }])
        
        self.bridge_df = pd.concat([self.bridge_df, new_entry], ignore_index=True)
        
        return team_uuid, canonical_name
    
    def save_bridge(self):
        """Save bridge table to disk."""
        self.bridge_df.to_parquet(self.bridge_path, index=False)
        print(f"✓ Saved bridge_team table: {len(self.bridge_df)} entries")


class BridgePlayerManager:
    """
    Manages the BridgePlayer table for player identification.
    
    Maps player names/IDs across different sources.
    """
    
    def __init__(self, config: DataLakeConfig):
        self.config = config
        self.bridge_path = config.bridge_player_path
        self._load_bridge()
        
    def _load_bridge(self):
        """Load existing bridge table or create new one."""
        if self.bridge_path.exists():
            self.bridge_df = pd.read_parquet(self.bridge_path)
        else:
            self.bridge_df = pd.DataFrame(columns=[
                'player_uuid',
                'canonical_name',
                'source_name',
                'source_player_id',
                'source_player_name',
                'position',
                'nationality',
                'created_at',
                'updated_at'
            ])
            
    def get_or_create_player_uuid(
        self,
        source_name: str,
        source_player_id: str,
        source_player_name: str,
        canonical_name: Optional[str] = None
    ) -> Tuple[str, str]:
        """
        Get or create a UUID for a player.
        
        Returns:
            Tuple[str, str]: (player_uuid, canonical_name)
        """
        # Check if this source + player_id already exists
        existing = self.bridge_df[
            (self.bridge_df['source_name'] == source_name) &
            (self.bridge_df['source_player_id'] == str(source_player_id))
        ]
        
        if not existing.empty:
            row = existing.iloc[0]
            return row['player_uuid'], row['canonical_name']
        
        # New player entry
        if canonical_name is None:
            canonical_name = source_player_name
        
        player_uuid = str(uuid.uuid4())
        
        # Add new entry
        new_entry = pd.DataFrame([{
            'player_uuid': player_uuid,
            'canonical_name': canonical_name,
            'source_name': source_name,
            'source_player_id': str(source_player_id),
            'source_player_name': source_player_name,
            'position': None,  # Will be enriched later
            'nationality': None,  # Will be enriched later
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }])
        
        self.bridge_df = pd.concat([self.bridge_df, new_entry], ignore_index=True)
        
        return player_uuid, canonical_name
    
    def save_bridge(self):
        """Save bridge table to disk."""
        self.bridge_df.to_parquet(self.bridge_path, index=False)
        print(f"✓ Saved bridge_player table: {len(self.bridge_df)} entries")


class DataLakeManager:
    """
    Main manager for the data lake.
    
    Coordinates bridge tables and provides high-level operations.
    """
    
    def __init__(self, root_dir: str = "data_lake"):
        self.config = DataLakeConfig(root_dir)
        self.config.create_structure()
        
        # Initialize bridge managers
        self.match_bridge = BridgeMatchManager(self.config)
        self.team_bridge = BridgeTeamManager(self.config)
        self.player_bridge = BridgePlayerManager(self.config)
        
    def save_all_bridges(self):
        """Save all bridge tables."""
        self.match_bridge.save_bridge()
        self.team_bridge.save_bridge()
        self.player_bridge.save_bridge()
    
    def save_fact_match_stats(self, match_stats_df: pd.DataFrame, match_uuid: str):
        """
        Save match statistics to the fact table.
        
        Args:
            match_stats_df: DataFrame with match statistics
            match_uuid: UUID of the match
        """
        # Add match_uuid if not present
        if 'match_uuid' not in match_stats_df.columns:
            match_stats_df['match_uuid'] = match_uuid
        
        # Create fact directory if it doesn't exist
        fact_dir = self.config.fact_match_stats_dir
        fact_dir.mkdir(parents=True, exist_ok=True)

        # Save as parquet file named by match_uuid
        output_file = fact_dir / f"{match_uuid}.parquet"
        match_stats_df.to_parquet(output_file, index=False)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics about the data lake."""
        return {
            'bridge_tables': {
                'matches': len(self.match_bridge.bridge_df),
                'teams': len(self.team_bridge.bridge_df),
                'players': len(self.player_bridge.bridge_df),
            },
            'fact_tables': {
                'match_stats': len(list(self.config.fact_match_stats_dir.glob('*.parquet'))) if self.config.fact_match_stats_dir.exists() else 0,
                'events': len(list(self.config.fact_events_dir.glob('*.parquet'))) if self.config.fact_events_dir.exists() else 0,
            },
            'dimension_tables': {
                'competitions': 0,  # To be implemented
                'seasons': 0,  # To be implemented
                'venues': 0,  # To be implemented
            }
        }

    def get_summary(self) -> Dict[str, Any]:
        """Return a structured summary used by `print_summary`.

        Combines bridge statistics and simple counts for facts/dimensions.
        """
        matches_stats = self.match_bridge.get_match_statistics()

        teams_total = len(self.team_bridge.bridge_df)
        unique_teams = self.team_bridge.bridge_df['team_uuid'].nunique() if teams_total > 0 else 0

        players_total = len(self.player_bridge.bridge_df)
        unique_players = self.player_bridge.bridge_df['player_uuid'].nunique() if players_total > 0 else 0

        fact_match_count = len(list(self.config.fact_match_stats_dir.glob('*.parquet'))) if self.config.fact_match_stats_dir.exists() else 0
        fact_player_count = len(list(self.config.fact_player_match_stats_dir.glob('*.parquet'))) if self.config.fact_player_match_stats_dir.exists() else 0
        fact_events_count = len(list(self.config.fact_events_dir.glob('*.parquet'))) if self.config.fact_events_dir.exists() else 0

        return {
            'matches': matches_stats,
            'teams': {
                'total_entries': teams_total,
                'unique_teams': unique_teams,
            },
            'players': {
                'total_entries': players_total,
                'unique_players': unique_players,
            },
            'fact_tables': {
                'match_stats': fact_match_count,
                'player_stats': fact_player_count,
                'events': fact_events_count,
            }
        }

    def deduplicate_matches(self, dry_run: bool = True, merge_facts: bool = False, prefer: str = "earliest") -> Dict[str, Any]:
        """Deduplicate bridge matches that share the same match_hash.

        Args:
            dry_run: If True, do not modify files; just return the planned mapping.
            merge_facts: If True, merge fact files named by old UUIDs into the canonical UUID file.
            prefer: Strategy to pick canonical UUID: 'earliest' (by created_at) or 'first'.

        Returns:
            Mapping summary with number of groups and mapping dict.
        """
        df = self.match_bridge.bridge_df.copy()

        # Group by match_hash where match_hash is not null/empty
        groups = df.groupby('match_hash')
        to_merge = {h: g for h, g in groups.groups.items() if h and len(g) > 1}

        mapping = {}  # old_uuid -> canonical_uuid
        merges = []

        for match_hash, idx in to_merge.items():
            group = df.loc[idx]
            # determine canonical uuid
            if prefer == "earliest" and 'created_at' in group.columns:
                # parse created_at if possible
                try:
                    group2 = group.copy()
                    group2['created_ts'] = pd.to_datetime(group2['created_at'], errors='coerce')
                    canonical_row = group2.sort_values('created_ts').iloc[0]
                except Exception:
                    canonical_row = group.iloc[0]
            else:
                canonical_row = group.iloc[0]

            canonical_uuid = canonical_row['match_uuid']
            old_uuids = group['match_uuid'].unique().tolist()
            for u in old_uuids:
                if u != canonical_uuid:
                    mapping[u] = canonical_uuid

            merges.append({'match_hash': match_hash, 'canonical': canonical_uuid, 'members': old_uuids})

        summary = {'groups': len(merges), 'mappings': mapping, 'merges': merges}

        if dry_run:
            print(f"Dry-run dedupe: {len(merges)} groups would be merged (total {len(mapping)} UUIDs mapped)")
            return summary

        # Apply mapping to bridge_df
        if mapping:
            self.match_bridge.bridge_df['match_uuid'] = self.match_bridge.bridge_df['match_uuid'].map(lambda u: mapping.get(u, u))

            # Update updated_at timestamp
            self.match_bridge.bridge_df['updated_at'] = datetime.now().isoformat()

            # Optionally merge fact files
            if merge_facts:
                fm = self.config.fact_match_stats_dir
                for old_uuid, canonical_uuid in mapping.items():
                    old_file = fm / f"{old_uuid}.parquet"
                    canonical_file = fm / f"{canonical_uuid}.parquet"
                    if old_file.exists():
                        try:
                            if canonical_file.exists():
                                # concat
                                df_old = pd.read_parquet(old_file)
                                df_can = pd.read_parquet(canonical_file)
                                df_concat = pd.concat([df_can, df_old], ignore_index=True)
                                df_concat.to_parquet(canonical_file, index=False)
                                old_file.unlink()
                            else:
                                old_file.rename(canonical_file)
                        except Exception as e:
                            print(f"Warning: could not merge {old_file} -> {canonical_file}: {e}")

            # Save bridge
            self.match_bridge.save_bridge()

        print(f"Deduplication complete. Applied {len(mapping)} UUID mappings in {len(merges)} groups.")
        return summary

    def standardize_and_rehash(self, dry_run: bool = True) -> Dict[str, Any]:
        """Recompute match_hash for all bridge entries using normalization utilities.

        This helps improve cross-source matching when used before dedupe.
        Requires `normalize` helpers in the same package.
        """
        try:
            from normalize import normalize_team_name, normalize_competition_name, normalize_season
        except Exception:
            # If normalize module is not available, inform user
            print("Normalization utilities not available. Please ensure `normalize.py` exists.")
            return {}

        df = self.match_bridge.bridge_df.copy()
        recomputed = []

        for idx, row in df.iterrows():
            md = row.get('match_date') or row.get('match_date')
            home = row.get('home_team') or ''
            away = row.get('away_team') or ''
            comp = row.get('competition_name') or ''
            season = row.get('season') or ''

            home_n = normalize_team_name(home)
            away_n = normalize_team_name(away)
            comp_n = normalize_competition_name(comp)
            season_n = normalize_season(season)

            # Use same generation function
            new_hash = self.match_bridge._generate_match_hash(md or '', home_n, away_n, comp_n, season_n)
            recomputed.append((idx, new_hash))

        changes = 0
        for idx, new_hash in recomputed:
            old_hash = self.match_bridge.bridge_df.at[idx, 'match_hash']
            if old_hash != new_hash:
                changes += 1
                if not dry_run:
                    self.match_bridge.bridge_df.at[idx, 'match_hash'] = new_hash

        if not dry_run and changes:
            self.match_bridge.save_bridge()

        print(f"Recomputed match_hash for {len(recomputed)} rows; {changes} would be/ were changed.")
        return {'rows': len(recomputed), 'changed': changes}
    
    def print_summary(self):
        """Print a formatted summary of the data lake."""
        # Build a summary dict from current bridges and facts
        summary = self.get_summary()
        
        print("\n" + "="*70)
        print("DATA LAKE SUMMARY")
        print("="*70)
        
        print("\n📊 MATCHES")
        print(f"  Total entries: {summary['matches']['total_entries']}")
        print(f"  Unique matches: {summary['matches']['unique_matches']}")
        print(f"  Multi-source matches: {summary['matches']['multi_source_matches']}")
        print(f"  Coverage ratio: {summary['matches']['coverage_ratio']:.1%}")
        print(f"  Sources: {', '.join(summary['matches']['sources'])}")
        
        print("\n👥 TEAMS")
        print(f"  Total entries: {summary['teams']['total_entries']}")
        print(f"  Unique teams: {summary['teams']['unique_teams']}")
        
        print("\n⚽ PLAYERS")
        print(f"  Total entries: {summary['players']['total_entries']}")
        print(f"  Unique players: {summary['players']['unique_players']}")
        
        print("\n" + "="*70)


# Alias for convenience
DataLake = DataLakeManager


if __name__ == "__main__":
    # Demo usage
    print("Initializing Data Lake...")
    
    dl = DataLakeManager()
    
    # Example: Register a match from Understat
    match_uuid = dl.match_bridge.find_match_uuid(
        match_date="2020-09-12",
        home_team="Crystal Palace",
        away_team="Southampton",
        competition="Premier League",
        season="2020-2021",
        source_name="Understat",
        source_match_id="14087"
    )
    
    dl.match_bridge.update_match_score(match_uuid, home_score=1, away_score=0)
    
    # Example: Same match from FBref
    match_uuid2 = dl.match_bridge.find_match_uuid(
        match_date="2020-09-12",
        home_team="Crystal Palace",
        away_team="Southampton",
        competition="Premier League",
        season="2020-2021",
        source_name="FBref",
        source_match_id="db261cb0"
    )
    
    print(f"\nMatch UUIDs match: {match_uuid == match_uuid2}")
    
    # Save bridges
    dl.save_all_bridges()
    
    # Print summary
    dl.print_summary()
