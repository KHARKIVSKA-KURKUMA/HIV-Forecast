import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from statsmodels.tsa.seasonal import seasonal_decompose

conn = sqlite3.connect(
    "../bd/hiv_monitor.db"
)

df = pd.read_sql("""
                 SELECT period_start,
                        SUM(absolute_value) AS total_cases
                 FROM monitoring_data
                 WHERE disease_group = 'ВІЛ'
                   AND indicator_name = 'нові випадки'
                   AND period_type = 'month'
                 GROUP BY period_start
                 ORDER BY period_start
                 """, conn)

conn.close()

# ==========================
# Підготовка
# ==========================

df["period_start"] = pd.to_datetime(
    df["period_start"]
)

df["total_cases"] = pd.to_numeric(
    df["total_cases"],
    errors="coerce"
)

df = (
    df
    .dropna()
    .set_index("period_start")
)


ts = df["total_cases"]

plt.figure(
    figsize=(12, 5)
)

plt.plot(
    ts
)

plt.title(
    "Історичні дані: нові випадки ВІЛ по Україні"
)

plt.xlabel(
    "Дата"
)

plt.ylabel(
    "Кількість випадків"
)

plt.grid()

plt.tight_layout()

plt.show()

decomposition = seasonal_decompose(
    ts,
    model="additive",
    period=12
)

check = pd.DataFrame({
    "real_cases": ts,
    "seasonal": decomposition.seasonal,
    "trend": decomposition.trend,
    "residual": decomposition.resid
})


print(check.to_string())

plt.figure(
    figsize=(12, 5)
)

plt.plot(
    decomposition.trend
)

plt.title(
    "Тренд нових випадків ВІЛ"
)

plt.xlabel(
    "Дата"
)

plt.ylabel(
    "Тренд"
)

plt.grid()
plt.tight_layout()
plt.show()

plt.figure(
    figsize=(12, 5)
)


plt.plot(
    decomposition.seasonal
)

plt.title(
    "Сезонність нових випадків ВІЛ"
)

plt.xlabel(
    "Дата"
)

plt.ylabel(
    "Сезонна компонента"
)

plt.grid()

plt.tight_layout()

plt.show()

plt.figure(
    figsize=(12, 5)
)

plt.scatter(
    decomposition.resid.index,
    decomposition.resid
)

plt.axhline(
    0
)

plt.title(
    "Залишки (аномалії)"
)

plt.xlabel(
    "Дата"
)

plt.ylabel(
    "Residual"
)

plt.grid()

plt.tight_layout()

plt.show()

