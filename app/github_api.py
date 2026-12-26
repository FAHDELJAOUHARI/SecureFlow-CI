
"""Read-only GitHub Actions metadata access for the SecureFlow dashboard."""

import json
import os
import re

import requests

from urllib.parse import urlencode, urlsplit


OWNER = os.getenv("GITHUB_REPOSITORY_OWNER", "FAHDELJAOUHARI")
REPOSITORY = os.getenv("GITHUB_REPOSITORY_NAME", "SecureFlow-CI")
BRANCH = os.getenv("GITHUB_BRANCH", "master")
WORKFLOW_FILE = os.getenv("GITHUB_WORKFLOW_FILE", "ci.yml")

API_HOST = "api.github.com"
MAX_RESPONSE_SIZE = 5 * 1024 * 1024

BASE_PATH = f"/repos/{OWNER}/{REPOSITORY}"


def _valid_repository_config():
    """Validate repository path components before using them."""
    owner_valid = re.fullmatch(
        r"[A-Za-z0-9-]+",
        OWNER,
    )

    repository_valid = re.fullmatch(
        r"[A-Za-z0-9._-]+",
        REPOSITORY,
    )

    return bool(
        owner_valid
        and repository_valid
        and REPOSITORY not in (".", "..")
    )


def _valid_endpoint(endpoint):
    """Allow only relative GitHub API paths and simple query strings."""
    if not isinstance(endpoint, str) or not endpoint:
        return False

    if "\\" in endpoint or endpoint.startswith("//"):
        return False

    if any(ord(char) < 32 or ord(char) == 127 for char in endpoint):
        return False

    parsed = urlsplit(endpoint)

    if parsed.scheme or parsed.netloc or parsed.fragment:
        return False

    if any(part in (".", "..") for part in parsed.path.split("/")):
        return False

    return bool(
        re.fullmatch(r"[A-Za-z0-9_./-]+", parsed.path)
        and re.fullmatch(r"[A-Za-z0-9_=&%.-]*", parsed.query)
    )


def github_get(endpoint, token=None):
    """GET a validated endpoint from the fixed GitHub API host."""
    if not _valid_repository_config():
        return None

    if not _valid_endpoint(endpoint):
        return None

    parsed = urlsplit(endpoint)

    request_target = (
        f"{BASE_PATH}/{parsed.path.lstrip('/')}"
    )

    if parsed.query:
        request_target += f"?{parsed.query}"

    url = f"https://{API_HOST}{request_target}"

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "SecureFlow-CI-Dashboard",
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        with requests.get(
            url,
            headers=headers,
            timeout=(5, 15),
            verify=True,
            allow_redirects=False,
            stream=True,
        ) as response:

            if response.status_code < 200 or response.status_code >= 300:
                return None

            content_length = response.headers.get("Content-Length")

            if content_length:
                if int(content_length) > MAX_RESPONSE_SIZE:
                    return None

            body = bytearray()

            for chunk in response.iter_content(chunk_size=65536):
                if not chunk:
                    continue

                if len(body) + len(chunk) > MAX_RESPONSE_SIZE:
                    return None

                body.extend(chunk)

            return json.loads(body.decode("utf-8"))

    except (
        requests.RequestException,
        ValueError,
    ):
        return None


def get_github_ci_status():
    """Return the latest run for the configured workflow on the target branch."""
    token = os.getenv("GITHUB_TOKEN")

    if not _valid_repository_config():
        return {
            "status": "UNAVAILABLE",
            "error": "Invalid GitHub repository configuration.",
        }

    if not re.fullmatch(r"[A-Za-z0-9_.-]+", WORKFLOW_FILE):
        return {
            "status": "UNAVAILABLE",
            "error": "Invalid GitHub workflow filename.",
        }

    query = urlencode({
        "branch": BRANCH,
        "per_page": 20,
    })

    runs_data = github_get(
        f"actions/workflows/{WORKFLOW_FILE}/runs?{query}",
        token,
    )

    if not isinstance(runs_data, dict):
        return {
            "status": "UNAVAILABLE",
            "error": "Could not retrieve GitHub Actions runs.",
        }

    runs = runs_data.get("workflow_runs", [])

    if not runs:
        return {
            "status": "UNAVAILABLE",
            "error": f"No runs found for {WORKFLOW_FILE} on {BRANCH}.",
        }

    run = runs[0]

    artifacts_data = github_get(
        f"actions/runs/{run['id']}/artifacts?per_page=100",
        token,
    )

    if not isinstance(artifacts_data, dict):
        return {
            "status": "AVAILABLE",
            "workflow": run.get("name", WORKFLOW_FILE),
            "run_id": run["id"],
            "run_status": run.get("status", "unknown"),
            "conclusion": run.get("conclusion"),
            "created_at": run.get("created_at", ""),
            "url": run.get("html_url", ""),
            "artifacts": [],
            "artifacts_status": "UNAVAILABLE",
            "artifacts_error": (
                "Could not retrieve workflow artifacts. "
                "Configure GITHUB_TOKEN with Actions read access."
            ),
        }

    artifacts = []

    for item in artifacts_data.get("artifacts", []):
        artifacts.append({
            "id": item.get("id"),
            "name": item.get("name", ""),
            "size": item.get("size_in_bytes", 0),
            "expired": item.get("expired", False),
            "created_at": item.get("created_at", ""),
            "download_url": item.get("archive_download_url", ""),
        })

    return {
        "status": "AVAILABLE",
        "workflow": run.get("name", WORKFLOW_FILE),
        "run_id": run["id"],
        "run_status": run.get("status", "unknown"),
        "conclusion": run.get("conclusion"),
        "created_at": run.get("created_at", ""),
        "url": run.get("html_url", ""),
        "artifacts": artifacts,
        "artifacts_status": "AVAILABLE",
    }
