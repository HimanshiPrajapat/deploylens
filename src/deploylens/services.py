
import platform
import shutil
import subprocess


def check_systemd_service(service_name, timeout=5):
    """Check the state of a Linux systemd service."""

    if (
        not isinstance(service_name, str)
        or not service_name.strip()
        or service_name.startswith("-")
    ):
        raise ValueError("A valid service name is required.")

    if platform.system() != "Linux":
        return {
            "service": service_name,
            "state": "unsupported",
            "active": False,
            "message": "systemd checks are supported on Linux only.",
        }

    systemctl = shutil.which("systemctl")

    if systemctl is None:
        return {
            "service": service_name,
            "state": "unavailable",
            "active": False,
            "message": "systemctl was not found.",
        }

    try:
        result = subprocess.run(
            [systemctl, "is-active", service_name],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

        state = (result.stdout or result.stderr).strip().lower()

        if not state:
            state = "unknown"

        return {
            "service": service_name,
            "state": state,
            "active": state == "active",
            "message": f"Service state: {state}",
        }

    except subprocess.TimeoutExpired:
        return {
            "service": service_name,
            "state": "unknown",
            "active": False,
            "message": "Service check timed out.",
        }
