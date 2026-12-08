
from deploylens.system import (
    collect_system_info,
    get_health_status,
)


def main():
    info = collect_system_info()

    print("\n========== DeployLens ==========")
    print("       SYSTEM HEALTH REPORT")
    print("================================")

    metrics = [
        ("CPU", "cpu_usage_percent"),
        ("Memory", "memory_usage_percent"),
        ("Disk", "disk_usage_percent"),
    ]

    for label, key in metrics:
        usage = info[key]
        status = get_health_status(usage)

        print(f"{label:15}: {usage:6.1f}% [{status}]")

    print("--------------------------------")
    print(f"Hostname        : {info['hostname']}")
    print(f"Operating System: {info['operating_system']}")
    print(f"OS Version      : {info['os_version']}")
    print(f"Total RAM       : {info['memory_total_gb']} GB")
    print(f"Total Disk      : {info['disk_total_gb']} GB")
    print("================================")


if __name__ == "__main__":
    main()
