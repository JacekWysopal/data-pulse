"""Fetch and validate current PR input in the trusted, read-only review job."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

from scripts.resolve_ai_review_pr import GitHubAPIError, github_get_json, github_request
from scripts.validate_ai_review_diff import DEFAULT_MAX_BYTES, ValidationError, validate_diff, validate_metadata

_TARGET_BRANCH = "master"
_SHA_PATTERN = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", re.IGNORECASE)
_REPOSITORY_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class InputPreparationError(ValidationError):
    """Raised when current PR metadata no longer matches verified provenance."""


def _verify_current_pr(repository: str, pr_number: int, verified_head_sha: str, pr: Any) -> dict:
    if not isinstance(pr, dict) or pr.get("number") != pr_number or pr.get("state") != "open":
        raise InputPreparationError("current pull request is unavailable or closed")
    base = pr.get("base")
    head = pr.get("head")
    if not isinstance(base, dict) or not isinstance(head, dict):
        raise InputPreparationError("current pull-request refs are unavailable")
    base_repo = base.get("repo")
    head_repo = head.get("repo")
    if (
        not isinstance(base_repo, dict)
        or not isinstance(head_repo, dict)
        or base_repo.get("full_name") != repository
        or head_repo.get("full_name") != repository
    ):
        raise InputPreparationError("current pull request is not from the same repository")
    if base.get("ref") != _TARGET_BRANCH:
        raise InputPreparationError("current pull request does not target the required base branch")
    if type(head.get("ref")) is not str or not head.get("ref"):
        raise InputPreparationError("current pull-request head branch is unavailable")
    current_head_sha = head.get("sha")
    if (
        type(current_head_sha) is not str
        or not _SHA_PATTERN.fullmatch(current_head_sha)
        or current_head_sha != verified_head_sha
    ):
        raise InputPreparationError("current pull-request head has changed")

    title = pr.get("title")
    body = pr.get("body")
    if type(title) is not str or not title.strip() or (body is not None and type(body) is not str):
        raise InputPreparationError("current pull-request text is invalid")
    return {"title": title, "body": body or ""}


def _write_private_file(path: Path, content: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    descriptor = os.open(path, flags, 0o600)
    with os.fdopen(descriptor, "wb") as output_file:
        output_file.write(content)


def prepare_review_input(
    repository: str,
    pr_number: int,
    verified_head_sha: str,
    api_get_json: Callable[[str], dict],
    api_get_diff: Callable[[str], bytes],
    root: Path,
) -> dict[str, str]:
    """Return paths for bounded, validated diff and PR metadata files."""
    if type(repository) is not str or not _REPOSITORY_PATTERN.fullmatch(repository):
        raise InputPreparationError("repository identity is invalid")
    if type(pr_number) is not int or pr_number <= 0:
        raise InputPreparationError("pull-request number is invalid")
    if type(verified_head_sha) is not str or not _SHA_PATTERN.fullmatch(verified_head_sha):
        raise InputPreparationError("verified pull-request head is invalid")

    pr = api_get_json(f"repos/{repository}/pulls/{pr_number}")
    metadata = _verify_current_pr(repository, pr_number, verified_head_sha, pr)
    try:
        root_path = Path(root).resolve(strict=True)
    except OSError:
        raise InputPreparationError("runner temporary directory is unavailable") from None
    if not root_path.is_dir():
        raise InputPreparationError("runner temporary directory is unavailable")

    input_directory = Path(tempfile.mkdtemp(prefix="ai-review-input-", dir=root_path))
    metadata_path = input_directory / "pr-metadata.json"
    diff_path = input_directory / "pr.diff"
    try:
        metadata_bytes = (json.dumps(metadata, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        _write_private_file(metadata_path, metadata_bytes)
        validate_metadata(metadata_path)

        diff_bytes = api_get_diff(f"repos/{repository}/pulls/{pr_number}")
        if not isinstance(diff_bytes, bytes):
            raise ValidationError("diff API response is invalid")
        if len(diff_bytes) > DEFAULT_MAX_BYTES:
            raise ValidationError("diff exceeds the permitted size")
        _write_private_file(diff_path, diff_bytes)
        validate_diff(diff_path, input_directory, max_bytes=DEFAULT_MAX_BYTES)
    except Exception:
        shutil.rmtree(input_directory, ignore_errors=True)
        raise

    return {"diff_file": str(diff_path), "metadata_file": str(metadata_path)}


def _write_outputs(output_path: Path, prepared: dict[str, str]) -> None:
    diff_file = prepared["diff_file"]
    metadata_file = prepared["metadata_file"]
    if any(line_break in path for path in (diff_file, metadata_file) for line_break in ("\n", "\r")):
        raise InputPreparationError("runner file paths cannot be written as single-line outputs")
    output = f"diff_file={diff_file}\nmetadata_file={metadata_file}\n"
    with Path(output_path).open("a", encoding="utf-8", newline="\n") as output_file:
        output_file.write(output)


def main() -> int:
    try:
        repository = os.environ["GITHUB_REPOSITORY"]
        token = os.environ["GITHUB_TOKEN"]
        pr_number = int(os.environ["PR_NUMBER"])
        verified_head_sha = os.environ["VERIFIED_HEAD_SHA"]
        root = Path(os.environ["RUNNER_TEMP"])
        prepared = prepare_review_input(
            repository,
            pr_number,
            verified_head_sha,
            lambda path: github_get_json(token, path),
            lambda path: github_request(
                token,
                path,
                accept="application/vnd.github.diff",
                max_bytes=DEFAULT_MAX_BYTES,
            ),
            root,
        )
        _write_outputs(Path(os.environ["GITHUB_OUTPUT"]), prepared)
    except KeyError:
        print("AI review input rejected: required runner metadata is unavailable", file=sys.stderr)
        return 1
    except (GitHubAPIError, ValidationError, ValueError):
        print("AI review input rejected: current PR input could not be validated", file=sys.stderr)
        return 1
    except OSError:
        print("AI review input rejected: runner files could not be written", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
