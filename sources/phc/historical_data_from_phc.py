import json
import pandas as pd
from datetime import datetime
from sources.regions import normalize_region
from bd.etl import load_data_to_db

# Завантажуємо JSON
with open("../../data/HIVStats.json", "r", encoding="utf-8") as f:
    data = json.load(f)

records = []

month_map = {
    "january": "01", "february": "02", "march": "03", "april": "04",
    "may": "05", "june": "06", "july": "07", "august": "08",
    "september": "09", "october": "10", "november": "11", "december": "12"
}

for year_str, months in data.items():
    for month_name, regions in months.items():
        period_start = f"{year_str}-{month_map.get(month_name, '01')}-01"

        for region_raw, stats in regions.items():
            if region_raw == "Україна":
                continue  # пропускаємо загальний рядок, якщо потрібно

            region_code, region_name = normalize_region(region_raw)

            # ВІЛ
            if "HIV" in stats:
                records.append({
                    "period_start": period_start,
                    "period_type": "month",
                    "region_code": region_code,
                    "region_name": region_name,
                    "disease_group": "ВІЛ",
                    "indicator_name": "нові випадки",
                    "absolute_value": stats["HIV"].get("cases"),
                    "rate_per_100k": stats["HIV"].get("rate"),
                    "population_year": int(year_str),
                    "loaded_at": datetime.now().isoformat(),
                    "quality_flag": "ok"
                })

            # СНІД
            if "AIDS" in stats:
                aids = stats["AIDS"]
                records.append({
                    "period_start": period_start,
                    "period_type": "month",
                    "region_code": region_code,
                    "region_name": region_name,
                    "disease_group": "СНІД",
                    "indicator_name": "нові випадки",
                    "absolute_value": aids.get("cases"),
                    "rate_per_100k": aids.get("rate"),
                    "population_year": int(year_str),
                    "loaded_at": datetime.now().isoformat(),
                    "quality_flag": "ok"
                })
                records.append({
                    "period_start": period_start,
                    "period_type": "month",
                    "region_code": region_code,
                    "region_name": region_name,
                    "disease_group": "СНІД",
                    "indicator_name": "смертність",
                    "absolute_value": aids.get("mortality"),
                    "rate_per_100k": aids.get("mortality_rate"),
                    "population_year": int(year_str),
                    "loaded_at": datetime.now().isoformat(),
                    "quality_flag": "ok"
                })

df_historical = pd.DataFrame(records)
print(f"📊 Підготовлено історичних записів: {len(df_historical)}")

# Завантажуємо в базу
load_data_to_db(
    df_historical,
    source_name="PHC HIV Historical Statistics",
    source_url="https://phc.org.ua/kontrol-zakhvoryuvan/vil/statistika-z-vil/statistichni-dovidki-pro-vilsnid",
    source_description="Історичні дані ВІЛ/СНІД 2020-2025 (JSON)",
    source_format="json"
)

print("✅ Історичні дані успішно завантажені в базу!")