
import os

from deploylens.permissions import check_file_permissions


def test_existing_file(tmp_path, monkeypatch):
    test_file = tmp_path / "config.conf"
    test_file.write_text("APP_ENV=production")

    monkeypatch.setattr(
        os,
        "access",
        lambda path, mode: mode in (os.R_OK, os.W_OK),
    )

    result = check_file_permissions(test_file)

    assert result["exists"] is True
    assert result["readable"] is True
    assert result["writable"] is True

    if os.name == "posix":
        assert result["executable"] is False
        assert result["mode"] is not None
    else:
        assert result["executable"] is None
        assert result["mode"] is None


def test_missing_file(tmp_path):
    result = check_file_permissions(
        tmp_path / "missing.conf"
    )

    assert result["exists"] is False
    assert result["mode"] is None
    assert result["readable"] is False


def test_read_only_access(tmp_path, monkeypatch):
    test_file = tmp_path / "readonly.conf"
    test_file.write_text("DATABASE=example")

    monkeypatch.setattr(
        os,
        "access",
        lambda path, mode: mode == os.R_OK,
    )

    result = check_file_permissions(test_file)

    assert result["readable"] is True
    assert result["writable"] is False

    if os.name == "posix":
        assert result["executable"] is False
    else:
        assert result["executable"] is None


def test_permission_mode_format(tmp_path):
    test_file = tmp_path / "script.sh"
    test_file.write_text("#!/bin/sh\necho Hello")

    result = check_file_permissions(test_file)

    if os.name == "posix":
        assert len(result["mode"]) == 4
        assert all(
            digit in "01234567"
            for digit in result["mode"]
        )
    else:
        assert result["mode"] is None
