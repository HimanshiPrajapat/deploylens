import json

import pytest

from deploylens.reports import write_json_report


def test_write_json_report_creates_parent_directories(tmp_path):
    report = {
        "overall_status": "HEALTHY",
        "system": {"hostname": "test-host"},
        "message": "Deployment checks passed",
    }
    output_path = tmp_path / "reports" / "nested" / "report.json"

    returned_path = write_json_report(report, output_path)

    assert returned_path == output_path
    assert output_path.exists()
    assert json.loads(output_path.read_text(encoding="utf-8")) == report


def test_write_json_report_preserves_unicode(tmp_path):
    output_path = tmp_path / "report.json"
    report = {"message": "café – 東京"}

    write_json_report(report, output_path)

    content = output_path.read_text(encoding="utf-8")
    assert "café – 東京" in content
    assert json.loads(content) == report


def test_write_json_report_overwrites_existing_file(tmp_path):
    output_path = tmp_path / "report.json"
    output_path.write_text('{"old": true}', encoding="utf-8")

    write_json_report({"new": True}, output_path)

    assert json.loads(output_path.read_text(encoding="utf-8")) == {"new": True}


def test_write_json_report_requires_dictionary(tmp_path):
    with pytest.raises(TypeError, match="dictionary"):
        write_json_report(["not", "a", "dictionary"], tmp_path / "report.json")


def test_write_json_report_rejects_non_json_data(tmp_path):
    output_path = tmp_path / "report.json"

    with pytest.raises(TypeError):
        write_json_report({"invalid": object()}, output_path)

    assert not output_path.exists()


def test_write_json_report_rejects_non_finite_numbers(tmp_path):
    output_path = tmp_path / "report.json"

    with pytest.raises(ValueError):
        write_json_report({"invalid": float("nan")}, output_path)

    assert not output_path.exists()
