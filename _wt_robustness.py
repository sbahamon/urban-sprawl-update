"""Walkthrough helper: print robustness check summary."""
import json

with open("data/final/regression_results.json") as f:
    data = json.load(f)

rob = data["robustness"]
categories = ["total_direct", "roadways", "sewerage", "police_protection"]

print("Density coefficients under robustness checks (Spec 1 | Spec 3)")
print("=" * 80)

for check_name, check_data in rob.items():
    desc = check_data["description"]
    n = check_data["n_counties"]
    extra = ""
    if "n_excluded" in check_data:
        extra = f", {check_data['n_excluded']} obs excluded"
    if "cutoffs" in check_data:
        c = check_data["cutoffs"]
        extra = f", density clipped to [{c['p1']:.1f}, {c['p99']:.1f}]"
    print(f"\n{check_name} ({n} counties{extra})")
    print(f"  {desc}")
    print(f"  {'Category':<25} {'Spec 1':>8} {'Spec 3':>8}")
    print(f"  {'-' * 43}")
    for cat in categories:
        s1 = check_data["results"][cat]["spec_1"]["coefficients"].get("density", None)
        s3 = check_data["results"][cat]["spec_3"]["coefficients"].get("density", None)
        s1s = f"{s1:.4f}" if s1 is not None else "N/A"
        s3s = f"{s3:.4f}" if s3 is not None else "N/A"
        print(f"  {cat:<25} {s1s:>8} {s3s:>8}")
