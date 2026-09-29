# IT Asset & Audit Reporter

A lightweight IT asset monitoring tool built with **Python**, **SQL (SQLite)**, **Bash**, and **PowerShell**.

Collects system health metrics from Windows and Linux machines, stores them in a local database, and generates audit reports — flagging machines that exceed configurable thresholds for disk, RAM, or CPU usage.

> Built as a portfolio project demonstrating scripting, SQL, and cross-platform automation skills relevant to sysadmin and cloud engineering roles.

---

## Features

- **Cross-platform collection** — Windows (psutil + PowerShell) and Linux (psutil + Bash agent)
- **SQL storage** — SQLite schema with `machines`, `health_snapshots`, and `event_logs` tables
- **Audit reports** — Query flagged machines by disk/RAM/CPU threshold via CLI
- **Export** — Output reports as CSV or JSON
- **Scheduling** — Windows Task Scheduler (PowerShell) and Linux cron support
- **Unit tested** — pytest suite covering the DB layer

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Database | SQLite (via `sqlite3` stdlib) |
| System metrics | `psutil` |
| Windows automation | PowerShell subprocess calls |
| Linux agent | Bash (`/proc`, `df`, `journalctl`) |
| Testing | `pytest` |

---

## Project Structure

```
it-asset-reporter/
├── main.py                      # CLI entry point
├── requirements.txt
├── assets.db                    # SQLite DB (generated on first run)
│
├── db/
│   └── database.py              # Schema, connection, insert helpers
│
├── collector/
│   ├── windows_collector.py     # Windows metrics via psutil + PowerShell
│   └── linux_collector.py       # Linux metrics via psutil + subprocess
│
├── reports/
│   ├── audit.py                 # SQL audit queries + CLI table output
│   └── export.py                # CSV / JSON export
│
├── scripts/
│   ├── collect_agent.sh         # Standalone Bash collector (outputs JSON)
│   └── schedule_task.ps1        # Register Windows Scheduled Task
│
└── tests/
    └── test_database.py         # pytest unit tests for DB layer
```

---

## Setup

```bash
git clone https://github.com/MikeTKing/it-asset-reporter
cd it-asset-reporter
pip install -r requirements.txt
python main.py init
```

---

## Usage

### Collect health data from the current machine
```bash
python main.py collect
```

### Run an audit (flag machines above 80% disk/RAM/CPU)
```bash
python main.py audit --check all --threshold 80
```

### Run a specific check
```bash
python main.py audit --check disk --threshold 90
```

### Export to CSV
```bash
python main.py export --format csv --output health_report
```

### Export to JSON (filtered by hostname)
```bash
python main.py export --format json --output desktop-01 --host DESKTOP-01
```

---

## Scheduling

### Linux (cron — every 6 hours)
```bash
crontab -e
# Add:
0 */6 * * * /usr/bin/python3 /opt/it-asset-reporter/main.py collect >> /var/log/asset-reporter.log 2>&1
```

### Windows (PowerShell — run as Administrator)
```powershell
.\scripts\schedule_task.ps1
```

---

## SQL Schema

```sql
CREATE TABLE machines (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    hostname    TEXT NOT NULL,
    os          TEXT,
    os_version  TEXT,
    first_seen  TEXT DEFAULT (datetime('now')),
    last_seen   TEXT DEFAULT (datetime('now'))
);

CREATE TABLE health_snapshots (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id      INTEGER NOT NULL,
    collected_at    TEXT DEFAULT (datetime('now')),
    cpu_percent     REAL,
    ram_total_gb    REAL,
    ram_used_gb     REAL,
    ram_percent     REAL,
    disk_total_gb   REAL,
    disk_used_gb    REAL,
    disk_percent    REAL,
    uptime_hours    REAL,
    antivirus       TEXT,
    FOREIGN KEY (machine_id) REFERENCES machines(id)
);

CREATE TABLE event_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id  INTEGER NOT NULL,
    logged_at   TEXT DEFAULT (datetime('now')),
    level       TEXT,
    source      TEXT,
    message     TEXT,
    FOREIGN KEY (machine_id) REFERENCES machines(id)
);
```

---

## Running Tests

```bash
python -m pytest tests/ -v
```

---

## Sample Audit Output

```
=== IT Asset Audit Report (threshold: 80%) ===

[DISK > 80%]
  hostname       collected_at          disk_used_gb  disk_total_gb  disk_percent
  -------------  --------------------  ------------  -------------  ------------
  DESKTOP-MK01   2025-06-01 14:32:00   198.4         256.0          77.5

[SUMMARY — Latest snapshot per machine]
  hostname       os       collected_at          cpu_percent  ram_percent  disk_percent  uptime_hours
  -------------  -------  --------------------  -----------  -----------  ------------  ------------
  DESKTOP-MK01   Windows  2025-06-01 14:32:00   12.4         61.0         77.5          48.5
  ubuntu-lab     Linux    2025-06-01 14:30:00   3.1          44.2         55.0          120.0
```

---

## Skills Demonstrated

- Python CLI development (`argparse`, modules, packages)
- SQL schema design, JOINs, subqueries, aggregates
- Cross-platform scripting (Windows PowerShell + Linux Bash)
- psutil for system metrics
- SQLite via Python stdlib (no ORM)
- Automated scheduling (cron + Task Scheduler)
- Unit testing with pytest
- Clean project structure and documentation

---

## Author

**Michael King** — IT Support Intern | A.A.S. Information Technology, Gwinnett Technical College  
[LinkedIn](https://linkedin.com/in/michael-king-724247366) · [GitHub](https://github.com/MikeTKing)
