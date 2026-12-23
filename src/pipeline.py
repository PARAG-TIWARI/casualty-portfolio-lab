"""Replay a 2007 valuation and evaluate it against subsequent filings."""

import base64
import hashlib
import json
import sqlite3
from importlib.metadata import distribution
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
SOURCE = "chainladder/utils/data/clrd2025.csv"
DIGEST = "045f10559ec9ed2bb0b4e5f74f9d611e20723ce51c7192a30b0dabcb75111456"
LINES = {
    "comauto": "Commercial auto",
    "medmal": "Medical malpractice",
    "othliab": "Other liability",
    "ppauto": "Private passenger auto",
    "prodliab": "Products liability",
    "wkcomp": "Workers compensation",
}


def load():
    path = distribution("chainladder").locate_file(SOURCE)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Source changed. Reconcile the new release before proceeding.")
    return pd.read_csv(path)


def validate(d):
    key = ["GRCODE", "LOB", "AccidentYear"]
    if d.isna().any().any() or d.duplicated(key + ["DevelopmentLag"]).any():
        raise ValueError("Missing value or duplicate snapshot")
    if set(d.LOB) != set(LINES) or not d.DevelopmentLag.between(1, 10).all():
        raise ValueError("Unexpected line or age")
    if not d.DevelopmentYear.eq(d.AccidentYear + d.DevelopmentLag - 1).all():
        raise ValueError("Invalid valuation year")
    cohorts = d.groupby(key)
    if (
        not cohorts.size().eq(10).all()
        or not cohorts.EarnedPremNet.nunique().eq(1).all()
    ):
        raise ValueError("Incomplete cohort or inconsistent premium")


def project(triangle, factors):
    # Only use the as-of diagonal and factors estimated before opening the holdout.
    start = triangle.query("valuation == 2007").copy()
    factors = factors.sort_values(["line", "age"], ascending=[True, False]).copy()
    factors["to_ten"] = factors.groupby("line").factor.cumprod()
    start = start.merge(factors, how="left", on=["line", "age"], validate="many_to_one")
    start.loc[start.age.eq(10), "to_ten"] = 1
    if not np.isfinite(start.to_ten).all():
        raise ValueError("Missing development factor")
    start["forecast"] = (start.paid * start.to_ten).round().astype(int)
    return start[
        ["line", "year", "age", "entities", "premium", "paid", "incurred", "forecast"]
    ]


def backtest(t):
    """One-year forecasts on matched line/age cells, refitted at each cutoff."""
    pairs = t.merge(
        t[["line", "year", "age", "paid"]].assign(age=t.age - 1),
        on=["line", "year", "age"],
        suffixes=("", "_next"),
        validate="one_to_one",
    )
    features = pd.get_dummies(pairs[["line", "age", "paid_ratio"]], dtype=float)
    features["incurred_ratio"] = pairs.incurred / pairs.premium
    scores = []
    for cutoff in range(2007, 2016):
        train = pairs.valuation < cutoff
        test = pairs.valuation == cutoff
        known = pairs.loc[train]
        model = RandomForestRegressor(
            n_estimators=160, min_samples_leaf=3, random_state=15
        )
        model.fit(features.loc[train], (known.paid_next - known.paid) / known.premium)
        ratio = model.predict(features.loc[test])
        sums = known.groupby(["line", "age"])[["paid", "paid_next"]].sum()
        sample = pairs.loc[test].copy()
        sample["forest"] = sample.paid + ratio * sample.premium
        sample = sample.join(
            (sums.paid_next / sums.paid).rename("link"), on=["line", "age"]
        )
        sample["ladder"] = sample.paid * sample.link
        sample["actual"] = sample.paid_next - sample.paid
        for name in ["forest", "ladder"]:
            sample[name] = sample[name] - sample.paid
        scores.append(
            sample[["line", "year", "valuation", "age", "actual", "forest", "ladder"]]
        )
    return pd.concat(scores, ignore_index=True).round(3)


def build(d, db):
    validate(d)
    d.to_sql("filings", db, index=False)
    pd.DataFrame(LINES.items(), columns=["code", "line"]).to_sql(
        "lines", db, index=False
    )
    db.executescript((ROOT / "sql/portfolio.sql").read_text())
    t = pd.read_sql("SELECT * FROM development ORDER BY line,year,age", db)
    factors = pd.read_sql("SELECT * FROM factors ORDER BY line,age", db)
    if len(t) != 600 or not t.premium.gt(0).all() or len(factors) != 54:
        raise ValueError("Unexpected panel")
    book = project(t.query("valuation<=2007"), factors)
    actual = t.query("age==10")[["line", "year", "paid"]].rename(
        columns={"paid": "actual"}
    )
    book = book.merge(actual, on=["line", "year"], validate="one_to_one")
    book["gap"] = book.actual - book.forecast
    if book.premium.sum() != d.query("DevelopmentLag==1").EarnedPremNet.sum() or (
        book.actual.sum() != t.incremental.sum()
    ):
        raise ValueError("Financial totals do not reconcile")
    return book, t, factors


def main():
    OUT.mkdir(exist_ok=True)
    d = load()
    with sqlite3.connect(":memory:") as db:
        book, t, factors = build(d, db)
        scores = backtest(t)
        book.to_sql("portfolio", db, index=False)
        db.commit()
        with sqlite3.connect(OUT / "book.sqlite") as target:
            db.backup(target)
    for frame, name in [
        (book, "portfolio"),
        (t, "development"),
        (factors, "factors"),
        (scores, "backtest"),
    ]:
        frame.to_csv(OUT / f"{name}.csv", index=False, float_format="%.8f")
    metrics = {
        name: float(
            (scores[name] - scores.actual).abs().sum() / scores.actual.abs().sum()
        )
        for name in ["forest", "ladder"]
    }
    (OUT / "model.json").write_text(json.dumps(metrics, indent=2))
    print(
        metrics,
        book.groupby("line")[["premium", "paid", "forecast", "actual", "gap"]].sum(),
    )
    template = (ROOT / "src/dashboard.html").read_text(encoding="utf8")
    page = (
        template.replace("__BOOK__", book.to_json(orient="records"))
        .replace("__TRIANGLE__", t.to_json(orient="records"))
        .replace("__SCORES__", scores.to_json(orient="records"))
    )
    src = ROOT / "src"
    fonts = src / "fonts"
    css = (src / "report.css").read_text(encoding="utf8")
    licenses = []
    for name, token in [("dm-sans", "__SANS__"), ("source-serif-4", "__SERIF__")]:
        encoded = base64.b64encode((fonts / f"{name}.woff2").read_bytes()).decode()
        css = css.replace(token, encoded)
        licenses.append((fonts / f"{name}.txt").read_text(encoding="utf8"))
    page = page.replace("__CSS__", css).replace("__LICENSES__", "\n".join(licenses))
    page = page.replace("__JS__", (src / "report.js").read_text(encoding="utf8"))
    (ROOT / "dashboard.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    main()
