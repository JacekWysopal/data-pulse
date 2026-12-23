---
topic: "Champion slice: evaluate the existing reviewer and plan a safe PR gate"
researcher: pi
git_commit: 819ba27
branch: dev
repository: data-pulse
tags: [research, champion, github-actions, code-review, promptfoo]
status: complete
---

# Research: AI review merge gate

## Summary

At research time, the M5L3 reviewer existed, but `.github/workflows/review.yml` was manually dispatched and had not been proven on a PR. The local working copy now contains a trusted `workflow_run` replacement, but hosted/default-branch behavior remains unverified. S-33 is a follow-up to `context/changes/ci-cd-code-review/`: evaluate the existing prompt against synthetic fixtures, then add a trusted, fail-closed review gate without running PR-controlled code with a secret or GitHub write permission.

## Repository Evidence

- At research time, `.github/workflows/review.yml` had an active `workflow_dispatch` trigger despite a misleading `DISABLED` comment. That deployed legacy version checked out the selected ref, set write-capable `GH_TOKEN`, and referenced `ANTHROPIC_API_KEY`; dispatching it from an untrusted ref could run branch-controlled workflow/action code with those privileges. The local working copy has since been replaced by the trusted design, but the owner must disable the deployed legacy workflow in GitHub until the replacement is on the default branch. `AI_REVIEW_ENABLED` does not guard the deployed legacy workflow.
- `.github/workflows/ci.yml` is the existing `CI` workflow. It runs on PRs to `dev` and `master` and grants only `contents: read`; it has no Anthropic key or write permission. S-31 corrected its test working directory.
- `.github/actions/ai-reviewer/action.yml` pins its Node setup action and exposes structured `verdict` and review-file outputs.
- `.github/actions/ai-reviewer/dist/review.js` forces a tool/JSON schema and reads the diff from a file. Its production fallback still points at retired model `claude-3-5-haiku-20241022`; production prompt/model have not been switched.
- The candidate `prompts/review.txt`, `promptfooconfig.yaml`, and synthetic safe/SQL-injection fixtures now exist. They are evaluation artifacts only; the owner has not run Promptfoo, and candidate account access is unconfirmed.
- The previous plan `context/changes/ci-cd-code-review/plan.md` explicitly deferred Promptfoo evaluation and branch protection.

## Security and Workflow Evidence

- GitHub's `workflow_run` documentation warns that the triggered workflow can access secrets and write tokens even when the upstream workflow cannot, and that untrusted code must not be run in that privileged context.
- GitHub documents that a `workflow_run` workflow file must exist on the repository default branch. Its event reference table identifies `GITHUB_SHA` as the last commit on the default branch and `GITHUB_REF` as the default branch. Therefore, `master` is not a safe assumption for either the workflow-run ref or the Environment allowlist; the owner must verify the real repository default/ref before adding a secret.
- The Actions REST workflow-run representation contains a `workflow_id` and a `pull_requests` association. That association may be empty or incomplete for a particular run, so the consumer must fail closed unless it finds exactly one valid PR and confirms the current PR record. A real hosted run/API response is still required to verify these fields for this repository.
- For PR workflows, the run's `head_sha` can represent a synthetic merge commit. Provenance should instead compare the run-associated PR's `head.sha` with the current PR record's `head.sha`; never treat the synthetic merge SHA as the PR's source head.
- GitHub Environment deployment branch rules and secrets are owner-managed. The `ai-review` environment must allow only the trusted `workflow_run` ref verified in a real run (normally the default branch), not automatically the PR target branch `master`.
- Existing CI and hosted workflow runs do not establish the required branch-protection context. The owner must verify the emitted `AI Code Review` commit status and require that exact context only after positive and negative test PRs.

Official references:

- Workflow events, including `workflow_run`: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run
- Actions REST API, “Get a workflow run”: https://docs.github.com/en/rest/actions/workflow-runs#get-a-workflow-run
- GitHub Environments and deployment branches: https://docs.github.com/en/actions/deployment/targeting-different-environments/using-environments-for-deployment
- Secure use of `pull_request_target` and `workflow_run`: https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions

## Evaluation Evidence

- Anthropic's official lifecycle table lists `claude-3-5-haiku-20241022` as retired on 2026-02-19 and `claude-haiku-5-5` / `claude-sonnet-5-5` as active. The selected evaluation pair is Haiku 5.5 as reviewer and Sonnet 5.5 as the separate `llm-rubric` grader; account access is unverified. Source: https://platform.claude.com/docs/en/about-claude/model-deprecations
- The published `promptfoo@0.126.0` package serializes forced `tool_use` as JSON with review fields under `.input`. The config pins owner execution to `npx --yes promptfoo@0.126.0` and asserts `.input.verdict`. Changing Promptfoo versions requires rechecking this output contract. Source: https://www.npmjs.com/package/promptfoo/v/0.126.0
- The candidate suite has not been executed; local static/config checks are not evaluation evidence. The owner must run it in their environment without sharing or echoing the key.

## Selected Security Design

- Keep the existing `CI` workflow as the unprivileged PR test stage with `contents: read`; do not add secrets or write permissions to it.
- Use a separate trusted `workflow_run` consumer. Its workflow and checked-out code come from the repository default-branch commit (`github.sha`), never from the PR merge/head ref. Do not use `pull_request_target`.
- The read-only `resolve` job verifies the source workflow ID and queries the run's REST `pull_requests` association plus the current PR record. It accepts exactly one open same-repository PR targeting `master` only when the associated and current PR number/base/head fields agree. It emits only verified PR number/head outputs and a sanitized summary. It runs while `AI_REVIEW_ENABLED` is unset, allowing the owner to check real hosted metadata before any secret is configured.
- The `review` job is gated by `AI_REVIEW_ENABLED`, checks out only trusted workflow-run code, and has read-only GitHub permissions. It re-fetches the current PR, fetches the diff through the API into a bounded file, rejects known secret-bearing paths and high-confidence credential/connection-string patterns in the diff and metadata, and passes the Anthropic key only to the composite-action step. The owner must confirm the repository's PR content is approved for this service. No PR checkout or PR-supplied artifact is used.
- The `publish` job has the required GitHub write permissions but no Anthropic key. It uses job-level `if: always()`, a result-artifact download with `continue-on-error: true`, and a step-level `if: always()` status publisher so a failed download does not suppress the failure status when a verified current PR head exists. `pass` maps to `success`, `fail` and processing errors map to `failure`, and an advanced PR head receives no status on the stale SHA. The exact context is `AI Code Review`.
- The gate remains disabled until the candidate suite passes, the owner verifies the actual workflow-run ref and PR association, the Environment allowlist matches that trusted ref, and a positive/negative live PR test succeeds.

## Owner-Only Evidence and Open Questions

- Confirm the repository's actual default branch and the `GITHUB_REF`/`github.sha` values of a real `workflow_run`; local branch `dev` and target branch `master` do not establish the repository default.
- Before adding the Environment secret, inspect a real same-repository PR-to-`master` run and its Actions REST response. Confirm the `CI` workflow ID, one associated PR, same-repository head/base, and matching `pull_requests[].head.sha` versus current PR `head.sha`.
- The owner must confirm that processing the repository's PR diffs/metadata with the configured Anthropic service is organizationally approved, confirm candidate model access, run the pinned Promptfoo evaluation, configure the `ai-review` Environment and repository variable, perform positive/negative PR runs, inspect secret boundaries/logs/artifacts, and configure branch protection.
- Until the replacement reaches the default branch, do not dispatch the active legacy `workflow_dispatch` workflow from an untrusted ref; the owner must disable it in GitHub or otherwise prevent untrusted dispatch.
- No Promptfoo/API call, GitHub Actions run, Environment change, branch-protection change, key read, commit, or push was performed during this research.
