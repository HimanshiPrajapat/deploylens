"""Command-line interface for DeployLens diagnostics."""

import argparse
from datetime import datetime, timezone

from deploylens.logs import analyze_log_file
from deploylens.network import check_tcp_port
from deploylens.permissions import check_file_permissions
from deploylens.reports import write_html_report, write_json_report
from deploylens.services import check_systemd_service
from deploylens.system import collect_system_info, get_health_status


NETWORK_CHECKS = [
    ("Application", "127.0.0.1", 5000),
    ("PostgreSQL", "127.0.0.1", 5432),
    ("Redis", "127.0.0.1", 6379),
]

SERVICE_CHECKS = ["nginx", "sshd", "postgresql"]
PERMISSION_CHECKS = [
    "README.md",
    "requirements.txt",
    "src/deploylens/cli.py",
]


def _overall_status(system, network, services, permissions, application_logs):
    """Summarize findings without treating unsupported checks as failures."""
    metric_statuses = [
        metric["status"] for metric in system["metrics"].values()
    ]

    if "CRITICAL" in metric_statuses:
        return "CRITICAL"
    if application_logs and application_logs["status"] == "CRITICAL":
        return "CRITICAL"
    if any(not item["exists"] or not item["readable"] for item in permissions):
        return "CRITICAL"

    if "WARNING" in metric_statuses:
        return "WARNING"
    if application_logs and application_logs["status"] == "WARNING":
        return "WARNING"
    if any(not item["reachable"] for item in network):
        return "WARNING"

    neutral_service_states = {"active", "unsupported", "unavailable"}
    if any(item["state"].lower() not in neutral_service_states for item in services):
        return "WARNING"

    return "HEALTHY"


def build_diagnostic_report(log_file=None):
    """Run all diagnostics and return a JSON-serializable report dictionary."""
    info = collect_system_info()

    system = {
        "hostname": info["hostname"],
        "operating_system": info["operating_system"],
        "os_version": info["os_version"],
        "memory_total_gb": info["memory_total_gb"],
        "disk_total_gb": info["disk_total_gb"],
        "metrics": {
            "cpu_usage_percent": {
                "value": info["cpu_usage_percent"],
                "status": get_health_status(info["cpu_usage_percent"]),
            },
            "memory_usage_percent": {
                "value": info["memory_usage_percent"],
                "status": get_health_status(info["memory_usage_percent"]),
            },
            "disk_usage_percent": {
                "value": info["disk_usage_percent"],
                "status": get_health_status(info["disk_usage_percent"]),
            },
        },
    }

    network = []
    for name, host, port in NETWORK_CHECKS:
        reachable = check_tcp_port(host, port)
        network.append({
            "name": name,
            "host": host,
            "port": port,
            "reachable": reachable,
            "status": "REACHABLE" if reachable else "UNREACHABLE",
        })

    services = [
        check_systemd_service(service_name)
        for service_name in SERVICE_CHECKS
    ]
    permissions = [
        check_file_permissions(file_path)
        for file_path in PERMISSION_CHECKS
    ]
    application_logs = analyze_log_file(log_file) if log_file else None

    report = {
        "metadata": {
            "report_version": "1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
        },
        "overall_status": None,
        "system": system,
        "network": network,
        "services": services,
        "permissions": permissions,
        "application_logs": application_logs,
    }

    report["overall_status"] = _overall_status(
        system,
        network,
        services,
        permissions,
        application_logs,
    )
    return report


def print_diagnostic_report(report):
    """Print the collected diagnostic report in a readable terminal format."""
    system = report["system"]

    print("\n========== DeployLens ==========")
    print("       SYSTEM HEALTH REPORT")
    print("================================")

    print("\n[ SYSTEM DIAGNOSTICS ]")
    metric_labels = {
        "cpu_usage_percent": "CPU",
        "memory_usage_percent": "Memory",
        "disk_usage_percent": "Disk",
    }
    for key, label in metric_labels.items():
        metric = system["metrics"][key]
        print(f"{label:15}: {metric['value']:6.1f}% [{metric['status']}]")

    print("\n[ NETWORK DIAGNOSTICS ]")
    for item in report["network"]:
        print(
            f"{item['name']:15}: {item['host']}:{item['port']} "
            f"[{item['status']}]"
        )

    print("\n[ SERVICE DIAGNOSTICS ]")
    for item in report["services"]:
        print(f"{item['service']:15}: [{item['state'].upper()}]")

    print("\n[ SYSTEM INFORMATION ]")
    print(f"Hostname        : {system['hostname']}")
    print(f"Operating System: {system['operating_system']}")
    print(f"OS Version      : {system['os_version']}")
    print(f"Total RAM       : {system['memory_total_gb']} GB")
    print(f"Total Disk      : {system['disk_total_gb']} GB")

    print("\n[ FILE PERMISSIONS DIAGNOSTICS ]")
    for item in report["permissions"]:
        print(f"\nFile: {item['path']}")
        print(f"  Exists     : {item['exists']}")
        print(f"  Mode       : {item['mode'] or 'N/A'}")
        print(f"  Readable   : {item['readable']}")
        print(f"  Writable   : {item['writable']}")
        print(f"  Executable : {item['executable']}")

    print("\n[ APPLICATION LOG ANALYSIS ]")
    logs = report["application_logs"]
    if logs is None:
        print("Log analysis skipped.")
        print("Use --log-file <path> to analyze an application log.")
    else:
        print(f"Log File       : {logs['path']}")
        print(f"File Exists    : {logs['exists']}")
        print(f"Total Lines    : {logs['total_lines']}")
        print(f"Critical Errors: {logs['critical_count']}")
        print(f"Errors         : {logs['error_count']}")
        print(f"Warnings       : {logs['warning_count']}")
        print("\nRecent Log Entries:")
        if logs["recent_entries"]:
            for entry in logs["recent_entries"]:
                print(f"  {entry}")
        else:
            print("  No matching log entries found.")
        print(f"\nLog Health     : [{logs['status']}]")
        print(f"Message        : {logs['message']}")

    print(f"\nOverall Status : [{report['overall_status']}]")
    print("================================")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="DeployLens - System and Application Diagnostics"
    )
    parser.add_argument(
        "--log-file",
        help="Path to the application log file to analyze",
    )
    parser.add_argument(
        "--json-report",
        metavar="PATH",
        help="Write the diagnostic report to a JSON file",
    )
    parser.add_argument(
        "--html-report",
        metavar="PATH",
        help="Write the diagnostic report to a standalone HTML file",
    )
    args = parser.parse_args(argv)

    report = build_diagnostic_report(log_file=args.log_file)
    print_diagnostic_report(report)

    if args.json_report:
        try:
            output_path = write_json_report(report, args.json_report)
        except (OSError, TypeError, ValueError) as error:
            print(f"\nFailed to write JSON report: {error}")
            return 1
        print(f"\nJSON report saved to: {output_path}")

    if args.html_report:
        try:
            output_path = write_html_report(report, args.html_report)
        except (OSError, TypeError, ValueError) as error:
            print(f"\nFailed to write HTML report: {error}")
            return 1
        print(f"HTML report saved to: {output_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
