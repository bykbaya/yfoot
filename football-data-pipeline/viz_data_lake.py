"""Visualization utilities for the Data Lake.

Produces simple PNG plots under `data_lake/plots/`:
- matches_per_source.png
- matches_per_competition.png
- multi_source_coverage.png

If matplotlib is not available the script writes CSV summaries instead.
"""

from __future__ import annotations

import sys
from pathlib import Path
import json
import pandas as pd


PLOTS_DIR = Path("data_lake/plots")
PLOTS_DIR.mkdir(parents=True, exist_ok=True)


def _safe_import_matplotlib():
    try:
        import matplotlib.pyplot as plt
        return plt
    except Exception:
        return None


def load_bridge() -> pd.DataFrame:
    p = Path("data_lake/bridge/bridge_match.parquet")
    if not p.exists():
        raise FileNotFoundError(f"Bridge file not found at {p}")
    return pd.read_parquet(p)


def matches_per_source(df: pd.DataFrame, plt=None):
    s = df["source_name"].fillna("unknown").value_counts()
    out_csv = PLOTS_DIR / "matches_per_source.csv"
    s.to_csv(out_csv, header=["count"])  # always save CSV
    if plt is None:
        print(f"matplotlib not available — wrote CSV summary to {out_csv}")
        return

    fig, ax = plt.subplots(figsize=(8, 5))
    s.plot(kind='bar', ax=ax)
    ax.set_title('Matches per source')
    ax.set_ylabel('Count')
    fig.tight_layout()
    out_png = PLOTS_DIR / "matches_per_source.png"
    fig.savefig(out_png)
    print(f"Saved {out_png}")


def matches_per_competition(df: pd.DataFrame, plt=None, top_n: int = 20):
    s = df["competition_name"].fillna("unknown").value_counts().head(top_n)
    out_csv = PLOTS_DIR / "matches_per_competition.csv"
    s.to_csv(out_csv, header=["count"])  # always save CSV
    if plt is None:
        print(f"matplotlib not available — wrote CSV summary to {out_csv}")
        return

    fig, ax = plt.subplots(figsize=(10, 6))
    s.plot(kind='bar', ax=ax)
    ax.set_title(f'Top {top_n} Competitions by match count')
    ax.set_ylabel('Count')
    fig.tight_layout()
    out_png = PLOTS_DIR / "matches_per_competition.png"
    fig.savefig(out_png)
    print(f"Saved {out_png}")


def multi_source_coverage(df: pd.DataFrame, plt=None):
    if 'match_uuid' not in df.columns:
        print("bridge data missing match_uuid column — cannot compute coverage")
        return
    src_counts = df.groupby('match_uuid')['source_name'].nunique()
    out_csv = PLOTS_DIR / "multi_source_coverage.csv"
    src_counts.value_counts().sort_index().to_csv(out_csv, header=["matches_with_n_sources"])  # save CSV
    if plt is None:
        print(f"matplotlib not available — wrote CSV summary to {out_csv}")
        return

    fig, ax = plt.subplots(figsize=(8, 5))
    # histogram with bins for each integer count
    max_n = int(src_counts.max()) if not src_counts.empty else 1
    ax.hist(src_counts, bins=range(1, max_n + 2), align='left')
    ax.set_title('Multi-source coverage (distinct sources per match)')
    ax.set_xlabel('Number of distinct sources')
    ax.set_ylabel('Matches')
    fig.tight_layout()
    out_png = PLOTS_DIR / "multi_source_coverage.png"
    fig.savefig(out_png)
    print(f"Saved {out_png}")


def run_all(top_n: int = 20):
    plt = _safe_import_matplotlib()
    if plt is None:
        print("matplotlib not installed. Install it with: pip install matplotlib")

    df = load_bridge()
    matches_per_source(df, plt=plt)
    matches_per_competition(df, plt=plt, top_n=top_n)
    multi_source_coverage(df, plt=plt)


def main():
    try:
        run_all()
        print("Visualization complete. Check data_lake/plots/")
    except Exception as e:
        print(f"Error while generating visualizations: {e}", file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
