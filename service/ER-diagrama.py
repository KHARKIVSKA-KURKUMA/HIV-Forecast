import sqlite3
from pathlib import Path
from html import escape
from graphviz import Digraph

# Шляхи до бази даних та діаграми
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "bd" / "hiv_monitor.db"
OUTPUT_PATH = BASE_DIR / "hiv_monitor_ER"

# Перевірка наявності бази даних
if not DB_PATH.is_file():
    raise FileNotFoundError(
        f"Базу даних не знайдено: {DB_PATH}"
    )

# Підключення до бази в режимі читання
conn = sqlite3.connect(
    DB_PATH.as_uri() + "?mode=ro",
    uri=True
)
cursor = conn.cursor()

print(f"Підключено до бази даних: {DB_PATH}")

# Отримання списку таблиць
cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    AND name NOT LIKE 'sqlite_%'
    ORDER BY name
""")

tables = [row[0] for row in cursor.fetchall()]

if not tables:
    conn.close()
    raise ValueError("База даних не містить таблиць")

print(f"Знайдено таблиці: {tables}")

# Налаштування ER-діаграми
dot = Digraph("ER_Diagram", format="png")

dot.attr(
    rankdir="LR",
    bgcolor="white",
    dpi="300",
    nodesep="0.6",
    ranksep="1.2",
    splines="polyline"
)

dot.attr("node", shape="plain", fontname="Arial")

dot.attr(
    "edge",
    fontname="Arial",
    fontsize="10",
    color="#475569",
    penwidth="1.2"
)

relationships = []

# Формування таблиць діаграми
for table in tables:

    safe_table = table.replace('"', '""')

    cursor.execute(
        f'PRAGMA table_info("{safe_table}")'
    )
    columns = cursor.fetchall()

    cursor.execute(
        f'PRAGMA foreign_key_list("{safe_table}")'
    )
    foreign_keys = cursor.fetchall()

    fk_columns = {fk[3] for fk in foreign_keys}

    label = '''
    <TABLE BORDER="1" CELLBORDER="1"
           CELLSPACING="0" CELLPADDING="7"
           COLOR="#64748B">
    '''

    # Назва таблиці
    label += f'''
    <TR>
        <TD COLSPAN="3" BGCOLOR="#24476B">
            <FONT COLOR="white">
                <B>{escape(table)}</B>
            </FONT>
        </TD>
    </TR>
    '''

    # Заголовки стовпців
    label += '''
    <TR>
        <TD BGCOLOR="#E2E8F0"><B>Key</B></TD>
        <TD BGCOLOR="#E2E8F0"><B>Attribute</B></TD>
        <TD BGCOLOR="#E2E8F0"><B>Data type</B></TD>
    </TR>
    '''

    # Атрибути таблиці
    for column in columns:

        cid, name, dtype, notnull, default, pk = column

        keys = []

        if pk:
            keys.append("PK")

        if name in fk_columns:
            keys.append("FK")

        key = ", ".join(keys)

        background = "#F1F5F9" if keys else "#FFFFFF"

        label += f'''
        <TR>
            <TD BGCOLOR="{background}">
                {key if key else "&#160;"}
            </TD>
            <TD PORT="{escape(name, quote=True)}"
                ALIGN="LEFT"
                BGCOLOR="{background}">
                {escape(name)}
            </TD>
            <TD ALIGN="LEFT"
                BGCOLOR="{background}">
                {escape(dtype)}
            </TD>
        </TR>
        '''

    label += "</TABLE>"

    dot.node(table, label=f"<{label}>")

    # Збереження інформації про зовнішні ключі
    for fk in foreign_keys:

        target_table = fk[2]
        source_column = fk[3]
        target_column = fk[4]

        relationships.append((
            table,
            source_column,
            target_table,
            target_column
        ))

# Побудова зв'язків між таблицями
for source_table, source_column, target_table, target_column in relationships:

    dot.edge(
        f"{target_table}:{target_column}",
        f"{source_table}:{source_column}",
        dir="both",
        arrowtail="tee",
        arrowhead="crow",
        taillabel="1",
        headlabel="N"
    )

# Закриття підключення
conn.close()

# Збереження PNG-діаграми
png_path = dot.render(
    filename=str(OUTPUT_PATH),
    format="png",
    cleanup=True
)

# Збереження SVG-діаграми
svg_path = dot.render(
    filename=str(OUTPUT_PATH),
    format="svg",
    cleanup=True
)

print("\nER-діаграму успішно створено!")
print(f"PNG: {png_path}")
print(f"SVG: {svg_path}")