import sqlite3
from datetime import datetime


def init_sources(db_name="hiv_monitor.db"):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    sources = [
        ("ЦГЗ", "http://phc.org.ua/kontrol-zakhvoryuvan/vil/statistika-z-vil",
         "Офіційна статистика ВІЛ/СНІД від Центру громадського здоров'я", "2026-05-01", "Excel/PDF"),
        ("data.gov.ua", "https://data.gov.ua", "Портал відкритих даних України", None, "CSV/Excel"),
        ("UNAIDS", "https://aidsinfo.unaids.org", "Глобальна база UNAIDS", "2025-12-01", "Excel/API"),
        ("НСЗУ", "https://nszu.gov.ua", "Національна служба здоров'я України", None, "Звіти"),
        ("WHO", "https://www.who.int/data/gho", "Global Health Observatory", None, "API/CSV"),
    ]

    for name, url, desc, updated, fmt in sources:
        cursor.execute('''
                       INSERT
                       OR IGNORE INTO data_sources (name, url, description, last_updated, format)
        VALUES (?, ?, ?, ?, ?)
                       ''', (name, url, desc, updated, fmt))

    conn.commit()
    conn.close()
    print("Джерела даних ініціалізовано.")


if __name__ == "__main__":
    init_sources()