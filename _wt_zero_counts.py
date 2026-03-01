"""Walkthrough helper: print zero counts table."""
import json

with open("data/final/regression_results.json") as f:
    data = json.load(f)

zc = data["zero_counts"]
print(f"{'Category':<28} {'N Zero':>6}  {'% Zero':>7}  {'N Total':>7}")
print("-" * 55)
for cat in sorted(zc.keys()):
    v = zc[cat]
    pct = f"{v['pct_zero']:.2f}%"
    print(f"{cat:<28} {v['n_zero']:>6}  {pct:>7}  {v['n_total']:>7}")
