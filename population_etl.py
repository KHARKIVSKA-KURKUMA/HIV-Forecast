import pandas as pd
import sqlite3
from pathlib import Path
from bd.database import init_db
from sources.regions import normalize_region_pop

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "bd" / "hiv_monitor.db"
FILE_PATH = BASE_DIR / "data" / "population.xlsx"



def load_population():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    xls = pd.ExcelFile(FILE_PATH)

    inserted = 0

    for sheet in xls.sheet_names:
        if sheet == "Опис":
            continue

        # регіон беремо з назви sheet
        region_code, region_name = normalize_region_pop(sheet)

        if region_code is None:
            continue

        df = pd.read_excel(FILE_PATH, sheet_name=sheet)

        for _, row in df.iterrows():

            attr = str(row.get("attributes", "")).lower()

            if "усього" not in attr:
                continue

            population = row.get("data")

            if pd.isna(population):
                continue

            SOURCE_ID = 4

            cursor.execute("""
                INSERT OR REPLACE INTO population_data
                (region_code, region_name, population, population_year, is_outdated, source_id)
                VALUES (?, ?, ?, ?, 0, ?)
            """, (
                region_code,
                region_name,
                int(population),
                2019,
                SOURCE_ID
            ))

            inserted += 1

    conn.commit()
    conn.close()

    print(f"Population loaded successfully: {inserted} rows")


if __name__ == "__main__":
    init_db()
    load_population()