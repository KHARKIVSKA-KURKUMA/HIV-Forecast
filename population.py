import pandas as pd
import sqlite3
from pathlib import Path
from bd.database import init_db
from sources.regions import normalize_region_pop

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "bd" / "hiv_monitor.db"
FILE_PATH = BASE_DIR / "data" / "population.xlsx"


SOURCE_ID = 4
POPULATION_YEAR = 2021


def load_population():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    cursor = conn.cursor()

    xls = pd.ExcelFile(FILE_PATH)

    inserted = 0

    for sheet in xls.sheet_names:
        if sheet.lower() == "опис":
            continue

        region_code, region_name = normalize_region_pop(sheet)

        if region_code is None:
            continue

        df = pd.read_excel(FILE_PATH, sheet_name=sheet)

        # прибираємо повністю сміттєві рядки
        df = df.dropna(subset=["attributes", "data"])

        for _, row in df.iterrows():

            attr = str(row["attributes"]).strip().lower()

            # беремо тільки "усього"
            if "усього" not in attr:
                continue

            # населення
            try:
                population = int(float(row["data"]))
            except:
                continue

            # фільтр на нуль/сміття
            if population <= 0:
                continue

            cursor.execute("""
                INSERT OR REPLACE INTO population_data
                (region_code, region_name, population, population_year, is_outdated, source_id)
                VALUES (?, ?, ?, ?, 0, ?)
            """, (
                region_code,
                region_name,
                population,
                POPULATION_YEAR,
                SOURCE_ID
            ))

            inserted += 1
            break  # важливо: беремо тільки "усього" 1 раз на sheet

    conn.commit()
    conn.close()

    print(f"Population loaded successfully: {inserted} rows")


if __name__ == "__main__":
    init_db()
    load_population()