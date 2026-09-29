"""
db/database.py
Handles SQLite connection, schema creation, and insert helpers.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "assets.db")


def get_connection():
    """Return a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # allows dict-like row access
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS machines (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            hostname    TEXT NOT NULL,
            os          TEXT,
            os_version  TEXT,
            first_seen  TEXT DEFAULT (datetime('now')),
            last_seen   TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS health_snapshots (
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

        CREATE TABLE IF NOT EXISTS event_logs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            machine_id  INTEGER NOT NULL,
            logged_at   TEXT DEFAULT (datetime('now')),
            level       TEXT,
            source      TEXT,
            message     TEXT,
            FOREIGN KEY (machine_id) REFERENCES machines(id)
        );
    """)

    conn.commit()
    conn.close()


def upsert_machine(hostname, os_name, os_version):
    """
    Insert a new machine or update last_seen if it already exists.
    Returns the machine's id.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM machines WHERE hostname = ?", (hostname,))
    row = cursor.fetchone()

    if row:
        cursor.execute(
            "UPDATE machines SET last_seen = datetime('now'), os = ?, os_version = ? WHERE id = ?",
            (os_name, os_version, row["id"])
        )
        machine_id = row["id"]
    else:
        cursor.execute(
            "INSERT INTO machines (hostname, os, os_version) VALUES (?, ?, ?)",
            (hostname, os_name, os_version)
        )
        machine_id = cursor.lastrowid

    conn.commit()
    conn.close()
    return machine_id


def insert_snapshot(machine_id, data: dict):
    """Insert a health snapshot row."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO health_snapshots
            (machine_id, cpu_percent, ram_total_gb, ram_used_gb, ram_percent,
             disk_total_gb, disk_used_gb, disk_percent, uptime_hours, antivirus)
        VALUES
            (:machine_id, :cpu_percent, :ram_total_gb, :ram_used_gb, :ram_percent,
             :disk_total_gb, :disk_used_gb, :disk_percent, :uptime_hours, :antivirus)
    """, {**data, "machine_id": machine_id})

    conn.commit()
    conn.close()


def insert_event(machine_id, level, source, message):
    """Insert a single event log entry."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO event_logs (machine_id, level, source, message)
        VALUES (?, ?, ?, ?)
    """, (machine_id, level, source, message))

    conn.commit()
    conn.close()
