"""Walkthrough helper: print standardized effects for total_direct across specs."""
import json

with open("data/final/regression_results.json") as f:
    data = json.load(f)

specs = ["spec_1", "spec_2", "spec_3", "spec_4", "spec_5", "spec_6"]
print(f"{'Spec':<10} {'FE':>8} {'SE':>10} {'Density Std Eff':>16} {'Land Std Eff':>14}")
print("-" * 62)
for s in specs:
    res = data["results"]["total_direct"][s]
    se = res.get("standardized_effects", {})
    d = se.get("density")
    u = se.get("urban_land_acres")
    d_str = f"{d:.4f}" if d is not None else "N/A"
    u_str = f"{u:.4f}" if u is not None else "N/A"
    print(f"{s:<10} {res['fe_type']:>8} {res['se_type']:>10} {d_str:>16} {u_str:>14}")
