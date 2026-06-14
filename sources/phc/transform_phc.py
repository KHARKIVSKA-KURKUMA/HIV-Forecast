import pandas as pd
from sources.regions import normalize_region


def safe_get(row, i):
    try:
        val = row.iloc[i]
        if pd.isna(val) or str(val).strip() in ['', 'nan', 'None', '—']:
            return None
        return val
    except:
        return None


def to_num(x):
    try:
        if x is None:
            return None
        x = str(x).replace(",", ".").replace(" ", "")
        x = "".join(c for c in x if c.isdigit() or c == ".")
        return float(x) if x else None
    except:
        return None


def is_valid_table(df):
    text = " ".join(df.astype(str).values.flatten()).lower()
    return "регіон" in text and "смерт" in text


def transform_phc_hiv(tables, period_start, meta=None):

    records = []

    for table_idx, table in enumerate(tables):
        df = table.df.copy()
        if df.empty:
            continue

        if not is_valid_table(df):
            continue

        print(f"Processing table {table_idx} with shape {df.shape}")
        df = df.dropna(axis=1, how='all')   # прибираємо порожні колонки

        for r_idx, row in df.iterrows():
            region_raw = str(safe_get(row, 0)).strip()
            if not region_raw or region_raw.lower() in ["регіони", "україна", ""]:
                continue

            region_code, region_name = normalize_region(region_raw)

            # Витягуємо всі числові значення з рядка
            nums = []
            for i in range(len(row)):
                val = to_num(safe_get(row, i))
                if val is not None:
                    nums.append((i, val))

            if len(nums) < 6:
                continue

            # === Розумне призначення колонок ===
            hiv_abs = nums[0][1] if len(nums) > 0 else None
            hiv_rate = nums[1][1] if len(nums) > 1 else None
            aids_abs = nums[2][1] if len(nums) > 2 else None
            aids_rate = nums[3][1] if len(nums) > 3 else None

            # Смертність — зараз зсунута на одну колонку вперед
            death_abs = nums[4][1] if len(nums) > 4 else None
            death_rate = nums[5][1] if len(nums) > 5 else None

            # Додаткове виправлення, якщо зсув інший
            if death_abs is not None and death_abs > 50:  # абс. смертність зазвичай маленьке
                death_abs = nums[3][1] if len(nums) > 3 else None
                death_rate = nums[4][1] if len(nums) > 4 else None
                print(f"Death column adjustment for {region_raw}")

            if all(v is None for v in [hiv_abs, aids_abs, death_abs]):
                continue

            records.extend([
                {
                    "period_start": period_start,
                    "period_type": "month",
                    "region_code": region_code,
                    "region_name": region_name,
                    "disease_group": "ВІЛ",
                    "indicator_name": "нові випадки",
                    "absolute_value": hiv_abs,
                    "rate_per_100k": hiv_rate,
                    "population_year": pd.to_datetime(period_start).year
                },
                {
                    "period_start": period_start,
                    "period_type": "month",
                    "region_code": region_code,
                    "region_name": region_name,
                    "disease_group": "СНІД",
                    "indicator_name": "нові випадки",
                    "absolute_value": aids_abs,
                    "rate_per_100k": aids_rate,
                    "population_year": pd.to_datetime(period_start).year
                },
                {
                    "period_start": period_start,
                    "period_type": "month",
                    "region_code": region_code,
                    "region_name": region_name,
                    "disease_group": "СНІД",
                    "indicator_name": "смертність",
                    "absolute_value": death_abs,
                    "rate_per_100k": death_rate,
                    "population_year": pd.to_datetime(period_start).year
                }
            ])

    out = pd.DataFrame(records)
    out["loaded_at"] = pd.Timestamp.now().isoformat()
    out["quality_flag"] = out.apply(
        lambda r: "missing" if pd.isna(r["absolute_value"]) and pd.isna(r["rate_per_100k"]) else "ok",
        axis=1
    )

    print("FINAL SHAPE:", out.shape)

    # Діагностика
    mortality = out[(out["disease_group"] == "СНІД") & (out["indicator_name"] == "смертність")]
    print("Mortality sample:\n", mortality[["region_name", "absolute_value", "rate_per_100k"]].head(8))

    return out