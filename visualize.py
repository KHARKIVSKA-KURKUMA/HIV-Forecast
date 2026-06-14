import sqlite3
import pandas as pd
import matplotlib.pyplot as plt


conn = sqlite3.connect("bd/hiv_monitor.db")

df = pd.read_sql("""
SELECT period_start, region_name, rate_per_100k
FROM monitoring_data
WHERE rate_per_100k IS NOT NULL
""", conn)

conn.close()

df["period_start"] = pd.to_datetime(df["period_start"])

print(df.head())

ukraine = df[df["region_name"] == "Україна"]

plt.figure()
plt.plot(ukraine["period_start"], ukraine["rate_per_100k"])
plt.title("ВІЛ: Україна (на 100 тис.)")
plt.xlabel("Рік")
plt.ylabel("Rate per 100k")
plt.show()

top_regions = (
    df.groupby("region_name")["rate_per_100k"]
    .mean()
    .sort_values(ascending=False)
    .head(5)
    .index
)

plt.figure()

for region in top_regions:
    r = df[df["region_name"] == region]
    plt.plot(r["period_start"], r["rate_per_100k"], label=region)

plt.title("ТОП-5 регіонів по ВІЛ")
plt.xlabel("Рік")
plt.ylabel("Rate per 100k")
plt.legend()
plt.show()

top_regions = (
    df.groupby("region_name")["rate_per_100k"]
    .mean()
    .sort_values(ascending=False)
    .head(5)
    .index
)

plt.figure()

for region in top_regions:
    r = df[df["region_name"] == region]
    plt.plot(r["period_start"], r["rate_per_100k"], label=region)

plt.title("ТОП-5 регіонів по ВІЛ")
plt.xlabel("Рік")
plt.ylabel("Rate per 100k")
plt.legend()
plt.show()