
import sqlite3
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


# ============================================================
# SETTINGS
# ============================================================

OUTPUT_DIR = "results_quality"

BG = "#F4F7FB"
DARK = "#183153"
TEXT = "#334155"
MUTED = "#718096"
BLUE = "#3977D5"
GREEN = "#239B75"
ORANGE = "#E49A36"
RED = "#D9534F"
WHITE = "#FFFFFF"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": WHITE,
    "axes.edgecolor": "#DCE3EC",
    "axes.labelcolor": TEXT,
    "text.color": DARK,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "font.size": 11,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "figure.dpi": 120
})


# ============================================================
# LOAD DATA
# ============================================================

def load_data():

    conn = sqlite3.connect(
        "bd/hiv_monitor.db"
    )

    query = """
    SELECT
        period_start,
        period_type,
        region_code,
        region_name,
        disease_group,
        indicator_name,
        absolute_value,
        rate_per_100k,
        population_year,
        quality_flag
    FROM monitoring_data
    WHERE disease_group = 'ВІЛ'
    """

    df = pd.read_sql_query(query, conn)

    conn.close()

    df["period_start"] = pd.to_datetime(
        df["period_start"],
        errors="coerce"
    )

    df["absolute_value"] = pd.to_numeric(
        df["absolute_value"],
        errors="coerce"
    )

    df["rate_per_100k"] = pd.to_numeric(
        df["rate_per_100k"],
        errors="coerce"
    )

    df["region_code"] = (
        df["region_code"]
        .astype("string")
        .str.strip()
        .str.zfill(2)
    )

    return df


# ============================================================
# QUALITY CHECKS
# ============================================================

def check_quality(df):

    print("\n" + "=" * 60)
    print("EPIDEMIOLOGICAL DATA QUALITY ANALYSIS")
    print("=" * 60)

    print(f"\nTotal HIV records: {len(df)}")

    # Missing values
    print("\n1. MISSING VALUES")

    required_columns = [
        "period_start",
        "period_type",
        "region_code",
        "region_name",
        "indicator_name",
        "absolute_value"
    ]

    for column in required_columns:

        missing = df[column].isna().sum()

        print(f"{column}: {missing}")

    # Quality flags
    print("\n2. QUALITY FLAGS")

    flags = (
        df["quality_flag"]
        .fillna("not specified")
        .astype(str)
        .str.strip()
        .replace("", "not specified")
    )

    print(flags.value_counts().to_string())

    # Duplicate records
    print("\n3. DUPLICATE RECORDS")

    duplicate_columns = [
        "period_start",
        "period_type",
        "region_code",
        "disease_group",
        "indicator_name"
    ]

    duplicate_rows = df.duplicated(
        subset=duplicate_columns,
        keep=False
    ).sum()

    print(
        "Rows belonging to duplicate groups:",
        duplicate_rows
    )

    # Negative values
    print("\n4. NEGATIVE VALUES")

    negative_absolute = (
        df["absolute_value"] < 0
    ).sum()

    negative_rate = (
        df["rate_per_100k"] < 0
    ).sum()

    print("Negative absolute values:", negative_absolute)
    print("Negative rates:", negative_rate)

    # Invalid dates
    print("\n5. INVALID DATES")

    invalid_dates = df["period_start"].isna().sum()

    print("Invalid dates:", invalid_dates)

    print("\n" + "=" * 60)


# ============================================================
# GRAPH 1. QUALITY FLAGS
# ============================================================

def create_quality_flags(df):

    flags = (
        df["quality_flag"]
        .fillna("not specified")
        .astype(str)
        .str.strip()
        .replace("", "not specified")
    )

    counts = flags.value_counts()

    fig, ax = plt.subplots(figsize=(10, 6))

    colors = []

    for label in counts.index:

        if label == "ok":
            colors.append(GREEN)

        elif label == "missing":
            colors.append(ORANGE)

        else:
            colors.append(BLUE)

    bars = ax.bar(
        counts.index,
        counts.values,
        color=colors,
        width=0.55
    )

    for bar, value in zip(bars, counts.values):

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:,}",
            ha="center",
            va="bottom",
            fontsize=11,
            fontweight="bold"
        )

    ax.set_title(
        "Distribution of Data Quality Flags",
        pad=18
    )

    ax.set_xlabel("Quality Status")
    ax.set_ylabel("Number of Records")

    ax.grid(
        axis="y",
        alpha=0.2
    )

    ax.set_axisbelow(True)

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)

    plt.tight_layout()

    # FIGURE 4.X - INSERT AFTER THE PARAGRAPH
    # DESCRIBING THE QUALITY_FLAG FIELD.

    plt.savefig(
        os.path.join(
            OUTPUT_DIR,
            "01_quality_flags.png"
        ),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


# ============================================================
# GRAPH 2. MONTHLY DATA COMPLETENESS
# ============================================================

def create_monthly_completeness(df):

    monthly = df[
        (df["period_type"] == "month") &
        (df["indicator_name"] == "нові випадки")
    ].copy()

    monthly = monthly.dropna(
        subset=["period_start", "region_code"]
    )

    monthly["year"] = monthly["period_start"].dt.year
    monthly["month"] = monthly["period_start"].dt.month

    # Number of unique months for each region and year
    regional_coverage = (
        monthly
        .groupby(["region_code", "year"])
        .agg(
            available_months=("month", "nunique")
        )
        .reset_index()
    )

    # Average number of available months across regions
    yearly_coverage = (
        regional_coverage
        .groupby("year")["available_months"]
        .mean()
    )

    fig, ax = plt.subplots(figsize=(11, 6))

    if len(yearly_coverage) > 0:

        bars = ax.bar(
            yearly_coverage.index.astype(str),
            yearly_coverage.values,
            color=BLUE,
            width=0.65
        )

        for bar, value in zip(
            bars,
            yearly_coverage.values
        ):

            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.15,
                f"{value:.1f}",
                ha="center",
                va="bottom",
                fontsize=10,
                fontweight="bold"
            )

        ax.axhline(
            12,
            color=GREEN,
            linestyle="--",
            linewidth=1.8,
            label="Complete year (12 months)"
        )

        ax.legend(frameon=False)

    else:

        ax.text(
            0.5, 0.5,
            "No monthly observations available",
            transform=ax.transAxes,
            ha="center",
            va="center"
        )

    ax.set_title(
        "Monthly Data Completeness by Year",
        pad=18
    )

    ax.set_xlabel("Year")
    ax.set_ylabel("Average Number of Available Months")

    ax.set_ylim(0, 13.5)

    ax.grid(
        axis="y",
        alpha=0.2
    )

    ax.set_axisbelow(True)

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)

    plt.tight_layout()

    # FIGURE 4.X - INSERT AFTER THE PARAGRAPH
    # DESCRIBING TEMPORAL COMPLETENESS.

    plt.savefig(
        os.path.join(
            OUTPUT_DIR,
            "02_monthly_completeness.png"
        ),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


# ============================================================
# GRAPH 3. ANNUAL VS MONTHLY DATA COMPARISON
# ============================================================

def create_annual_monthly_comparison(df):

    # Monthly new cases
    monthly = df[
        (df["period_type"] == "month") &
        (df["indicator_name"] == "нові випадки")
    ].copy()

    # Annual new cases
    annual = df[
        (df["period_type"] == "year") &
        (df["indicator_name"] == "нові випадки")
    ].copy()

    monthly = monthly.dropna(
        subset=["period_start", "region_code", "absolute_value"]
    )

    annual = annual.dropna(
        subset=["period_start", "region_code", "absolute_value"]
    )

    monthly["year"] = monthly["period_start"].dt.year
    monthly["month"] = monthly["period_start"].dt.month

    annual["year"] = annual["period_start"].dt.year

    # Monthly values by region and year
    monthly_grouped = (
        monthly
        .groupby(["region_code", "year"])
        .agg(
            monthly_total=("absolute_value", "sum"),
            row_count=("absolute_value", "size"),
            month_count=("month", "nunique")
        )
        .reset_index()
    )

    # Annual values by region and year
    annual_grouped = (
        annual
        .groupby(["region_code", "year"])
        .agg(
            annual_total=("absolute_value", "sum"),
            annual_row_count=("absolute_value", "size")
        )
        .reset_index()
    )

    comparison = pd.merge(
        monthly_grouped,
        annual_grouped,
        on=["region_code", "year"],
        how="inner"
    )

    # Compare only region-year pairs with:
    # 12 monthly records, 12 unique months and one annual record.
    comparison = comparison[
        (comparison["row_count"] == 12) &
        (comparison["month_count"] == 12) &
        (comparison["annual_row_count"] == 1)
    ].copy()

    yearly_comparison = (
        comparison
        .groupby("year")
        .agg(
            monthly_total=("monthly_total", "sum"),
            annual_total=("annual_total", "sum"),
            regions_compared=("region_code", "nunique")
        )
        .reset_index()
    )

    fig, ax = plt.subplots(figsize=(11, 6))

    if len(yearly_comparison) > 0:

        x = np.arange(len(yearly_comparison))
        width = 0.36

        ax.bar(
            x - width / 2,
            yearly_comparison["monthly_total"],
            width,
            label="Sum of Monthly Values",
            color=BLUE
        )

        ax.bar(
            x + width / 2,
            yearly_comparison["annual_total"],
            width,
            label="Annual Values",
            color=ORANGE
        )

        ax.set_xticks(x)

        ax.set_xticklabels(
            yearly_comparison["year"].astype(str)
        )

        ax.legend(frameon=False)

        ax.grid(
            axis="y",
            alpha=0.2
        )

        ax.set_axisbelow(True)

        print("\n6. ANNUAL AND MONTHLY COMPARISON")

        print(
            yearly_comparison.to_string(index=False)
        )

    else:

        ax.text(
            0.5, 0.5,
            "No comparable complete region-year records found",
            transform=ax.transAxes,
            ha="center",
            va="center"
        )

        print(
            "\nNo region-year pairs satisfy the comparison criteria."
        )

    ax.set_title(
        "Comparison of Annual and Monthly HIV Cases",
        pad=18
    )

    ax.set_xlabel("Year")
    ax.set_ylabel("Number of Cases")

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)

    plt.tight_layout()

    # FIGURE 4.X - INSERT AFTER THE PARAGRAPH
    # DESCRIBING THE COMPARISON OF MONTHLY AND ANNUAL DATA.

    plt.savefig(
        os.path.join(
            OUTPUT_DIR,
            "03_annual_monthly_comparison.png"
        ),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


# ============================================================
# MAIN
# ============================================================

def main():

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )

    df = load_data()

    if df.empty:

        print("No HIV records found in the database.")
        return

    check_quality(df)

    create_quality_flags(df)

    create_monthly_completeness(df)

    create_annual_monthly_comparison(df)

    print("\nAnalysis completed successfully.")

    print("\nImages saved in:", OUTPUT_DIR)

    print("\nGenerated files:")

    print("01_quality_flags.png")
    print("02_monthly_completeness.png")
    print("03_annual_monthly_comparison.png")


if __name__ == "__main__":
    main()
