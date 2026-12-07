from __future__ import annotations

import sqlite3
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tools.sm_exceptions import ConvergenceWarning

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "bd" / "hiv_monitor.db"
OUTPUT_DIR = BASE_DIR / "results_forecast"

HORIZON = 1
MIN_TRAIN_MONTHS = 24
RECENT_MONTHS = 12
SEASONAL_PERIODS = 12
MODELS = ("Naive", "Holt", "Holt-Winters", "SARIMA")

SARIMA_ORDER = (1, 1, 1)
SARIMA_SEASONAL_ORDER = (1, 1, 1, 12)
# Require at least this many comparable recent predictions to select a winner.
MIN_RECENT_COVERAGE = 0.75


def load_data() -> pd.DataFrame:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"SQLite database not found: {DB_PATH}")
    with sqlite3.connect(DB_PATH) as con:
        df = pd.read_sql_query(
            """SELECT period_start,
                      region_code,
                      region_name,
                      absolute_value,
                      quality_flag
               FROM monitoring_data
               WHERE disease_group = 'ВІЛ'
                 AND indicator_name = 'нові випадки'
                 AND period_type = 'month'""", con,
        )
    if df.empty:
        raise ValueError("No matching monthly HIV case records in monitoring_data")
    df["date"] = pd.to_datetime(df["period_start"], errors="coerce")
    df["value"] = pd.to_numeric(df["absolute_value"], errors="coerce")
    df["region_code"] = df["region_code"].astype("string").str.strip().str.zfill(2)
    return df


def prepare_region(group: pd.DataFrame):
    code = str(group["region_code"].iloc[0])
    name = group["region_name"].dropna().mode().iloc[0] if group["region_name"].notna().any() else code
    issues = []
    if group["date"].isna().any():
        issues.append("invalid_dates")
    if group["date"].duplicated().any():
        issues.append("duplicate_months")
    if group["value"].isna().any():
        issues.append("missing_values")
    if (group["value"] < 0).any():
        issues.append("negative_counts")
    if group["date"].notna().any():
        # Normalize dates to month starts; dates are expected to be monthly.
        months = group["date"].dt.to_period("M").dt.to_timestamp()
        if months.duplicated().any():
            issues.append("duplicate_calendar_months")
        indexed = group.assign(month=months).set_index("month")["value"].sort_index()
        if not indexed.index.has_duplicates:
            indexed = indexed.asfreq("MS")
            if indexed.isna().any():
                issues.append("missing_months")
    else:
        indexed = pd.Series(dtype=float)
    flag = group["quality_flag"].fillna("missing").astype(str).str.strip().str.lower()
    bad_flags = int((flag != "ok").sum())
    if bad_flags:
        issues.append("non_ok_quality_flags")
    report = {
        "region_code": code, "region_name": name,
        "observed_rows": len(group), "non_ok_quality_flags": bad_flags,
        "quality_status": "warning" if issues else "ok",
        "quality_issues": "; ".join(dict.fromkeys(issues)),
        "first_month": indexed.index.min() if len(indexed) else pd.NaT,
        "last_month": indexed.index.max() if len(indexed) else pd.NaT,
    }
    # Invalid, missing, or duplicate observations are not silently imputed.
    fatal = {"invalid_dates", "duplicate_months", "missing_values",
             "negative_counts", "duplicate_calendar_months", "missing_months"}
    if fatal.intersection(issues) or len(indexed) < MIN_TRAIN_MONTHS + HORIZON:
        if len(indexed) < MIN_TRAIN_MONTHS + HORIZON:
            report["quality_issues"] += "; insufficient_history"
        report["eligible"] = False
        return None, report
    report["eligible"] = True
    return indexed.astype(float), report


def forecast(model_name: str, train: pd.Series) -> float:
    if model_name == "Naive":
        prediction = float(train.iloc[-1])
    elif model_name in ("Holt", "Holt-Winters"):
        seasonal = "add" if model_name == "Holt-Winters" else None
        fitted = ExponentialSmoothing(
            train, trend="add", damped_trend=True,
            seasonal=seasonal,
            seasonal_periods=SEASONAL_PERIODS if seasonal else None,
            initialization_method="estimated",
        ).fit(optimized=True)
        prediction = float(fitted.forecast(HORIZON).iloc[-1])
    elif model_name == "SARIMA":
        fitted = SARIMAX(
            train, order=SARIMA_ORDER,
            seasonal_order=SARIMA_SEASONAL_ORDER,
            enforce_stationarity=False,
            enforce_invertibility=False,
        ).fit(disp=False, maxiter=200)
        if not fitted.mle_retvals.get("converged", False):
            raise RuntimeError("SARIMA optimization did not converge")
        prediction = float(fitted.forecast(HORIZON).iloc[-1])
    else:
        raise ValueError(f"Unknown model: {model_name}")
    if not np.isfinite(prediction):
        raise ValueError("Non-finite forecast")
    return max(0.0, prediction)


def safe_forecast(model_name: str, train: pd.Series) -> float:
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always", ConvergenceWarning)
        prediction = forecast(model_name, train)
    if any(issubclass(w.category, ConvergenceWarning) for w in recorded):
        raise RuntimeError("ConvergenceWarning during model fitting")
    return prediction


def backtest_region(code: str, name: str, series: pd.Series):
    predictions, failures = [], []
    for end in range(MIN_TRAIN_MONTHS, len(series)):
        train = series.iloc[:end]
        target_date = series.index[end]
        actual = float(series.iloc[end])
        for model in MODELS:
            try:
                predicted = safe_forecast(model, train)
                predictions.append({
                    "region_code": code, "region_name": name,
                    "target_date": target_date, "train_end": train.index[-1],
                    "model": model, "actual": actual, "prediction": predicted,
                })
            except Exception as exc:
                failures.append({
                    "region_code": code, "region_name": name,
                    "target_date": target_date, "model": model,
                    "reason": str(exc),
                })
    return predictions, failures


def comparable_predictions(predictions: pd.DataFrame) -> pd.DataFrame:
    keys = ["region_code", "target_date"]
    if predictions.duplicated(keys + ["model"]).any():
        raise ValueError("Duplicate predictions detected")
    counts = predictions.groupby(keys)["model"].nunique()
    valid = counts[counts == len(MODELS)].index
    return predictions.set_index(keys).loc[valid].reset_index() if len(valid) else predictions.iloc[0:0].copy()


def metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    error = actual - predicted
    denom = np.abs(actual) + np.abs(predicted)
    smape = np.divide(200 * np.abs(error), denom,
                      out=np.zeros_like(error), where=denom != 0)
    nz = actual != 0
    return {
        "N": len(actual),
        "MAE": float(np.mean(np.abs(error))),
        "RMSE": float(np.sqrt(np.mean(error ** 2))),
        "sMAPE": float(np.mean(smape)),
        "MAPE": float(np.mean(100 * np.abs(error[nz] / actual[nz]))) if nz.any() else np.nan,
    }


def build_metrics(fair: pd.DataFrame, recent_start: pd.Timestamp):
    rows = []
    for period, frame in (
            ("full_history", fair),
            ("recent_12_months", fair.loc[fair["target_date"] >= recent_start]),
    ):
        for (code, name, model), group in frame.groupby(
                ["region_code", "region_name", "model"], sort=True
        ):
            rows.append({
                "period": period, "region_code": code,
                "region_name": name, "model": model,
                **metrics(group["actual"], group["prediction"]),
            })
    return pd.DataFrame(rows)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = load_data()
    last_date = df["date"].dropna().dt.to_period("M").dt.to_timestamp().max()
    recent_start = last_date - pd.DateOffset(months=RECENT_MONTHS - 1)
    print(f"Database: {DB_PATH}")
    print(f"Last data month: {last_date.date()}")
    print(f"Recent period: {recent_start.date()} – {last_date.date()}")
    print(f"Horizon: {HORIZON}; minimum train: {MIN_TRAIN_MONTHS} months")

    all_predictions, all_failures, quality_reports = [], [], []
    series_by_region = {}
    for code, group in df.groupby("region_code", sort=True):
        if pd.isna(code):
            continue
        series, quality = prepare_region(group)
        quality_reports.append(quality)
        if series is None:
            print(f"{code} {quality['region_name']}: skipped ({quality['quality_issues']})")
            continue
        # The recent comparison is defined against a common calendar endpoint.
        if series.index[-1] < last_date:
            quality["eligible"] = False
            quality["quality_issues"] += "; ends_before_global_last_month"
            print(f"{code} {quality['region_name']}: skipped (incomplete recent history)")
            continue
        series_by_region[code] = series
        predictions, failures = backtest_region(code, quality["region_name"], series)
        all_predictions.extend(predictions)
        all_failures.extend(failures)
        print(f"{code} {quality['region_name']}: {len(predictions)} predictions, {len(failures)} failed fits")

    quality_df = pd.DataFrame(quality_reports)
    quality_df.to_csv(OUTPUT_DIR / "data_quality_report.csv", index=False, encoding="utf-8-sig")
    failure_columns = ["region_code", "region_name", "target_date", "model", "reason"]
    pd.DataFrame(all_failures, columns=failure_columns).to_csv(
        OUTPUT_DIR / "model_failures.csv", index=False, encoding="utf-8-sig"
    )
    if not all_predictions:
        raise ValueError("No predictions. See data_quality_report.csv")
    predictions = pd.DataFrame(all_predictions)
    predictions.to_csv(OUTPUT_DIR / "backtest_predictions.csv", index=False, encoding="utf-8-sig")
    fair = comparable_predictions(predictions)
    fair.to_csv(OUTPUT_DIR / "comparable_backtest.csv", index=False, encoding="utf-8-sig")
    if fair.empty:
        raise ValueError("No common dates for all models; inspect model_failures.csv")

    metrics_df = build_metrics(fair, recent_start)
    metrics_df.to_csv(OUTPUT_DIR / "all_model_metrics.csv", index=False, encoding="utf-8-sig")
    for period, filename in (
            ("full_history", "metrics_full_history.csv"),
            ("recent_12_months", "metrics_recent.csv"),
    ):
        metrics_df.loc[metrics_df["period"] == period].to_csv(
            OUTPUT_DIR / filename, index=False, encoding="utf-8-sig"
        )

    recent = metrics_df.loc[metrics_df["period"] == "recent_12_months"].copy()
    recent["coverage_pct"] = 100 * recent["N"] / RECENT_MONTHS
    recent = recent.merge(
        quality_df[["region_code", "quality_status", "quality_issues"]],
        on="region_code", how="left",
    )
    recent.to_csv(OUTPUT_DIR / "regional_model_comparison.csv", index=False, encoding="utf-8-sig")

    eligible = recent.loc[recent["coverage_pct"] >= MIN_RECENT_COVERAGE * 100].copy()
    # sMAPE is the primary selection criterion; RMSE and MAE break ties.
    winners = (eligible.sort_values(["region_code", "sMAPE", "RMSE", "MAE", "model"])
               .drop_duplicates("region_code").copy())
    full = metrics_df.loc[metrics_df["period"] == "full_history", [
        "region_code", "model", "N", "MAE", "RMSE", "sMAPE", "MAPE"
    ]].rename(columns={"N": "full_N", "MAE": "full_MAE",
                       "RMSE": "full_RMSE", "sMAPE": "full_sMAPE", "MAPE": "full_MAPE"})
    winners = winners.merge(full, on=["region_code", "model"], how="left")

    future_rows = []
    for _, row in winners.iterrows():
        code, model = row["region_code"], row["model"]
        series = series_by_region[code]
        next_date = series.index[-1] + pd.offsets.MonthBegin(1)
        try:
            value = safe_forecast(model, series)
            status = "ok"
        except Exception as exc:
            value = np.nan
            status = f"failed: {exc}"
        future_rows.append({"region_code": code, "forecast_date": next_date,
                            "next_month_forecast": value, "forecast_status": status})
    future = pd.DataFrame(future_rows, columns=[
        "region_code", "forecast_date", "next_month_forecast", "forecast_status"
    ])
    future.to_csv(OUTPUT_DIR / "next_month_forecasts.csv", index=False, encoding="utf-8-sig")
    summary = winners.merge(future, on="region_code", how="left")
    summary = summary[[
        "region_code", "region_name", "model", "N", "coverage_pct",
        "MAE", "RMSE", "sMAPE", "MAPE",
        "full_N", "full_MAE", "full_RMSE", "full_sMAPE", "full_MAPE",
        "forecast_date", "next_month_forecast", "quality_status", "forecast_status"
    ]].sort_values("region_code")
    summary.to_csv(OUTPUT_DIR / "regional_summary.csv", index=False, encoding="utf-8-sig")

    print("\nREGIONAL SUMMARY — RECENT PERIOD, HORIZON 1 MONTH")
    if summary.empty:
        print("No eligible winners. Check regional_model_comparison.csv")
    else:
        print(summary[["region_name", "model", "N", "MAE", "RMSE", "sMAPE",
                       "next_month_forecast", "quality_status"]].round(2).to_string(index=False))
    print(f"\nRegions with selected models: {len(summary)}")
    print(f"Results saved to: {OUTPUT_DIR}")
    print("Note: full-history metrics refer to out-of-sample months after the initial 24-month training window.")
    print("Note: choosing the winner on recent-period scores can be optimistic; independent validation is recommended.")


if __name__ == "__main__":
    main()
