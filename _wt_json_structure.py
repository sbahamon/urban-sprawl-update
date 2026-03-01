"""Walkthrough helper: show JSON output structure."""
import json

with open("data/final/regression_results.json") as f:
    data = json.load(f)

print("Top-level keys:")
for k in data.keys():
    v = data[k]
    if isinstance(v, dict):
        print(f"  {k}: dict with {len(v)} entries")
    else:
        print(f"  {k}: {type(v).__name__}")

print()
print("Metadata:")
for k, v in data["metadata"].items():
    print(f"  {k}: {v}")

print()
print("Example result structure (total_direct / spec_1):")
r = data["results"]["total_direct"]["spec_1"]
for k, v in r.items():
    if isinstance(v, dict):
        print(f"  {k}: dict with {len(v)} entries")
    else:
        print(f"  {k}: {v}")
