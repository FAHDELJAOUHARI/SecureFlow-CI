# SecureFlow-CI

**A practical DevSecOps security pipeline with a Flask security dashboard.**

SecureFlow-CI integrates application tests, SAST, secret scanning, dependency scanning, container vulnerability scanning, and hardened Docker runtime checks into GitHub Actions. The dashboard displays the latest workflow metadata and parses reports uploaded as workflow artifacts.

## Technology stack

| Area | Technology |
|---|---|
| Application | Python 3.14, Flask |
| Tests | Pytest |
| SAST | Bandit, Semgrep |
| Secret scanning | Gitleaks |
| Dependency and image scanning | Trivy |
| Containerization | Docker |
| CI | GitHub Actions |

## Project structure

```text
SecureFlow-CI/
├── app/
│   ├── dashboard.py
│   ├── github_api.py
│   ├── github_artifacts.py
│   ├── main.py
│   └── templates/dashboard.html
├── tests/
├── .github/workflows/ci.yml
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Security pipeline

The workflow contains six jobs:

1. Application tests.
2. Bandit Python static analysis.
3. Semgrep static analysis and JSON report generation.
4. Gitleaks repository secret scanning.
5. Trivy dependency scanning.
6. Docker image scanning and hardened runtime verification.

Reports are uploaded as GitHub Actions artifacts. The workflow may intentionally fail when a configured security gate detects findings; an uploaded report can still be available because artifact upload steps use `if: always()`.

## Dashboard data sources

The dashboard selects the latest run for `ci.yml` on the configured branch (`master` by default). It reads these artifact names:

| Artifact | Report inside artifact |
|---|---|
| `bandit-security-report` | `bandit-report.json` |
| `semgrep-security-report` | `semgrep-report.json` |
| `gitleaks-security-report` | `gitleaks-report.sarif` |
| `trivy-dependency-report` | `trivy-lockfiles.json` |
| `trivy-docker-image-report` | `trivy-image.json` |

The dashboard uses `GITHUB_TOKEN` to list and download workflow artifacts. Create a fine-grained token restricted to this repository with **Actions: Read-only** permission. Supply it to the application through the runtime environment; do not commit it, put it in the Docker image, or paste it into source code.

If the token is absent or artifacts cannot be downloaded, the dashboard displays `N/A` for unavailable scanner results. `N/A` means **no report was available**, not zero vulnerabilities. Local reports under `reports/` are a development fallback only; this directory is excluded from the Docker build context.

### Run locally (PowerShell)

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -v
$env:GITHUB_TOKEN = & "C:\Program Files\GitHub CLI\gh.exe" auth token
python -m app.main
```

Open `http://127.0.0.1:5000/dashboard`.

### Build and run with Docker (PowerShell)

```powershell
docker build --pull -t secureflow-ci:dashboard .
docker run -d --name secureflow-dashboard `
  -p 127.0.0.1:5000:5000 `
  -e GITHUB_TOKEN `
  secureflow-ci:dashboard
```

Set `$env:GITHUB_TOKEN` in the current PowerShell session before running the container. On this Windows setup, obtain it without printing it using `& "C:\Program Files\GitHub CLI\gh.exe" auth token`. Docker receives the environment variable at runtime; it is not baked into the image. Do not use `--env-file` with a file committed to Git.

Check health and dashboard:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/health
Invoke-WebRequest http://127.0.0.1:5000/dashboard -UseBasicParsing
```

Stop and remove the container:

```powershell
docker rm -f secureflow-dashboard
```

## Tests

Run:

```powershell
python -m pytest -v
```

The dashboard route test mocks its data provider, so the test suite does not require a live GitHub API connection. Parser tests cover Bandit, Semgrep, Gitleaks SARIF, and Trivy report structures, including the distinction between unavailable data and a genuine zero-finding report.

## Container hardening

The image runs as the unprivileged `appuser` account and removes SUID permissions from the mount utilities. The CI runtime checks run the container with:

```bash
--cap-drop ALL
--security-opt no-new-privileges:true
```

These controls reduce runtime privileges. They do not remediate vulnerabilities in operating-system or Python packages; review current Trivy findings separately.

## Configuration

Optional environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `GITHUB_TOKEN` | unset | Read workflow artifacts (Actions read-only) |
| `GITHUB_REPOSITORY_OWNER` | `FAHDELJAOUHARI` | Repository owner |
| `GITHUB_REPOSITORY_NAME` | `SecureFlow-CI` | Repository name |
| `GITHUB_BRANCH` | `master` | Branch whose latest run is displayed |
| `GITHUB_WORKFLOW_FILE` | `ci.yml` | Workflow file selected by dashboard |
| `HOST` | `127.0.0.1` | Flask bind address; Docker sets `0.0.0.0` |

## Limitations

- The Flask development server is suitable for this educational project, not production deployment.
- Artifact download requires a valid GitHub token with repository Actions read permission.
- A successful scan does not prove that an application is completely secure.
- Vulnerability findings must be assessed against the exact image, dependency versions, and scan date.
- The dashboard shows the latest matching workflow run, which may still be in progress.

## Disclaimer

This project is intended for educational and authorized security-testing purposes.
