"""Safely read allow-listed JSON/SARIF reports from GitHub artifact ZIPs."""

import json
import os
from io import BytesIO
from pathlib import PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import BadZipFile, ZipFile

MAX_ARCHIVE_SIZE = 20 * 1024 * 1024
MAX_FILES = 100
MAX_UNCOMPRESSED_SIZE = 50 * 1024 * 1024


class StripAuthRedirectHandler(HTTPRedirectHandler):
    """Do not forward the GitHub API bearer token to redirect targets."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected:
            redirected.remove_header("Authorization")
        return redirected


def download_artifact(download_url, token=None):
    """Download an artifact ZIP in memory, with strict size limits."""
    token = token or os.getenv("GITHUB_TOKEN")
    if not token:
        return {"status": "UNAVAILABLE", "error": "GITHUB_TOKEN is not configured."}
    if not isinstance(download_url, str) or not download_url.startswith("https://api.github.com/"):
        return {"status": "ERROR", "error": "Artifact URL is not an approved GitHub API URL."}

    request = Request(download_url, headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "SecureFlow-CI-Dashboard",
        "Authorization": f"Bearer {token}",
    })
    try:
        with build_opener(StripAuthRedirectHandler).open(request, timeout=30) as response:
            data = response.read(MAX_ARCHIVE_SIZE + 1)
        if len(data) > MAX_ARCHIVE_SIZE:
            return {"status": "ERROR", "error": "Artifact exceeds the maximum download size."}
        return {"status": "SUCCESS", "data": data}
    except (HTTPError, URLError, TimeoutError, OSError) as error:
        return {"status": "ERROR", "error": f"Artifact download failed: {type(error).__name__}"}


def read_artifact_report(download_url, expected_filename, token=None):
    """Read one expected JSON/SARIF file without extracting the ZIP to disk."""
    result = download_artifact(download_url, token)
    if result["status"] != "SUCCESS":
        return result

    try:
        with ZipFile(BytesIO(result["data"])) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_FILES:
                return {"status": "ERROR", "error": "Artifact contains too many files."}
            if sum(entry.file_size for entry in entries) > MAX_UNCOMPRESSED_SIZE:
                return {"status": "ERROR", "error": "Artifact expands beyond the allowed size."}
            if archive.testzip() is not None:
                return {"status": "ERROR", "error": "Artifact ZIP integrity check failed."}

            matches = []
            for entry in entries:
                path = PurePosixPath(entry.filename)
                if path.is_absolute() or ".." in path.parts or "\\" in entry.filename:
                    return {"status": "ERROR", "error": "Unsafe path detected in artifact."}
                if not entry.is_dir() and path.name == expected_filename:
                    matches.append(entry)

            if len(matches) != 1:
                return {"status": "ERROR", "error": f"Expected exactly one {expected_filename} in artifact."}

            with archive.open(matches[0]) as report_file:
                report = json.loads(report_file.read().decode("utf-8"))
            return {"status": "SUCCESS", "data": report}
    except (BadZipFile, OSError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "ERROR", "error": "Artifact is not a valid ZIP containing valid JSON."}
