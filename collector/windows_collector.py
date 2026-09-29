"""
collector/windows_collector.py
Collects system health metrics on Windows using psutil.
"""

import platform
import socket
import psutil
import datetime
from db.database import upsert_machine, insert_snapshot, insert_event


def get_uptime_hours():
    boot_time = psutil.boot_time()
    now = datetime.datetime.now().timestamp()
    return round((now - boot_time) / 3600, 2)


def get_antivirus_status():
    """
    Attempts to detect antivirus via WMI (Windows only).
    Returns a string like 'Windows Defender' or 'Unknown'.
    """
    try:
        import subprocess
        result = subprocess.run(
            ["powershell", "-Command",
             "Get-MpComputerStatus | Select-Object -ExpandProperty AMProductVersion"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0 and result.stdout.strip():
            return f"Windows Defender ({result.stdout.strip()})"
        return "Unknown"
    except Exception:
        return "Unknown"


def get_critical_events(machine_id, limit=5):
    """Pull recent critical/error events from Windows Event Log via PowerShell."""
    try:
        import subprocess
        cmd = (
            "Get-EventLog -LogName System -EntryType Error,Warning "
            f"-Newest {limit} | Select-Object EntryType,Source,Message | "
            "ConvertTo-Csv -NoTypeInformation"
        )
        result = subprocess.run(
            ["powershell", "-Command", cmd],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode != 0 or not result.stdout.strip():
            return

        lines = result.stdout.strip().splitlines()
        for line in lines[1:]:  # skip header
            parts = line.strip('"').split('","')
            if len(parts) >= 3:
                level, source, message = parts[0], parts[1], parts[2][:300]
                insert_event(machine_id, level, source, message)
    except Exception as e:
        print(f"  [!] Could not collect event logs: {e}")


def collect_windows(hostname_override=None):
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

    # Disk (C: drive)
    disk = psutil.disk_usage("C:\\")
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
