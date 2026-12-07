import sqlite3


def init_db(db_name="hiv_monitor.db"):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    # Таблиця джерел даних
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS data_sources (
            source_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            url TEXT,
            description TEXT,
            last_updated DATE,
            format TEXT
        )
    """)

    # Основна таблиця моніторингу
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS monitoring_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            period_start DATE NOT NULL,
            period_type TEXT NOT NULL
                CHECK (period_type IN ('month', 'week', 'quarter', 'year')),

            region_code TEXT NOT NULL,
            region_name TEXT NOT NULL,

            disease_group TEXT NOT NULL,
            indicator_name TEXT NOT NULL,

            absolute_value REAL,
            rate_per_100k REAL,
            population_year INTEGER,

            source_id INTEGER,

            loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            quality_flag TEXT DEFAULT 'ok'
                CHECK (
                    quality_flag IN (
                        'ok',
                        'missing',
                        'outdated',
                        'estimated',
                        'needs_check'
                    )
                ),

            FOREIGN KEY (source_id)
                REFERENCES data_sources(source_id),

            UNIQUE (
                period_start,
                period_type,
                region_code,
                region_name,
                disease_group,
                indicator_name
            )
        )
    """)

    # Таблиця населення
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS population_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            region_code TEXT NOT NULL,
            region_name TEXT NOT NULL,

            population INTEGER NOT NULL,

            population_year INTEGER NOT NULL,

            is_outdated INTEGER DEFAULT 0
                CHECK (is_outdated IN (0,1)),

            source_id INTEGER,

            loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (source_id)
                REFERENCES data_sources(source_id),

            UNIQUE(region_code, population_year)
        )
    """)

    # Індекси monitoring_data
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_period
        ON monitoring_data(period_start)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_region
        ON monitoring_data(region_code)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_indicator
        ON monitoring_data(indicator_name)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_disease
        ON monitoring_data(disease_group)
    """)

    # Індекси population_data
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_population_region
        ON population_data(region_code)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_population_year
        ON population_data(population_year)
    """)

    conn.commit()
    conn.close()

    print("База даних успішно ініціалізована.")


if __name__ == "__main__":
    init_db()