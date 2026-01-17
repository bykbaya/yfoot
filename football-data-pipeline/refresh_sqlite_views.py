"""Utility script to recreate SQLite JSON views.

Run with the project virtualenv: `python refresh_sqlite_views.py`.
"""
from __future__ import annotations

from sqlite_store import MatchStatsSQLiteStore


def main() -> None:
    store = MatchStatsSQLiteStore()
    store.refresh_views()
    print("✓ match_stats_union view refreshed (if JSON1 available)")
    print("✓ match_stats_flat view refreshed (if JSON1 available)")


if __name__ == "__main__":
    main()
