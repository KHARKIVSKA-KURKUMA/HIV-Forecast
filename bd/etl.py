import sqlite3
import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "bd", "hiv_monitor.db")



def get_or_create_source(cursor, name, url=None, description=None, fmt=None):
    cursor.execute("SELECT source_id FROM data_sources WHERE name = ?", (name,))
    row = cursor.fetchone()

    if row:
        return row[0]

    cursor.execute("""
        INSERT INTO data_sources (name, url, description, format, last_updated)
        VALUES (?, ?, ?, ?, datetime('now'))
    """, (name, url, description, fmt))

    return cursor.lastrowid


def load_data_to_db(
    df,
    db_name="hiv_monitor.db",
    source_name="unknown",
    source_url=None,
    source_description=None,
    source_format=None
):


    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    source_id = get_or_create_source(
        cursor, source_name, source_url, source_description, source_format
    )

    df = df.copy()

    df["source_id"] = source_id

    # 🔥 FIX SQLite-safe datetime
    df["loaded_at"] = pd.Timestamp.now().isoformat()

    # 🔥 FIX: prevent Timestamp crash
    df["period_start"] = df["period_start"].astype(str)

    df["quality_flag"] = "ok"
    df.loc[
        df["absolute_value"].isna() & df["rate_per_100k"].isna(),
        "quality_flag"
    ] = "missing"

    data = list(df[[
        "period_start",
        "period_type",
        "region_code",
        "region_name",
        "disease_group",
        "indicator_name",
        "absolute_value",
        "rate_per_100k",
        "population_year",
        "source_id",
        "loaded_at",
        "quality_flag"
    ]].itertuples(index=False, name=None))

    cursor.executemany("""
    INSERT OR REPLACE INTO monitoring_data (
        period_start,
        period_type,
        region_code,
        region_name,
        disease_group,
        indicator_name,
        absolute_value,
        rate_per_100k,
        population_year,
        source_id,
        loaded_at,
        quality_flag
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, data)

    conn.commit()
    conn.close()

    print(f"✅ ETL: {len(data)} записів")
    print(f"📦 source_id = {source_id}")