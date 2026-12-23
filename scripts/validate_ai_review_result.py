"""Validate AI-review artifacts and publish a status only for the current PR head."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any

from scripts.resolve_ai_review_pr import GitHubAPIError, github_get_json, github_request
from scripts.validate_ai_review_diff import (
    DEFAULT_MAX_BYTES,
    ValidationError,
    _contains_sensitive_pattern,
    _decode_text,
    _read_bounded_file,
)

RESULT_SCORE_KEYS = (
    "implementationCorrectness",
    "idiomaticity",
    "complexity",
    "testRiskCoverage",
    "documentation",
    "securitySafety",
)
STATUS_CONTEXT = "AI Code Review"
_RESULT_KEYS = {*RESULT_SCORE_KEYS, "verdict", "summary"}
_SHA_PATTERN = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", re.IGNORECASE)
_REPOSITORY_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class ResultValidationError(ValidationError):
    """Raised when the review artifact is unsafe or violates its schema."""


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ResultValidationError("review result contains duplicate keys")
        result[key] = value
    return result


def _validate_review_object(result: Any) -> dict:
    if not isinstance(result, dict) or set(result) != _RESULT_KEYS:
        raise ResultValidationError("review result has an unexpected shape")
    for key in RESULT_SCORE_KEYS:
        score = result[key]
        if type(score) not in (int, float):
            raise ResultValidationError("review scores must be numeric")
        if type(score) is float and not math.isfinite(score):
            raise ResultValidationError("review scores must be finite")
        if not 1 <= score <= 10:
            raise ResultValidationError("review scores are outside the permitted range")
    if type(result["verdict"]) is not str or result["verdict"] not in {"pass", "fail"}:
        raise ResultValidationError("review verdict is invalid")
    if type(result["summary"]) is not str:
        raise ResultValidationError("review summary must be text")
    if "\x00" in result["summary"]:
        raise ResultValidationError("review summary contains a NUL character")
    if _contains_sensitive_pattern(result["summary"]):
        raise ResultValidationError("review summary contains a prohibited credential pattern")
    return result


def validate_review_result(path: Path) -> dict:
    """Load a bounded regular JSON file and validate the exact review contract."""
    result_path = Path(os.path.abspath(path))
    content = _read_bounded_file(result_path, result_path.parent, DEFAULT_MAX_BYTES)
    text = _decode_text(content)
    try:
        result = json.loads(text, object_pairs_hook=_unique_json_object)
    except ResultValidationError:
        raise
    except (ValueError, TypeError):
        raise ResultValidationError("review result is not valid JSON") from None
    return _validate_review_object(result)


def resolve_commit_status(
    review_job_result: str,
    artifact_download_outcome: str,
    parsed_result: dict | None,
    verified_head_sha: str,
    current_head_sha: str | None,
) -> str | None:
    """Resolve the required status; never write to a head that has advanced."""
    if (
        type(verified_head_sha) is not str
        or not _SHA_PATTERN.fullmatch(verified_head_sha)
        or current_head_sha != verified_head_sha
    ):
        return None
    if review_job_result != "success" or artifact_download_outcome != "success":
        return "failure"
    try:
        result = _validate_review_object(parsed_result)
    except ResultValidationError:
        return "failure"
    return "success" if result["verdict"] == "pass" else "failure"


def build_status_payload(state: str, target_url: str | None = None) -> dict[str, str]:
    if state not in {"success", "failure"}:
        raise ValueError("commit status state must be success or failure")
    payload = {
        "state": state,
        "context": STATUS_CONTEXT,
        "description": "AI review passed" if state == "success" else "AI review failed",
    }
    if type(target_url) is str and target_url.startswith("https://"):
        payload["target_url"] = target_url
    return payload


def format_review_comment(result: dict, gate_state: str) -> str:
    result = _validate_review_object(result)
    safe_summary = result["summary"].replace("@", "@\u200b").replace("<!--", "&lt;!--").replace("-->", "--&gt;")
    rows = (
        ("Implementation Correctness", "implementationCorrectness"),
        ("Idiomaticity", "idiomaticity"),
        ("Complexity", "complexity"),
        ("Test/Risk Coverage", "testRiskCoverage"),
        ("Documentation", "documentation"),
        ("Security", "securitySafety"),
    )
    table = "\n".join(f"| {label} | {result[key]} |" for label, key in rows)
    note = ""
    if result["verdict"] == "pass" and gate_state == "failure":
        note = "\n\n> The merge gate failed because the review job or artifact processing did not complete successfully."
    return (
        f"## AI Code Review: {result['verdict']}\n\n"
        "| Criterion | Score |\n|---|---|\n"
        f"{table}\n\n{safe_summary}{note}"
    )


def _current_head_for_publish(pr: Any, repository: str, pr_number: int) -> str | None:
    if not isinstance(pr, dict):
        return None
    if type(pr.get("number")) is not int or pr.get("number") != pr_number or pr.get("state") != "open":
        return None
    base = pr.get("base")
    head = pr.get("head")
    if not isinstance(base, dict) or not isinstance(head, dict) or base.get("ref") != "master":
        return None
    base_repo = base.get("repo")
    head_repo = head.get("repo")
    if (
        not isinstance(base_repo, dict)
        or not isinstance(head_repo, dict)
        or base_repo.get("full_name") != repository
        or head_repo.get("full_name") != repository
    ):
        return None
    current_sha = head.get("sha")
    if type(current_sha) is not str or not _SHA_PATTERN.fullmatch(current_sha):
        return None
    return current_sha


def _write_step_summary(path: Path, state: str) -> None:
    if state == "stale":
        text = "AI Code Review status not published: the current PR head could not be safely verified.\n"
    else:
        text = f"AI Code Review commit status published: `{state}`.\n"
    with Path(path).open("a", encoding="utf-8", newline="\n") as summary_file:
        summary_file.write(text)


def _ensure_gate_label(repository: str, pr_number: int, gate_state: str, api_request) -> None:
    passed_label = "ai-cr:passed"
    failed_label = "ai-cr:failed"
    current_label = passed_label if gate_state == "success" else failed_label
    other_labels = {failed_label, passed_label, "ai-cr:review"} - {current_label}

    try:
        api_request(
            f"repos/{repository}/labels",
            method="POST",
            payload={
                "name": current_label,
                "color": "0e8a16" if gate_state == "success" else "b60205",
                "description": "AI code review gate result",
            },
        )
    except GitHubAPIError:
        # The label may already exist; adding it below distinguishes that from an unusable token/API.
        pass

    labels_endpoint = f"repos/{repository}/issues/{pr_number}/labels"
    api_request(labels_endpoint, method="POST", payload={"labels": [current_label]})
    try:
        response = api_request(labels_endpoint)
        labels = json.loads(response.decode("utf-8", errors="strict"))
    except (GitHubAPIError, UnicodeDecodeError, json.JSONDecodeError, AttributeError):
        raise GitHubAPIError("GitHub issue labels could not be verified") from None
    if not isinstance(labels, list):
        raise GitHubAPIError("GitHub issue labels could not be verified")

    existing_names = {item.get("name") for item in labels if isinstance(item, dict)}
    for label in other_labels & existing_names:
        encoded_label = urllib.parse.quote(label, safe="")
        api_request(f"{labels_endpoint}/{encoded_label}", method="DELETE")


def publish_status(
    repository: str,
    pr_number: int,
    verified_head_sha: str,
    review_job_result: str,
    artifact_download_outcome: str,
    result_path: Path,
    api_get_pr,
    api_request,
    target_url: str | None = None,
) -> str | None:
    """Revalidate the PR head, publish its status, then publish valid review details."""
    if type(repository) is not str or not _REPOSITORY_PATTERN.fullmatch(repository):
        raise ValueError("repository identity is invalid")
    if type(pr_number) is not int or pr_number <= 0:
        raise ValueError("pull-request number is invalid")

    current_pr = api_get_pr(f"repos/{repository}/pulls/{pr_number}")
    current_sha = _current_head_for_publish(current_pr, repository, pr_number)

    parsed_result = None
    if artifact_download_outcome == "success":
        try:
            parsed_result = validate_review_result(result_path)
        except ValidationError:
            parsed_result = None

    state = resolve_commit_status(
        review_job_result,
        artifact_download_outcome,
        parsed_result,
        verified_head_sha,
        current_sha,
    )
    if state is None:
        return None

    api_request(
        f"repos/{repository}/statuses/{verified_head_sha}",
        method="POST",
        payload=build_status_payload(state, target_url),
    )
    if parsed_result is not None:
        api_request(
            f"repos/{repository}/issues/{pr_number}/comments",
            method="POST",
            payload={"body": format_review_comment(parsed_result, state)},
        )
        _ensure_gate_label(repository, pr_number, state, api_request)
    return state


def main() -> int:
    try:
        repository = os.environ["GITHUB_REPOSITORY"]
        token = os.environ["GITHUB_TOKEN"]
        pr_number = int(os.environ["PR_NUMBER"])
        verified_head_sha = os.environ["VERIFIED_HEAD_SHA"]
        review_job_result = os.environ["REVIEW_JOB_RESULT"]
        download_outcome = os.environ["ARTIFACT_DOWNLOAD_OUTCOME"]
        result_path = Path(os.environ["REVIEW_RESULT_FILE"])
        current_pr = github_get_json(token, f"repos/{repository}/pulls/{pr_number}")
        target_url = None
        server_url = os.environ.get("GITHUB_SERVER_URL", "")
        run_id = os.environ.get("GITHUB_RUN_ID", "")
        if server_url.startswith("https://") and run_id.isdigit():
            target_url = f"{server_url.rstrip('/')}/{repository}/actions/runs/{run_id}"
        state = publish_status(
            repository,
            pr_number,
            verified_head_sha,
            review_job_result,
            download_outcome,
            result_path,
            lambda _path: current_pr,
            lambda path, **kwargs: github_request(token, path, **kwargs),
            target_url,
        )
        _write_step_summary(Path(os.environ["GITHUB_STEP_SUMMARY"]), state or "stale")
    except KeyError:
        print("AI review status not published: required runner metadata is unavailable", file=sys.stderr)
        return 1
    except (GitHubAPIError, ValueError, OSError):
        print("AI review status publication failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
