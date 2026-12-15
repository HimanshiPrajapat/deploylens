# DeployLens

DeployLens is a cross-platform Python diagnostic toolkit for DevOps engineers. It collects basic system health information and checks network connectivity, Linux `systemd` services, file permissions, and application log severity. It can also export the collected results as a JSON report.

## Features

- **System monitoring:** CPU, memory, and disk utilization.
- **Network diagnostics:** TCP connectivity checks for configured application, PostgreSQL, and Redis endpoints.
- **systemd diagnostics:** service-state checks on Linux. The check reports `unsupported` on platforms that do not use systemd.
- **File permissions:** existence, read/write access, and POSIX permission mode where available.
- **Application log analysis:** counts `CRITICAL`, `ERROR`, and `WARNING` entries and retains the most recent matching lines.
- **JSON reports:** exports all collected diagnostic sections, a UTC generation timestamp, and an overall status.
- **HTML reports:** creates a standalone, browser-readable dashboard with status indicators, tables, and application log details.

## Requirements

- Python 3.10 or newer
- `psutil`
- `pytest` for running the test suite

## Installation

Clone the repository and enter the project directory:

```bash
git clone <your-repository-url>
cd DeployLens
```

Create and activate a virtual environment.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project and development dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Usage

Run the diagnostics and display the results in the terminal:

```bash
python -m deploylens.cli
```

Analyze an application log file:

```bash
python -m deploylens.cli --log-file sample.log
```

Generate a JSON report:

```bash
python -m deploylens.cli --json-report reports/deploylens-report.json
```

Generate a JSON report that also includes application log analysis:

```bash
python -m deploylens.cli --log-file sample.log --json-report reports/deploylens-report.json
```

Generate a standalone HTML dashboard:

```bash
python -m deploylens.cli --html-report reports/deploylens-report.html
```

Generate both JSON and HTML reports from the same diagnostic run:

```bash
python -m deploylens.cli --log-file sample.log \
  --json-report reports/deploylens-report.json \
  --html-report reports/deploylens-report.html
```

The report's parent directory is created automatically. Existing report files at the specified destination are replaced. Generated files under `reports/` are ignored by Git by default. The HTML report is self-contained and can be opened directly in a browser; values from diagnostic output are HTML-escaped before rendering.

## JSON report structure

A report contains these top-level fields:

| Field | Description |
|---|---|
| `metadata` | Report schema version and UTC generation timestamp |
| `overall_status` | Summary status: `HEALTHY`, `WARNING`, or `CRITICAL` |
| `system` | Host details, resource utilization, and per-metric health status |
| `network` | Configured TCP endpoint checks and reachability |
| `services` | systemd service results, including unsupported/unavailable states |
| `permissions` | File existence, access flags, and permission mode where supported |
| `application_logs` | Log analysis results, or `null` when `--log-file` is omitted |

### Overall status rules

- `CRITICAL` is reported for a critical system metric, critical application-log result, or a required checked file that is missing or unreadable.
- `WARNING` is reported for warning-level system/log results, an unreachable configured TCP endpoint, or a service state that is neither active nor explicitly unsupported/unavailable.
- `HEALTHY` is reported when none of those conditions apply.

The overall status is a summary of the configured checks. An unreachable endpoint may be expected in a local development environment if its service is not running. Review the individual check results before taking action.

## Run tests

```bash
python -m pytest -v
```

## Platform notes

DeployLens can collect system metrics and run TCP and file-access checks on Windows and Linux. The `systemd` diagnostic is Linux-specific and reports `unsupported` on Windows. The configured network endpoints and file checks are examples and should be adjusted for the target environment before using DeployLens operationally.

## Project structure

```text
src/deploylens/
├── cli.py
├── logs.py
├── network.py
├── permissions.py
├── reports.py
├── services.py
└── system.py

tests/
├── test_cli.py
├── test_logs.py
├── test_network.py
├── test_permissions.py
├── test_reports.py
├── test_html_reports.py
├── test_services.py
└── test_system.py
```

## License

See [LICENSE](LICENSE).
