"""Inspect match_stats.csv files under data_output and report schema per source."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any, Set

import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_OUTPUT = ROOT / "data_output"


def collect_match_stats_schema() -> Dict[str, Any]:
    summary: Dict[str, Dict[str, Any]] = {}

    if not DATA_OUTPUT.exists():
        raise SystemExit(f"data_output directory not found at {DATA_OUTPUT}")

    for csv_path in DATA_OUTPUT.glob("**/match_stats.csv"):
        rel_path = csv_path.relative_to(DATA_OUTPUT)
        parts = rel_path.parts
        source = parts[0] if parts else "UNKNOWN"

        entry = summary.setdefault(
            source,
            {
                "total_files": 0,
                "empty_files": 0,
                "columns": {},  # column -> set(dtypes)
                "examples": {},  # column -> example value
                "failures": [],
            },
        )

        entry["total_files"] += 1

        try:
            df = pd.read_csv(csv_path)
        except Exception as exc:  # pragma: no cover - diagnostics only
            entry["failures"].append({"file": str(rel_path), "error": str(exc)})
            continue

        if df.empty:
            entry["empty_files"] += 1
            continue

        for col in df.columns:
            dtype = str(df[col].dtype)
            dtypes: Set[str] = entry["columns"].setdefault(col, set())
            dtypes.add(dtype)

            if col not in entry["examples"]:
                # store first non-null example to help manual inspection
                first_valid = df[col].dropna().iloc[0] if not df[col].dropna().empty else None
                if first_valid is not None:
                    entry["examples"][col] = first_valid

    # convert sets to sorted lists for JSON serialization
    serializable_summary: Dict[str, Any] = {}
    for source, info in summary.items():
        serializable_summary[source] = {
            "total_files": info["total_files"],
            "empty_files": info["empty_files"],
            "columns": {col: sorted(list(dtypes)) for col, dtypes in info["columns"].items()},
            "examples": info["examples"],
            "failures": info["failures"],
        }

    return serializable_summary


def main() -> None:
    summary = collect_match_stats_schema()
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
