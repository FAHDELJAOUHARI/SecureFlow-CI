from app.main import app
from app.dashboard import (
    get_bandit_results,
    get_gitleaks_results,
    get_semgrep_results,
    get_trivy_results,
)


def test_home():
    app.config["TESTING"] = True
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert response.get_json() == {
        "application": "SecureFlow",
        "status": "running",
        "security": "under testing",
    }


def test_health():
    app.config["TESTING"] = True
    response = app.test_client().get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}


def test_dashboard_without_external_network(monkeypatch):
    app.config["TESTING"] = True
    sample = {
        "application": "SecureFlow-CI",
        "scans": {
            "bandit": {"status": "NOT_AVAILABLE", "total": None, "source": "NOT_AVAILABLE"},
            "semgrep": {"status": "NOT_AVAILABLE", "total": None, "source": "NOT_AVAILABLE"},
            "gitleaks": {"status": "NOT_AVAILABLE", "total": None, "source": "NOT_AVAILABLE"},
            "dependencies": {"status": "NOT_AVAILABLE", "total": None, "severities": None, "source": "NOT_AVAILABLE"},
            "docker": {"status": "NOT_AVAILABLE", "total": None, "severities": None, "source": "NOT_AVAILABLE"},
        },
        "github": {"status": "UNAVAILABLE", "error": "Mocked in test."},
    }
    monkeypatch.setattr("app.main.get_security_dashboard_data", lambda: sample)
    response = app.test_client().get("/dashboard")
    assert response.status_code == 200
    assert b"SecureFlow-CI" in response.data
    assert b"Security Overview" in response.data
    assert b"N/A" in response.data


def test_scanner_parsers():
    assert get_bandit_results({"results": [], "metrics": {"_totals": {}}}, "TEST") ["total"] == 0
    assert get_semgrep_results({"results": [{}, {}]}, "TEST")["total"] == 2
    assert get_gitleaks_results({"runs": [{"results": [{}]}]}, "TEST")["total"] == 1
    trivy = get_trivy_results({"Results": [{"Vulnerabilities": [{"Severity": "HIGH"}]}]}, "TEST")
    assert trivy["total"] == 1
    assert trivy["severities"]["HIGH"] == 1


def test_missing_reports_are_not_zero():
    assert get_semgrep_results(None)["status"] == "NOT_AVAILABLE"
    assert get_semgrep_results(None)["total"] is None
    assert get_trivy_results(None)["severities"] is None
