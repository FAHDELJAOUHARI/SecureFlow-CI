\# SecureFlow-CI



\*\*A Practical DevSecOps Security Pipeline\*\*



SecureFlow-CI is a hands-on DevSecOps project designed to integrate security testing into the software development lifecycle.



The project demonstrates how static code analysis, secret detection, dependency scanning, container security assessment, and automated testing can help identify security weaknesses before deployment.



\## Project Objectives



\- Detect security issues in application source code.

\- Identify exposed secrets and sensitive information.

\- Assess third-party dependencies for known vulnerabilities.

\- Analyze Docker images for security weaknesses.

\- Execute automated application tests.

\- Collect security reports and document remediation efforts.

\- Integrate security checks into a CI/CD workflow.



\## Technology Stack



| Category | Tools |

|---|---|

| Application | Python, Flask |

| Testing | Pytest |

| SAST | Bandit, Semgrep |

| Secret Scanning | Gitleaks |

| SCA | Trivy |

| Containerization | Docker |

| Dependency Management | pip-tools |

| Version Control | Git |



\## Project Structure



```text

SecureFlow-CI/

├── app/

│   └── main.py

├── tests/

│   └── test\_app.py

├── security/

├── reports/

├── .github/

│   └── workflows/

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



\## Implemented Security Checks



\### 1. Static Application Security Testing (SAST)



Tools: Bandit and Semgrep.



A configuration issue involving binding the Flask application to all network interfaces was detected and corrected for local development.



\### 2. Secret Scanning



Tool: Gitleaks.



Initial scanning identified potential secret patterns inside the Python virtual environment.



The scanning scope was subsequently configured to exclude generated environments and reports.



Note: Excluding a path from scanning does not prove that previously detected values were harmless.



\### 3. Software Composition Analysis (SCA)



Tool: Trivy.



Application dependency lockfiles were scanned for known vulnerabilities.



No vulnerability findings were reported in the scanned dependency lockfiles.



\### 4. Container Security



Tools: Docker and Trivy.



The Docker image was assessed for vulnerabilities and runtime configuration.



Runtime checks confirmed:

\- The application runs as a non-root user.

\- The host port is bound to localhost.

\- The application health endpoint returns HTTP 200.

\- The container uses the expected network configuration.



Trivy identified unresolved package-level vulnerability findings in the container image. These findings remain documented for further investigation.



\## Automated Tests



Run the application tests using:



```powershell

python -m pytest -v

```



Current test coverage includes:

\- Home endpoint response.

\- Health endpoint response.



\## Run Locally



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



\## Build and Run with Docker



Build the image:



```powershell

docker build -t secureflow-ci:v3 .

```



Run the container:



```powershell

docker run -d --rm --name secureflow-test -p 127.0.0.1:5000:5000 secureflow-ci:v3

```



Check application health:



```powershell

curl.exe http://127.0.0.1:5000/health

```



Stop the container:



```powershell

docker stop secureflow-test

```



\## Current Project Status



| Component | Status |

|---|---|

| Flask application | Implemented |

| Automated tests | Passing |

| Bandit and Semgrep | Initial scans completed |

| Gitleaks | Initial scans completed |

| Dependency scanning | Completed |

| Docker runtime checks | Completed |

| Container vulnerability investigation | Ongoing |

| GitHub Actions CI/CD | Planned |

| Security Dashboard | Planned |



\## Limitations



\- The Flask development server is used for this educational project and is not intended for production deployment.

\- A clean scan does not guarantee that an application is completely secure.

\- Container vulnerability findings remain unresolved.

\- GitHub Actions integration and the security dashboard are not yet implemented.



\## Disclaimer



This project is developed for educational and authorized security-testing purposes.
