
from types import SimpleNamespace

import pytest

from deploylens import services


def test_active_service(monkeypatch):
    monkeypatch.setattr(
        services.platform,
        "system",
        lambda: "Linux",
    )
    monkeypatch.setattr(
        services.shutil,
        "which",
        lambda command: "/usr/bin/systemctl",
    )
    monkeypatch.setattr(
        services.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout="active\n",
            stderr="",
        ),
    )

    result = services.check_systemd_service("nginx")

    assert result["state"] == "active"
    assert result["active"] is True


def test_inactive_service(monkeypatch):
    monkeypatch.setattr(
        services.platform,
        "system",
        lambda: "Linux",
    )
    monkeypatch.setattr(
        services.shutil,
        "which",
        lambda command: "/usr/bin/systemctl",
    )
    monkeypatch.setattr(
        services.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=3,
            stdout="inactive\n",
            stderr="",
        ),
    )

    result = services.check_systemd_service("nginx")

    assert result["state"] == "inactive"
    assert result["active"] is False


def test_unsupported_platform(monkeypatch):
    monkeypatch.setattr(
        services.platform,
        "system",
        lambda: "Windows",
    )

    result = services.check_systemd_service("nginx")

    assert result["state"] == "unsupported"


def test_invalid_service_name():
    with pytest.raises(ValueError):
        services.check_systemd_service("")


def test_systemctl_not_available(monkeypatch):
    monkeypatch.setattr(
        services.platform,
        "system",
        lambda: "Linux",
    )
    monkeypatch.setattr(
        services.shutil,
        "which",
        lambda command: None,
    )

    result = services.check_systemd_service("nginx")

    assert result["state"] == "unavailable"
