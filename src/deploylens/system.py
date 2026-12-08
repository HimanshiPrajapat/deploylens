
import platform
import socket
from pathlib import Path

import psutil


def collect_system_info():
    """Collect basic system health information."""

    memory = psutil.virtual_memory()

    disk_path = Path.home().anchor or "/"
    disk = psutil.disk_usage(disk_path)

    cpu_usage = psutil.cpu_percent(interval=0.2)

    return {
        "hostname": socket.gethostname(),
        "operating_system": platform.system(),
        "os_version": platform.release(),
        "cpu_usage_percent": cpu_usage,
        "memory_usage_percent": memory.percent,
        "memory_total_gb": round(memory.total / (1024 ** 3), 2),
        "disk_usage_percent": disk.percent,
        "disk_total_gb": round(disk.total / (1024 ** 3), 2),
    }


def get_health_status(usage_percent):
    """Classify resource utilization."""

    if usage_percent >= 90:
        return "CRITICAL"

    elif usage_percent >= 70:
        return "WARNING"

    return "HEALTHY"

