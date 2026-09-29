#!/usr/bin/env python3
"""
IT Asset & Audit Reporter
CLI entry point
"""

import argparse
import sys
from db.database import init_db
from collector.windows_collector import collect_windows
from collector.linux_collector import collect_linux
from reports.audit import run_audit
from reports.export import export_report
import platform


def main():
    parser = argparse.ArgumentParser(
        prog="asset-reporter",
        description="IT Asset & Audit Reporter — collect, store, and report on machine health"
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # --- collect ---
    collect_parser = subparsers.add_parser("collect", help="Collect health data from this machine")
    collect_parser.add_argument("--host", default=None, help="Override hostname label")

    # --- audit ---
    audit_parser = subparsers.add_parser("audit", help="Run audit queries against stored data")
    audit_parser.add_argument(
        "--check",
        choices=["disk", "ram", "cpu", "all"],
        default="all",
        help="Which health metric to audit"
    )
    audit_parser.add_argument("--threshold", type=int, default=80,
                               help="Usage %% threshold to flag (default: 80)")

    # --- export ---
    export_parser = subparsers.add_parser("export", help="Export report to CSV or JSON")
    export_parser.add_argument("--format", choices=["csv", "json"], default="csv")
    export_parser.add_argument("--output", default="report", help="Output filename (no extension)")
    export_parser.add_argument("--host", default=None, help="Filter by hostname")

    # --- init ---
    subparsers.add_parser("init", help="Initialize the SQLite database")

    args = parser.parse_args()

    if args.command == "init":
        init_db()
        print("[+] Database initialized.")

    elif args.command == "collect":
        init_db()
        os_type = platform.system()
        if os_type == "Windows":
            collect_windows(hostname_override=args.host)
        elif os_type == "Linux":
            collect_linux(hostname_override=args.host)
        else:
            print(f"[!] Unsupported OS: {os_type}")
            sys.exit(1)

    elif args.command == "audit":
        run_audit(check=args.check, threshold=args.threshold)

    elif args.command == "export":
        export_report(fmt=args.format, output=args.output, host_filter=args.host)


if __name__ == "__main__":
    main()
