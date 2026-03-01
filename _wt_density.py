"""Walkthrough helper: print density coefficients across specs vs original."""
import json

with open("data/final/regression_results.json") as f:
    data = json.load(f)

results = data["results"]
original = data["original_coefficients"]["density_coefficients"]
specs = ["spec_1", "spec_2", "spec_3", "spec_4", "spec_5", "spec_6"]
categories = [
    "total_direct", "capital_facilities", "roadways", "other_transportation",
    "sewerage", "trash_collection", "housing_community_dev", "police_protection",
    "fire_protection", "parks_recreation", "education", "libraries",
]

header = f"{'Category':<25} {'Original':>9}"
for s in specs:
    header += f" {s.replace('spec_', 'S'):>7}"
print(header)
print("-" * len(header))

for cat in categories:
    orig = original.get(cat, {}).get("coefficient", None)
    orig_str = f"{orig:.3f}" if orig is not None else "  N/A"
    row = f"{cat:<25} {orig_str:>9}"
    for s in specs:
        c = results[cat][s]["coefficients"].get("density", None)
        if c is not None:
            row += f" {c:>7.3f}"
        else:
            row += f" {'N/A':>7}"
    print(row)
