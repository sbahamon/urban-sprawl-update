#!/usr/bin/env python
"""
Entry point: Build the reproducibility guide HTML page.

Generates a self-contained HTML reproducibility guide at
output/reproducibility.html.

Usage:
    uv run python scripts/31_build_reproducibility.py
"""

import sys
from pathlib import Path

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.build_reproducibility import build_reproducibility


def main() -> None:
    print("Building reproducibility guide...")
    output_path = build_reproducibility()
    size_kb = output_path.stat().st_size / 1024
    print(f"Reproducibility guide written to: {output_path}")
    print(f"File size: {size_kb:.1f} KB")


if __name__ == "__main__":
    main()
