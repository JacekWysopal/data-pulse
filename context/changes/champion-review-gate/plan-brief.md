# Champion AI Review Gate — Plan Brief

> Full plan: `context/changes/champion-review-gate/plan.md`
> Research: `context/changes/champion-review-gate/research.md`
> Prior implementation: `context/changes/ci-cd-code-review/plan.md`

## What & Why

The M5L3 reviewer already exists, but its workflow is manually dispatched and has not been proven on a real PR. This slice adds repeatable prompt-quality evidence and a safe, fail-closed review gate for same-repository PRs to `master`.

## Starting Point

At plan creation, `.github/workflows/review.yml` had an active `workflow_dispatch` trigger despite a misleading `DISABLED` comment. That legacy version checked out the selected ref, set a write-capable `GH_TOKEN`, and referenced the Anthropic key; do not dispatch it from an untrusted ref. The local working copy now contains the trusted `workflow_run` replacement, but the owner must disable the deployed legacy workflow in GitHub until the replacement is on the default branch. `AI_REVIEW_ENABLED` does not guard the deployed legacy workflow. The composite action writes the diff to a file, emits a schema-constrained verdict, comments, and labels. The Promptfoo candidate config, prompt, and synthetic fixtures already exist; no owner-run evaluation or branch-protection evidence exists. The earlier change explicitly deferred evaluation and branch protection.

## Desired End State

Promptfoo evaluates the existing reviewer prompt against fixed safe and unsafe synthetic diffs. The existing `CI` workflow remains read-only (`contents: read`, no API key or write permission). A trusted `workflow_run` consumer obtains its code from the repository default branch, verifies the CI workflow ID and source run through the REST API, requires exactly one associated same-repository PR to `master`, and compares the associated PR head SHA to the current open PR record. Do not compare the source run's `head_sha`, which may be a synthetic merge commit.

Three jobs keep capabilities separate:

1. `resolve` uses read-only permissions, emits the verified PR number/head SHA, and runs even while `AI_REVIEW_ENABLED` is unset so the owner can inspect real hosted metadata without a secret.
2. `review` runs only when enabled, uses trusted workflow-run code and the `ai-review` Environment, fetches and validates the diff into a file, and passes the provider key only to the composite-action step. It has no GitHub write permission.
3. `publish` has GitHub write permissions but no Anthropic key. With job-level `if: always()`, failure-tolerant result-artifact download (`continue-on-error: true`), and a step-level `if: always()` status publisher, it maps a valid verdict to `AI Code Review`; a failed review job or missing/invalid result sets `failure` on the verified current PR head. If the PR head advanced, it does not publish a stale status.

The Environment deployment allowlist must match the actual trusted `workflow_run` ref (normally the repository default branch); it is not automatically `master`. The owner must verify this ref and the associated-PR API fields on a real no-secret run before adding the key.

## Key Decisions Made

| Decision | Choice | Why | Source |
|---|---|---|---|
| Reuse existing reviewer | Yes; no rewrite | The action and structured verdict already exist | Research |
| Trigger | Existing read-only `CI` run plus trusted `workflow_run` gate | Reuse the read-only PR stage; privileged processing uses trusted default-branch code | Security design |
| PR provenance | Query the Actions run and its `pull_requests` association, then re-fetch the current PR | Confirms workflow identity and current head/base without trusting the merge SHA | Review finding |
| Prompt/model change | Keep production runtime unchanged until owner-run fixed-suite evaluation passes | The configured model is retired; candidate access is unconfirmed | Research addendum and Anthropic lifecycle table |
| Secret boundary | Only the review job receives the environment-scoped key, and only the composite-action step receives it; resolver is read-only; publisher is write-only | No job with a secret or write permission executes PR-controlled code | Security design |
| GitHub settings | Owner checklist, including actual default-ref verification | Secret, Environment deployment rules, and branch protection are outside repository files | Owner gate |

## Scope

**In scope:** `.github/workflows/review.yml`, a standard-library test step in `.github/workflows/ci.yml`, the targeted `.gitignore` exception for composite-action runtime scripts, `.github/actions/ai-reviewer/action.yml`, `dist/review.js` and `dist/pr-metadata.js`, verification/reuse of the existing shared prompt/config/fixtures, trusted-run/diff/result helpers and Python/Node tests, owner-run Promptfoo and live-PR verification.

**Out of scope:** New reviewer provider architecture, plan-adherence review, fork PR secrets, a GitHub App, Django feature changes, key creation by the agent, and enabling the gate before the manual prerequisites pass.

## Architecture / Approach

The existing CI workflow is the unprivileged PR stage. A separate trusted `workflow_run` workflow gets its code from the default-branch commit (`github.sha`), never the PR SHA. `resolve` queries `GET /repos/{owner}/{repo}/actions/runs/{run_id}`, checks the exact `.github/workflows/ci.yml` workflow ID and one associated PR, then verifies the current PR record, base `master`, state `open`, same-repository head/base, and matching PR head SHA. It outputs only verified PR identifiers and a sanitized summary; it does not fetch a diff or create an input artifact.

When enabled, `review` re-fetches the current PR, fetches the diff through the API into a bounded file, rejects known secret-bearing paths and high-confidence credential/connection-string patterns in the diff and metadata, then invokes the existing action. The owner must confirm the repository's PR content is approved for the configured model provider (Alibaba Cloud Model Studio Token Plan). Only the structured review result is uploaded between jobs. In `publish`, result-artifact download uses `continue-on-error: true`; the following status-publish step uses step-level `if: always()` and inspects the download outcome, artifact presence, review-job result, and schema. This ensures a missing artifact does not skip the failure status. Its status mapping is structural: `pass` → `success`, `fail` or processing failure → `failure`; a stale head receives no status. All third-party actions are pinned to full SHAs.

## Security Design

**Intent:** Provide automatic same-repository PR review without running PR-controlled code with an API secret or a write token.

**Goals:** preserve the fixed prompt evaluation; keep multiline diffs in files; validate source-run provenance and diff size; pass only a trusted review-result artifact between jobs; tie merge status only to `verdict`; fail closed; leave review and publishing disabled until owner prerequisites pass.

**Non-goals / anti-goals:** no `pull_request_target`, no checkout or execution of a PR ref in privileged jobs, no fork secrets, no artifact execution, and no passing status inferred from model prose.

**Approaches considered:** (1) direct `pull_request` plus local action — rejected because the local action could come from the PR merge tree while the job has a secret/write token; (2) existing read-only CI run plus trusted `workflow_run` consumer that fetches the diff itself — selected because it avoids privileged PR execution and PR-supplied artifacts; (3) manual `workflow_dispatch` — rejected because it can select untrusted code and does not provide the automatic PR gate. The current legacy trigger must be disabled until the replacement is on the default branch.

## Phases at a Glance

| Phase | What it delivers | Key risk |
|---|---|---|
| 1. Promptfoo candidate evaluation | Fixed candidate evaluation across synthetic diffs before a production model switch | Candidate account access or nondeterministic rubric results |
| 2. Shared prompt and secure PR gate | Trusted review jobs, result validation, required commit status, and fail-closed publishing | Provenance confusion or a workflow accidentally receiving both secret and write access |

**Prerequisites:** S-31 CI baseline; owner access to an active Alibaba Cloud Model Studio Token Plan key for evaluation/live PR.
**Estimated effort:** ~1–2 focused sessions plus manual GitHub configuration and live verification.

## Open Risks & Assumptions

- **Provider update (2026-12-29):** the owner approved Alibaba Cloud Model Studio Token Plan instead of Anthropic. The fixed Promptfoo suite passed 2/2 with reviewer `qwen3.8-flash` and independent grader `deepseek-v4-pro` (`eval-v8G-2026-12-29T11:55:17`); runtime action now loads `prompts/review.txt` and uses the same evaluated model/endpoint with forced `submit_review` tool use.
- Promptfoo is pinned to `0.126.0`. Its `openai:chat` provider serializes the forced function call as an array with the review JSON in `[0].function.arguments`; keep the assertions aligned if changing the version or provider.
- The repository default branch and the actual `workflow_run` ref have not been confirmed from GitHub. The owner must verify a real no-secret same-repository PR run, its workflow ID and `pull_requests` association, and the current PR head/base fields before configuring the Environment secret. Restrict the Environment to that observed trusted ref, not automatically `master`.
- GitHub-hosted event/API behavior, Environment branch filtering, emitted status context, and branch-protection selection require owner verification; local mocks are not proof of hosted behavior.
- The deployed legacy workflow's `workflow_dispatch` trigger remains active in GitHub until it is disabled or replaced on the default branch. The owner must not dispatch it from an untrusted ref; `AI_REVIEW_ENABLED` does not guard it.
- Fork PRs remain manual. Never use `pull_request_target` or execute PR code in a job that has the provider key or GitHub write permissions.

## Success Criteria (Summary)

- Fixed Promptfoo cases pass schema, rubric, and verdict assertions before any prompt/model changes.
- A same-repository PR to `master` receives a comment/label and a required check that fails on `fail`, review-job failure, or missing/invalid result; no stale status is written to an old head.
- The owner confirms the actual trusted `workflow_run` ref, associated PR metadata, and organizational approval for processing PR content before adding the Environment secret.
- No API key appears in code, PR output, artifacts, or logs; no PR-controlled code runs with the key or write permissions.
