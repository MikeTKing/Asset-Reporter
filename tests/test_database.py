"""
tests/test_database.py
Basic unit tests for the database layer.
Run with: python -m pytest tests/
"""

import os
import sys
import pytest
import sqlite3

# Allow imports from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Point DB at a temp file during tests
TEST_DB = "/tmp/test_assets.db"
import db.database as db_module
db_module.DB_PATH = TEST_DB


from db.database import init_db, upsert_machine, insert_snapshot, get_connection


@pytest.fixture(autouse=True)
def fresh_db():
    """Wipe and re-init the test DB before each test."""
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    init_db()
    yield
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


def test_init_creates_tables():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row["name"] for row in cursor.fetchall()}
    conn.close()
    assert "machines" in tables
    assert "health_snapshots" in tables
    assert "event_logs" in tables


def test_upsert_machine_inserts():
    machine_id = upsert_machine("test-host", "Linux", "5.15.0")
    assert machine_id is not None
    assert isinstance(machine_id, int)


def test_upsert_machine_is_idempotent():
    id1 = upsert_machine("host-a", "Windows", "10.0")
    id2 = upsert_machine("host-a", "Windows", "10.0")
    assert id1 == id2

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as cnt FROM machines WHERE hostname='host-a'")
    count = cursor.fetchone()["cnt"]
    conn.close()
    assert count == 1


def test_insert_snapshot():
    machine_id = upsert_machine("snap-host", "Linux", "5.15.0")
    snapshot = {
        "cpu_percent": 45.2,
        "ram_total_gb": 16.0,
        "ram_used_gb": 8.5,
        "ram_percent": 53.1,
        "disk_total_gb": 256.0,
        "disk_used_gb": 100.0,
        "disk_percent": 39.0,
        "uptime_hours": 72.5,
        "antivirus": "clamav",
    }
    insert_snapshot(machine_id, snapshot)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM health_snapshots WHERE machine_id=?", (machine_id,))
    row = cursor.fetchone()
    conn.close()

    assert row is not None
    assert row["cpu_percent"] == 45.2
    assert row["disk_percent"] == 39.0
    assert row["antivirus"] == "clamav"


def test_multiple_snapshots_per_machine():
    machine_id = upsert_machine("multi-host", "Linux", "5.15.0")
    for i in range(3):
        insert_snapshot(machine_id, {
            "cpu_percent": 10.0 * (i + 1),
            "ram_total_gb": 8.0, "ram_used_gb": 2.0, "ram_percent": 25.0,
            "disk_total_gb": 100.0, "disk_used_gb": 50.0, "disk_percent": 50.0,
            "uptime_hours": float(i), "antivirus": "None",
        })

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as cnt FROM health_snapshots WHERE machine_id=?", (machine_id,))
    count = cursor.fetchone()["cnt"]
    conn.close()
    assert count == 3
