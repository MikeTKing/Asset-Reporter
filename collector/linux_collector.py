"""
collector/linux_collector.py
Collects system health metrics on Linux using psutil + subprocess.
"""

import platform
import socket
import psutil
import subprocess
import datetime
from db.database import upsert_machine, insert_snapshot, insert_event


def get_uptime_hours():
    boot_time = psutil.boot_time()
    now = datetime.datetime.now().timestamp()
    return round((now - boot_time) / 3600, 2)


def get_antivirus_status():
    """Check for common Linux AV tools."""
    tools = ["clamav", "clamd", "rkhunter", "chkrootkit"]
    for tool in tools:
        try:
            result = subprocess.run(["which", tool], capture_output=True, text=True)
            if result.returncode == 0:
                return tool
        except Exception:
            continue
    return "None detected"


def get_critical_events(machine_id, lines=20):
    """Pull recent critical/error entries from journalctl or /var/log/syslog."""
    try:
        result = subprocess.run(
            ["journalctl", "-p", "err", "-n", str(lines), "--no-pager", "--output=short"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().splitlines():
                insert_event(machine_id, "ERROR", "journalctl", line[:300])
            return
    except FileNotFoundError:
        pass

    # fallback: /var/log/syslog
    try:
        result = subprocess.run(
            ["tail", f"-{lines}", "/var/log/syslog"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            for line in result.stdout.strip().splitlines():
                if any(k in line.lower() for k in ["error", "critical", "fail"]):
                    insert_event(machine_id, "ERROR", "syslog", line[:300])
    except Exception as e:
        print(f"  [!] Could not collect event logs: {e}")


def collect_linux(hostname_override=None):
    hostname = hostname_override or socket.gethostname()
    os_name = platform.system()
    os_version = platform.version()

    print(f"[+] Collecting from: {hostname} ({os_name} {os_version})")

    machine_id = upsert_machine(hostname, os_name, os_version)

    # CPU
    cpu_percent = psutil.cpu_percent(interval=1)

    # RAM
    ram = psutil.virtual_memory()
    ram_total_gb = round(ram.total / (1024 ** 3), 2)
    ram_used_gb = round(ram.used / (1024 ** 3), 2)
    ram_percent = ram.percent

    # Disk (root partition)
    disk = psutil.disk_usage("/")
    disk_total_gb = round(disk.total / (1024 ** 3), 2)
    disk_used_gb = round(disk.used / (1024 ** 3), 2)
    disk_percent = disk.percent

    uptime = get_uptime_hours()
    antivirus = get_antivirus_status()

    snapshot = {
        "cpu_percent": cpu_percent,
        "ram_total_gb": ram_total_gb,
        "ram_used_gb": ram_used_gb,
        "ram_percent": ram_percent,
        "disk_total_gb": disk_total_gb,
        "disk_used_gb": disk_used_gb,
        "disk_percent": disk_percent,
        "uptime_hours": uptime,
        "antivirus": antivirus,
    }

    insert_snapshot(machine_id, snapshot)
    get_critical_events(machine_id)

    print(f"    CPU:    {cpu_percent}%")
    print(f"    RAM:    {ram_used_gb}GB / {ram_total_gb}GB ({ram_percent}%)")
    print(f"    Disk:   {disk_used_gb}GB / {disk_total_gb}GB ({disk_percent}%)")
    print(f"    Uptime: {uptime} hours")
    print(f"    AV:     {antivirus}")
    print("[+] Snapshot saved.")
