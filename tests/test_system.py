
from deploylens.system import (
    collect_system_info,
    get_health_status,
)


def test_collect_system_info():
    info = collect_system_info()

    assert isinstance(info, dict)
    assert "hostname" in info
    assert "operating_system" in info
    assert "cpu_usage_percent" in info
    assert "memory_usage_percent" in info
    assert "disk_usage_percent" in info


def test_health_status():
    assert get_health_status(30) == "HEALTHY"
    assert get_health_status(70) == "WARNING"
    assert get_health_status(85) == "WARNING"
    assert get_health_status(90) == "CRITICAL"
    assert get_health_status(100) == "CRITICAL"
