import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ==========================
# Підключення
# ==========================

conn = sqlite3.connect(
    "../bd/hiv_monitor.db"
)

# ==================================================
# 1. Heatmap
# Вперше встановлений діагноз
# на 100 тис.
# ==================================================

df_rate = pd.read_sql("""
                      SELECT region_code,
                             region_name,
                             period_start,
                             indicator_name,
                             rate_per_100k
                      FROM monitoring_data
                      WHERE rate_per_100k IS NOT NULL
                      """, conn)

df_rate["period_start"] = pd.to_datetime(
    df_rate["period_start"],
    errors="coerce"
)

df_rate["region_code"] = (
    df_rate["region_code"]
    .astype(str)
    .str.replace(".0", "", regex=False)
    .str.strip()
)

df_rate["region_code"] = (
    df_rate["region_code"]
    .astype(int)
    .astype(str)
    .str.zfill(2)
)

df_rate = df_rate[
    df_rate["indicator_name"]
    ==
    "вперше встановлений діагноз"
    ]

df_rate["year"] = (
    df_rate["period_start"]
    .dt.year
)

pivot_rate = pd.pivot_table(
    df_rate,
    values="rate_per_100k",
    index="region_name",
    columns="year",
    aggfunc="mean"
).round(1)

plt.figure(figsize=(18, 12))

sns.heatmap(
    pivot_rate,
    cmap="YlOrRd",
    annot=True,
    fmt=".1f",
    linewidths=0.5,
    annot_kws={"size": 7}
)

plt.title(
    "ВІЛ: вперше встановлений діагноз (на 100 тис.)"
)

plt.xlabel("Рік")
plt.ylabel("Область")

plt.tight_layout()

plt.show()

# ==================================================
# 2. Heatmap
# Нові випадки абсолютні
# ==================================================


df_cases = pd.read_sql("""
                       SELECT region_code,
                              region_name,
                              absolute_value,
                              population_year
                       FROM monitoring_data
                       WHERE period_type = 'month'
                         AND disease_group = 'ВІЛ'
                         AND indicator_name = 'нові випадки'
                       """, conn)

df_cases["region_code"] = (
    df_cases["region_code"]
    .astype(str)
    .str.replace(".0", "", regex=False)
    .str.strip()
)

df_cases["region_code"] = (
    df_cases["region_code"]
    .astype(int)
    .astype(str)
    .str.zfill(2)
)

df_cases["absolute_value"] = pd.to_numeric(
    df_cases["absolute_value"],
    errors="coerce"
)

yearly_cases = (
    df_cases
    .groupby(
        [
            "region_code",
            "region_name",
            "population_year"
        ]
    )
    ["absolute_value"]
    .sum()
    .reset_index()
)

pivot_cases = yearly_cases.pivot(
    index="region_name",
    columns="population_year",
    values="absolute_value"
)

plt.figure(figsize=(18, 12))

sns.heatmap(
    pivot_cases,
    cmap="YlOrRd",
    annot=True,
    fmt=".0f",
    linewidths=0.5,
    annot_kws={"size": 7}
)

plt.title(
    "ВІЛ: нові випадки (річна кількість)"
)

plt.xlabel("Рік")
plt.ylabel("Область")

plt.tight_layout()

plt.show()

# ==================================================
# 3. Heatmap
# Нові випадки на 100 тис.
# ==================================================


population = pd.read_sql("""
                         SELECT region_code,
                                population
                         FROM population_data
                         """, conn)

population["region_code"] = (
    population["region_code"]
    .astype(str)
    .str.replace(".0", "", regex=False)
    .str.strip()
)

population["region_code"] = (
    population["region_code"]
    .astype(int)
    .astype(str)
    .str.zfill(2)
)

population["population"] = pd.to_numeric(
    population["population"],
    errors="coerce"
)

# перевірка населення

print("\n=== Населення ===")

print(
    population.head()
)

yearly_rate = (
    df_cases
    .groupby(
        [
            "region_code",
            "region_name",
            "population_year"
        ]
    )
    ["absolute_value"]
    .sum()
    .reset_index()
)

yearly_rate = yearly_rate.merge(
    population,
    on="region_code",
    how="left"
)

print("\n=== Без населення ===")

print(
    yearly_rate[
        yearly_rate["population"].isna()
    ][
        [
            "region_code",
            "region_name"
        ]
    ]
    .drop_duplicates()
)

yearly_rate["rate_per_100k"] = (
        yearly_rate["absolute_value"]
        /
        yearly_rate["population"]
        *
        100000
)

pivot_new_rate = yearly_rate.pivot(
    index="region_name",
    columns="population_year",
    values="rate_per_100k"
).round(1)

plt.figure(figsize=(20, 12))

sns.heatmap(
    pivot_new_rate,
    cmap="YlOrRd",
    annot=True,
    fmt=".1f",
    linewidths=0.5,
    annot_kws={"size": 9}
)

plt.title(
    "ВІЛ: нові випадки на 100 тис. населення"
)

plt.xlabel("Рік")
plt.ylabel("Область")

plt.tight_layout()

plt.show()

conn.close()
