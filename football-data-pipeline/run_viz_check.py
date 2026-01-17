"""Small runner to generate Data Lake visualizations (or CSV summaries).

Usage (project root, preferably in `.venv312`):
    python run_viz_check.py
"""
from __future__ import annotations

from viz_data_lake import make_plots
from pathlib import Path
import json


def main():
    dl_root = Path("data_lake")
    print("Generating visualizations (or CSV summaries) in:", dl_root / "plots")
    res = make_plots(dl_root)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
