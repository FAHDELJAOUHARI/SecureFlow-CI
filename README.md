# SecureFlow-CI

**A Practical DevSecOps Security Pipeline**

SecureFlow-CI is a hands-on DevSecOps project designed to integrate security testing into the software development lifecycle.

The project demonstrates how static code analysis, secret detection, dependency scanning, container security assessment, automated testing, and CI automation can help identify security weaknesses before deployment.

## Project Objectives

- Detect security issues in application source code.
- Identify exposed secrets and sensitive information.
- Assess third-party dependencies for known vulnerabilities.
- Analyze Docker images for security weaknesses.
- Execute automated application tests.
- Collect security reports and document remediation efforts.
- Integrate security checks into a CI/CD workflow.

## Technology Stack

| Category | Tools |
|---|---|
| Application | Python, Flask |
| Testing | Pytest |
| SAST | Bandit, Semgrep |
| Secret Scanning | Gitleaks |
| SCA | Trivy |
| Containerization | Docker |
| Dependency Management | pip-tools |
| Version Control | Git, GitHub |
| CI/CD | GitHub Actions |

## Project Structure

```text
SecureFlow-CI/
├── app/
│   └── main.py
├── tests/
│   └── test_app.py
├── security/
├── reports/
├── .github/
│   └── workflows/
│       └── ci.yml
├── Dockerfile
├── requirements.in
├── requirements.txt
├── requirements-dev.in
├── requirements-dev.txt
├── .gitignore
├── .dockerignore
├── .gitleaks.toml
└── README.md
```

## Implemented Security Checks

### 1. Static Application Security Testing (SAST)

**Tools:** Bandit and Semgrep.

Both tools identified an insecure Flask configuration involving binding the application to all network interfaces.

The configuration was corrected by using an environment variable with `127.0.0.1` as the default host for local development.

Subsequent scans reported no findings for the tested configuration.

### 2. Secret Scanning

**Tool:** Gitleaks.

Initial filesystem scanning identified potential secret patterns inside the Python virtual environment.

The scanning configuration was subsequently updated to exclude generated environments and reports.

Gitleaks was also integrated into GitHub Actions with full Git history checkout.

**Note:** Excluding a path from scanning does not prove that previously detected values were harmless. Potential real secrets must be investigated and rotated if necessary.

### 3. Software Composition Analysis (SCA)

**Tool:** Trivy.

Application dependency lockfiles were scanned for known vulnerabilities.

The scan reported zero vulnerability findings in the scanned application dependency lockfile.

The scan result reflects the vulnerability database and dependency versions available at the time of assessment.

### 4. Container Security

**Tools:** Docker and Trivy.

The Docker image was assessed for vulnerabilities, package composition, and runtime security configuration.

Runtime security checks confirmed:

- The application runs as a non-root user (`appuser`).
- The host port is bound to `127.0.0.1`.
- The application health endpoint returns HTTP 200.
- All Linux capabilities were dropped in the hardened test container.
- `no-new-privileges` was enabled and verified.
- The effective, permitted, and bounding capability sets were zero in the hardened test container.

Trivy identified unresolved package-level vulnerability findings in the Debian-based container image, as well as separate Python package findings requiring further investigation.

These findings remain documented and have not been declared resolved.

### 5. Container Runtime Hardening

The hardened runtime configuration was tested successfully without breaking the application.

The following Docker options were used:

```powershell
--cap-drop ALL
--security-opt no-new-privileges:true
```

These settings reduce the privileges available to processes inside the container.

The hardened container successfully returned HTTP 200 from the `/health` endpoint.

## Automated Tests

Run the application tests using:

```powershell
python -m pytest -v
```

Current test coverage includes:

- Home endpoint response.
- Health endpoint response.

Current test result: **2 tests passed**.

## Run Locally

Install dependencies:

```powershell
pip install -r requirements-dev.txt
```

Start the application:

```powershell
python app/main.py
```

Application endpoint:

`http://127.0.0.1:5000`

Health endpoint:

`http://127.0.0.1:5000/health`

## Build and Run with Docker

Build the image:

```powershell
docker build -t secureflow-ci:v3 .
```

Run the container with hardened security options:

```powershell
docker run -d --rm `
  --name secureflow-test `
  --cap-drop ALL `
  --security-opt no-new-privileges:true `
  -p 127.0.0.1:5000:5000 `
  secureflow-ci:v3
```

Check application health:

```powershell
curl.exe http://127.0.0.1:5000/health
```

Stop the container:

```powershell
docker stop secureflow-test
```

## GitHub Actions CI/CD

GitHub Actions is integrated into the project to automate application testing and security scanning.

The workflow currently includes five jobs:

| Job | Purpose |
|---|---|
| Application Tests | Execute automated Pytest tests |
| Bandit | Perform Python static security analysis |
| Semgrep | Perform additional static security analysis |
| Gitleaks | Detect potential exposed secrets |
| Trivy | Scan dependency lockfiles for known vulnerabilities |

Security reports are uploaded as workflow artifacts where configured.

All five jobs have completed successfully in the validated workflow run.

## Current Project Status

| Component | Status |
|---|---|
| Flask application | Implemented |
| Automated tests | Passing |
| Bandit and Semgrep | Integrated and tested |
| Gitleaks | Integrated and tested |
| Dependency scanning | Integrated and tested |
| Docker runtime security | Hardened configuration tested |
| Container vulnerability investigation | Ongoing |
| GitHub Actions CI/CD | Implemented |
| Security Dashboard | Planned |

## Limitations

- The Flask development server is used for this educational project and is not intended for production deployment.
- A clean security scan does not guarantee that an application is completely secure.
- Container vulnerability findings remain unresolved and require further investigation.
- Runtime hardening reduces available privileges but does not eliminate all container security risks.
- The Security Dashboard is planned but has not yet been implemented.

## Disclaimer

This project is developed for educational and authorized security-testing purposes.
