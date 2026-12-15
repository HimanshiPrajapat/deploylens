"""Utilities for exporting DeployLens diagnostic reports."""

import json
import os
import tempfile
from pathlib import Path


def write_json_report(report, output_path):
    """Write a diagnostic report as formatted JSON.

    Parent directories are created automatically. The file is written to a
    temporary file and then atomically replaced to avoid leaving a partially
    written report if the process is interrupted.

    Returns the destination as a :class:`pathlib.Path`.
    Raises ``TypeError`` for invalid/non-serializable data and ``OSError`` for
    filesystem errors.
    """
    if not isinstance(report, dict):
        raise TypeError("report must be a dictionary.")

    serialized = json.dumps(
        report,
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    ) + "\n"

    destination = Path(output_path)
    parent = destination.parent
    parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(serialized)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, destination)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass

    return destination


def _html_escape(value):
    """Convert a report value to safe HTML text."""
    from html import escape

    if value is None:
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return escape(str(value))


def _status_badge(status):
    """Render a status label using a controlled CSS class."""
    from html import escape

    label = str(status or "UNKNOWN")
    css_class = {
        "HEALTHY": "healthy",
        "REACHABLE": "healthy",
        "ACTIVE": "healthy",
        "WARNING": "warning",
        "CRITICAL": "critical",
        "UNREACHABLE": "critical",
        "INACTIVE": "warning",
        "FAILED": "critical",
        "UNSUPPORTED": "neutral",
        "UNAVAILABLE": "neutral",
        "UNKNOWN": "neutral",
    }.get(label.upper(), "neutral")
    return f'<span class="badge {css_class}">{escape(label)}</span>'


def _html_table(headers, rows):
    """Render a small escaped HTML table from headers and cell values."""
    header_html = "".join(f"<th>{_html_escape(item)}</th>" for item in headers)
    row_html = []
    for row in rows:
        cells = "".join(f"<td>{cell}</td>" for cell in row)
        row_html.append(f"<tr>{cells}</tr>")
    if not row_html:
        row_html.append(
            f'<tr><td colspan="{len(headers)}" class="empty">No data available.</td></tr>'
        )
    return (
        f"<div class=\"table-wrap\"><table><thead><tr>{header_html}</tr></thead>"
        f"<tbody>{''.join(row_html)}</tbody></table></div>"
    )


def render_html_report(report):
    """Return a standalone, self-contained HTML diagnostic report."""
    if not isinstance(report, dict):
        raise TypeError("report must be a dictionary.")

    metadata = report.get("metadata") or {}
    system = report.get("system") or {}
    metrics = system.get("metrics") or {}
    metric_labels = {
        "cpu_usage_percent": "CPU usage",
        "memory_usage_percent": "Memory usage",
        "disk_usage_percent": "Disk usage",
    }
    metric_rows = []
    for key, label in metric_labels.items():
        item = metrics.get(key) or {}
        metric_rows.append([
            _html_escape(label),
            _html_escape(f"{item.get('value')}%" if item.get("value") is not None else None),
            _status_badge(item.get("status")),
        ])

    system_rows = [
        [_html_escape("Hostname"), _html_escape(system.get("hostname"))],
        [_html_escape("Operating system"), _html_escape(system.get("operating_system"))],
        [_html_escape("OS version"), _html_escape(system.get("os_version"))],
        [_html_escape("Total memory"), _html_escape(f"{system.get('memory_total_gb')} GB" if system.get("memory_total_gb") is not None else None)],
        [_html_escape("Total disk"), _html_escape(f"{system.get('disk_total_gb')} GB" if system.get("disk_total_gb") is not None else None)],
    ]

    network_rows = []
    for item in report.get("network") or []:
        network_rows.append([
            _html_escape(item.get("name")),
            _html_escape(f"{item.get('host')}:{item.get('port')}"),
            _status_badge(item.get("status")),
        ])

    service_rows = []
    for item in report.get("services") or []:
        service_rows.append([
            _html_escape(item.get("service")),
            _status_badge(str(item.get("state", "unknown")).upper()),
            _html_escape(item.get("message")),
        ])

    permission_rows = []
    for item in report.get("permissions") or []:
        permission_rows.append([
            _html_escape(item.get("path")),
            _html_escape(item.get("mode") or "N/A"),
            _html_escape(item.get("exists")),
            _html_escape(item.get("readable")),
            _html_escape(item.get("writable")),
            _html_escape(item.get("executable")),
        ])

    logs = report.get("application_logs")
    if logs is None:
        log_summary = '<p class="muted">Application log analysis was not requested.</p>'
        log_entries = '<p class="muted">No log entries to display.</p>'
    else:
        log_summary = _html_table(
            ["Log file", "Lines", "Critical", "Errors", "Warnings", "Health"],
            [[
                _html_escape(logs.get("path")),
                _html_escape(logs.get("total_lines")),
                _html_escape(logs.get("critical_count")),
                _html_escape(logs.get("error_count")),
                _html_escape(logs.get("warning_count")),
                _status_badge(logs.get("status")),
            ]],
        )
        entries = logs.get("recent_entries") or []
        if entries:
            log_entries = "<ul class=\"log-entries\">" + "".join(
                f"<li><code>{_html_escape(entry)}</code></li>" for entry in entries
            ) + "</ul>"
        else:
            log_entries = '<p class="muted">No matching log entries found.</p>'

    overall_status = report.get("overall_status", "UNKNOWN")
    title = "DeployLens Diagnostic Report"
    generated_at = metadata.get("generated_at", "Unknown")
    version = metadata.get("report_version", "Unknown")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_html_escape(title)}</title>
  <style>
    :root {{ color-scheme: light; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    body {{ margin: 0; background: #f3f6fa; color: #172033; }}
    header {{ background: #172b4d; color: #fff; padding: 30px max(22px, calc((100% - 1100px) / 2)); }}
    header h1 {{ margin: 0 0 8px; font-size: 27px; }}
    header p {{ margin: 4px 0; color: #d8e2f0; }}
    main {{ max-width: 1100px; margin: 24px auto; padding: 0 18px 36px; }}
    .summary {{ display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; background: #fff; border: 1px solid #e1e7ef; border-radius: 12px; padding: 18px 20px; margin-bottom: 20px; }}
    .summary strong {{ font-size: 14px; color: #526078; }}
    section {{ background: #fff; border: 1px solid #e1e7ef; border-radius: 12px; padding: 18px 20px; margin: 16px 0; }}
    h2 {{ margin: 0 0 14px; font-size: 18px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    th, td {{ padding: 11px 10px; text-align: left; border-bottom: 1px solid #edf0f4; vertical-align: top; }}
    th {{ color: #526078; background: #f8fafc; font-weight: 600; }}
    tr:last-child td {{ border-bottom: 0; }}
    .table-wrap {{ overflow-x: auto; }}
    .badge {{ display: inline-block; border-radius: 999px; padding: 4px 9px; font-size: 12px; font-weight: 700; white-space: nowrap; }}
    .healthy {{ color: #166534; background: #dcfce7; }}
    .warning {{ color: #92400e; background: #fef3c7; }}
    .critical {{ color: #991b1b; background: #fee2e2; }}
    .neutral {{ color: #475569; background: #e2e8f0; }}
    .muted, .empty {{ color: #64748b; }}
    .log-entries {{ padding-left: 22px; }}
    .log-entries li {{ margin: 8px 0; overflow-wrap: anywhere; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 12px; }}
    footer {{ color: #64748b; text-align: center; font-size: 12px; padding: 10px; }}
    @media print {{ body {{ background: #fff; }} main {{ margin: 0 auto; }} section, .summary {{ break-inside: avoid; }} }}
  </style>
</head>
<body>
  <header>
    <h1>{_html_escape(title)}</h1>
    <p>Generated: {_html_escape(generated_at)} · Schema version: {_html_escape(version)}</p>
  </header>
  <main>
    <div class="summary"><strong>Overall system status</strong>{_status_badge(overall_status)}</div>
    <section><h2>System information</h2>{_html_table(["Property", "Value"], system_rows)}</section>
    <section><h2>Resource utilization</h2>{_html_table(["Resource", "Usage", "Status"], metric_rows)}</section>
    <section><h2>Network diagnostics</h2>{_html_table(["Check", "Endpoint", "Result"], network_rows)}</section>
    <section><h2>systemd service diagnostics</h2>{_html_table(["Service", "State", "Details"], service_rows)}</section>
    <section><h2>File permissions</h2>{_html_table(["File", "Mode", "Exists", "Readable", "Writable", "Executable"], permission_rows)}</section>
    <section><h2>Application log analysis</h2>{log_summary}{log_entries}</section>
    <footer>Generated by DeployLens · Review individual checks before taking operational action.</footer>
  </main>
</body>
</html>
"""


def write_html_report(report, output_path):
    """Write a standalone HTML report and return its destination Path."""
    html_content = render_html_report(report)
    destination = Path(output_path)
    parent = destination.parent
    parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(html_content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, destination)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass

    return destination
