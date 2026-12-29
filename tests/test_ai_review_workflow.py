import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from scripts.prepare_ai_review_input import InputPreparationError, _write_outputs, prepare_review_input
from scripts.resolve_ai_review_pr import (
    GitHubAPIError,
    ProvenanceError,
    github_request,
    resolve_pull_request,
)
from scripts.validate_ai_review_diff import ValidationError, validate_diff, validate_metadata
from scripts.validate_ai_review_result import (
    RESULT_SCORE_KEYS,
    STATUS_CONTEXT,
    build_status_payload,
    publish_status,
    resolve_commit_status,
    validate_review_result,
)


class DiffValidationTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name) / "runner-temp"
        self.root.mkdir()
        self.diff_path = self.root / "pr.diff"

    def write_diff(self, content):
        self.diff_path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        return self.diff_path

    def test_accepts_nonempty_utf8_diff_inside_runner_root(self):
        diff = "diff --git a/src/checks.py b/src/checks.py\n+return True\n"
        self.write_diff(diff)

        self.assertEqual(validate_diff(self.diff_path, self.root), diff)

    def test_rejects_empty_diff(self):
        self.write_diff("")

        with self.assertRaises(ValidationError):
            validate_diff(self.diff_path, self.root)

    def test_rejects_non_git_text_as_malformed_diff(self):
        self.write_diff("this is not a diff\n")

        with self.assertRaises(ValidationError):
            validate_diff(self.diff_path, self.root)

    def test_rejects_invalid_utf8_diff(self):
        self.write_diff(b"diff --git a/x b/x\n\xff")

        with self.assertRaises(ValidationError):
            validate_diff(self.diff_path, self.root)

    def test_rejects_nul_byte_in_diff(self):
        self.write_diff(b"diff --git a/x b/x\n\x00")

        with self.assertRaises(ValidationError):
            validate_diff(self.diff_path, self.root)

    def test_rejects_diff_over_size_limit(self):
        self.write_diff("123456")

        with self.assertRaises(ValidationError):
            validate_diff(self.diff_path, self.root, max_bytes=5)

    def test_rejects_diff_outside_runner_root(self):
        outside = Path(self.temporary_directory.name) / "outside.diff"
        outside.write_text("diff", encoding="utf-8")

        with self.assertRaises(ValidationError):
            validate_diff(outside, self.root)

    def test_rejects_directory_instead_of_regular_file(self):
        with self.assertRaises(ValidationError):
            validate_diff(self.root, self.root)

    def test_rejects_symlinked_diff(self):
        target = self.root / "target.diff"
        target.write_text("diff --git a/x b/x\n", encoding="utf-8")
        link = self.root / "link.diff"
        try:
            link.symlink_to(target)
        except (NotImplementedError, OSError) as error:
            self.skipTest(f"symlink creation unavailable: {error}")

        with self.assertRaises(ValidationError):
            validate_diff(link, self.root)

    def test_rejects_known_secret_bearing_file_path(self):
        diff = "diff --git a/config/.env b/config/.env\n--- a/config/.env\n+++ b/config/.env\n+EXAMPLE=value\n"
        self.write_diff(diff)

        with self.assertRaises(ValidationError):
            validate_diff(self.diff_path, self.root)

    def test_rejects_secret_file_names_and_secret_directories(self):
        for file_path in (
            "config/secret",
            "config/.credentials",
            "secrets/runtime.yaml",
            "credentials/production.txt",
        ):
            with self.subTest(file_path=file_path):
                self.write_diff(
                    f"diff --git a/{file_path} b/{file_path}\n--- a/{file_path}\n+++ b/{file_path}\n+EXAMPLE=value\n"
                )
                with self.assertRaises(ValidationError):
                    validate_diff(self.diff_path, self.root)

    def test_rejects_synthetic_connection_string_without_echoing_value(self):
        synthetic_connection = "postgresql" + "://" + "demo:synthetic-password-123456" + "@db.invalid/app"
        self.write_diff(f"diff --git a/config.py b/config.py\n+DATABASE_URL = '{synthetic_connection}'\n")

        with self.assertRaises(ValidationError) as caught:
            validate_diff(self.diff_path, self.root)

        self.assertNotIn(synthetic_connection, str(caught.exception))

    def test_rejects_synthetic_anthropic_key_without_echoing_value(self):
        synthetic_key = "sk-ant-" + "x" * 32
        self.write_diff(f"diff --git a/src/config.py b/src/config.py\n+provider = '{synthetic_key}'\n")

        with self.assertRaises(ValidationError) as caught:
            validate_diff(self.diff_path, self.root)

        self.assertNotIn(synthetic_key, str(caught.exception))


class MetadataValidationTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.metadata_path = Path(self.temporary_directory.name) / "pr-metadata.json"

    def write_metadata(self, content):
        if isinstance(content, bytes):
            self.metadata_path.write_bytes(content)
        else:
            self.metadata_path.write_text(content, encoding="utf-8")
        return self.metadata_path

    def test_accepts_title_and_body_strings(self):
        self.write_metadata('{"title":"Add a safe parser","body":"Includes boundary tests."}')

        self.assertEqual(
            validate_metadata(self.metadata_path),
            {"title": "Add a safe parser", "body": "Includes boundary tests."},
        )

    def test_accepts_empty_body(self):
        self.write_metadata('{"title":"Safe change","body":""}')

        self.assertEqual(validate_metadata(self.metadata_path)["body"], "")

    def test_rejects_unexpected_metadata_keys(self):
        self.write_metadata('{"title":"Safe change","body":"","author":"untrusted"}')

        with self.assertRaises(ValidationError):
            validate_metadata(self.metadata_path)

    def test_rejects_non_string_metadata_values(self):
        self.write_metadata('{"title":"Safe change","body":null}')

        with self.assertRaises(ValidationError):
            validate_metadata(self.metadata_path)

    def test_rejects_duplicate_metadata_keys(self):
        self.write_metadata('{"title":"Safe change","body":"first","body":"second"}')

        with self.assertRaises(ValidationError):
            validate_metadata(self.metadata_path)

    def test_rejects_invalid_json_and_utf8(self):
        for content in (b"not-json", b"{\"title\":\"\xff\",\"body\":\"\"}"):
            with self.subTest(content=content):
                self.write_metadata(content)
                with self.assertRaises(ValidationError):
                    validate_metadata(self.metadata_path)

    def test_rejects_metadata_with_nul_byte(self):
        self.write_metadata(b'{"title":"Safe\x00change","body":""}')

        with self.assertRaises(ValidationError):
            validate_metadata(self.metadata_path)

    def test_rejects_json_escaped_nul_in_metadata(self):
        self.write_metadata(r'{"title":"Safe\u0000change","body":""}')

        with self.assertRaises(ValidationError):
            validate_metadata(self.metadata_path)

    def test_rejects_oversized_metadata(self):
        body = "x" * 262145
        self.write_metadata('{"title":"Safe change","body":"' + body + '"}')

        with self.assertRaises(ValidationError):
            validate_metadata(self.metadata_path)

    def test_rejects_synthetic_connection_string_without_echoing_value(self):
        synthetic_connection = "postgresql" + "://" + "demo:synthetic-password-123456" + "@db.invalid/app"
        self.write_metadata(
            '{"title":"Safe change","body":"' + synthetic_connection + '"}'
        )

        with self.assertRaises(ValidationError) as caught:
            validate_metadata(self.metadata_path)

        self.assertNotIn(synthetic_connection, str(caught.exception))

    def test_rejects_synthetic_anthropic_key_in_metadata_without_echoing_value(self):
        synthetic_key = "sk-ant-" + "x" * 32
        self.write_metadata(json.dumps({"title": "Safe change", "body": synthetic_key}))

        with self.assertRaises(ValidationError) as caught:
            validate_metadata(self.metadata_path)

        self.assertNotIn(synthetic_key, str(caught.exception))


class PullRequestProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.repository = "example/data-pulse"
        self.event = {"workflow_run": {"id": 101}}
        self.workflow = {"id": 41, "path": ".github/workflows/ci.yml"}
        self.associated_pr = {
            "number": 7,
            "base": {"ref": "master", "sha": "b" * 40, "repo_id": 100},
            "head": {"ref": "feature", "sha": "a" * 40, "repo_id": 100},
        }
        self.run = {
            "id": 101,
            "workflow_id": 41,
            "event": "pull_request",
            "head_sha": "c" * 40,
            "repository": {"full_name": self.repository},
            "pull_requests": [self.associated_pr],
        }
        self.current_pr = {
            "number": 7,
            "state": "open",
            "base": {
                "ref": "master",
                "sha": "b" * 40,
                "repo": {"id": 100, "full_name": self.repository},
            },
            "head": {
                "ref": "feature",
                "sha": "a" * 40,
                "repo": {"id": 100, "full_name": self.repository},
            },
        }

    def resolve(self):
        responses = {
            f"repos/{self.repository}/actions/runs/101": self.run,
            f"repos/{self.repository}/actions/workflows/ci.yml": self.workflow,
            f"repos/{self.repository}/pulls/7": self.current_pr,
        }

        def api_get(endpoint):
            return responses[endpoint]

        return resolve_pull_request(self.event, self.repository, api_get)

    def _use_real_run_pull_request_repo_shape(self):
        # GitHub's workflow-run API returns nested repo metadata with id/name/url
        # (no full_name) and no top-level repo_id on pull_requests entries.
        nested_repo = {
            "id": 100,
            "name": "data-pulse",
            "url": "https://api.github.com/repos/example/data-pulse",
        }
        for side in ("base", "head"):
            self.associated_pr[side].pop("repo_id", None)
            self.associated_pr[side]["repo"] = dict(nested_repo)

    def test_accepts_real_workflow_run_pr_repo_shape(self):
        self._use_real_run_pull_request_repo_shape()

        self.assertEqual(self.resolve(), {"pr_number": 7, "head_sha": "a" * 40})

    def test_rejects_associated_repo_mismatch_without_full_name(self):
        self._use_real_run_pull_request_repo_shape()
        self.associated_pr["base"]["repo"]["id"] = 200

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_associated_repo_name_mismatch_without_full_name(self):
        self._use_real_run_pull_request_repo_shape()
        self.associated_pr["base"]["repo"]["name"] = "other-repo"

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_accepts_exact_ci_run_and_current_same_repository_pr(self):
        self.assertEqual(self.resolve(), {"pr_number": 7, "head_sha": "a" * 40})

    def test_does_not_compare_synthetic_workflow_run_head_sha(self):
        self.run["head_sha"] = "c" * 40

        self.assertEqual(self.resolve()["head_sha"], "a" * 40)

    def test_rejects_wrong_workflow_id(self):
        self.run["workflow_id"] = 99

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_missing_workflow_id(self):
        self.workflow.pop("id")
        self.run.pop("workflow_id")

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_wrong_workflow_path(self):
        self.workflow["path"] = ".github/workflows/other.yml"

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_non_pull_request_run(self):
        self.run["event"] = "push"

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_zero_associated_prs(self):
        self.run["pull_requests"] = []

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_multiple_associated_prs(self):
        self.run["pull_requests"].append({"number": 8})

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_fork_head(self):
        self.current_pr["head"]["repo"]["full_name"] = "contributor/fork"
        self.current_pr["head"]["repo"]["id"] = 200
        self.associated_pr["head"]["repo_id"] = 200

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_wrong_base_branch(self):
        self.current_pr["base"]["ref"] = "dev"
        self.associated_pr["base"]["ref"] = "dev"

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_closed_pull_request(self):
        self.current_pr["state"] = "closed"

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_stale_associated_head_sha(self):
        self.current_pr["head"]["sha"] = "d" * 40

        with self.assertRaises(ProvenanceError):
            self.resolve()

    def test_rejects_associated_base_mismatch(self):
        self.associated_pr["base"]["ref"] = "dev"

        with self.assertRaises(ProvenanceError):
            self.resolve()


class ReviewInputPreparationTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name) / "runner-temp"
        self.root.mkdir()
        self.repository = "example/data-pulse"
        self.head_sha = "a" * 40
        self.pull_request = {
            "number": 7,
            "state": "open",
            "title": "Add a safe parser",
            "body": "Tests cover malformed and boundary values.",
            "base": {"ref": "master", "repo": {"full_name": self.repository}},
            "head": {
                "ref": "feature",
                "sha": self.head_sha,
                "repo": {"full_name": self.repository},
            },
        }
        self.diff = b"diff --git a/src/checks.py b/src/checks.py\n+return True\n"
        self.diff_calls = []

    def prepare(self, pull_request=None, diff=None):
        pr = self.pull_request if pull_request is None else pull_request
        raw_diff = self.diff if diff is None else diff
        return prepare_review_input(
            self.repository,
            7,
            self.head_sha,
            lambda endpoint: pr,
            lambda endpoint: self._get_diff(endpoint, raw_diff),
            self.root,
        )

    def _get_diff(self, endpoint, raw_diff):
        self.diff_calls.append(endpoint)
        return raw_diff

    def test_write_outputs_writes_expected_two_lines_for_safe_paths(self):
        output_path = self.root / "github-output.txt"
        prepared = {
            "diff_file": str(self.root / "pr.diff"),
            "metadata_file": str(self.root / "pr-metadata.json"),
        }

        _write_outputs(output_path, prepared)

        self.assertEqual(
            output_path.read_text(encoding="utf-8"),
            f"diff_file={prepared['diff_file']}\nmetadata_file={prepared['metadata_file']}\n",
        )

    def test_write_outputs_rejects_line_break_in_individual_path(self):
        output_path = self.root / "github-output.txt"
        safe_path = str(self.root / "safe-file")
        for field in ("diff_file", "metadata_file"):
            for line_break in ("\n", "\r"):
                with self.subTest(field=field, line_break=repr(line_break)):
                    prepared = {"diff_file": safe_path, "metadata_file": safe_path}
                    prepared[field] = f"{safe_path}{line_break}unexpected=value"

                    with self.assertRaises(InputPreparationError):
                        _write_outputs(output_path, prepared)

    def test_writes_validated_diff_and_metadata_under_runner_temp(self):
        prepared = self.prepare()

        self.assertEqual(set(prepared), {"diff_file", "metadata_file"})
        self.assertTrue(Path(prepared["diff_file"]).is_relative_to(self.root))
        self.assertTrue(Path(prepared["metadata_file"]).is_relative_to(self.root))
        self.assertEqual(Path(prepared["diff_file"]).read_bytes(), self.diff)
        self.assertEqual(
            json.loads(Path(prepared["metadata_file"]).read_text(encoding="utf-8")),
            {"title": "Add a safe parser", "body": "Tests cover malformed and boundary values."},
        )
        self.assertEqual(self.diff_calls, ["repos/example/data-pulse/pulls/7"])

    def test_rejects_stale_head_before_fetching_diff(self):
        stale_pr = {**self.pull_request, "head": {**self.pull_request["head"], "sha": "b" * 40}}

        with self.assertRaises(ValidationError):
            self.prepare(pull_request=stale_pr)

        self.assertEqual(self.diff_calls, [])

    def test_rejects_closed_or_wrong_base_pull_request(self):
        for change in (
            {"state": "closed"},
            {"base": {"ref": "dev", "repo": {"full_name": self.repository}}},
        ):
            with self.subTest(change=change):
                pr = {**self.pull_request, **change}
                with self.assertRaises(ValidationError):
                    self.prepare(pull_request=pr)
        self.assertEqual(self.diff_calls, [])

    def test_rejects_fork_pull_request_before_fetching_diff(self):
        fork_pr = {
            **self.pull_request,
            "head": {
                **self.pull_request["head"],
                "repo": {"full_name": "contributor/fork"},
            },
        }

        with self.assertRaises(ValidationError):
            self.prepare(pull_request=fork_pr)

        self.assertEqual(self.diff_calls, [])

    def test_rejects_sensitive_metadata_before_fetching_diff(self):
        scheme = "postgresql"
        separator = "://"
        user_and_password = "demo:synthetic-password-123456"
        address = "@db.invalid/app"
        pr = {**self.pull_request, "body": scheme + separator + user_and_password + address}

        with self.assertRaises(ValidationError):
            self.prepare(pull_request=pr)

        self.assertEqual(self.diff_calls, [])

    def test_rejects_sensitive_path_in_api_diff(self):
        secret_path_diff = b"diff --git a/.env b/.env\n+EXAMPLE=value\n"

        with self.assertRaises(ValidationError):
            self.prepare(diff=secret_path_diff)

    def test_rejects_invalid_utf8_api_diff(self):
        with self.assertRaises(ValidationError):
            self.prepare(diff=b"diff --git a/x b/x\n+\xff")

    def test_rejects_oversized_api_diff(self):
        with self.assertRaises(ValidationError):
            self.prepare(diff=b"diff --git a/x b/x\n+" + b"x" * 262145)


class GitHubAPITransportTests(unittest.TestCase):
    class FakeResponse:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self, limit):
            return self.body[:limit]

    def test_get_request_uses_scoped_token_and_github_api_headers(self):
        response = self.FakeResponse(b'{"id":101}')
        with patch("scripts.resolve_ai_review_pr.urllib.request.urlopen", return_value=response) as urlopen:
            body = github_request(
                "test-token",
                "repos/example/data-pulse/actions/runs/101",
                api_url="https://api.github.com",
            )

        request = urlopen.call_args.args[0]
        self.assertEqual(body, b'{"id":101}')
        self.assertEqual(request.full_url, "https://api.github.com/repos/example/data-pulse/actions/runs/101")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-token")
        self.assertEqual(request.get_header("X-github-api-version"), "2022-11-28")

    def test_post_request_encodes_json_payload(self):
        response = self.FakeResponse(b"{}")
        with patch("scripts.resolve_ai_review_pr.urllib.request.urlopen", return_value=response) as urlopen:
            github_request(
                "test-token",
                "repos/example/data-pulse/statuses/" + "a" * 40,
                method="POST",
                payload={"state": "success"},
                api_url="https://api.github.com",
            )

        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(json.loads(request.data), {"state": "success"})

    def test_rejects_oversized_response_without_echoing_body(self):
        response = self.FakeResponse(b"synthetic-response-secret-987654")
        with patch("scripts.resolve_ai_review_pr.urllib.request.urlopen", return_value=response):
            with self.assertRaises(GitHubAPIError) as caught:
                github_request(
                    "test-token",
                    "repos/example/data-pulse/pulls/7",
                    max_bytes=5,
                    api_url="https://api.github.com",
                )

        self.assertNotIn("synthetic-response-secret-987654", str(caught.exception))

    def test_rejects_http_error_without_echoing_body_or_token(self):
        response_body = "synthetic-error-content-987654"
        error = urllib.error.HTTPError(
            "https://api.github.com/repos/example/data-pulse/pulls/7",
            403,
            "forbidden",
            {},
            io.BytesIO(response_body.encode("utf-8")),
        )
        with patch("scripts.resolve_ai_review_pr.urllib.request.urlopen", side_effect=error):
            with self.assertRaises(GitHubAPIError) as caught:
                github_request(
                    "test-token",
                    "repos/example/data-pulse/pulls/7",
                    api_url="https://api.github.com",
                )

        self.assertNotIn(response_body, str(caught.exception))
        self.assertNotIn("test-token", str(caught.exception))


class ReviewResultValidationTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.result_path = Path(self.temporary_directory.name) / "ai-review.json"

    def valid_result(self, verdict="pass"):
        return {
            "implementationCorrectness": 8,
            "idiomaticity": 7,
            "complexity": 9,
            "testRiskCoverage": 8,
            "documentation": 7,
            "securitySafety": 9,
            "verdict": verdict,
            "summary": "The change is safe and has boundary tests.",
        }

    def write_result(self, result):
        self.result_path.write_text(json.dumps(result), encoding="utf-8")
        return self.result_path

    def test_accepts_complete_structured_review(self):
        result = self.valid_result()
        self.write_result(result)

        self.assertEqual(validate_review_result(self.result_path), result)

    def test_rejects_missing_or_unexpected_result_keys(self):
        missing = self.valid_result()
        missing.pop("documentation")
        extra = {**self.valid_result(), "comment": "unexpected"}

        for invalid in (missing, extra):
            with self.subTest(keys=sorted(invalid)):
                self.write_result(invalid)
                with self.assertRaises(ValidationError):
                    validate_review_result(self.result_path)

    def test_rejects_scores_outside_one_to_ten(self):
        for score in (0, 11):
            with self.subTest(score=score):
                result = self.valid_result()
                result[RESULT_SCORE_KEYS[0]] = score
                self.write_result(result)
                with self.assertRaises(ValidationError):
                    validate_review_result(self.result_path)

    def test_rejects_boolean_and_non_finite_scores(self):
        for score in (True, float("inf"), float("nan")):
            with self.subTest(score=score):
                result = self.valid_result()
                result[RESULT_SCORE_KEYS[0]] = score
                self.write_result(result)
                with self.assertRaises(ValidationError):
                    validate_review_result(self.result_path)

    def test_rejects_invalid_verdict_and_non_string_summary(self):
        invalid_verdict = self.valid_result(verdict="maybe")
        unhashable_verdict = self.valid_result(verdict=["pass"])
        invalid_summary = {**self.valid_result(), "summary": ["not", "text"]}

        for invalid in (invalid_verdict, unhashable_verdict, invalid_summary):
            with self.subTest(result=invalid):
                self.write_result(invalid)
                with self.assertRaises(ValidationError):
                    validate_review_result(self.result_path)

    def test_rejects_json_escaped_nul_in_summary(self):
        result = {**self.valid_result(), "summary": "Safe text\x00unexpected suffix"}
        self.write_result(result)

        with self.assertRaises(ValidationError):
            validate_review_result(self.result_path)

    def test_rejects_synthetic_secret_pattern_without_echoing_value(self):
        synthetic_connection = "postgresql" + "://" + "demo:synthetic-password-123456" + "@db.invalid/app"
        result = {**self.valid_result(), "summary": "Potential leak: " + synthetic_connection}
        self.write_result(result)

        with self.assertRaises(ValidationError) as caught:
            validate_review_result(self.result_path)

        self.assertNotIn(synthetic_connection, str(caught.exception))

    def test_rejects_synthetic_anthropic_key_in_summary_without_echoing_value(self):
        synthetic_key = "sk-ant-" + "x" * 32
        result = {**self.valid_result(), "summary": synthetic_key}
        self.write_result(result)

        with self.assertRaises(ValidationError) as caught:
            validate_review_result(self.result_path)

        self.assertNotIn(synthetic_key, str(caught.exception))

    def test_rejects_invalid_json_and_invalid_utf8(self):
        for content in (b"not-json", b"{\"summary\":\"\\xff\"}"):
            with self.subTest(content=content):
                self.result_path.write_bytes(content)
                with self.assertRaises(ValidationError):
                    validate_review_result(self.result_path)

    def test_maps_only_verified_structural_pass_to_success(self):
        verified_sha = "a" * 40
        current_sha = verified_sha

        self.assertEqual(
            resolve_commit_status("success", "success", self.valid_result("pass"), verified_sha, current_sha),
            "success",
        )
        self.assertEqual(
            resolve_commit_status("success", "success", self.valid_result("fail"), verified_sha, current_sha),
            "failure",
        )

    def test_maps_review_job_or_download_failure_to_failure(self):
        verified_sha = "a" * 40
        result = self.valid_result("pass")

        self.assertEqual(
            resolve_commit_status("failure", "success", result, verified_sha, verified_sha),
            "failure",
        )
        self.assertEqual(
            resolve_commit_status("success", "failure", result, verified_sha, verified_sha),
            "failure",
        )

    def test_maps_missing_or_invalid_result_to_failure(self):
        verified_sha = "a" * 40

        self.assertEqual(
            resolve_commit_status("success", "success", None, verified_sha, verified_sha),
            "failure",
        )
        self.assertEqual(
            resolve_commit_status("success", "success", {"verdict": "pass"}, verified_sha, verified_sha),
            "failure",
        )

    def test_changed_current_head_produces_no_status_on_old_sha(self):
        result = self.valid_result("pass")

        self.assertIsNone(
            resolve_commit_status("success", "success", result, "a" * 40, "b" * 40)
        )

    def test_status_payload_uses_exact_branch_protection_context(self):
        payload = build_status_payload("success", "https://github.com/example/data-pulse/actions/runs/101")

        self.assertEqual(STATUS_CONTEXT, "AI Code Review")
        self.assertEqual(payload["context"], "AI Code Review")
        self.assertEqual(payload["state"], "success")


class ReviewStatusPublishingTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.result_path = Path(self.temporary_directory.name) / "ai-review.json"
        self.repository = "example/data-pulse"
        self.pr_number = 7
        self.head_sha = "a" * 40
        self.current_pr = {
            "number": self.pr_number,
            "state": "open",
            "base": {"ref": "master", "repo": {"full_name": self.repository}},
            "head": {
                "ref": "feature",
                "sha": self.head_sha,
                "repo": {"full_name": self.repository},
            },
        }
        self.review_result = {
            "implementationCorrectness": 8,
            "idiomaticity": 7,
            "complexity": 9,
            "testRiskCoverage": 8,
            "documentation": 7,
            "securitySafety": 9,
            "verdict": "pass",
            "summary": "The change is safe and has boundary tests.",
        }

    def api_get_pr(self, endpoint):
        self.assertEqual(endpoint, f"repos/{self.repository}/pulls/{self.pr_number}")
        return self.current_pr

    def api_request(self, endpoint, **kwargs):
        self.api_calls.append((endpoint, kwargs))
        if endpoint.endswith(f"/issues/{self.pr_number}/labels") and kwargs.get("method", "GET") == "GET":
            return b"[]"
        return b"{}"

    def publish(self, review_result="present", review_job_result="success", download_outcome="success"):
        if review_result == "present":
            self.result_path.write_text(json.dumps(self.review_result), encoding="utf-8")
        self.api_calls = []
        return publish_status(
            self.repository,
            self.pr_number,
            self.head_sha,
            review_job_result,
            download_outcome,
            self.result_path,
            self.api_get_pr,
            self.api_request,
            "https://github.com/example/data-pulse/actions/runs/101",
        )

    def test_missing_artifact_publishes_failure_status_on_current_head(self):
        self.result_path.unlink(missing_ok=True)
        result = self.publish(review_result="missing", download_outcome="failure")

        self.assertEqual(result, "failure")
        self.assertEqual(len(self.api_calls), 1)
        endpoint, arguments = self.api_calls[0]
        self.assertEqual(endpoint, f"repos/{self.repository}/statuses/{self.head_sha}")
        self.assertEqual(arguments["payload"]["state"], "failure")
        self.assertEqual(arguments["payload"]["context"], "AI Code Review")

    def test_valid_result_publishes_status_comment_and_gate_label(self):
        result = self.publish()

        self.assertEqual(result, "success")
        status_endpoint, status_arguments = self.api_calls[0]
        self.assertEqual(status_endpoint, f"repos/{self.repository}/statuses/{self.head_sha}")
        self.assertEqual(status_arguments["payload"]["state"], "success")
        self.assertEqual(status_arguments["payload"]["context"], "AI Code Review")
        comment_endpoint, comment_arguments = self.api_calls[1]
        self.assertEqual(comment_endpoint, f"repos/{self.repository}/issues/{self.pr_number}/comments")
        self.assertIn("| Security | 9 |", comment_arguments["payload"]["body"])
        self.assertIn((f"repos/{self.repository}/issues/{self.pr_number}/labels", {"method": "POST", "payload": {"labels": ["ai-cr:passed"]}}), self.api_calls)

    def test_stale_current_head_publishes_no_status_or_comment(self):
        self.current_pr["head"]["sha"] = "b" * 40
        self.result_path.write_text(json.dumps(self.review_result), encoding="utf-8")
        self.api_calls = []

        result = self.publish()

        self.assertIsNone(result)
        self.assertEqual(self.api_calls, [])

    def test_invalid_artifact_publishes_failure_without_comment_or_label(self):
        self.result_path.write_text('{"verdict":"pass"}', encoding="utf-8")
        self.api_calls = []
        result = self.publish(review_result="invalid")

        self.assertEqual(result, "failure")
        self.assertEqual(len(self.api_calls), 1)
        self.assertEqual(self.api_calls[0][1]["payload"]["context"], "AI Code Review")


class WorkflowContractTests(unittest.TestCase):
    repository_root = Path(__file__).resolve().parents[1]

    def setUp(self):
        self.workflow_text = (self.repository_root / ".github/workflows/review.yml").read_text(encoding="utf-8")
        self.ci_text = (self.repository_root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.action_text = (self.repository_root / ".github/actions/ai-reviewer/action.yml").read_text(encoding="utf-8")

    def root_section(self, text, name):
        lines = text.splitlines()
        start = next(index for index, line in enumerate(lines) if line == f"{name}:")
        end = next(
            (index for index in range(start + 1, len(lines)) if lines[index] and not lines[index].startswith(" ")),
            len(lines),
        )
        return lines[start:end]

    def job_block(self, name):
        lines = self.root_section(self.workflow_text, "jobs")
        start = next(index for index, line in enumerate(lines) if line == f"  {name}:")
        end = next(
            (
                index
                for index in range(start + 1, len(lines))
                if lines[index].startswith("  ") and not lines[index].startswith("    ") and lines[index].endswith(":")
            ),
            len(lines),
        )
        return lines[start:end]

    def job_permissions(self, job):
        start = next(index for index, line in enumerate(job) if line == "    permissions:")
        permissions = {}
        for line in job[start + 1 :]:
            if not line.startswith("      "):
                break
            key, value = line.strip().split(":", 1)
            permissions[key] = value.strip()
        return permissions

    def job_steps(self, job):
        steps_start = next(index for index, line in enumerate(job) if line == "    steps:")
        steps = []
        current = []
        for line in job[steps_start + 1 :]:
            if line.startswith("      - "):
                if current:
                    steps.append(current)
                current = [line]
            elif current:
                current.append(line)
        if current:
            steps.append(current)
        return steps

    def named_step(self, job, name):
        return next(step for step in self.job_steps(job) if step[0] == f"      - name: {name}")

    def test_helper_module_entrypoints_reach_safe_missing_metadata_handling(self):
        expected_errors = {
            "scripts.prepare_ai_review_input": "AI review input rejected: required runner metadata is unavailable\n",
            "scripts.validate_ai_review_result": "AI review status not published: required runner metadata is unavailable\n",
        }
        for module, expected_error in expected_errors.items():
            with self.subTest(module=module):
                result = subprocess.run(
                    [sys.executable, "-m", module],
                    cwd=self.repository_root,
                    env={},
                    capture_output=True,
                    text=True,
                    check=False,
                )

                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, expected_error)

    def test_workflow_invokes_helpers_as_python_modules(self):
        self.assertIn("run: python -m scripts.prepare_ai_review_input", self.workflow_text)
        self.assertIn("run: python -m scripts.validate_ai_review_result", self.workflow_text)

    def test_replacement_has_only_trusted_workflow_run_trigger(self):
        on_lines = self.root_section(self.workflow_text, "on")
        trigger_keys = [
            line.strip().split(":", 1)[0]
            for line in on_lines[1:]
            if line.startswith("  ") and not line.startswith("    ")
        ]

        self.assertEqual(trigger_keys, ["workflow_run"])
        self.assertIn('    workflows: ["CI"]', on_lines)
        self.assertIn("    types: [completed]", on_lines)
        self.assertNotIn("workflow_dispatch", self.workflow_text)
        self.assertNotIn("pull_request_target", self.workflow_text)
        self.assertRegex(self.workflow_text, r"(?m)^permissions:\s*\{\}\s*$")
        self.assertNotIn("GH_TOKEN", self.workflow_text)

    def test_concurrency_group_isolates_push_run_from_pull_request_run(self):
        section = "\n".join(self.root_section(self.workflow_text, "concurrency"))
        self.assertIn("github.event.workflow_run.event", section)
        self.assertIn("github.event.workflow_run.pull_requests[0].number || github.event.workflow_run.id", section)

    def test_jobs_keep_github_permissions_separated(self):
        resolve = self.job_block("resolve")
        review = self.job_block("review")
        publish = self.job_block("publish")

        self.assertEqual(
            self.job_permissions(resolve),
            {"actions": "read", "contents": "read", "pull-requests": "read"},
        )
        self.assertEqual(self.job_permissions(review), {"contents": "read", "pull-requests": "read"})
        self.assertEqual(
            self.job_permissions(publish),
            {
                "contents": "read",
                "actions": "read",
                "pull-requests": "write",
                "issues": "write",
                "statuses": "write",
            },
        )
        for name in ("resolve", "review", "publish"):
            block = self.job_block(name)
            self.assertEqual("secrets.ALIBABA_TOKEN_PLAN_API_KEY" in "\n".join(block), name == "review")
            self.assertIn("ref: ${{ github.sha }}", "\n".join(block))
        checkout_refs = [
            line.strip().split(":", 1)[1].strip()
            for line in self.workflow_text.splitlines()
            if line.strip().startswith("ref:")
        ]
        self.assertEqual(checkout_refs, ["${{ github.sha }}"] * 3)
        self.assertNotIn("AI_REVIEW_ENABLED", "\n".join(resolve))
        self.assertIn("environment: ai-review", "\n".join(review))
        self.assertIn("vars.AI_REVIEW_ENABLED == 'true'", "\n".join(review))

    def test_publisher_runs_after_failed_download_and_handles_status(self):
        publish = self.job_block("publish")
        steps = self.job_steps(publish)
        download_index = next(
            index for index, step in enumerate(steps) if any("id: download" in line for line in step)
        )
        status_index = next(index for index, step in enumerate(steps) if "name: Publish AI review status" in step[0])
        download = steps[download_index]
        status = steps[status_index]

        self.assertRegex("\n".join(publish), r"(?m)^    if: always\(\) && ")
        self.assertIn("continue-on-error: true", "\n".join(download))
        self.assertEqual(status_index, download_index + 1)
        self.assertIn("if: always()", "\n".join(status))
        self.assertIn("${{ needs.review.result }}", "\n".join(status))
        self.assertIn("${{ steps.download.outcome }}", "\n".join(status))
        self.assertIn("AI_REVIEW_ENABLED", "\n".join(publish))
        self.assertIn("needs.resolve.outputs.pr_number != ''", "\n".join(publish))
        self.assertIn("needs.resolve.outputs.head_sha != ''", "\n".join(publish))

    def test_workflow_actions_are_pinned_to_full_commit_shas(self):
        for text in (self.workflow_text, self.ci_text, self.action_text):
            for line in text.splitlines():
                match = re.search(r"\buses:\s*([^\s#]+)", line)
                if not match:
                    continue
                action = match.group(1)
                if action.startswith("./") or action.startswith("docker://"):
                    continue
                self.assertRegex(action, r"^[^@]+@[0-9a-f]{40}$", msg=line)
                self.assertIn("# v", line, msg=line)

    def test_ci_runs_offline_contract_tests_before_django_tests(self):
        contract_command = "python -m unittest discover -s tests -p 'test_ai_review_workflow.py' -v"
        self.assertIn(contract_command, self.ci_text)
        self.assertLess(self.ci_text.index(contract_command), self.ci_text.index("python manage.py test monitor"))
        self.assertRegex(self.ci_text, r"(?m)^permissions:\n  contents: read$")
        self.assertNotRegex(self.ci_text, r"(?m)^\s+(?:contents|pull-requests|issues|statuses):\s*write\s*$")

    def test_composite_action_accepts_trusted_metadata_file(self):
        self.assertIn("pr-metadata-file:", self.action_text)
        self.assertIn("PR_METADATA_FILE:", self.action_text)
        self.assertIn("pr-metadata-file:", self.workflow_text)
        self.assertIn("python -m scripts.prepare_ai_review_input", self.workflow_text)

    def test_composite_action_uses_evaluated_alibaba_provider_defaults(self):
        combined = self.action_text + "\n" + self.workflow_text
        self.assertIn("ALIBABA_TOKEN_PLAN_API_KEY", self.action_text)
        self.assertIn("ALIBABA_TOKEN_PLAN_API_KEY", self.workflow_text)
        self.assertIn(
            "https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1",
            self.action_text,
        )
        self.assertIn("qwen3.8-flash", self.action_text)
        self.assertNotIn("ANTHROPIC_API_KEY", combined)
        review_js = (self.repository_root / ".github/actions/ai-reviewer/dist/review.js").read_text(encoding="utf-8")
        self.assertIn('"prompts", "review.txt"', review_js)
        self.assertIn("qwen3.8-flash", review_js)


if __name__ == "__main__":
    unittest.main()
