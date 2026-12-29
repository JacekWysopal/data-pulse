# Champion AI Review Gate — Implementation Plan

> For agentic workers: follow `/10x-implement champion-review-gate phase <n>` one phase at a time. Use test-first changes and pause at each Manual Verification gate. If implementing outside the 10x workflow, use `superpowers:executing-plans`.

**Goal:** Complete the existing M5L3 implementation so a stable evaluation set checks the reviewer and every same-repository PR to `master` receives a required AI status, without running PR-controlled code with secrets or write permissions.

**Architecture:** Keep the existing composite action and structured `pass`/`fail` output. Evaluate the unchanged prompt with an active replacement candidate, then use a trusted `workflow_run` after the existing read-only `CI` workflow. The privileged workflow fetches the diff to a file, never checks out the PR head, separates the Anthropic key from GitHub write permissions, and remains disabled until owner prerequisites pass.

**Tech Stack:** GitHub Actions, Node 24, existing Anthropic Messages API integration, Promptfoo.

**Spec:** `context/certification/design.md`; `context/changes/champion-review-gate/research.md`; prior implementation `context/changes/ci-cd-code-review/plan.md`.

## Global Constraints

- Never add `ANTHROPIC_API_KEY` or any other credential to repository files, commits, screenshots, artifacts, comments, or logs. Do not send secrets, connection strings, production data, or credential-bearing PR content to Anthropic; the owner must confirm the repository's PR content is approved for this processing.
- The existing `CI` workflow on PRs must remain read-only (`contents: read`) and must not receive the Anthropic key or GitHub write permissions.
- The privileged reviewer listens only to completed runs of the exact `.github/workflows/ci.yml` workflow; verify its workflow ID and PR metadata before processing.
- Until the trusted replacement is on the repository default branch, never manually dispatch the **currently deployed legacy version** of `.github/workflows/review.yml`: its `workflow_dispatch` trigger is active, checks out the selected ref, and exposes a write-capable `GH_TOKEN` plus the action secret. The local working copy may already contain the replacement, but that does not change GitHub's deployed workflow. `AI_REVIEW_ENABLED` does not guard the legacy workflow. The owner must disable it in GitHub or otherwise ensure no untrusted ref can be dispatched before replacement.
- Never use `pull_request_target`. No job with a secret or GitHub write permission may checkout or execute a PR head.
- Store the key in the `ai-review` GitHub Environment. Restrict deployments to the trusted `workflow_run` ref verified on a real run (normally the repository default branch; it may not be target branch `master`); the owner must confirm the default branch/ref before adding the secret. Keep `AI_REVIEW_ENABLED` unset until the candidate evaluation and GitHub configuration pass.
- Separate capabilities: the resolver has read-only GitHub permissions and no secret; the review job has read-only GitHub permissions plus the Anthropic key; the publish job has only required GitHub write permissions and no Anthropic key.
- Fetch the diff through the GitHub API into a file. Accept only strict UTF-8, regular files no larger than 262144 bytes; fail closed on missing, invalid, stale, or oversized input.
- Keep the gate on the structured `verdict` field, never on `summary` text; publish the `AI Code Review` commit status on the verified PR head SHA.
- Pass multiline diffs through files; do not place them in one-line `$GITHUB_OUTPUT` values. PR title/body must be passed through a JSON metadata file or collision-safe environment-file delimiters, never shell interpolation.
- Pin every third-party GitHub Action to a full SHA with its release tag in a comment.
- The configured production model is retired. Do not change the production prompt/model or enable the workflow until the active candidate passes the fixed evaluation.
- No change to Django application behavior.

## Review Focus

- A missing key, API error, malformed review JSON, missing verdict, unavailable artifact, oversized/invalid diff, or detected secret-bearing input must fail closed and must not create a passing status; never log a matched secret value.
- `pass` and `fail` are the only allowed verdicts; status and labels must never be inferred from natural-language summary text.
- The source workflow ID, same-repository PR, target branch `master`, open state, and current PR head SHA must be verified; stale or fork runs must not publish a passing status.
- The SQL-injection fixture must be rejected and the safe fixture must produce a valid structured review.
- No untrusted PR title/body/diff may be interpolated into shell source; the diff is a validated file and metadata is passed through safe files/environment values.
- Fork PRs remain manual. Do not use an unsafe event or run PR-controlled code with the API key or GitHub write permissions.

## Overview

S-33 is a follow-up to the already implemented `ci-cd-code-review` change. It does not rebuild the reviewer. It creates repeatable prompt-quality evidence, consumes the existing read-only PR CI run through a trusted `workflow_run`, and closes the manual merge-gate setup through a separate owner checklist.

## Current State Analysis

- At plan start, `.github/workflows/review.yml` had an active `workflow_dispatch` trigger despite a misleading `DISABLED` comment. That legacy version checked out the selected ref, set write-capable `GH_TOKEN`, and referenced `ANTHROPIC_API_KEY`; it must not be dispatched from an untrusted ref. The local working copy has since been replaced by the trusted `workflow_run` design, but the version deployed in GitHub/default branch remains unverified and must be treated as legacy until the owner confirms the replacement is present there. `AI_REVIEW_ENABLED` does not guard the deployed legacy workflow.
- The old direct-PR plan checks out the merge tree and invokes `.github/actions/ai-reviewer` with `ANTHROPIC_API_KEY`; the job-wide `GH_TOKEN` also has write permissions. A PR can change the local action, so this path is unsafe and must not be enabled.
- `.github/workflows/ci.yml` already runs PR code with `contents: read`, synthetic app settings, no API key, and no GitHub write permissions. Its completed PR run can trigger a trusted `workflow_run` consumer, whose workflow ref is the repository default branch.
- `.github/actions/ai-reviewer/action.yml` and `dist/review.js` use forced tool schema and the current model default `claude-3-5-haiku-20241022`, which Anthropic retired on 2026-02-19.
- The promptfoo config and synthetic fixtures now exist. The evaluation candidates are `claude-haiku-5-5` (reviewer) and `claude-sonnet-5-5` (rubric grader); owner access and evaluation are pending. Promptfoo is pinned to `0.126.0`, whose published tool-use output nests review fields under `.input`.
- `context/changes/ci-cd-code-review/` is marked implemented and explicitly deferred Promptfoo plus branch protection. This slice closes those items without rewriting its history.

## Desired End State

A fixed synthetic diff set evaluates the unchanged prompt using the active replacement candidate, JSON/rubric assertions, and JavaScript assertions against `output.input`. The existing read-only CI run is the trigger source. A trusted `workflow_run` consumer queries the completed run through the REST API, verifies its workflow ID and exactly one associated same-repository PR to `master`, then verifies the current open PR head/base before acting. It fetches the diff to a bounded file and never checks out or executes the PR head. The read-only resolver publishes verified PR number/head outputs; the review job has the environment-scoped API key and read-only GitHub permissions; the publisher has GitHub write permissions but no API key. The owner restricts the Environment to the actual trusted workflow-run ref (normally the default branch) after confirming it on a real run. Once enabled by the owner, the consumer comments with the six scores and summary, applies the correct label, and sets `AI Code Review` commit status from the structural verdict. Missing, invalid, stale, or failed input cannot pass.

### Key Discoveries

- Direct `pull_request` execution of the local composite action would expose a secret and write-capable token to PR-controlled action code; the plan must use trusted `workflow_run` code instead.
- The previous configured model is retired, so the candidate evaluation is not a baseline for a working production model and must precede any runtime model switch.
- Promptfoo `0.126.0` serializes forced `tool_use` as JSON with the schema fields under `.input`; assertions must follow that published package contract.
- The existing CI workflow is already a read-only PR stage; reusing it avoids adding a second PR artifact producer.
- GitHub Environment setup, owner-run evaluation, branch protection, and real PR evidence cannot be proven from a local YAML change.

## What We're NOT Doing

- No new AI reviewer, provider abstraction, model comparison matrix, or plan-adherence workflow.
- No `pull_request_target`, fork secrets, GitHub App, or artifact supplied by PR code.
- No production prompt/model switch or workflow activation before the fixed candidate evaluation passes.
- No PR checkout or PR-controlled code execution in the privileged workflow.
- No change to Django application behavior.

## Implementation Approach

The candidate evaluation config and synthetic fixtures are prepared first; the retired production model is not run. The owner must run Promptfoo `0.126.0` with the candidate pair and confirm account access. In parallel, local security scaffolding and regression tests may be built while `AI_REVIEW_ENABLED` remains unset and the `ai-review` environment secret is absent. The production prompt/model switch and real PR activation remain gated on the owner-run evaluation and GitHub configuration. The trusted workflow listens to the existing read-only `CI` run, verifies its workflow ID and PR metadata, fetches the diff into a file, and separates the read-only review job from the write-capable publish job.

## Phase 1: Promptfoo evaluation for the replacement reviewer

### Overview

Create a reproducible evaluation of the replacement candidate before changing the production prompt or model, using synthetic diffs and the rubric template already present in the repository. The current production model is retired; do not attempt to call it or describe the candidate run as a baseline for a working production model.

### Changes Required:

#### 1. Prompt copy, evaluation configuration, and fixtures

**Files**: Verify the existing `.github/actions/ai-reviewer/prompts/review.txt`, `.github/actions/ai-reviewer/promptfooconfig.yaml`, and synthetic fixtures under `.github/actions/ai-reviewer/fixtures/`; create only an asset that is genuinely missing.

**Intent**: Measure the current reviewer rubric/model on repeatable cases before changing the production action.

**Contract**: Verify that the existing `prompts/review.txt` is a verbatim copy of the current Polish six-criterion system prompt; do not edit `dist/review.js` or production prompt wording in this step. Verify the existing configuration uses reviewer candidate `claude-haiku-5-5` and separate grader `claude-sonnet-5-5`, and is pinned to Promptfoo `0.126.0`; change an asset only to fix a verified mismatch. Include a safe, well-tested change and a SQL-injection/security regression. Assert valid JSON (`is-json`), rubric coverage (`llm-rubric`), and the exact binding verdict with JavaScript against `JSON.parse(output).input`. Fixtures contain no production code or secrets. This is a candidate evaluation, not a baseline for the retired production model.

### Success Criteria:

#### Automated Verification:

- The prompt/config/fixture files exist and contain no credentials.

#### Manual Verification:

- Run `npx --yes promptfoo@0.126.0 eval -c .github/actions/ai-reviewer/promptfooconfig.yaml` from the owner's environment; confirm the safe and unsafe candidate assertions pass without sharing or echoing the key.
- Confirm the prompt file is an exact copy of the existing rubric and both candidate model IDs are available to the configured account.

**Implementation Note**: Do not run the retired production model. The candidate IDs in the Promptfoo config are evaluation-only. Do not update the production model or activate the privileged workflow until the owner records a passing fixed-suite result and verifies the GitHub Environment configuration. If a candidate is unavailable or fails, select a supported replacement and rerun the same fixed suite.

---

## Phase 2: Share the evaluated prompt and enable the PR gate

### Overview

Build and test the secure replacement locally while its review/publish jobs remain gated. The version currently deployed in GitHub/default branch may still have an active legacy `workflow_dispatch`; the owner must disable it in GitHub until the replacement is on the default branch and must not dispatch it from an untrusted ref (`AI_REVIEW_ENABLED` does not guard it). After the candidate evaluation passes and the owner configures the protected environment, the runtime may switch to the evaluated prompt/model and the owner may enable live PR processing. Local scaffolding must not create or expose a secret, set `AI_REVIEW_ENABLED`, or run the privileged review job during this phase.

### Changes Required:

#### 1. Runtime prompt source

**File**: `.github/actions/ai-reviewer/dist/review.js`

**Intent**: Ensure the production reviewer uses the exact prompt text that passed the evaluation.

**Contract**: After the candidate evaluation passes, load `.github/actions/ai-reviewer/prompts/review.txt` relative to the trusted action directory. Preserve the six-criterion prompt text, JSON schema/tool-use contract, API request, and stdout JSON shape. Set both the action input default and script fallback to the exact evaluated candidate only after owner verification; do not run the retired model.

#### 2. Trusted workflow-run gate

**Files**: `.github/workflows/review.yml`, `.github/workflows/ci.yml`

**Intent**: Review same-repository PRs to `master` without executing PR-controlled code in a job that has the Anthropic key or GitHub write permissions.

**Contract**: Replace the active legacy `workflow_dispatch` workflow with a trigger only on `workflow_run` completion for the existing `CI` workflow; remove the old dispatch trigger and job-wide `GH_TOKEN` path. Until the trusted replacement is present on the default branch, the owner disables the old workflow in GitHub and does not dispatch it from an untrusted ref. `AI_REVIEW_ENABLED` gates only the replacement review/publish jobs, not the legacy workflow. Never use `pull_request_target`. Keep `.github/workflows/ci.yml` read-only (`contents: read`) and add the standard-library workflow contract tests there. Set workflow-level `permissions` to none, then grant only `contents: read`, `actions: read`, and `pull-requests: read` to `resolve`; `contents: read` and `pull-requests: read` to `review`; and `contents: read`, `actions: read`, `pull-requests: write`, `issues: write`, and `statuses: write` to `publish`. The `review` job alone receives the Anthropic key; `resolve` and `publish` must not. The `workflow_run` definition and checked-out files must come from the trusted repository default-branch commit (`github.sha`); do not assume that branch is `master`, and never checkout the PR SHA.

The read-only `resolve` job is not gated by `AI_REVIEW_ENABLED`, so the owner can inspect real hosted metadata while review remains disabled. It reads `workflow_run.id`, queries `GET /repos/{owner}/{repo}/actions/runs/{run_id}` and the workflow metadata for `.github/workflows/ci.yml`, and verifies the exact workflow ID, `event == pull_request`, exactly one associated PR in the run's `pull_requests` array, same-repository head and base, target base `master`, open current PR state, and matching PR number/base/head. Compare the associated PR's `head.sha` with the current PR record's `head.sha`; do not compare the run's `head_sha`, which may be a synthetic merge commit. Only after these checks, emit the verified PR number and head SHA as job outputs and a sanitized summary; do not log full API responses, fetch a diff, or upload an input artifact in this job. If provenance cannot be verified, produce no PR outputs and fail/skip closed.

The `review` job runs only when `AI_REVIEW_ENABLED == 'true'` and `resolve` succeeded. It checks out only the trusted workflow-run commit, uses the `ai-review` Environment, and has read-only GitHub permissions. Before invoking the composite action, `scripts/prepare_ai_review_input.py` re-fetches the current PR, confirms it is still open on the verified base/head, fetches its diff through the API into a bounded file, writes title/body to `pr-metadata.json`, and validates the input. The diff and metadata stay as files in the trusted job; never checkout the PR head or put the diff in `$GITHUB_OUTPUT`. Pass the API key only to the composite-action step. Upload only the returned structured JSON as `ai-review-result`.

The `publish` job has only `contents: read`, `actions: read`, `statuses: write`, `pull-requests: write`, and `issues: write`, but no Anthropic key. It has job-level `if: always()` and is gated by `AI_REVIEW_ENABLED`, successful provenance resolution, and non-empty verified PR outputs, so a failed/skipped review cannot suppress the required failure status. It revalidates the current PR head; if the PR has advanced, do not publish a status on the stale SHA. Download `ai-review-result` with `continue-on-error: true`; the single status-decision/publish step must also use step-level `if: always()` and inspect the download step's outcome, artifact/file presence, `needs.review.result`, and structured schema. Do not put a failure-prone step between download and that status step. If the review job failed, the artifact download failed or file is missing/invalid, or result validation fails while the verified head is still current, set a `failure` commit status with context `AI Code Review`; a valid `pass` maps to `success`, and `fail` maps to `failure`. Only the structural verdict controls pass/fail. Post the comment/labels when valid review output is available. When the gate is disabled or provenance is untrusted, do not publish a status. All third-party actions are pinned to full SHAs.

#### 3. Run provenance and data validation helpers

**Files**: Create `scripts/resolve_ai_review_pr.py`, `scripts/prepare_ai_review_input.py`, `scripts/validate_ai_review_diff.py`, `scripts/validate_ai_review_result.py`, and `tests/test_ai_review_workflow.py`.

**Intent**: Keep source-run verification and untrusted PR data validation in small, standard-library code that can be tested offline.

**Interfaces and contracts**:

- `resolve_ai_review_pr.py` reads the `workflow_run.id` from `GITHUB_EVENT_PATH`, `GITHUB_REPOSITORY`, and a read-only `GITHUB_TOKEN`. It queries `GET /repos/{owner}/{repo}/actions/runs/{run_id}`, the metadata for `.github/workflows/ci.yml`, and the associated current PR record. Accept only the exact CI workflow ID, `event == pull_request`, exactly one run-associated PR, same-repository head/base, target base `master`, open state, and matching associated/current PR number, base, and `head.sha`. Do not compare `run.head_sha` with the PR head. Only after all provenance checks, write the verified PR number/head SHA as single-line `$GITHUB_OUTPUT` values and a sanitized job summary; never log the token or raw API responses. This job does not fetch the diff, so successful context outputs remain available if a later review step fails.
- `prepare_ai_review_input.py` runs in the read-only review job with the verified PR number/head SHA and a read-only `GITHUB_TOKEN`. It re-fetches the current PR, fails if state/base/head changed, fetches the diff through the REST API into a runner-temp directory, writes title/body to `pr-metadata.json`, validates both files (including sensitive-path/content checks), and returns file paths for the composite action. Keep multiline data in files, never `$GITHUB_OUTPUT`; never log the token, raw API response body, or matched content.
- `validate_ai_review_diff.py` exposes `validate_diff(path: Path, root: Path, max_bytes: int = 262144) -> str` and `validate_metadata(path: Path) -> dict`; reject symlinks, non-regular/out-of-root files, empty input, files over the limit, invalid UTF-8, NUL bytes, unexpected metadata keys/types, known secret-bearing file paths (including `.env`, credential files, key stores, and MCP credential configs), and high-confidence credential/connection-string patterns in diff or title/body before the model call. Log only a generic rejection reason, never the matched value.
- `validate_ai_review_result.py` exposes `validate_review_result(path: Path) -> dict`; require the six numeric scores in `[1, 10]`, `verdict` in `{pass, fail}`, a string `summary`, no unexpected keys, and no high-confidence credential/connection-string pattern in publishable text. It also exposes a pure status resolver that receives the review-job result, artifact-download outcome, parsed result (or `None`), and verified/current head SHAs. A successful review job plus successful artifact download and `pass` maps to `success`; `fail`, failed jobs/downloads, or missing/invalid results map to `failure`; a changed current PR head maps to `None` (do not publish on a stale SHA). The workflow publishes only context `AI Code Review` on the verified SHA.
- `tests/test_ai_review_workflow.py` uses only `unittest` and mocks GitHub API responses. Cover valid and wrong workflow IDs, zero/multiple PR associations, fork/wrong-base/closed/stale PRs, associated-head versus current-head mismatches, malformed/oversized diffs, secret-path and high-confidence secret-pattern rejection using synthetic test values, invalid result schemas, and the workflow permission/event contracts. Assert the replacement workflow has only the intended `workflow_run` trigger (no `workflow_dispatch` or `pull_request_target`), no workflow-wide write permission or `GH_TOKEN`, and exposes the Anthropic key only to `review`. Cover status mappings `pass -> success`, `fail -> failure`, review-job failure, artifact-download failure, missing or invalid result -> failure on the verified current SHA, stale current head -> no status on the old SHA, and exact context `AI Code Review`. Add workflow-contract checks that artifact download has `continue-on-error: true` and that the subsequent status-publish step has step-level `if: always()` and handles a failed/missing download. It must not make network requests or read secrets.
- Add one `.github/workflows/ci.yml` step to run `python -m unittest discover -s tests -p 'test_ai_review_workflow.py' -v` before Django tests; add no dependencies and preserve `contents: read`.

#### 4. Composite action contract audit

**Files**: `.gitignore`, `.github/actions/ai-reviewer/action.yml`, `.github/actions/ai-reviewer/dist/review.js`, `.github/actions/ai-reviewer/dist/pr-metadata.js`, `tests/test_ai_review_metadata.cjs`

**Intent**: Ensure only trusted reviewer code receives the API key and the action never gains GitHub write permissions.

**Contract**: Keep the key as an input/environment variable only, preserve the `verdict` and review-file outputs, and retain the pinned Node setup action. Add an optional `pr-metadata-file` input containing JSON `{ "title": string, "body": string }`; prefer it over the legacy string inputs without evaluating its content. After the fixed candidate evaluation passes, update both the action default and script fallback to that exact candidate and load the evaluated shared prompt file. The review action must not receive `GH_TOKEN` or any GitHub write capability.

### Success Criteria:

#### Automated Verification:

- `node --test tests/test_ai_review_metadata.cjs` and `node --check .github/actions/ai-reviewer/dist/review.js` pass after metadata integration; the prompt/model switch remains gated.
- `python -m unittest discover -s tests -p 'test_ai_review_workflow.py' -v` passes the source-run, PR provenance, diff-boundary, result-schema, and workflow-permission contracts without network access or secrets.

#### Manual Verification:

- Confirm the runtime action loads the exact prompt file evaluated in Phase 1 and uses the exact candidate model. Confirm the organization has approved sending this repository's PR diff and metadata to the configured Anthropic service.
- Confirm the deployed legacy version of `.github/workflows/review.yml` is disabled in GitHub until the trusted replacement is on the default branch; never dispatch its `workflow_dispatch` from an untrusted ref. The local working copy being replaced is not evidence of deployed state. `AI_REVIEW_ENABLED` does not protect the legacy workflow.
- Before adding any secret, keep `AI_REVIEW_ENABLED` unset and verify a real same-repository PR-to-`master` `workflow_run`: confirm the trusted run ref/default branch, CI workflow ID, one associated PR, and matching current PR head/base fields in the run/API data. Then configure Environment `ai-review` to allow only that verified trusted workflow-run ref (not automatically `master`), add `ANTHROPIC_API_KEY`, and set `AI_REVIEW_ENABLED=true` only after evaluation and security checks pass. After that, a test PR receives the six-score comment, matching `ai-cr` label, and `AI Code Review` commit status on the current head SHA.

- A positive verdict succeeds; a negative verdict, missing/invalid output, failed input validation, or oversized diff yields a failing status and cannot be merged.
- No PR-controlled code runs with the key or write token; no secret or production data is sent to the model or appears in workflow logs, artifacts, or comments, and branch protection requires the `AI Code Review` status.

**Implementation Note**: Local workflow scaffolding and contract tests may be completed while the replacement gate is disabled. The legacy `workflow_dispatch` workflow may still be active in GitHub/default branch; the local working copy now contains its replacement, but do not dispatch the deployed legacy version from an untrusted ref, and have the owner disable it in GitHub until the safe replacement is on the default branch. `AI_REVIEW_ENABLED` does not guard the legacy workflow. The read-only resolver may run with `AI_REVIEW_ENABLED` unset to let the owner verify the actual hosted `workflow_run` ref and PR association before any secret is added. Do not add the Environment secret, set `AI_REVIEW_ENABLED`, or run the review job before the candidate evaluation, source-run checks, permissions, and trusted default-branch checkout/ref have been verified. Pause after the first positive and negative live PR tests for owner verification before requiring the status in branch protection.

## Testing Strategy

### Automated Evaluation and Contracts

- Run the fixed Promptfoo candidate suite only from the owner's environment with the pinned `0.126.0` CLI; do not call an API from this session.
- Keep `is-json`, `llm-rubric`, and JavaScript verdict assertions on the same fixture cases and target `JSON.parse(output).input`.
- Use standard-library unit tests to mock GitHub API responses and test source workflow ID, exactly one associated PR, same-repository/open/master/current-head checks, associated-head matching, path/symlink/UTF-8/size rejection, result schema, status mappings/failure paths, and permission separation.
- Run `python -m unittest discover -s tests -p 'test_ai_review_workflow.py' -v`, `node --test tests/test_ai_review_metadata.cjs`, and `node --check .github/actions/ai-reviewer/dist/review.js`.
- Parse all changed YAML locally; never run the privileged review job or Promptfoo evaluation without owner authorization and key. The read-only resolver remains safe to exercise with the gate disabled.

### Integration / Manual Testing

1. The owner disables the legacy manual workflow in GitHub until the replacement is on the default branch. After the replacement is present there, keep `AI_REVIEW_ENABLED` unset and inspect a real same-repository PR-to-`master` resolver run. Confirm the workflow ref/default branch, source workflow ID, one associated PR, and matching current PR head/base; no secret or review call is involved.
2. After the candidate evaluation passes and those hosted fields are confirmed, the owner restricts Environment `ai-review` to the observed trusted workflow-run ref (normally the default branch), adds the API key there, and sets `AI_REVIEW_ENABLED=true`.
3. Open a same-repository PR to `master`; verify the trusted workflow-run, `AI Code Review` status on the current PR SHA, comment, and label. Confirm no PR ref is checked out in privileged jobs.
4. Use a synthetic SQL-injection diff for the negative case; verify `fail` and a red status, then close without merging.
5. Confirm branch protection requires the exact `AI Code Review` commit-status context.

## Performance Considerations

The fixed Promptfoo candidate suite calls the external model and is run only by the owner, not on every PR. Each enabled AI review also makes an Anthropic API call; the owner must explicitly enable `AI_REVIEW_ENABLED` only after accepting the per-PR cost. Keep the fixture set small and synthetic, and use the PR concurrency group to cancel stale review runs.

## Migration Notes

No Django or database migration. The `ai-review` GitHub Environment secret, allowed deployment branch, `AI_REVIEW_ENABLED` repository variable, branch protection, and live PR evidence are owner-only configuration documented in `context/certification/manual-checklist.md`.

## References

- Research: `context/changes/champion-review-gate/research.md`
- Previous implementation: `context/changes/ci-cd-code-review/plan.md`
- Promptfoo template: `.kiro/config-templates/m5l3-promptfooconfig.yaml.template`
- Workflow: `.github/workflows/review.yml`
- Composite action: `.github/actions/ai-reviewer/action.yml`
- Reviewer: `.github/actions/ai-reviewer/dist/review.js`
- Metadata loader: `.github/actions/ai-reviewer/dist/pr-metadata.js`
- Workflow contract tests: `tests/test_ai_review_workflow.py`, `tests/test_ai_review_metadata.cjs`
- Trusted-run helpers: `scripts/resolve_ai_review_pr.py`, `scripts/prepare_ai_review_input.py`, `scripts/validate_ai_review_diff.py`, `scripts/validate_ai_review_result.py`
- Manual steps: `context/certification/manual-checklist.md`
- Roadmap: `context/foundation/roadmap.md` (M-08 / S-33)

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

> Provider amendment (2026-12-29): the course portal allows a non-Anthropic provider; the owner approved Alibaba Cloud Model Studio Token Plan (OpenAI-compatible endpoint `https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1`). The evaluated pair is reviewer `qwen3.8-flash` and independent rubric grader `deepseek-v4-pro`. Runtime loads `prompts/review.txt` and calls the same endpoint with forced `submit_review` tool use and `enable_thinking: false` for deterministic structured output.

### Phase 1: Promptfoo evaluation for the replacement reviewer

#### Automated

- [x] 1.1 Prompt/config/fixture files exist and contain no credentials.

#### Manual

- [x] 1.2 Owner runs Promptfoo evaluation; safe and unsafe fixture assertions pass without sharing or echoing the key. — owner-authorized Promptfoo 0.126.0 eval (Alibaba Token Plan: `qwen3.8-flash` + `deepseek-v4-pro`) passed 2/2 (`eval-v8G-2026-12-29T11:55:17`), no key logged.
- [x] 1.3 Confirm prompt parity and model availability without exposing the key. — `prompts/review.txt` matches the production rubric; both Token Plan model IDs available and respond to forced `submit_review` tool calls.

### Phase 2: Share the evaluated prompt and enable the PR gate

#### Automated

- [x] 2.1 `node --check .github/actions/ai-reviewer/dist/review.js` passes after prompt integration. — runtime verified end-to-end on both synthetic fixtures (safe -> pass, SQL injection -> fail).
- [x] 2.6 Python workflow/provenance/diff/result contract tests pass without network access or secrets.
- [x] 2.8 Resolver handles actual workflow_run pull_requests repo metadata (nested id/name/url without full_name) with regression tests. — 0db64f5
- [x] 2.9 Resolver verified on real same-repository PR with AI_REVIEW_ENABLED unset: resolve success, review/publish skipped (run 52509803856).
- [x] 2.10 Concurrency group isolates push-triggered workflow_run (which also lists the open PR) from pull_request-triggered review, preventing accidental cancellation of PR review on branch pushes.

#### Manual

- [x] 2.2 Confirm the runtime action loads the same prompt file evaluated in Phase 1. — runtime loads `prompts/review.txt` (evaluated via `system_message: file://prompts/review.txt`) and defaults to `qwen3.8-flash`.
- [x] 2.7 Owner verifies the read-only resolver's real workflow-run ref and PR association while the gate is disabled; then configures the Environment allowlist to that trusted ref, adds the key, and enables `AI_REVIEW_ENABLED` only after evaluation and security prerequisites pass. — resolver verified on PR #5 (run 52516327922); Environment `ai-review` restricted to `master`, secret `ALIBABA_TOKEN_PLAN_API_KEY` added, `AI_REVIEW_ENABLED=true`.
- [x] 2.3 Same-repository PR to `master` produces the `AI Code Review` check with the expected comment and label. — PR #6: pass status, six-score comment, `ai-cr:passed` (run 52542195791).
- [x] 2.4 The structured pass verdict succeeds and fail/missing verdict fails the gate; negative test PR remains unmerged. — PR #6 pass; PR #7 fail + `ai-cr:failed` (run 52542957441); PR #8 fail-closed validation failure without model call (run 52543640274); PR #7/#8 unmerged.
- [x] 2.5 Review logs/artifacts/comments for secret leakage and configure branch protection. — log scan 0 matches; comments/artifacts contain no key; branch protection on `master` requires `AI Code Review`.
