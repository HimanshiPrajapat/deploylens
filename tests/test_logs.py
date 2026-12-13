
import pytest

from deploylens.logs import analyze_log_file


def test_analyze_log_file_counts(tmp_path):
    log_file = tmp_path / "app.log"

    log_file.write_text(
        "INFO Application started\n"
        "WARNING High memory usage\n"
        "ERROR Database connection failed\n"
        "CRITICAL Service unavailable\n"
        "INFO Request completed\n",
        encoding="utf-8",
    )

    result = analyze_log_file(log_file)

    assert result["exists"] is True
    assert result["total_lines"] == 5
    assert result["critical_count"] == 1
    assert result["error_count"] == 1
    assert result["warning_count"] == 1
    assert result["status"] == "CRITICAL"


def test_warning_only_logs(tmp_path):
    log_file = tmp_path / "app.log"

    log_file.write_text(
        "WARNING CPU usage is high\n",
        encoding="utf-8",
    )

    result = analyze_log_file(log_file)

    assert result["warning_count"] == 1
    assert result["status"] == "WARNING"


def test_healthy_logs(tmp_path):
    log_file = tmp_path / "app.log"

    log_file.write_text(
        "INFO Application started\n"
        "INFO Database connected\n",
        encoding="utf-8",
    )

    result = analyze_log_file(log_file)

    assert result["status"] == "HEALTHY"
    assert result["error_count"] == 0
    assert result["warning_count"] == 0


def test_empty_log_file(tmp_path):
    log_file = tmp_path / "app.log"
    log_file.write_text("", encoding="utf-8")

    result = analyze_log_file(log_file)

    assert result["total_lines"] == 0
    assert result["status"] == "HEALTHY"


def test_missing_log_file(tmp_path):
    log_file = tmp_path / "missing.log"

    result = analyze_log_file(log_file)

    assert result["exists"] is False
    assert result["status"] == "UNKNOWN"
    assert result["message"] != ""


def test_recent_entries_limit(tmp_path):
    log_file = tmp_path / "app.log"

    log_file.write_text(
        "ERROR First error\n"
        "ERROR Second error\n"
        "ERROR Third error\n",
        encoding="utf-8",
    )

    result = analyze_log_file(log_file, max_entries=2)

    assert len(result["recent_entries"]) == 2
    assert "Second error" in result["recent_entries"][0]
    assert "Third error" in result["recent_entries"][1]


def test_case_insensitive_detection(tmp_path):
    log_file = tmp_path / "app.log"

    log_file.write_text(
        "error lowercase error\n"
        "Warning lowercase warning\n",
        encoding="utf-8",
    )

    result = analyze_log_file(log_file)

    assert result["error_count"] == 1
    assert result["warning_count"] == 1


def test_invalid_max_entries(tmp_path):
    log_file = tmp_path / "app.log"

    with pytest.raises(ValueError):
        analyze_log_file(log_file, max_entries=0)
