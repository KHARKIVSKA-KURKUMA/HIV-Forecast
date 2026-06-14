import sqlite3

conn = sqlite3.connect("../bd/hiv_monitor.db")
cur = conn.cursor()

cur.execute("""DELETE FROM monitoring_data
WHERE source_id = 2;""")

conn.commit()
conn.close()

print("OK: monitoring_data очищено")