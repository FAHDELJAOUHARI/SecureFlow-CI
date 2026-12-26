"""Build dashboard metrics from the latest GitHub Actions artifacts.

Local reports are used only as an explicit development fallback when no CI
artifact report is available. Missing reports remain NOT_AVAILABLE, never zero.
"""

import json
from pathlib import Path

from app.github_artifacts import read_artifact_report
from app.github_api import get_github_ci_status

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"

TRIVY_SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")


def load_json_report(filename):
    """Load a local JSON report safely."""
    report_path = REPORTS_DIR / filename
    if not report_path.is_file():
        return None
    try:
        with report_path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return None


def _unavailable(extra=None):
    result = {"status": "NOT_AVAILABLE", "total": None}
    if extra:
        result.update(extra)
    return result


def _artifact_data(github, artifact_name, filename):
    """Find and parse one named artifact from the latest workflow run."""
    if github.get("status") != "AVAILABLE":
        return None
    for artifact in github.get("artifacts", []):
        if artifact.get("name") != artifact_name or artifact.get("expired"):
            continue
        result = read_artifact_report(artifact.get("download_url"), filename)
        if result.get("status") == "SUCCESS":
            return result.get("data")
    return None


def _get_report(github, artifact_name, artifact_filename, local_filename):
    """Prefer CI artifact data; use local report only for local development."""
    data = _artifact_data(github, artifact_name, artifact_filename)
    if data is not None:
        return data, "GITHUB_ACTIONS_ARTIFACT"
    local = load_json_report(local_filename)
    if local is not None:
        return local, "LOCAL_REPORT"
    return None, "NOT_AVAILABLE"


def get_bandit_results(data=None, source="NOT_AVAILABLE"):
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        return _unavailable({"high": None, "medium": None, "low": None, "source": source})
    results = data["results"]
    if not isinstance(results, list):
        return _unavailable({"high": None, "medium": None, "low": None, "source": source})
    metrics = data.get("metrics", {}).get("_totals", {})
    if not isinstance(metrics, dict):
        metrics = {}
    return {
        "status": "AVAILABLE", "total": len(results),
        "high": metrics.get("SEVERITY.HIGH", 0),
        "medium": metrics.get("SEVERITY.MEDIUM", 0),
        "low": metrics.get("SEVERITY.LOW", 0), "source": source,
    }


def get_semgrep_results(data=None, source="NOT_AVAILABLE"):
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        return _unavailable({"source": source})
    return {"status": "AVAILABLE", "total": len(data["results"]), "source": source}


def _sarif_findings(data):
    if not isinstance(data, dict):
        return None
    runs = data.get("runs")
    if not isinstance(runs, list):
        return None
    return [finding for run in runs if isinstance(run, dict)
            for finding in run.get("results", []) if isinstance(finding, dict)]


def get_gitleaks_results(data=None, source="NOT_AVAILABLE"):
    if isinstance(data, list):
        findings = data
    else:
        findings = _sarif_findings(data)
    if findings is None:
        return _unavailable({"source": source})
    return {"status": "AVAILABLE", "total": len(findings), "source": source}


def get_trivy_results(data=None, source="NOT_AVAILABLE"):
    severities = {severity: 0 for severity in TRIVY_SEVERITIES}
    if not isinstance(data, dict) or not isinstance(data.get("Results"), list):
        return _unavailable({"severities": None, "source": source})

    vulnerabilities = []
    for result in data.get("Results", []):
        if isinstance(result, dict) and isinstance(result.get("Vulnerabilities") or [], list):
            vulnerabilities.extend(result.get("Vulnerabilities") or [])

    for vulnerability in vulnerabilities:
        if not isinstance(vulnerability, dict):
            continue
        severity = str(vulnerability.get("Severity") or "UNKNOWN").upper()
        severities[severity if severity in severities else "UNKNOWN"] += 1

    return {"status": "AVAILABLE", "total": len(vulnerabilities),
            "severities": severities, "source": source}


def get_security_dashboard_data():
    """Collect the latest workflow metadata and its security reports."""
    github = get_github_ci_status()

    bandit, bandit_source = _get_report(
        github, "bandit-security-report", "bandit-report.json", "bandit-after.json"
    )
    semgrep, semgrep_source = _get_report(
        github, "semgrep-security-report", "semgrep-report.json", "semgrep-after.json"
    )
    gitleaks, gitleaks_source = _get_report(
        github, "gitleaks-security-report", "gitleaks-report.sarif", "gitleaks-after-exclude.json"
    )
    dependencies, dependencies_source = _get_report(
        github, "trivy-dependency-report", "trivy-lockfiles.json", "trivy-lockfiles.json"
    )
    docker, docker_source = _get_report(
        github, "trivy-docker-image-report", "trivy-image.json", "trivy-image.json"
    )

    return {
        "application": "SecureFlow-CI",
        "scans": {
            "bandit": get_bandit_results(bandit, bandit_source),
            "semgrep": get_semgrep_results(semgrep, semgrep_source),
            "gitleaks": get_gitleaks_results(gitleaks, gitleaks_source),
            "dependencies": get_trivy_results(dependencies, dependencies_source),
            "docker": get_trivy_results(docker, docker_source),
        },
        "github": github,
    }
