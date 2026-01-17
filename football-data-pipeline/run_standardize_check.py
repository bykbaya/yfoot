"""Small runner to perform a dry-run standardization check.

Usage: run in project root (preferably in `.venv312`):
    python run_standardize_check.py

Outputs a short JSON-like summary to stdout.
"""
from __future__ import annotations

import json
from pathlib import Path

from data_lake import DataLakeManager


def main():
    print("Loading Data Lake...")
    dl = DataLakeManager()
    print("Running standardize_and_rehash(dry_run=True)...")
    res = dl.standardize_and_rehash(dry_run=True)
    print("Result:")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
