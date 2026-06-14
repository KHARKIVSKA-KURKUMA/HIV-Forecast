import pandas as pd


def transform_hiv_regions(df, meta=None):
    df = df[df["code"] != "коди"].copy()

    out = pd.DataFrame()

    out["period_start"] = pd.to_datetime(df["period"].astype(str) + "-01-01")
    out["period_type"] = "year"

    out["region_code"] = df["code"].astype(str)
    out["region_name"] = df["attributes"].astype(str)

    out["disease_group"] = "ВІЛ"
    out["indicator_name"] = "вперше встановлений діагноз"

    out["absolute_value"] = None
    out["rate_per_100k"] = pd.to_numeric(df["data"], errors="coerce")

    out["population_year"] = pd.to_numeric(df["period"], errors="coerce")
    out.attrs["source"] = meta

    return out