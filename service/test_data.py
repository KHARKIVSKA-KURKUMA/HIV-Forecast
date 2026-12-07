
import sqlite3
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


# ============================================================
# 1. COLORS
# ============================================================

BG = "#F4F7FB"
DARK = "#183153"
TEXT = "#334155"
MUTED = "#718096"
GREEN = "#239B75"
RED = "#D9534F"
ORANGE = "#E49A36"
BLUE = "#3977D5"
WHITE = "#FFFFFF"


# ============================================================
# 2. DATABASE CHECKS
# ============================================================

def check_database(conn):

    cursor = conn.cursor()
    results = {}

    # Structure
    monitoring_columns = [
        row[1] for row in cursor.execute(
            "PRAGMA table_info(monitoring_data)"
        ).fetchall()
    ]

    population_columns = [
        row[1] for row in cursor.execute(
            "PRAGMA table_info(population_data)"
        ).fetchall()
    ]

    required_monitoring = [
        "period_start", "period_type", "region_code",
        "region_name", "disease_group", "indicator_name",
        "absolute_value", "rate_per_100k", "quality_flag"
    ]

    required_population = [
        "region_code", "region_name", "population",
        "population_year", "is_outdated"
    ]

    missing_monitoring = [
        x for x in required_monitoring
        if x not in monitoring_columns
    ]

    missing_population = [
        x for x in required_population
        if x not in population_columns
    ]

    results["structure"] = (
        len(missing_monitoring) == 0
        and len(missing_population) == 0
    )

    if not results["structure"]:
        results["missing_columns"] = (
            missing_monitoring + missing_population
        )
        return results

    # General statistics
    cursor.execute("""
        SELECT COUNT(*),
               COUNT(DISTINCT region_code),
               COUNT(DISTINCT period_start)
        FROM monitoring_data
    """)

    records, regions, periods = cursor.fetchone()

    results["general"] = {
        "records": records,
        "regions": regions,
        "periods": periods
    }

    # Missing values
    cursor.execute("""
        SELECT
            SUM(CASE WHEN period_start IS NULL
                OR TRIM(period_start) = '' THEN 1 ELSE 0 END),
            SUM(CASE WHEN region_code IS NULL
                OR TRIM(region_code) = '' THEN 1 ELSE 0 END),
            SUM(CASE WHEN absolute_value IS NULL
                THEN 1 ELSE 0 END),
            SUM(CASE WHEN quality_flag = 'missing'
                THEN 1 ELSE 0 END)
        FROM monitoring_data
    """)

    row = cursor.fetchone()

    results["missing"] = {
        "dates": row[0] or 0,
        "regions": row[1] or 0,
        "values": row[2] or 0,
        "flagged": row[3] or 0
    }

    results["missing"]["total"] = sum([
        results["missing"]["dates"],
        results["missing"]["regions"],
        results["missing"]["values"]
    ])

    # Duplicates
    cursor.execute("""
        SELECT COALESCE(SUM(cnt - 1), 0)
        FROM (
            SELECT COUNT(*) AS cnt
            FROM monitoring_data
            GROUP BY period_start, period_type,
                     region_code, disease_group, indicator_name
            HAVING COUNT(*) > 1
        )
    """)

    results["duplicates"] = cursor.fetchone()[0] or 0

    # Regions
    cursor.execute("""
        SELECT COUNT(*)
        FROM monitoring_data
        WHERE region_code IS NULL
           OR TRIM(region_code) = ''
           OR region_name IS NULL
           OR TRIM(region_name) = ''
    """)

    invalid_regions = cursor.fetchone()[0] or 0

    cursor.execute("""
        SELECT COUNT(*)
        FROM monitoring_data
        WHERE region_code = '26'
    """)

    kyiv = cursor.fetchone()[0] or 0

    results["regions"] = {
        "invalid": invalid_regions,
        "kyiv": kyiv
    }

    # Negative values
    cursor.execute("""
        SELECT COUNT(*)
        FROM monitoring_data
        WHERE absolute_value < 0
    """)

    negative_absolute = cursor.fetchone()[0] or 0

    cursor.execute("""
        SELECT COUNT(*)
        FROM monitoring_data
        WHERE rate_per_100k < 0
    """)

    negative_rate = cursor.fetchone()[0] or 0

    results["negative"] = (
        negative_absolute + negative_rate
    )

    # Population
    cursor.execute("""
        SELECT COUNT(*), COUNT(DISTINCT region_code)
        FROM population_data
    """)

    population_records, population_regions = cursor.fetchone()

    cursor.execute("""
        SELECT COUNT(*)
        FROM population_data
        WHERE population IS NULL OR population <= 0
    """)

    invalid_population = cursor.fetchone()[0] or 0

    cursor.execute("""
        SELECT COUNT(*)
        FROM population_data
        WHERE is_outdated = 1
    """)

    outdated_population = cursor.fetchone()[0] or 0

    results["population"] = {
        "records": population_records,
        "regions": population_regions,
        "invalid": invalid_population,
        "outdated": outdated_population
    }

    # Quality flags
    cursor.execute("""
        SELECT COALESCE(quality_flag, 'NULL'), COUNT(*)
        FROM monitoring_data
        GROUP BY quality_flag
    """)

    results["quality"] = dict(cursor.fetchall())

    # Period types
    cursor.execute("""
        SELECT period_type, COUNT(*)
        FROM monitoring_data
        GROUP BY period_type
    """)

    results["periods"] = dict(cursor.fetchall())

    return results


# ============================================================
# 3. VISUALIZATION HELPERS
# ============================================================

def draw_card(ax, x, y, title, value, description, color=BLUE):

    card = FancyBboxPatch(
        (x, y), 0.43, 0.15,
        boxstyle="round,pad=0.012,rounding_size=0.025",
        facecolor=WHITE,
        edgecolor="#E1E8F0",
        linewidth=1,
        transform=ax.transAxes
    )

    ax.add_patch(card)

    ax.add_patch(
        FancyBboxPatch(
            (x, y), 0.012, 0.15,
            boxstyle="round,pad=0.002,rounding_size=0.01",
            facecolor=color,
            edgecolor=color,
            transform=ax.transAxes
        )
    )

    ax.text(
        x + 0.035, y + 0.105,
        title,
        fontsize=10,
        color=MUTED,
        transform=ax.transAxes
    )

    ax.text(
        x + 0.035, y + 0.055,
        str(value),
        fontsize=21,
        fontweight="bold",
        color=DARK,
        transform=ax.transAxes
    )

    ax.text(
        x + 0.035, y + 0.018,
        description,
        fontsize=8,
        color=MUTED,
        transform=ax.transAxes
    )


def draw_check(ax, x, y, title, value, status):

    colors = {
        "ok": GREEN,
        "warning": ORANGE,
        "error": RED
    }

    labels = {
        "ok": "ПРОЙДЕНО",
        "warning": "УВАГА",
        "error": "ПОМИЛКА"
    }

    color = colors[status]

    ax.text(
        x, y,
        title,
        fontsize=8.5,
        color=TEXT,
        va="center",
        transform=ax.transAxes
    )

    ax.text(
        x + 0.29, y,
        str(value),
        fontsize=8.5,
        color=MUTED,
        ha="right",
        va="center",
        transform=ax.transAxes
    )

    ax.text(
        x + 0.31, y,
        labels[status],
        fontsize=7,
        fontweight="bold",
        color=color,
        ha="left",
        va="center",
        transform=ax.transAxes
    )


# ============================================================
# 4. CREATE REPORT WINDOW
# ============================================================

def show_report(data):

    fig = plt.figure(figsize=(16, 11))
    fig.patch.set_facecolor(BG)

    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(BG)
    ax.axis("off")

    # Header
    ax.text(
        0.05, 0.95,
        "ЗВІТ ПРО ПЕРЕВІРКУ ЯКОСТІ ДАНИХ",
        fontsize=21,
        fontweight="bold",
        color=DARK,
        transform=ax.transAxes
    )

    ax.text(
        0.05, 0.915,
        "Інформаційна система моніторингу захворюваності на ВІЛ",
        fontsize=10,
        color=MUTED,
        transform=ax.transAxes
    )

    if not data["structure"]:

        ax.text(
            0.05, 0.80,
            "ПОМИЛКА СТРУКТУРИ БАЗИ ДАНИХ",
            fontsize=15,
            color=RED,
            fontweight="bold",
            transform=ax.transAxes
        )

        ax.text(
            0.05, 0.74,
            "Відсутні поля: " + ", ".join(data["missing_columns"]),
            fontsize=11,
            color=TEXT,
            transform=ax.transAxes
        )

        plt.show()
        return

    general = data["general"]

    # General cards
    draw_card(
        ax, 0.05, 0.70,
        "Кількість записів",
        general["records"],
        "Таблиця monitoring_data",
        BLUE
    )

    draw_card(
        ax, 0.52, 0.70,
        "Кількість регіонів",
        general["regions"],
        "Унікальні регіональні коди",
        GREEN
    )

    draw_card(
        ax, 0.05, 0.52,
        "Кількість періодів",
        general["periods"],
        "Унікальні дати спостережень",
        BLUE
    )

    draw_card(
        ax, 0.52, 0.52,
        "Демографічні записи",
        data["population"]["records"],
        "Таблиця population_data",
        GREEN
    )

    # Validation section
    ax.text(
        0.05, 0.465,
        "РЕЗУЛЬТАТИ ПЕРЕВІРОК",
        fontsize=13,
        fontweight="bold",
        color=DARK,
        transform=ax.transAxes
    )

    m = data["missing"]
    p = data["population"]
    r = data["regions"]

    checks = [
        (
            "Структура таблиць",
            "Необхідні поля наявні",
            "ok"
        ),
        (
            "Пропущені значення",
            m["total"],
            "ok" if m["total"] == 0 else "warning"
        ),
        (
            "Позначка quality_flag = missing",
            m["flagged"],
            "ok" if m["flagged"] == 0 else "warning"
        ),
        (
            "Дублікати записів",
            data["duplicates"],
            "ok" if data["duplicates"] == 0 else "error"
        ),
        (
            "Некоректні регіональні дані",
            r["invalid"],
            "ok" if r["invalid"] == 0 else "warning"
        ),
        (
            "Місто Київ (код 26)",
            "Наявне" if r["kyiv"] > 0 else "Відсутнє",
            "ok" if r["kyiv"] > 0 else "warning"
        ),
        (
            "Від'ємні значення показників",
            data["negative"],
            "ok" if data["negative"] == 0 else "error"
        ),
        (
            "Некоректна чисельність населення",
            p["invalid"],
            "ok" if p["invalid"] == 0 else "warning"
        ),
        (
            "Застарілі дані населення",
            p["outdated"],
            "ok" if p["outdated"] == 0 else "warning"
        )
    ]

    # Two columns with increased spacing
    for i, (title, value, status) in enumerate(checks):

        column = 0 if i < 5 else 1
        row = i if i < 5 else i - 5

        x = 0.05 if column == 0 else 0.53
        y = 0.405 - row * 0.058

        draw_check(ax, x, y, title, value, status)

    # Distribution section
    ax.text(
        0.05, 0.075,
        "РОЗПОДІЛ ДАНИХ",
        fontsize=12,
        fontweight="bold",
        color=DARK,
        transform=ax.transAxes
    )

    quality_text = "   |   ".join(
        f"{key}: {value}"
        for key, value in data["quality"].items()
    )

    period_text = "   |   ".join(
        f"{key}: {value}"
        for key, value in data["periods"].items()
    )

    ax.text(
        0.05, 0.045,
        "Якість: " + (quality_text or "немає даних"),
        fontsize=9,
        color=TEXT,
        transform=ax.transAxes
    )

    ax.text(
        0.05, 0.020,
        "Типи періодів: " + (period_text or "немає даних"),
        fontsize=9,
        color=TEXT,
        transform=ax.transAxes
    )

    # Final status
    errors = sum(
        1 for _, _, s in checks if s == "error"
    )

    warnings = sum(
        1 for _, _, s in checks if s == "warning"
    )

    if errors:
        final_text = "ВИЯВЛЕНО ПОМИЛКИ"
        final_color = RED
    elif warnings:
        final_text = "ПОТРІБНА УВАГА"
        final_color = ORANGE
    else:
        final_text = "УСІ ПЕРЕВІРКИ ПРОЙДЕНО"
        final_color = GREEN

    ax.text(
        0.95, 0.012,
        f"{final_text} | Помилки: {errors} | Попередження: {warnings}",
        fontsize=9,
        fontweight="bold",
        color=final_color,
        ha="right",
        transform=ax.transAxes
    )

    plt.show()


# ============================================================
# 5. MAIN
# ============================================================

def main():

    conn = sqlite3.connect(
        "../bd/hiv_monitor.db"
    )

    try:
        data = check_database(conn)
    finally:
        conn.close()

    show_report(data)


if __name__ == "__main__":
    main()
