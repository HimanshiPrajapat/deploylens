from html.parser import HTMLParser

import pytest

from deploylens.reports import render_html_report, write_html_report


class ReportHTMLParser(HTMLParser):
    """Small parser used to confirm that generated HTML is structurally readable."""


def sample_report(application_logs=None):
    return {
        "metadata": {
            "report_version": "1.0",
            "generated_at": "2026-12-14T10:00:00+00:00",
        },
        "overall_status": "WARNING",
        "system": {
            "hostname": "test-host",
            "operating_system": "Linux",
            "os_version": "test-release",
            "memory_total_gb": 8.0,
            "disk_total_gb": 100.0,
            "metrics": {
                "cpu_usage_percent": {"value": 20.0, "status": "HEALTHY"},
                "memory_usage_percent": {"value": 75.0, "status": "WARNING"},
                "disk_usage_percent": {"value": 40.0, "status": "HEALTHY"},
            },
        },
        "network": [{
            "name": "Application", "host": "127.0.0.1", "port": 5000,
            "reachable": False, "status": "UNREACHABLE",
        }],
        "services": [{
            "service": "nginx", "state": "active", "active": True,
            "message": "Service state: active",
        }],
        "permissions": [{
            "path": "README.md", "exists": True, "mode": "0644",
            "readable": True, "writable": True, "executable": False,
            "message": "Permission check completed.",
        }],
        "application_logs": application_logs,
    }


def test_render_html_report_contains_all_diagnostic_sections():
    html = render_html_report(sample_report())

    assert "DeployLens Diagnostic Report" in html
    assert "System information" in html
    assert "Resource utilization" in html
    assert "Network diagnostics" in html
    assert "systemd service diagnostics" in html
    assert "File permissions" in html
    assert "Application log analysis" in html
    assert "WARNING" in html
    assert "test-host" in html


def test_render_html_report_includes_log_summary_and_entries():
    logs = {
        "path": "sample.log", "total_lines": 4, "critical_count": 1,
        "error_count": 1, "warning_count": 1, "status": "CRITICAL",
        "recent_entries": ["ERROR database unavailable"],
    }

    html = render_html_report(sample_report(application_logs=logs))

    assert "sample.log" in html
    assert "database unavailable" in html
    assert "CRITICAL" in html


def test_render_html_report_handles_skipped_log_analysis():
    html = render_html_report(sample_report())

    assert "Application log analysis was not requested." in html


def test_render_html_report_escapes_untrusted_values():
    report = sample_report()
    report["system"]["hostname"] = '<script>alert("x")</script>'
    report["network"][0]["name"] = "<img src=x onerror=alert(1)>"

    html = render_html_report(report)

    assert "<script>alert" not in html
    assert "<img src=x" not in html
    assert "&lt;script&gt;" in html
    assert "&lt;img" in html


def test_render_html_report_rejects_non_dictionary():
    with pytest.raises(TypeError, match="dictionary"):
        render_html_report(["not", "a", "report"])


def test_write_html_report_creates_parent_and_writes_parseable_html(tmp_path):
    output_path = tmp_path / "reports" / "nested" / "report.html"

    returned_path = write_html_report(sample_report(), output_path)

    assert returned_path == output_path
    assert output_path.exists()
    content = output_path.read_text(encoding="utf-8")
    parser = ReportHTMLParser()
    parser.feed(content)
    assert content.startswith("<!DOCTYPE html>")
    assert "test-host" in content


def test_write_html_report_overwrites_existing_file(tmp_path):
    output_path = tmp_path / "report.html"
    output_path.write_text("old report", encoding="utf-8")

    write_html_report(sample_report(), output_path)

    assert "old report" not in output_path.read_text(encoding="utf-8")
    assert "DeployLens Diagnostic Report" in output_path.read_text(encoding="utf-8")
