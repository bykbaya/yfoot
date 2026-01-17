"""Utilities for persisting match-level statistics into SQLite.

This module stores every source row as JSON so we never lose any columns.
It also exposes helpers to reconstruct a combined view for a given match.
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

import pandas as pd


class MatchStatsSQLiteStore:
    """Lightweight wrapper around a SQLite database for match stats."""

    def __init__(self, db_path: Path | str = Path("data_lake/data_lake.sqlite")) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    # ---------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA temp_store = MEMORY;")
        return conn

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS match_stats_raw (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    match_uuid TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    source_match_id TEXT NOT NULL,
                    ingested_at TEXT NOT NULL,
                    json_data TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS uq_match_stats_raw
                ON match_stats_raw(match_uuid, source_name, source_match_id)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_match_stats_raw_uuid
                ON match_stats_raw(match_uuid)
                """
            )
            self._create_match_stats_union_view(conn)
            self._create_match_stats_flat_view(conn)

    def _create_match_stats_union_view(self, conn: sqlite3.Connection) -> None:
        """Create or refresh the JSON union view for per-match data."""
        try:
            conn.execute("DROP VIEW IF EXISTS match_stats_union")
            conn.execute(
                """
                CREATE VIEW match_stats_union AS
                WITH source_rows AS (
                    SELECT
                        match_uuid,
                        source_name,
                        json_data,
                        NULLIF(
                            COALESCE(
                                json_extract(json_data, '$.records[0].match_date'),
                                json_extract(json_data, '$.records[0].date')
                            ),
                            ''
                        ) AS match_date_value,
                        NULLIF(
                            COALESCE(
                                json_extract(json_data, '$.records[0].competition'),
                                json_extract(json_data, '$.records[0].competition_name'),
                                json_extract(json_data, '$.records[0].league'),
                                json_extract(json_data, '$.records[0].league_name')
                            ),
                            ''
                        ) AS competition_value,
                        NULLIF(
                            COALESCE(
                                json_extract(json_data, '$.records[0].season'),
                                json_extract(json_data, '$.records[0].season_name'),
                                json_extract(json_data, '$.records[0].season_id')
                            ),
                            ''
                        ) AS season_value,
                        NULLIF(
                            COALESCE(
                                json_extract(json_data, '$.records[0].home_team'),
                                json_extract(json_data, '$.records[0].HomeTeam')
                            ),
                            ''
                        ) AS home_team_value,
                        NULLIF(
                            COALESCE(
                                json_extract(json_data, '$.records[0].away_team'),
                                json_extract(json_data, '$.records[0].AwayTeam')
                            ),
                            ''
                        ) AS away_team_value
                    FROM match_stats_raw
                ),
                sources_agg AS (
                    SELECT
                        match_uuid,
                        json_group_object(source_name, json_data) AS sources_json
                    FROM source_rows
                    GROUP BY match_uuid
                ),
                metadata AS (
                    SELECT
                        match_uuid,
                        json_group_object(source_name, match_date_value) AS matches_dates_json,
                        json_group_object(source_name, competition_value) AS competitions_json,
                        json_group_object(source_name, season_value) AS seasons_json,
                        json_group_object(source_name, home_team_value) AS home_teams_json,
                        json_group_object(source_name, away_team_value) AS away_teams_json
                    FROM source_rows
                    GROUP BY match_uuid
                )
                SELECT
                    s.match_uuid,
                    s.sources_json,
                    json_object(
                        'dates', m.matches_dates_json,
                        'competitions', m.competitions_json,
                        'seasons', m.seasons_json,
                        'home_teams', m.home_teams_json,
                        'away_teams', m.away_teams_json
                    ) AS metadata_json
                FROM sources_agg AS s
                LEFT JOIN metadata AS m ON m.match_uuid = s.match_uuid
                """
            )
        except sqlite3.DatabaseError:
            # Likely due to JSON1 extension being unavailable; view creation is optional.
            pass

    def _create_match_stats_flat_view(self, conn: sqlite3.Connection) -> None:
        """Create/refresh a view that flattens all source columns per match.

        Columns are named using the pattern `<source>__<column>` with all
        non-alphanumeric characters replaced by underscores. Values come from
        the first row in the JSON records for that source.
        """

        def sanitize_identifier(value: str) -> str:
            cleaned = re.sub(r"[^0-9a-zA-Z]+", "_", value).strip("_") or "col"
            if cleaned[0].isdigit():
                cleaned = f"_{cleaned}"
            return cleaned.lower()

        try:
            rows = conn.execute(
                "SELECT source_name, json_data FROM match_stats_raw"
            ).fetchall()
        except sqlite3.DatabaseError:
            return

        conn.execute("DROP VIEW IF EXISTS match_stats_flat")

        if not rows:
            # No data yet; create a placeholder view for compatibility.
            conn.execute(
                """
                CREATE VIEW match_stats_flat AS
                SELECT match_uuid, NULL AS sources_json
                FROM match_stats_union
                WHERE 1=0
                """
            )
            return

        column_map: Dict[str, set[str]] = {}
        for row in rows:
            source = row["source_name"]
            payload = json.loads(row["json_data"] or "{}")
            declared_cols = payload.get("columns")
            if not declared_cols:
                records = payload.get("records", [])
                if records:
                    declared_cols = list(records[0].keys())
            if not declared_cols:
                continue
            column_map.setdefault(source, set()).update(str(col) for col in declared_cols)

        if not column_map:
            conn.execute(
                """
                CREATE VIEW match_stats_flat AS
                SELECT match_uuid, NULL AS sources_json
                FROM match_stats_union
                WHERE 1=0
                """
            )
            return

        select_parts = ["match_uuid"]
        for source in sorted(column_map):
            source_alias = sanitize_identifier(source)
            for col in sorted(column_map[source]):
                col_alias = sanitize_identifier(col)
                json_key = col.replace('"', '""')
                expr = (
                    f"MAX(CASE WHEN source_name = '{source}' "
                    f"THEN json_extract(json_data, '$.records[0][\"{json_key}\"]') END) "
                    f"AS \"{source_alias}__{col_alias}\""
                )
                select_parts.append(expr)

        select_sql = ",\n        ".join(select_parts)

        try:
            conn.execute(
                f"""
                CREATE VIEW match_stats_flat AS
                SELECT
                    {select_sql}
                FROM match_stats_raw
                GROUP BY match_uuid
                """
            )
        except sqlite3.DatabaseError:
            # Likely JSON1 absence; leave view unset.
            pass

    def refresh_views(self) -> None:
        """Force recreation of derived SQLite views."""
        with self._connect() as conn:
            self._create_match_stats_union_view(conn)
            self._create_match_stats_flat_view(conn)

    # ---------------------------------------------------------------------
    # Public API
    # ---------------------------------------------------------------------
    def upsert_dataframe(
        self,
        match_uuid: str,
        source_name: str,
        source_match_id: Optional[str],
        df: pd.DataFrame,
        ingested_at: Optional[datetime] = None,
    ) -> None:
        """Store the dataframe rows as JSON for a given match/source."""
        if ingested_at is None:
            ingested_at = datetime.utcnow()

        if df.empty:
            records: List[Dict[str, Any]] = []
        else:
            records = [self._sanitize_record(rec) for rec in df.to_dict(orient="records")]

        payload = {
            "records": records,
            "columns": list(df.columns),
            "row_count": len(records),
        }

        source_match_id_str = str(source_match_id or "")

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO match_stats_raw(match_uuid, source_name, source_match_id, ingested_at, json_data)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(match_uuid, source_name, source_match_id)
                DO UPDATE SET
                    ingested_at = excluded.ingested_at,
                    json_data = excluded.json_data
                """,
                (
                    match_uuid,
                    source_name,
                    source_match_id_str,
                    ingested_at.isoformat(),
                    json.dumps(payload, ensure_ascii=False),
                ),
            )

    def fetch_sources(self, match_uuid: str) -> Mapping[str, Any]:
        """Return a dictionary {source_name: payload} for the match."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT source_name, json_data
                FROM match_stats_raw
                WHERE match_uuid = ?
                ORDER BY source_name
                """,
                (match_uuid,),
            ).fetchall()

        data: Dict[str, Any] = {}
        for row in rows:
            data[row["source_name"]] = json.loads(row["json_data"])
        return data

    def fetch_combined(self, match_uuid: str) -> Dict[str, Any]:
        """Return a combined view with union of columns across sources."""
        sources = self.fetch_sources(match_uuid)
        column_union: Dict[str, Dict[str, Any]] = {}

        for source, payload in sources.items():
            for record in payload.get("records", []):
                for key, value in record.items():
                    column_union.setdefault(key, {})[source] = value

        return {
            "match_uuid": match_uuid,
            "sources": sources,
            "columns": column_union,
        }

    def iter_match_uuids(self) -> Iterable[str]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT DISTINCT match_uuid
                FROM match_stats_raw
                ORDER BY match_uuid
                """
            )
            for row in rows:
                yield row["match_uuid"]

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------
    @staticmethod
    def _sanitize_record(record: Mapping[str, Any]) -> Dict[str, Any]:
        clean: Dict[str, Any] = {}
        for key, value in record.items():
            if pd.isna(value):
                clean[key] = None
            elif isinstance(value, (datetime, pd.Timestamp)):
                clean[key] = value.isoformat()
            else:
                clean[key] = value
        return clean


__all__ = ["MatchStatsSQLiteStore"]
