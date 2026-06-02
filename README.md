# Asset-Reporter
<div align="center">

```
██╗████████╗     █████╗ ███████╗███████╗███████╗████████╗
██║╚══██╔══╝    ██╔══██╗██╔════╝██╔════╝██╔════╝╚══██╔══╝
██║   ██║       ███████║███████╗███████╗█████╗     ██║   
██║   ██║       ██╔══██║╚════██║╚════██║██╔══╝     ██║   
██║   ██║       ██║  ██║███████║███████║███████╗   ██║   
╚═╝   ╚═╝       ╚═╝  ╚═╝╚══════╝╚══════╝╚══════╝   ╚═╝   
    R E P O R T E R
```

**IT Asset & Audit Reporter** — cross-platform health monitoring CLI

![Python](https://img.shields.io/badge/Python-3.10+-00e676?style=flat-square&labelColor=0d1117&color=00e676)
![SQLite](https://img.shields.io/badge/SQLite-stdlib-40c4ff?style=flat-square&labelColor=0d1117&color=40c4ff)
![PowerShell](https://img.shields.io/badge/PowerShell-Windows-ffb300?style=flat-square&labelColor=0d1117&color=ffb300)
![Bash](https://img.shields.io/badge/Bash-Linux-8b949e?style=flat-square&labelColor=0d1117&color=8b949e)
![Tests](https://img.shields.io/badge/pytest-5%2F5%20passing-00e676?style=flat-square&labelColor=0d1117&color=00e676)

</div>

---

A CLI tool that collects system health metrics from Windows and Linux machines, stores snapshots in a local SQLite database, and generates audit reports — flagging machines that exceed configurable thresholds for disk, RAM, or CPU usage.

> Built as a portfolio project demonstrating Python scripting, SQL design, and cross-platform automation relevant to sysadmin and cloud engineering roles.

---

## Setup

```powershell
git clone https://github.com/MikeTKing/it-asset-reporter
cd it-asset-reporter
pip install -r requirements.txt
python main.py init
# [+] Database initialized.
```

---

## Usage

```powershell
# Collect health snapshot from this machine
python main.py collect

# [+] Collecting from: DESKTOP-2SS92RT (Windows 10.0.26200)
#     CPU:    53.1%
#     RAM:    13.66GB / 15.92GB (85.8%)
#     Disk:   403.59GB / 464.21GB (86.9%)
#     Uptime: 6.62 hours
#     AV:     Windows Defender (4.18.26050.15)
# [+] Snapshot saved.

# Audit all metrics above 80% threshold
python main.py audit --check all --threshold 80

# Audit a single metric
python main.py audit --check disk --threshold 90

# Export to CSV
python main.py export --format csv --output health_report

# Export to JSON filtered by hostname
python main.py export --format json --output desktop-01 --host DESKTOP-01
```

```bash
# Linux — schedule via cron (every 6 hours)
crontab -e
# Add: 0 */6 * * * python3 /opt/it-asset-reporter/main.py collect
```

```powershell
# Windows — register scheduled task (run as Administrator)
.\scripts\schedule_task.ps1
```

---

## Sample Audit Output

```
=== IT Asset Audit Report (threshold: 80%) ===

[DISK > 80%]
  hostname         collected_at          disk_used_gb  disk_total_gb  disk_percent
  ---------------  --------------------  ------------  -------------  ------------
  DESKTOP-2SS92RT  2026-06-02 19:01:20   403.59        464.21         86.9

[RAM > 80%]
  hostname         collected_at          ram_used_gb  ram_total_gb  ram_percent
  ---------------  --------------------  -----------  ------------  -----------
  DESKTOP-2SS92RT  2026-06-02 19:01:20   13.66        15.92         85.8

[CPU > 80%]
  No results.

[SUMMARY — Latest snapshot per machine]
  hostname         os       collected_at          cpu_percent  ram_percent  disk_percent  uptime_hours  antivirus
  ---------------  -------  --------------------  -----------  -----------  ------------  ------------  --------------------------------
  DESKTOP-Example  Windows  2026-06-02 19:01:20   53.1         85.8         86.9          6.62          Windows Defender (4.18.26050.15)
```

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Language | Python 3.10+ | CLI, modules, argparse |
| Metrics | psutil | CPU, RAM, disk, uptime |
| Database | SQLite (stdlib) | Schema, JOINs, subqueries |
| Windows | PowerShell subprocess | Event logs, AV status |
| Linux | Bash + /proc | journalctl, syslog, df |
| Scheduling | cron / Task Scheduler | Automated collection |
| Testing | pytest | 5 passing unit tests |
| Export | csv / json (stdlib) | Report output |

---

## Project Structure

```
it-asset-reporter/
├── main.py                       # CLI entry point (argparse subcommands)
├── requirements.txt
│
├── db/
│   └── database.py               # Schema, connection, upsert/insert helpers
│
├── collector/
│   ├── windows_collector.py      # psutil + PowerShell subprocess calls
│   └── linux_collector.py        # psutil + journalctl/syslog parsing
│
├── reports/
│   ├── audit.py                  # SQL JOIN, GROUP BY, threshold queries
│   └── export.py                 # CSV + JSON export
│
├── scripts/
│   ├── collect_agent.sh          # Pure Bash collector — outputs JSON
│   └── schedule_task.ps1         # Windows Scheduled Task registration
│
└── tests/
    └── test_database.py          # pytest — 5 passing unit tests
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
    level       TEXT,  -- ERROR · WARNING · INFO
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

```
tests/test_database.py::test_init_creates_tables          PASSED
tests/test_database.py::test_upsert_machine_inserts       PASSED
tests/test_database.py::test_upsert_machine_is_idempotent PASSED
tests/test_database.py::test_insert_snapshot              PASSED
tests/test_database.py::test_multiple_snapshots_per_machine PASSED

5 passed in 0.12s
```

---

## Skills Demonstrated

- Python CLI development (`argparse`, packages, modules)
- SQL schema design, `JOIN`, subqueries, `GROUP BY`, aggregates
- Cross-platform scripting (Windows PowerShell + Linux Bash)
- `psutil` for live system metrics
- SQLite via Python stdlib — no ORM
- Automated scheduling (cron + Task Scheduler)
- Unit testing with pytest
- Clean project structure and documentation

---

<div align="center">

**Michael King** · IT Support Intern · A.A.S. Information Technology, Gwinnett Technical College

[github.com/MikeTKing](https://github.com/MikeTKing) · [linkedin.com/in/michael-king-724247366](https://linkedin.com/in/michael-king-724247366)

</div>
