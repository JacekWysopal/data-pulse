"""Resolve an Actions run to one current, trusted same-repository PR."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

CI_WORKFLOW_PATH = ".github/workflows/ci.yml"
TARGET_BRANCH = "master"
_SHA_PATTERN = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", re.IGNORECASE)
_REPOSITORY_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class ProvenanceError(ValueError):
    """Raised when a source run cannot be tied to one current trusted PR."""


class GitHubAPIError(RuntimeError):
    """Raised for an API failure without retaining response content."""


def _positive_integer(value: Any) -> bool:
    return type(value) is int and value > 0


def _repository_name(value: Any) -> str:
    if type(value) is not str or not _REPOSITORY_PATTERN.fullmatch(value):
        raise ProvenanceError("repository identity is invalid")
    return value


def _require_object(value: Any, message: str) -> dict:
    if not isinstance(value, dict):
        raise ProvenanceError(message)
    return value


def _require_ref(side: dict, name: str) -> str:
    value = side.get("ref")
    if type(value) is not str or not value:
        raise ProvenanceError(f"{name} branch is unavailable")
    return value


def _check_repository_side(associated: dict, current: dict, repository: str, name: str) -> None:
    current_repo = _require_object(current.get("repo"), f"current {name} repository is unavailable")
    if current_repo.get("full_name") != repository:
        raise ProvenanceError(f"current {name} is not in the repository")

    current_repo_id = current_repo.get("id")
    associated_repo = associated.get("repo")
    if associated_repo is not None:
        associated_repo = _require_object(associated_repo, f"associated {name} repository is invalid")
        associated_full_name = associated_repo.get("full_name")
        if associated_full_name is not None and associated_full_name != repository:
            raise ProvenanceError(f"associated {name} is not in the repository")
        associated_name = associated_repo.get("name")
        if associated_name is not None and associated_name != repository.split("/", 1)[1]:
            raise ProvenanceError(f"associated {name} is not in the repository")
        associated_nested_id = associated_repo.get("id")
        if associated_nested_id is not None and current_repo_id is not None:
            if associated_nested_id != current_repo_id:
                raise ProvenanceError(f"associated {name} repository does not match the current PR")
        if associated_full_name is None and associated_name is None and associated_nested_id is None:
            raise ProvenanceError(f"associated {name} repository is unavailable")

    associated_repo_id = associated.get("repo_id")
    if associated_repo_id is not None and current_repo_id is not None:
        if associated_repo_id != current_repo_id:
            raise ProvenanceError(f"associated {name} repository does not match the current PR")


def resolve_pull_request(
    event: dict,
    repository: str,
    api_get: Callable[[str], dict],
) -> dict[str, Any]:
    """Return verified PR number/head SHA; never trust the run's synthetic head SHA."""
    repository = _repository_name(repository)
    event_object = _require_object(event, "workflow event is invalid")
    workflow_run_event = _require_object(event_object.get("workflow_run"), "workflow-run metadata is missing")
    run_id = workflow_run_event.get("id")
    if not _positive_integer(run_id):
        raise ProvenanceError("workflow-run identifier is invalid")

    run = _require_object(api_get(f"repos/{repository}/actions/runs/{run_id}"), "workflow-run response is invalid")
    workflow = _require_object(
        api_get(f"repos/{repository}/actions/workflows/ci.yml"), "CI workflow response is invalid"
    )
    if not _positive_integer(run.get("id")) or run.get("id") != run_id:
        raise ProvenanceError("workflow-run identifier does not match the event")
    workflow_id = workflow.get("id")
    if (
        workflow.get("path") != CI_WORKFLOW_PATH
        or not _positive_integer(workflow_id)
        or not _positive_integer(run.get("workflow_id"))
        or run.get("workflow_id") != workflow_id
    ):
        raise ProvenanceError("source run is not from the trusted CI workflow")
    if run.get("event") != "pull_request":
        raise ProvenanceError("source run is not a pull-request event")

    run_repository = _require_object(run.get("repository"), "source run repository is unavailable")
    if run_repository.get("full_name") != repository:
        raise ProvenanceError("source run belongs to another repository")

    associated_prs = run.get("pull_requests")
    if not isinstance(associated_prs, list) or len(associated_prs) != 1:
        raise ProvenanceError("source run must be associated with exactly one pull request")
    associated_pr = _require_object(associated_prs[0], "associated pull request is invalid")
    pr_number = associated_pr.get("number")
    if not _positive_integer(pr_number):
        raise ProvenanceError("associated pull-request number is invalid")

    current_pr = _require_object(
        api_get(f"repos/{repository}/pulls/{pr_number}"), "current pull-request response is invalid"
    )
    if current_pr.get("number") != pr_number or current_pr.get("state") != "open":
        raise ProvenanceError("pull request is no longer open or has a different number")

    associated_base = _require_object(associated_pr.get("base"), "associated base metadata is unavailable")
    associated_head = _require_object(associated_pr.get("head"), "associated head metadata is unavailable")
    current_base = _require_object(current_pr.get("base"), "current base metadata is unavailable")
    current_head = _require_object(current_pr.get("head"), "current head metadata is unavailable")

    if _require_ref(associated_base, "associated base") != TARGET_BRANCH:
        raise ProvenanceError("pull request does not target the required base branch")
    if _require_ref(current_base, "current base") != TARGET_BRANCH:
        raise ProvenanceError("pull request does not target the required base branch")
    if _require_ref(associated_base, "associated base") != _require_ref(current_base, "current base"):
        raise ProvenanceError("associated and current base branches do not match")

    associated_head_ref = _require_ref(associated_head, "associated head")
    current_head_ref = _require_ref(current_head, "current head")
    if associated_head_ref != current_head_ref:
        raise ProvenanceError("associated and current head branches do not match")

    associated_head_sha = associated_head.get("sha")
    current_head_sha = current_head.get("sha")
    if (
        type(associated_head_sha) is not str
        or not _SHA_PATTERN.fullmatch(associated_head_sha)
        or associated_head_sha != current_head_sha
    ):
        raise ProvenanceError("associated and current pull-request heads do not match")

    _check_repository_side(associated_base, current_base, repository, "base")
    _check_repository_side(associated_head, current_head, repository, "head")
    return {"pr_number": pr_number, "head_sha": current_head_sha}


def _api_url(path: str, base_url: str | None = None) -> str:
    base_url = (base_url or os.environ.get("GITHUB_API_URL", "https://api.github.com")).rstrip("/")
    parsed = urlsplit(base_url)
    path_parts = urlsplit(path)
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or path_parts.scheme
        or path_parts.netloc
        or path_parts.query
        or path_parts.fragment
        or "\n" in path
        or "\r" in path
    ):
        raise GitHubAPIError("GitHub API URL is invalid")
    return f"{base_url}/{path.lstrip('/')}"


def github_request(
    token: str,
    path: str,
    *,
    method: str = "GET",
    accept: str = "application/vnd.github+json",
    payload: dict | None = None,
    max_bytes: int = 1048576,
    api_url: str | None = None,
) -> bytes:
    if not token:
        raise GitHubAPIError("GitHub token is unavailable")
    if type(max_bytes) is not int or max_bytes <= 0:
        raise GitHubAPIError("GitHub API response limit is invalid")
    request_method = method.upper()
    if request_method not in {"GET", "POST", "DELETE"}:
        raise GitHubAPIError("GitHub API method is not allowed")

    headers = {
        "Accept": accept,
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "DataPulse-AI-Review",
    }
    request_body = None
    if payload is not None:
        request_body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(
        _api_url(path, api_url),
        data=request_body,
        headers=headers,
        method=request_method,
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = response.read(max_bytes + 1)
    except urllib.error.HTTPError as error:
        raise GitHubAPIError(f"GitHub API returned HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise GitHubAPIError("GitHub API request failed") from None
    if len(body) > max_bytes:
        raise GitHubAPIError("GitHub API response exceeds the permitted size")
    return body


def github_get_json(token: str, path: str, max_bytes: int = 1048576) -> dict:
    body = github_request(token, path, max_bytes=max_bytes)
    try:
        data = json.loads(body.decode("utf-8", errors="strict"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise GitHubAPIError("GitHub API response is invalid") from None
    if not isinstance(data, dict):
        raise GitHubAPIError("GitHub API response is invalid")
    return data


def _write_outputs(output_path: Path, summary_path: Path, result: dict[str, Any]) -> None:
    output = f"pr_number={result['pr_number']}\nhead_sha={result['head_sha']}\n"
    summary = (
        "## AI review provenance\n\n"
        f"Verified same-repository PR #{result['pr_number']} targeting `master`.\n\n"
        f"Verified current head SHA: `{result['head_sha']}`.\n"
    )
    with Path(output_path).open("a", encoding="utf-8", newline="\n") as output_file:
        output_file.write(output)
    with Path(summary_path).open("a", encoding="utf-8", newline="\n") as summary_file:
        summary_file.write(summary)


def main() -> int:
    try:
        event_path = Path(os.environ["GITHUB_EVENT_PATH"])
        repository = _repository_name(os.environ["GITHUB_REPOSITORY"])
        token = os.environ["GITHUB_TOKEN"]
        output_path = Path(os.environ["GITHUB_OUTPUT"])
        summary_path = Path(os.environ["GITHUB_STEP_SUMMARY"])
        try:
            event = json.loads(event_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            raise ProvenanceError("workflow event file is invalid") from None
        result = resolve_pull_request(event, repository, lambda path: github_get_json(token, path))
        _write_outputs(output_path, summary_path, result)
    except (KeyError, GitHubAPIError, ProvenanceError, OSError) as error:
        print(f"AI review provenance rejected: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
