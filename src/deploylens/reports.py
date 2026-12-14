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
