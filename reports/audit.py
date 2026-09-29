"""
reports/audit.py
Runs SQL audit queries against the health_snapshots table and prints flagged results.
"""

from db.database import get_connection


AUDIT_QUERIES = {
    "disk": """
        SELECT
            m.hostname,
            s.collected_at,
            s.disk_used_gb,
            s.disk_total_gb,
            s.disk_percent
        FROM health_snapshots s
        JOIN machines m ON m.id = s.machine_id
        WHERE s.disk_percent >= :threshold
        ORDER BY s.disk_percent DESC
    """,

    "ram": """
        SELECT
            m.hostname,
            s.collected_at,
            s.ram_used_gb,
            s.ram_total_gb,
            s.ram_percent
        FROM health_snapshots s
        JOIN machines m ON m.id = s.machine_id
        WHERE s.ram_percent >= :threshold
        ORDER BY s.ram_percent DESC
    """,

    "cpu": """
        SELECT
            m.hostname,
            s.collected_at,
            s.cpu_percent
        FROM health_snapshots s
        JOIN machines m ON m.id = s.machine_id
        WHERE s.cpu_percent >= :threshold
        ORDER BY s.cpu_percent DESC
    """,
}

SUMMARY_QUERY = """
    SELECT
        m.hostname,
        m.os,
        s.collected_at,
        s.cpu_percent,
        s.ram_percent,
        s.disk_percent,
        s.uptime_hours,
        s.antivirus
    FROM health_snapshots s
    JOIN machines m ON m.id = s.machine_id
    -- get only the most recent snapshot per machine
    WHERE s.id IN (
        SELECT MAX(id) FROM health_snapshots GROUP BY machine_id
    )
    ORDER BY m.hostname
"""


def _print_table(rows, headers):
    if not rows:
        print("  No results.")
        return
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, val in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(val)))

    fmt = "  " + "  ".join(f"{{:<{w}}}" for w in col_widths)
    print(fmt.format(*headers))
    print("  " + "  ".join("-" * w for w in col_widths))
    for row in rows:
        print(fmt.format(*[str(v) for v in row]))


def run_audit(check="all", threshold=80):
    conn = get_connection()
    cursor = conn.cursor()

    checks = list(AUDIT_QUERIES.keys()) if check == "all" else [check]

    print(f"\n=== IT Asset Audit Report (threshold: {threshold}%) ===\n")

    for name in checks:
        print(f"[{name.upper()} > {threshold}%]")
        cursor.execute(AUDIT_QUERIES[name], {"threshold": threshold})
        rows = cursor.fetchall()
        headers = [desc[0] for desc in cursor.description]
        _print_table([tuple(r) for r in rows], headers)
        print()

    # Always print summary
    print("[SUMMARY — Latest snapshot per machine]")
    cursor.execute(SUMMARY_QUERY)
    rows = cursor.fetchall()
    headers = [desc[0] for desc in cursor.description]
    _print_table([tuple(r) for r in rows], headers)
    print()

    conn.close()
