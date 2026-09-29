"""
reports/export.py
Exports health snapshot data to CSV or JSON.
"""

import csv
import json
from db.database import get_connection


EXPORT_QUERY = """
    SELECT
        m.hostname,
        m.os,
        m.os_version,
        s.collected_at,
        s.cpu_percent,
        s.ram_total_gb,
        s.ram_used_gb,
        s.ram_percent,
        s.disk_total_gb,
        s.disk_used_gb,
        s.disk_percent,
        s.uptime_hours,
        s.antivirus
    FROM health_snapshots s
    JOIN machines m ON m.id = s.machine_id
    {where_clause}
    ORDER BY s.collected_at DESC
"""


def export_report(fmt="csv", output="report", host_filter=None):
    conn = get_connection()
    cursor = conn.cursor()

    if host_filter:
        where = "WHERE m.hostname = ?"
        cursor.execute(EXPORT_QUERY.format(where_clause=where), (host_filter,))
    else:
        cursor.execute(EXPORT_QUERY.format(where_clause=""))

    rows = cursor.fetchall()
    headers = [desc[0] for desc in cursor.description]
    conn.close()

    filename = f"{output}.{fmt}"

    if fmt == "csv":
        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows([tuple(r) for r in rows])
        print(f"[+] Exported {len(rows)} rows to {filename}")

    elif fmt == "json":
        data = [dict(zip(headers, tuple(r))) for r in rows]
        with open(filename, "w") as f:
            json.dump(data, f, indent=2)
        print(f"[+] Exported {len(rows)} records to {filename}")
