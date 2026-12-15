import json

import pytest

from deploylens import cli


@pytest.fixture
def mocked_diagnostics(monkeypatch):
    info = {
        "hostname": "test-host",
        "operating_system": "Linux",
        "os_version": "test-release",
        "cpu_usage_percent": 20.0,
        "memory_usage_percent": 30.0,
        "memory_total_gb": 8.0,
        "disk_usage_percent": 40.0,
        "disk_total_gb": 100.0,
    }
    monkeypatch.setattr(cli, "collect_system_info", lambda: info)
    monkeypatch.setattr(cli, "check_tcp_port", lambda host, port: True)
    monkeypatch.setattr(
        cli,
        "check_systemd_service",
        lambda name: {
            "service": name,
            "state": "active",
            "active": True,
            "message": "Service state: active",
        },
    )
    monkeypatch.setattr(
        cli,
        "check_file_permissions",
        lambda path: {
            "path": str(path),
            "exists": True,
            "mode": "0644",
            "readable": True,
            "writable": True,
            "executable": False,
            "message": "Permission check completed.",
        },
    )
    monkeypatch.setattr(
        cli,
        "analyze_log_file",
        lambda path: {
            "path": str(path),
            "exists": True,
            "total_lines": 2,
            "critical_count": 0,
            "error_count": 0,
            "warning_count": 1,
            "recent_entries": ["WARNING sample warning"],
            "status": "WARNING",
            "message": "Log analysis completed successfully.",
        },
    )


def test_build_diagnostic_report_contains_all_sections(mocked_diagnostics):
    report = cli.build_diagnostic_report()

    assert report["metadata"]["report_version"] == "1.0"
    assert report["metadata"]["generated_at"]
    assert report["overall_status"] == "HEALTHY"
    assert set(report) == {
        "metadata",
        "overall_status",
        "system",
        "network",
        "services",
        "permissions",
        "application_logs",
    }
    assert len(report["network"]) == 3
    assert len(report["services"]) == 3
    assert len(report["permissions"]) == 3
    assert report["application_logs"] is None


def test_build_diagnostic_report_includes_application_logs(
    mocked_diagnostics,
):
    report = cli.build_diagnostic_report(log_file="sample.log")

    assert report["application_logs"]["path"] == "sample.log"
    assert report["overall_status"] == "WARNING"


def test_main_writes_json_report(tmp_path, mocked_diagnostics, capsys):
    output_path = tmp_path / "reports" / "deploylens.json"

    exit_code = cli.main(["--log-file", "sample.log", "--json-report", str(output_path)])

    assert exit_code == 0
    assert output_path.exists()
    saved_report = json.loads(output_path.read_text(encoding="utf-8"))
    assert saved_report["application_logs"]["path"] == "sample.log"
    assert "JSON report saved to:" in capsys.readouterr().out


def test_main_without_json_option_does_not_create_report(
    tmp_path, mocked_diagnostics, capsys
):
    exit_code = cli.main([])

    assert exit_code == 0
    assert "Overall Status" in capsys.readouterr().out
    assert list(tmp_path.iterdir()) == []


def test_main_returns_error_when_report_cannot_be_written(
    monkeypatch, mocked_diagnostics, capsys
):
    def fail_write(report, output_path):
        raise OSError("permission denied")

    monkeypatch.setattr(cli, "write_json_report", fail_write)

    exit_code = cli.main(["--json-report", "report.json"])

    assert exit_code == 1
    assert "Failed to write JSON report: permission denied" in capsys.readouterr().out


def test_main_writes_html_report(tmp_path, mocked_diagnostics, monkeypatch, capsys):
    output_path = tmp_path / "reports" / "deploylens.html"

    exit_code = cli.main(["--html-report", str(output_path)])

    assert exit_code == 0
    assert output_path.exists()
    content = output_path.read_text(encoding="utf-8")
    assert "DeployLens Diagnostic Report" in content
    assert "System information" in content
    assert "HTML report saved to:" in capsys.readouterr().out
