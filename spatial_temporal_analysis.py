
import sqlite3
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


# ============================================================
# 1. SETTINGS
# ============================================================

BG = "#F4F7FB"
DARK = "#183153"
TEXT = "#334155"
MUTED = "#718096"
BLUE = "#3977D5"
GREEN = "#239B75"
ORANGE = "#E49A36"
RED = "#D9534F"
WHITE = "#FFFFFF"

OUTPUT_DIR = "results_spatial"

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["font.size"] = 9
plt.rcParams["axes.titlesize"] = 12
plt.rcParams["axes.labelsize"] = 9


# English region names for chart labels
REGION_NAMES = {
    "Вінницька": "Vinnytsia",
    "Волинська": "Volyn",
    "Дніпропетровська": "Dnipropetrovsk",
    "Донецька": "Donetsk",
    "Житомирська": "Zhytomyr",
    "Закарпатська": "Zakarpattia",
    "Запорізька": "Zaporizhzhia",
    "Івано-Франківська": "Ivano-Frankivsk",
    "Київська": "Kyiv Oblast",
    "Кіровоградська": "Kirovohrad",
    "Луганська": "Luhansk",
    "Львівська": "Lviv",
    "Миколаївська": "Mykolaiv",
    "Одеська": "Odesa",
    "Полтавська": "Poltava",
    "Рівненська": "Rivne",
    "Сумська": "Sumy",
    "Тернопільська": "Ternopil",
    "Тернопільска": "Ternopil",
    "Харківська": "Kharkiv",
    "Херсонська": "Kherson",
    "Хмельницька": "Khmelnytskyi",
    "Черкаська": "Cherkasy",
    "Чернівецька": "Chernivtsi",
    "Чернігівська": "Chernihiv",
    "м. Київ": "Kyiv City",
    "АР Крим": "Autonomous Republic of Crimea",
    "Автономна Республіка Крим": "Autonomous Republic of Crimea"
}


# ============================================================
# 2. LOAD DATA
# ============================================================

def load_data():

    conn = sqlite3.connect(
        "bd/hiv_monitor.db"
    )

    try:

        annual = pd.read_sql_query("""
            SELECT
                period_start,
                region_code,
                region_name,
                rate_per_100k
            FROM monitoring_data
            WHERE period_type = 'year'
              AND disease_group = 'ВІЛ'
              AND indicator_name = 'вперше встановлений діагноз'
              AND region_name IS NOT NULL
              AND TRIM(region_name) != ''
              AND region_name != 'Україна'
        """, conn)

        monthly = pd.read_sql_query("""
            SELECT
                period_start,
                region_code,
                region_name,
                absolute_value
            FROM monitoring_data
            WHERE period_type = 'month'
              AND disease_group = 'ВІЛ'
              AND indicator_name = 'нові випадки'
              AND region_name IS NOT NULL
              AND TRIM(region_name) != ''
              AND region_name != 'Україна'
        """, conn)

    finally:
        conn.close()

    # Convert dates
    annual["period_start"] = pd.to_datetime(
        annual["period_start"],
        errors="coerce"
    )

    monthly["period_start"] = pd.to_datetime(
        monthly["period_start"],
        errors="coerce"
    )

    # Convert numeric values
    annual["rate_per_100k"] = pd.to_numeric(
        annual["rate_per_100k"],
        errors="coerce"
    )

    monthly["absolute_value"] = pd.to_numeric(
        monthly["absolute_value"],
        errors="coerce"
    )

    # Remove invalid values
    annual = annual.dropna(
        subset=["period_start", "rate_per_100k"]
    )

    monthly = monthly.dropna(
        subset=["period_start", "absolute_value"]
    )

    # Normalize region codes
    annual["region_code"] = (
        annual["region_code"]
        .astype(str)
        .str.strip()
        .str.zfill(2)
    )

    monthly["region_code"] = (
        monthly["region_code"]
        .astype(str)
        .str.strip()
        .str.zfill(2)
    )

    # Extract year and month
    annual["year"] = annual["period_start"].dt.year

    monthly["year"] = monthly["period_start"].dt.year
    monthly["month"] = monthly["period_start"].dt.month

    # Translate region names into English
    annual["region_name_en"] = (
        annual["region_name"]
        .map(REGION_NAMES)
        .fillna(annual["region_name"])
    )

    monthly["region_name_en"] = (
        monthly["region_name"]
        .map(REGION_NAMES)
        .fillna(monthly["region_name"])
    )

    return annual, monthly


# ============================================================
# 3. PREPARE DATA
# ============================================================

def prepare_data(annual, monthly):

    # Annual regional rates
    annual = annual[
        annual["rate_per_100k"] >= 0
    ].copy()

    annual_grouped = (
        annual.groupby(
            ["region_code", "region_name_en", "year"],
            as_index=False
        )["rate_per_100k"]
        .mean()
    )

    # Heatmap data
    heatmap_data = annual_grouped.pivot(
        index="region_name_en",
        columns="year",
        values="rate_per_100k"
    )

    heatmap_data = heatmap_data.loc[
        heatmap_data.mean(axis=1).sort_values(
            ascending=False
        ).index
    ]

    # Select the latest year with sufficient regional coverage
    coverage = (
        annual_grouped.groupby("year")["region_code"]
        .nunique()
    )

    suitable_years = coverage[coverage >= 20]

    if suitable_years.empty:
        raise ValueError(
            "Not enough regional data to create the ranking."
        )

    latest_year = int(suitable_years.index.max())

    ranking = annual_grouped[
        annual_grouped["year"] == latest_year
    ].sort_values(
        "rate_per_100k",
        ascending=True
    )

    # Monthly nationwide totals
    monthly = monthly[
        monthly["absolute_value"] >= 0
    ].copy()

    monthly_total = (
        monthly.groupby("period_start")["absolute_value"]
        .sum()
        .sort_index()
    )

    # Seasonal analysis using complete calendar years
    coverage_months = (
        monthly.groupby("year")["month"].nunique()
    )

    complete_years = coverage_months[
        coverage_months == 12
    ].index

    monthly_complete = monthly[
        monthly["year"].isin(complete_years)
    ]

    seasonal_data = (
        monthly_complete.groupby(
            ["year", "month"]
        )["absolute_value"]
        .sum()
        .reset_index()
    )

    seasonal_average = (
        seasonal_data.groupby("month")["absolute_value"]
        .mean()
        .reindex(range(1, 13))
    )

    return (
        heatmap_data,
        ranking,
        monthly_total,
        seasonal_average,
        latest_year,
        complete_years
    )


# ============================================================
# 4. CHART 1 - REGIONAL HEATMAP
# ============================================================

def create_heatmap(data):

    fig, ax = plt.subplots(figsize=(14, 11))

    fig.patch.set_facecolor(BG)
    ax.set_facecolor(WHITE)

    image = ax.imshow(
        data.to_numpy(dtype=float),
        aspect="auto",
        cmap="YlOrRd",
        interpolation="nearest"
    )

    ax.set_title(
        "Regional Dynamics of Newly Diagnosed HIV Cases",
        fontsize=14,
        fontweight="bold",
        color=DARK,
        pad=18
    )

    ax.set_xlabel("Year")
    ax.set_ylabel("Region")

    ax.set_xticks(range(len(data.columns)))
    ax.set_xticklabels(data.columns, rotation=45)

    ax.set_yticks(range(len(data.index)))
    ax.set_yticklabels(data.index)

    ax.tick_params(length=0)

    colorbar = fig.colorbar(
        image,
        ax=ax,
        fraction=0.025,
        pad=0.03
    )

    colorbar.set_label(
        "Cases per 100,000 population"
    )

    ax.spines[:].set_visible(False)

    fig.tight_layout()

    fig.savefig(
        os.path.join(
            OUTPUT_DIR,
            "01_heatmap_regions.png"
        ),
        dpi=300,
        bbox_inches="tight",
        facecolor=BG
    )

    plt.close(fig)


# ============================================================
# 5. CHART 2 - REGIONAL RANKING
# ============================================================

def create_ranking(data, year):

    fig, ax = plt.subplots(figsize=(12, 10))

    fig.patch.set_facecolor(BG)
    ax.set_facecolor(WHITE)

    values = data["rate_per_100k"].to_numpy()
    labels = data["region_name_en"].to_numpy()

    average = np.nanmean(values)

    colors = [
        RED if value >= average else BLUE
        for value in values
    ]

    ax.barh(
        labels,
        values,
        color=colors,
        height=0.65
    )

    ax.set_title(
        f"Regional Ranking by Newly Diagnosed HIV Cases, {year}",
        fontsize=13,
        fontweight="bold",
        color=DARK,
        pad=18
    )

    ax.set_xlabel(
        "Cases per 100,000 population"
    )

    ax.axvline(
        average,
        color=ORANGE,
        linestyle="--",
        linewidth=1.5,
        label=f"Average: {average:.1f}"
    )

    for i, value in enumerate(values):

        ax.text(
            value,
            i,
            f" {value:.1f}",
            va="center",
            fontsize=8,
            color=TEXT
        )

    ax.legend(loc="lower right")

    ax.grid(
        axis="x",
        linestyle="--",
        alpha=0.25
    )

    ax.set_axisbelow(True)

    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)

    fig.tight_layout()

    fig.savefig(
        os.path.join(
            OUTPUT_DIR,
            "02_region_ranking.png"
        ),
        dpi=300,
        bbox_inches="tight",
        facecolor=BG
    )

    plt.close(fig)


# ============================================================
# 6. CHART 3 - MONTHLY DYNAMICS
# ============================================================

def create_monthly_dynamics(data):

    fig, ax = plt.subplots(figsize=(14, 6))

    fig.patch.set_facecolor(BG)
    ax.set_facecolor(WHITE)

    ax.plot(
        data.index,
        data.values,
        color=BLUE,
        linewidth=1.8
    )

    ax.fill_between(
        data.index,
        data.values,
        color=BLUE,
        alpha=0.12
    )

    ax.set_title(
        "Monthly Dynamics of New HIV Cases in Ukraine",
        fontsize=14,
        fontweight="bold",
        color=DARK,
        pad=18
    )

    ax.set_xlabel("Year")
    ax.set_ylabel("Number of Cases")

    ax.xaxis.set_major_locator(
        mdates.YearLocator()
    )

    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%Y")
    )

    ax.grid(
        linestyle="--",
        alpha=0.3
    )

    ax.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()

    fig.savefig(
        os.path.join(
            OUTPUT_DIR,
            "03_monthly_dynamics.png"
        ),
        dpi=300,
        bbox_inches="tight",
        facecolor=BG
    )

    plt.close(fig)


# ============================================================
# 7. CHART 4 - SEASONALITY
# ============================================================

def create_seasonality(data, complete_years):

    fig, ax = plt.subplots(figsize=(12, 6))

    fig.patch.set_facecolor(BG)
    ax.set_facecolor(WHITE)

    months = [
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December"
    ]

    values = data.values
    average = np.nanmean(values)

    colors = [
        ORANGE if value >= average else BLUE
        for value in values
    ]

    ax.bar(
        range(1, 13),
        values,
        color=colors,
        width=0.65
    )

    ax.axhline(
        average,
        color=RED,
        linestyle="--",
        linewidth=1.5,
        label=f"Average: {average:.1f}"
    )

    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(
        months,
        rotation=30,
        ha="right"
    )

    ax.set_title(
        "Seasonal Distribution of New HIV Cases",
        fontsize=14,
        fontweight="bold",
        color=DARK,
        pad=18
    )

    ax.set_xlabel("Month")
    ax.set_ylabel("Average Number of Cases")

    ax.text(
        0.98,
        0.95,
        f"Complete years: {len(complete_years)}",
        transform=ax.transAxes,
        ha="right",
        va="top",
        color=MUTED
    )

    ax.legend()

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    ax.set_axisbelow(True)

    ax.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()

    fig.savefig(
        os.path.join(
            OUTPUT_DIR,
            "04_seasonality.png"
        ),
        dpi=300,
        bbox_inches="tight",
        facecolor=BG
    )

    plt.close(fig)


# ============================================================
# 8. MAIN
# ============================================================

def main():

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    annual, monthly = load_data()

    if annual.empty:
        raise ValueError(
            "Annual data not found."
        )

    if monthly.empty:
        raise ValueError(
            "Monthly data not found."
        )

    (
        heatmap_data,
        ranking,
        monthly_total,
        seasonal_average,
        latest_year,
        complete_years
    ) = prepare_data(
        annual,
        monthly
    )

    if monthly_total.empty:
        raise ValueError(
            "Not enough monthly data."
        )

    if seasonal_average.isna().all():
        raise ValueError(
            "No complete calendar years available for seasonal analysis."
        )

    # Create four separate charts
    create_heatmap(heatmap_data)

    create_ranking(
        ranking,
        latest_year
    )

    create_monthly_dynamics(
        monthly_total
    )

    create_seasonality(
        seasonal_average,
        complete_years
    )

    # Display all four charts
    images = [
        "01_heatmap_regions.png",
        "02_region_ranking.png",
        "03_monthly_dynamics.png",
        "04_seasonality.png"
    ]

    for filename in images:

        image = plt.imread(
            os.path.join(
                OUTPUT_DIR,
                filename
            )
        )

        fig, ax = plt.subplots(figsize=(13, 8))

        fig.patch.set_facecolor(BG)

        ax.imshow(image)
        ax.axis("off")

        fig.tight_layout()

        plt.show()
        plt.close(fig)


if __name__ == "__main__":
    main()
