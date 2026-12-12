
import os
import stat
from pathlib import Path


def check_file_permissions(file_path):
    """Inspect file existence, access and POSIX permissions."""

    path = Path(file_path)

    try:
        metadata = path.stat()

    except OSError as error:
        return {
            "path": str(path),
            "exists": False,
            "mode": None,
            "readable": False,
            "writable": False,
            "executable": None,
            "message": str(error),
        }

    is_posix = os.name == "posix"

    permission_mode = (
        format(stat.S_IMODE(metadata.st_mode), "04o")
        if is_posix else None
    )

    return {
        "path": str(path),
        "exists": True,
        "mode": permission_mode,
        "readable": os.access(path, os.R_OK),
        "writable": os.access(path, os.W_OK),
        "executable": (
            os.access(path, os.X_OK)
            if is_posix else None
        ),
        "message": "Permission check completed.",
    }
