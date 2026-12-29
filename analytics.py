"""Daily sales planning. Each physical unit has its own time series."""
from pathlib import Path
import numpy as np
import pandas as pd


def demo():
    rng = np.random.default_rng(42)
    rows = []
    items = [
        ("Full cream · 1 L", 68, 220), ("Toned milk · 500 ml", 30, 290),
        ("Paneer · 200 g", 88, 76), ("Curd · 400 g", 42, 115),
        ("Ghee · 500 ml", 345, 9), ("Buttermilk · 250 ml", 18, 50),
        ("Cream · 200 ml", 80, 6), ("Lassi · 200 ml", 25, 4)]
    for i, day in enumerate(pd.date_range("2025-04-01", periods=91)):
        for j, (name, price, base) in enumerate(items):
            if j >= 6 and rng.random() < .56:
                continue
            mean = base * (1 + i / 400) * (1.32 if day.weekday() >= 5 else 1)
            for buyer in rng.choice(80 if i < 65 else 60, 4, replace=False):
                qty = int(rng.poisson(mean / 4))
                if qty:
                    rows.append([day, name, qty, "Pcs.", price, price * qty, f"C{buyer:03}"])
    return pd.DataFrame(rows, columns="Date Item Quantity Unit Price Amount Customer".split())


def clean(raw):
    d = raw.dropna(how="all").copy()
    d.columns = d.columns.str.strip()
    required = "Date Item Quantity Unit Price Amount".split()
    if not set(required).issubset(d.columns) or d.empty:
        raise ValueError("Expected nonempty sales with " + ", ".join(required))
    d["Date"] = pd.to_datetime(d.Date, errors="raise").dt.normalize()
    for key in ("Item", "Unit", "Customer"):
        if key in d:
            d[key] = d[key].astype("string").str.strip().replace("", pd.NA)
    for key in ("Quantity", "Price", "Amount"):
        d[key] = pd.to_numeric(d[key], errors="raise")
        if not np.isfinite(d[key]).all() or (d[key] <= 0).any():
            raise ValueError("Expected positive finite values for " + key)
    if d[required].isna().any().any():
        raise ValueError("Missing required value")
    if ((d.Quantity * d.Price - d.Amount).abs() > .010001).any():
        raise ValueError("Quantity times price differs from amount")
    if "LineID" in d:
        if d.LineID.isna().any() or d.groupby("LineID").nunique(dropna=False).gt(1).any().any():
            raise ValueError("Missing or conflicting LineID")
        d = d.drop_duplicates("LineID")
    return d.sort_values("Date", kind="stable")


def read(path):
    if not path:
        return demo()
    if Path(path).suffix.lower() == ".xlsx":
        return pd.read_excel(path, sheet_name="Sheet1", dtype={"Customer": str})
    return pd.read_csv(path, dtype={"Customer": str})


def segments(d):
    if "Customer" not in d or d.Customer.isna().any():
        return None
    buyers = d.groupby("Customer").agg(last=("Date", "max"), visits=("Date", "nunique"),
                                       value=("Amount", "sum"))
    stale = (d.Date.max() - buyers["last"]).dt.days > 14
    top = buyers.value >= buyers.value.quantile(.75)
    buyers["segment"] = np.select([stale, buyers.visits == 1, top],
                                  ["Inactive", "Single day", "High value"], "Repeat")
    return [dict(name=k, buyers=len(g), sales=round(float(g.value.sum()), 2),
                 average_days=round(float(g.visits.mean()), 1))
            for k, g in buyers.groupby("segment")]


def predict(history, lead):
    # Unknown calendar dates remain NaN. Fall back to recent observed sales.
    avg = np.nanmean(history[-14:])
    weekly = history[-7:-7 + lead]
    weeks = np.stack([weekly, history[-14:-14 + lead]])
    valid = np.isfinite(weeks).sum(axis=0)
    return {"Recent mean": avg * lead,
            "Last week": np.where(np.isnan(weekly), avg, weekly).sum(),
            "Weekday mean": np.divide(np.nansum(weeks, axis=0), valid,
                                      out=np.full(lead, avg, dtype=float), where=valid > 0).sum(),
            "Smoothing": pd.Series(history).ewm(alpha=.35, adjust=False,
                                                 ignore_na=True).mean().iloc[-1] * lead}


def benchmark(y, lead, service):
    """Expanding origins. Freeze the model before the final two calendar weeks."""
    split = len(y) - 14
    folds = []
    for t in range(14, len(y) - lead + 1):
        actual = y[t:t + lead]
        if np.isfinite(actual).all() and np.isfinite(y[t-14:t]).any():
            folds.append((t, actual.sum(), predict(y[:t], lead)))
    train = [f for f in folds if f[0] + lead <= split]
    test = [f for f in folds if f[0] >= split]
    if len(train) < 7 or len(test) < 4 or not np.isfinite(y[-14:]).any():
        raise ValueError("Insufficient complete windows for this lead time")
    scores = []
    total = sum(a for _, a, _ in test)
    for name in train[0][2]:
        val = np.array([a - p[name] for _, a, p in train])
        err = np.array([a - p[name] for _, a, p in test])
        scores.append(dict(name=name, validation=float(abs(val).mean()),
                           mae=float(abs(err).mean()), rmse=float(np.sqrt((err**2).mean())),
                           wape=float(100 * abs(err).sum() / total) if total else None))
    winner = min(scores, key=lambda s: s["validation"])["name"]
    errors = [a - p[winner] for _, a, p in train]
    # Empirical asymmetric loss minimizer constrained to nonnegative buffers.
    buffer = max(0., float(np.quantile(errors, service / 100, method="inverted_cdf")))
    demand = float(predict(y, lead)[winner])
    shortages = [a - p[winner] for _, a, p in test]
    return dict(model=winner, scores=scores, validation_windows=len(train), windows=len(test),
                forecast=round(demand, 2), buffer=round(buffer, 2),
                reorder=int(np.ceil(demand + buffer)),
                covered=sum(int(x <= buffer) for x in shortages),
                unbuffered=sum(int(x <= 0) for x in shortages))


def analyze(raw, lead=2, service=90):
    if lead not in (1, 2, 3) or not 50 <= service <= 99:
        raise ValueError("Invalid planning assumptions")
    d = clean(raw)
    index = pd.date_range(d.Date.min(), d.Date.max())
    revenue = d.groupby("Date").Amount.sum().reindex(index)
    mix = d.groupby("Item").Amount.sum().sort_values(ascending=False)
    share = mix / mix.sum() * 100
    cumulative = share.cumsum()
    abc = dict(zip(mix.index, np.select([cumulative <= 70, cumulative <= 90],
                                       ["A", "B"], "C")))
    abc[mix.index[0]] = "A"
    plans = []
    for (name, unit), g in d.groupby(["Item", "Unit"]):
        daily = g.groupby("Date").Quantity.sum().reindex(index, fill_value=0).astype(float)
        daily[revenue.isna()] = np.nan
        cv = float(daily.std(ddof=0) / daily.mean())
        xyz = "X" if cv <= .5 else "Y" if cv <= 1 else "Z"
        plans.append(dict(item=name, unit=unit, sales=round(float(g.Amount.sum()), 2),
                          active=int((daily > 0).sum()), group=str(abc[name])+xyz,
                          cv=round(cv, 3), **benchmark(daily.to_numpy(), lead, service)))
    return dict(rows=len(d), duplicates=int(d.duplicated().sum()), days=len(index),
                missing=index[revenue.isna()].strftime("%Y-%m-%d").tolist(),
                sales=round(float(mix.sum()), 2), products=len(mix),
                top3=round(float(share.head(3).sum()), 3),
                dates=index.strftime("%Y-%m-%d").tolist(),
                daily=[None if pd.isna(v) else round(v, 2) for v in revenue],
                mix=[dict(item=k, share=round(float(v), 3), category=str(abc[k]))
                     for k, v in share.items()],
                customers=segments(d), plans=sorted(plans, key=lambda p: -p["sales"]))
