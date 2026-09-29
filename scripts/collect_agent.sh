#!/usr/bin/env bash
# scripts/collect_agent.sh
# Lightweight Linux health collector.
# Outputs a single JSON line that can be piped into the Python tool
# or logged for later ingestion.
#
# Usage:
#   ./scripts/collect_agent.sh
#   ./scripts/collect_agent.sh | python3 main.py collect --stdin  (future feature)
#
# Cron example (every 6 hours):
#   0 */6 * * * /opt/it-asset-reporter/scripts/collect_agent.sh >> /var/log/asset-reporter.log 2>&1

set -euo pipefail

HOSTNAME=$(hostname -f)
OS=$(uname -s)
OS_VERSION=$(uname -r)
COLLECTED_AT=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

# --- CPU (1-second sample) ---
CPU_PERCENT=$(top -bn1 | grep "Cpu(s)" | awk '{print $2 + $4}')

# --- RAM ---
RAM_TOTAL_KB=$(grep MemTotal /proc/meminfo | awk '{print $2}')
RAM_AVAIL_KB=$(grep MemAvailable /proc/meminfo | awk '{print $2}')
RAM_USED_KB=$(( RAM_TOTAL_KB - RAM_AVAIL_KB ))
RAM_TOTAL_GB=$(awk "BEGIN {printf \"%.2f\", $RAM_TOTAL_KB/1048576}")
RAM_USED_GB=$(awk "BEGIN {printf \"%.2f\", $RAM_USED_KB/1048576}")
RAM_PERCENT=$(awk "BEGIN {printf \"%.1f\", ($RAM_USED_KB/$RAM_TOTAL_KB)*100}")

# --- Disk (root partition) ---
DISK_INFO=$(df -BG / | tail -1)
DISK_TOTAL_GB=$(echo "$DISK_INFO" | awk '{gsub("G",""); print $2}')
DISK_USED_GB=$(echo "$DISK_INFO"  | awk '{gsub("G",""); print $3}')
DISK_PERCENT=$(echo "$DISK_INFO"  | awk '{gsub("%",""); print $5}')

# --- Uptime ---
UPTIME_SECS=$(awk '{print int($1)}' /proc/uptime)
UPTIME_HOURS=$(awk "BEGIN {printf \"%.2f\", $UPTIME_SECS/3600}")

# --- Antivirus ---
AV="None detected"
for tool in clamd clamav rkhunter chkrootkit; do
    if command -v "$tool" &>/dev/null; then
        AV="$tool"
        break
    fi
done

# --- Output JSON ---
cat <<EOF
{
  "hostname":     "$HOSTNAME",
  "os":           "$OS",
  "os_version":   "$OS_VERSION",
  "collected_at": "$COLLECTED_AT",
  "cpu_percent":  $CPU_PERCENT,
  "ram_total_gb": $RAM_TOTAL_GB,
  "ram_used_gb":  $RAM_USED_GB,
  "ram_percent":  $RAM_PERCENT,
  "disk_total_gb": $DISK_TOTAL_GB,
  "disk_used_gb":  $DISK_USED_GB,
  "disk_percent":  $DISK_PERCENT,
  "uptime_hours":  $UPTIME_HOURS,
  "antivirus":    "$AV"
}
EOF

echo "[agent] Collection complete for $HOSTNAME at $COLLECTED_AT" >&2
