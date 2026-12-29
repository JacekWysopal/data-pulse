"use strict";

const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

const { loadPullRequestMetadata } = require("../.github/actions/ai-reviewer/dist/pr-metadata.js");

function withTemporaryDirectory(run) {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "ai-review-metadata-"));
  try {
    run(directory);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
}

function runReviewer(directory, responseSource, metadataFile = "") {
  const preloadPath = path.join(directory, "fake-fetch.cjs");
  const requestPath = path.join(directory, "captured-request.json");
  const diffPath = path.join(directory, "pr.diff");
  const reviewerPath = path.resolve(__dirname, "../.github/actions/ai-reviewer/dist/review.js");
  fs.writeFileSync(
    preloadPath,
    `global.fetch = async (_url, options) => {\n` +
      `  require("node:fs").writeFileSync(${JSON.stringify(requestPath)}, options.body);\n` +
      `  return ${responseSource};\n` +
      `};\n`,
  );
  fs.writeFileSync(diffPath, "diff --git a/src/checks.py b/src/checks.py\n+return True\n");

  const env = {
    PATH: process.env.PATH || "",
    ALIBABA_TOKEN_PLAN_API_KEY: "test-only-api-key",
    REVIEW_API_BASE_URL: "https://example.invalid/v1",
    REVIEW_MODEL: "test-only-model",
    DIFF_FILE: diffPath,
    PR_TITLE: "Legacy title",
    PR_BODY: "Legacy body",
    PR_METADATA_FILE: metadataFile,
  };
  for (const name of ["SystemRoot", "WINDIR", "TEMP", "TMP"]) {
    if (process.env[name]) env[name] = process.env[name];
  }

  return {
    processResult: spawnSync(process.execPath, ["--require", preloadPath, reviewerPath], {
      encoding: "utf8",
      env,
      timeout: 5000,
    }),
    requestPath,
  };
}

test("metadata file takes precedence over legacy string inputs", () => {
  withTemporaryDirectory((directory) => {
    const metadataFile = path.join(directory, "pr-metadata.json");
    fs.writeFileSync(metadataFile, JSON.stringify({ title: "Trusted title", body: "Trusted body" }));

    assert.deepEqual(
      loadPullRequestMetadata({ metadataFile, title: "legacy title", body: "legacy body" }),
      { title: "Trusted title", body: "Trusted body" },
    );
  });
});

test("reviewer sends metadata-file title and body instead of legacy environment inputs", () => {
  withTemporaryDirectory((directory) => {
    const metadataFile = path.join(directory, "pr-metadata.json");
    fs.writeFileSync(metadataFile, JSON.stringify({ title: "Trusted title", body: "Trusted body" }));
    const providerResponse =
      '({ ok: true, status: 200, json: async () => ({ choices: [{ message: { tool_calls: [{ type: "function", function: { name: "submit_review", arguments: JSON.stringify({ verdict: "pass" }) } }] } }] }) })';

    const { processResult, requestPath } = runReviewer(directory, providerResponse, metadataFile);

    assert.equal(processResult.status, 0);
    const request = JSON.parse(fs.readFileSync(requestPath, "utf8"));
    const systemMessage = request.messages.find((message) => message.role === "system");
    const userMessage = request.messages.find((message) => message.role === "user").content;
    assert.equal(
      systemMessage.content,
      fs.readFileSync(path.resolve(__dirname, "../.github/actions/ai-reviewer/prompts/review.txt"), "utf8"),
    );
    assert.equal(request.model, "test-only-model");
    assert.equal(request.enable_thinking, false);
    assert.equal(request.tool_choice.function.name, "submit_review");
    assert.ok(userMessage.startsWith("PR Title: Trusted title\n\nPR Description:\nTrusted body"));
    assert.doesNotMatch(userMessage, /Legacy title|Legacy body/);
  });
});

test("legacy title and body remain available when no metadata file is supplied", () => {
  assert.deepEqual(
    loadPullRequestMetadata({ metadataFile: "", title: "Legacy title", body: "Legacy body" }),
    { title: "Legacy title", body: "Legacy body" },
  );
});

test("metadata file must have exactly string title and body fields", () => {
  withTemporaryDirectory((directory) => {
    const metadataFile = path.join(directory, "pr-metadata.json");
    for (const content of [
      JSON.stringify({ title: "Valid title", body: "", extra: "unexpected" }),
      JSON.stringify({ title: "Valid title", body: null }),
      JSON.stringify({ title: "", body: "" }),
      "not-json",
    ]) {
      fs.writeFileSync(metadataFile, content);
      assert.throws(
        () => loadPullRequestMetadata({ metadataFile, title: "ignored", body: "ignored" }),
        /PR metadata file is invalid/,
      );
    }
  });
});

test("metadata file rejects invalid UTF-8, NUL, and oversized input", () => {
  withTemporaryDirectory((directory) => {
    const metadataFile = path.join(directory, "pr-metadata.json");
    for (const content of [
      Buffer.from([0xff]),
      Buffer.from('{"title":"valid\\u0000title","body":""}', "utf8"),
      Buffer.from(JSON.stringify({ title: "valid", body: "x".repeat(262145) }), "utf8"),
    ]) {
      fs.writeFileSync(metadataFile, content);
      assert.throws(
        () => loadPullRequestMetadata({ metadataFile, title: "ignored", body: "ignored" }),
        /PR metadata file is invalid/,
      );
    }
  });
});

test("reviewer does not echo provider error response content", () => {
  withTemporaryDirectory((directory) => {
    const responseContent = "synthetic-provider-error-content-123456";
    const { processResult } = runReviewer(
      directory,
      `({ ok: false, status: 503, text: async () => ${JSON.stringify(responseContent)} })`,
    );

    assert.equal(processResult.status, 1);
    assert.match(processResult.stderr, /HTTP 503/);
    assert.doesNotMatch(processResult.stderr, new RegExp(responseContent));
  });
});

test("reviewer does not echo malformed provider response content", () => {
  withTemporaryDirectory((directory) => {
    const responseContent = "synthetic-model-response-content-123456";
    const { processResult } = runReviewer(
      directory,
      `({ ok: true, status: 200, json: async () => ({ choices: [{ message: { role: "assistant", content: ${JSON.stringify(responseContent)} } }] }) })`,
    );

    assert.equal(processResult.status, 1);
    assert.match(processResult.stderr, /Expected a submit_review tool call/);
    assert.doesNotMatch(processResult.stderr, new RegExp(responseContent));
  });
});

test("metadata file rejects symlink paths", (context) => {
  withTemporaryDirectory((directory) => {
    const target = path.join(directory, "target.json");
    const link = path.join(directory, "linked.json");
    fs.writeFileSync(target, JSON.stringify({ title: "Valid", body: "" }));
    try {
      fs.symlinkSync(target, link);
    } catch (error) {
      context.skip(`symlink creation unavailable: ${error.code || error.message}`);
      return;
    }

    assert.throws(
      () => loadPullRequestMetadata({ metadataFile: link, title: "ignored", body: "ignored" }),
      /PR metadata file is invalid/,
    );
  });
});
