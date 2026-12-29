#!/usr/bin/env node
// review.js — AI code review agent for DataPulse CI (M5L3)
// Reads the PR diff from DIFF_FILE, calls an OpenAI-compatible Alibaba Cloud
// Model Studio Token Plan model via forced function calling, and prints a
// single JSON object to stdout. All errors go to stderr.
// Exit 0 on success, 1 on any error.

"use strict";
const { readFileSync } = require("fs");
const path = require("path");
const { loadPullRequestMetadata } = require("./pr-metadata.js");

// ---------------------------------------------------------------------------
// Provider and evaluated prompt
// ---------------------------------------------------------------------------

const DEFAULT_API_BASE_URL =
  "https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1";
const DEFAULT_MODEL = "qwen3.8-flash";
const REVIEW_PROMPT_FILE = path.join(__dirname, "..", "prompts", "review.txt");
const REVIEW_TOOL_NAME = "submit_review";

// Compiled draft-07 JSON Schema from z.toJSONSchema(REVIEW_SCHEMA, { target: "draft-07" })
const REVIEW_JSON_SCHEMA = {
  $schema: "http://json-schema.org/draft-07/schema#",
  type: "object",
  properties: {
    implementationCorrectness: {
      type: "number",
      description:
        "Poprawność implementacji (skala 1-10). " +
        "1: logika jest błędna, pomija oczywiste przypadki brzegowe lub po cichu psuje istniejące zachowania. " +
        "10: poprawny na ścieżce głównej, w przypadkach brzegowych i w obsłudze błędów, bez regresji.",
    },
    idiomaticity: {
      type: "number",
      description:
        "Idiomatyczność (skala 1-10). " +
        "1: walczy z idiomami stacku i wzorcami repozytorium. " +
        "10: nie do odróżnienia od dobrze napisanego kodu wokół.",
    },
    complexity: {
      type: "number",
      description:
        "Złożoność (skala 1-10). " +
        "1: przekombinowane lub splątane, przypadkowa złożoność zasłania intencję. " +
        "10: najprostszy projekt, który w pełni rozwiązuje problem.",
    },
    testRiskCoverage: {
      type: "number",
      description:
        "Pokrycie testami proporcjonalne do ryzyka (skala 1-10). " +
        "1: ryzykowna logika bez testów albo testy, które nic nie sprawdzają. " +
        "10: najbardziej ryzykowne ścieżki są przetestowane celowo i dobrze.",
    },
    documentation: {
      type: "number",
      description:
        "Dokumentacja (skala 1-10). " +
        '1: brak komentarzy i dokumentacji tam, gdzie są potrzebne; intencję trzeba odtwarzać. ' +
        '10: tyle dokumentacji, ile trzeba, by wyjaśnić "dlaczego", bez powtarzania oczywistości.',
    },
    securitySafety: {
      type: "number",
      description:
        "Bezpieczeństwo (skala 1-10). " +
        "1: podatność, wyciek sekretów lub niebezpieczne zaufanie do danych z zewnątrz. " +
        "10: wejście walidowane, sekrety obsłużone poprawnie, brak nowej powierzchni ataku.",
    },
    verdict: {
      type: "string",
      enum: ["pass", "fail"],
      description: "Wiążący werdykt dla całej zmiany; czyta go bramka w CI",
    },
    summary: {
      type: "string",
      description: "Podsumowanie w Markdown, gotowe jako komentarz do PR-a",
    },
  },
  required: [
    "implementationCorrectness",
    "idiomaticity",
    "complexity",
    "testRiskCoverage",
    "documentation",
    "securitySafety",
    "verdict",
    "summary",
  ],
  additionalProperties: false,
};

// ---------------------------------------------------------------------------
// Main
// ---------------------------------------------------------------------------

async function main() {
  const apiKey = process.env.ALIBABA_TOKEN_PLAN_API_KEY;
  if (!apiKey) {
    console.error("ERROR: ALIBABA_TOKEN_PLAN_API_KEY environment variable is not set");
    process.exit(1);
  }

  const diffFile = process.env.DIFF_FILE;
  if (!diffFile) {
    console.error("ERROR: DIFF_FILE environment variable is not set");
    process.exit(1);
  }

  let diff;
  try {
    diff = readFileSync(diffFile, "utf8");
  } catch {
    console.error("ERROR: Could not read diff file");
    process.exit(1);
  }

  let systemPrompt;
  try {
    systemPrompt = readFileSync(REVIEW_PROMPT_FILE, "utf8");
  } catch {
    console.error("ERROR: Could not read evaluated review prompt file");
    process.exit(1);
  }

  const model = process.env.REVIEW_MODEL || DEFAULT_MODEL;
  const apiBaseUrl = (process.env.REVIEW_API_BASE_URL || DEFAULT_API_BASE_URL).replace(/\/+$/, "");
  const { title: prTitle, body: prBody } = loadPullRequestMetadata({
    metadataFile: process.env.PR_METADATA_FILE || "",
    title: process.env.PR_TITLE || "",
    body: process.env.PR_BODY || "",
  });

  const userMessage =
    `PR Title: ${prTitle}\n\nPR Description:\n${prBody || "(empty)"}\n\nDiff:\n\`\`\`diff\n${diff}\n\`\`\``;

  let response;
  try {
    response = await fetch(`${apiBaseUrl}/chat/completions`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "content-type": "application/json",
      },
      body: JSON.stringify({
        model,
        max_tokens: 2048,
        // Alibaba's thinking mode is not needed for structured review and can
        // consume the response budget before the forced tool call is emitted.
        enable_thinking: false,
        messages: [
          { role: "system", content: systemPrompt },
          { role: "user", content: userMessage },
        ],
        tools: [
          {
            type: "function",
            function: {
              name: REVIEW_TOOL_NAME,
              description: "Submit the structured code review",
              parameters: REVIEW_JSON_SCHEMA,
            },
          },
        ],
        tool_choice: {
          type: "function",
          function: { name: REVIEW_TOOL_NAME },
        },
      }),
    });
  } catch {
    console.error("ERROR: Network request to LLM provider failed");
    process.exit(1);
  }

  if (!response.ok) {
    console.error(`ERROR: LLM provider returned HTTP ${response.status}`);
    process.exit(1);
  }

  let data;
  try {
    data = await response.json();
  } catch {
    console.error("ERROR: Could not parse LLM provider response as JSON");
    process.exit(1);
  }

  const choice = data && Array.isArray(data.choices) ? data.choices[0] : undefined;
  const message = choice && choice.message;
  const toolCalls = message && Array.isArray(message.tool_calls) ? message.tool_calls : [];
  const toolCall = toolCalls.find(
    (item) =>
      item &&
      item.type === "function" &&
      item.function &&
      item.function.name === REVIEW_TOOL_NAME,
  );
  if (!toolCall) {
    console.error("ERROR: Expected a submit_review tool call in the response");
    process.exit(1);
  }

  let review;
  try {
    review = JSON.parse(toolCall.function.arguments);
  } catch {
    console.error("ERROR: Could not parse submit_review tool arguments as JSON");
    process.exit(1);
  }

  if (!review || typeof review !== "object" || Array.isArray(review)) {
    console.error("ERROR: Expected submit_review tool arguments to be a JSON object");
    process.exit(1);
  }

  if (!["pass", "fail"].includes(review.verdict)) {
    console.error('ERROR: verdict must be "pass" or "fail"');
    process.exit(1);
  }

  // stdout: exactly one JSON object, nothing else
  process.stdout.write(JSON.stringify(review) + "\n");
}

main().catch(() => {
  console.error("ERROR: Reviewer failed");
  process.exit(1);
});
