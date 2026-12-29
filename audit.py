"""Produce aggregate checks without distributing source records."""
import json
import sys
import pandas as pd
from analytics import analyze, read


def impact(records):
    """Compare equal-definition before/after counts. No causal interpretation."""
    result = {}
    for name, denominator in [("Stockouts", "Orders"), ("Waste", "Produced")]:
        totals = records.groupby("Period")[[name, denominator]].sum()
        if (set(totals.index) != {"before", "after"} or records.isna().any().any()
                or (records[denominator] <= 0).any() or (records[name] < 0).any()
                or (records[name] > records[denominator]).any()):
            raise ValueError("Invalid operational records")
        rates = totals[name] / totals[denominator]
        result[name] = dict(before_pct=100*rates.before, after_pct=100*rates.after,
                            change_pp=100*(rates.after-rates.before))
    return result


def summary(raw):
    a = analyze(raw)
    plans = a["plans"]
    groups = {}
    for group in "ABC":
        items = [m for m in a["mix"] if m["category"] == group]
        names = {m["item"] for m in items}
        groups[group] = dict(products=len(items), revenue=round(sum(
            p["sales"] for p in plans if p["item"] in names), 2))
    return {**{k: a[k] for k in ("rows", "days", "missing", "sales", "products", "top3", "duplicates")},
            "start": a["dates"][0], "end": a["dates"][-1], "groups": groups,
            "series": len(plans), "customer_data": a["customers"] is not None,
            "backtest": {"lead_days": 2, "target_pct": 90,
                         "windows": sum(p["windows"] for p in plans),
                         "covered": sum(p["covered"] for p in plans),
                         "unbuffered": sum(p["unbuffered"] for p in plans),
                         "zero_actual_series": sum(p["scores"][0]["wape"] is None for p in plans),
                         "median_wape_pct": {s["name"]: round(float(pd.Series(
                             [p["scores"][i]["wape"] for p in plans]).median()), 3)
                             for i, s in enumerate(plans[0]["scores"])}}}


if __name__ == "__main__":
    report = summary(read(sys.argv[1]))
    if len(sys.argv) > 2:
        report["operations"] = impact(pd.read_csv(sys.argv[2]))
    print(json.dumps(report, indent=2, allow_nan=False))
