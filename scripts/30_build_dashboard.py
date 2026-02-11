#!/usr/bin/env python
"""
Entry point: Build the interactive HTML dashboard.

Loads regression results from data/final/regression_results.json and
generates an interactive HTML dashboard at output/dashboard.html.

Usage:
    uv run python scripts/30_build_dashboard.py
"""

import sys
from pathlib import Path

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.build_dashboard import build_dashboard


def main() -> None:
    print("Building dashboard...")
    output_path = build_dashboard()
    size_kb = output_path.stat().st_size / 1024
    print(f"Dashboard written to: {output_path}")
    print(f"File size: {size_kb:.1f} KB")


if __name__ == "__main__":
    main()
