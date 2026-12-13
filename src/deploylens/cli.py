
import argparse

from deploylens.system import (
    collect_system_info,
    get_health_status,
)
from deploylens.network import check_tcp_port
from deploylens.services import check_systemd_service
from deploylens.permissions import check_file_permissions
from deploylens.logs import analyze_log_file


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="DeployLens - System and Application Diagnostics"
    )

    parser.add_argument(
        "--log-file",
        help="Path to the application log file to analyze",
    )

    args = parser.parse_args(argv)

    info = collect_system_info()

    print("\n========== DeployLens ==========")
    print("       SYSTEM HEALTH REPORT")
    print("================================")

    # 1. System diagnostics
    print("\n[ SYSTEM DIAGNOSTICS ]")

    metrics = [
        ("CPU", "cpu_usage_percent"),
        ("Memory", "memory_usage_percent"),
        ("Disk", "disk_usage_percent"),
    ]

    for label, key in metrics:
        usage = info[key]
        status = get_health_status(usage)
        print(f"{label:15}: {usage:6.1f}% [{status}]")

    # 2. Network diagnostics
    print("\n[ NETWORK DIAGNOSTICS ]")

    network_checks = [
        ("Application", "127.0.0.1", 5000),
        ("PostgreSQL", "127.0.0.1", 5432),
        ("Redis", "127.0.0.1", 6379),
    ]

    for name, host, port in network_checks:
        reachable = check_tcp_port(host, port)
        status = "REACHABLE" if reachable else "UNREACHABLE"
        print(f"{name:15}: {host}:{port} [{status}]")

    # 3. systemd service diagnostics
    print("\n[ SERVICE DIAGNOSTICS ]")

    service_checks = [
        "nginx",
        "sshd",
        "postgresql",
    ]

    for service_name in service_checks:
        result = check_systemd_service(service_name)
        print(
            f"{service_name:15}: "
            f"[{result['state'].upper()}]"
        )

    # 4. System information
    print("\n[ SYSTEM INFORMATION ]")
    print(f"Hostname        : {info['hostname']}")
    print(f"Operating System: {info['operating_system']}")
    print(f"OS Version      : {info['os_version']}")
    print(f"Total RAM       : {info['memory_total_gb']} GB")
    print(f"Total Disk      : {info['disk_total_gb']} GB")

    print("\n================================")

    # 5. File permissions diagnostics
    print("\n[ FILE PERMISSIONS DIAGNOSTICS ]")

    files_to_check = [
        "README.md",
        "requirements.txt",
        "src/deploylens/cli.py",
    ]

    for file_path in files_to_check:
        result = check_file_permissions(file_path)

        print(f"\nFile: {file_path}")
        print(f"  Exists     : {result['exists']}")
        print(f"  Mode       : {result['mode'] or 'N/A'}")
        print(f"  Readable   : {result['readable']}")
        print(f"  Writable   : {result['writable']}")
        print(f"  Executable : {result['executable']}")

    # 6. Application log analysis
    print("\n[ APPLICATION LOG ANALYSIS ]")

    if args.log_file:
        result = analyze_log_file(args.log_file)

        print(f"Log File       : {result['path']}")
        print(f"File Exists    : {result['exists']}")
        print(f"Total Lines    : {result['total_lines']}")
        print(f"Critical Errors: {result['critical_count']}")
        print(f"Errors         : {result['error_count']}")
        print(f"Warnings       : {result['warning_count']}")

        print("\nRecent Log Entries:")

        if result["recent_entries"]:
            for entry in result["recent_entries"]:
                print(f"  {entry}")
        else:
            print("  No matching log entries found.")

        print(f"\nLog Health     : [{result['status']}]")
        print(f"Message        : {result['message']}")

    else:
        print("Log analysis skipped.")
        print("Use --log-file <path> to analyze an application log.")

    print("\n================================")


if __name__ == "__main__":
    main()
