
import re
from pathlib import Path


def analyze_log_file(log_file, max_entries=10):
    """
    Analyze an application log file.

    Detect CRITICAL, ERROR and WARNING messages.
    Return severity counts and recent matching entries.
    """

    if (
        not isinstance(max_entries, int)
        or isinstance(max_entries, bool)
        or max_entries < 1
    ):
        raise ValueError("max_entries must be a positive integer.")

    path = Path(log_file)

    result = {
        "path": str(path),
        "exists": False,
        "total_lines": 0,
        "critical_count": 0,
        "error_count": 0,
        "warning_count": 0,
        "recent_entries": [],
        "status": "UNKNOWN",
        "message": "",
    }

    try:
        with path.open(
            "r",
            encoding="utf-8",
            errors="replace"
        ) as log_file_handle:

            result["exists"] = True

            for line in log_file_handle:
                result["total_lines"] += 1
                entry = line.strip()

                if re.search(r"\bCRITICAL\b", entry, re.IGNORECASE):
                    result["critical_count"] += 1
                    result["recent_entries"].append(entry)

                elif re.search(r"\bERROR\b", entry, re.IGNORECASE):
                    result["error_count"] += 1
                    result["recent_entries"].append(entry)

                elif re.search(r"\bWARNING\b", entry, re.IGNORECASE):
                    result["warning_count"] += 1
                    result["recent_entries"].append(entry)

                if len(result["recent_entries"]) > max_entries:
                    result["recent_entries"].pop(0)

    except (OSError, ValueError) as error:
        result["message"] = str(error)
        return result

    if result["critical_count"] > 0 or result["error_count"] > 0:
        result["status"] = "CRITICAL"

    elif result["warning_count"] > 0:
        result["status"] = "WARNING"

    else:
        result["status"] = "HEALTHY"

    result["message"] = "Log analysis completed successfully."

    return result
