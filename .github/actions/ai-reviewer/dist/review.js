#!/usr/bin/env node
// review.js — AI code review agent for DataPulse CI (M5L3)
// Reads the PR diff from DIFF_FILE, calls Anthropic claude-3-5-haiku via tool use,
// and prints a single JSON object to stdout. All errors go to stderr.
// Exit 0 on success, 1 on any error.

"use strict";
const { readFileSync } = require("fs");
const { loadPullRequestMetadata } = require("./pr-metadata.js");

// ---------------------------------------------------------------------------
// Constants inlined from m5l2-review-schema.ts.template
// ---------------------------------------------------------------------------

const SYSTEM_PROMPT = `Jesteś precyzyjnym, konstruktywnym recenzentem kodu oceniającym pull request.
Oceń podany diff w sześciu kryteriach w skali 1-10 (1 = poważne braki, 10 = wzorowo):
poprawność implementacji, idiomatyczność, złożoność, pokrycie testami względem ryzyka,
dokumentacja, bezpieczeństwo.
Następnie wydaj wiążący werdykt (pass/fail) dla całej zmiany i dołącz krótkie podsumowanie (2-3 zdania)
w Markdown, na podstawie którego autor PR-a będzie mógł działać.`;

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
  const apiKey = process.env.ANTHROPIC_API_KEY;
  if (!apiKey) {
    console.error("ERROR: ANTHROPIC_API_KEY environment variable is not set");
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

  const model = process.env.REVIEW_MODEL || "claude-3-5-haiku-20241022";
  const { title: prTitle, body: prBody } = loadPullRequestMetadata({
    metadataFile: process.env.PR_METADATA_FILE || "",
    title: process.env.PR_TITLE || "",
    body: process.env.PR_BODY || "",
  });

  const userMessage =
    `PR Title: ${prTitle}\n\nPR Description:\n${prBody || "(empty)"}\n\nDiff:\n\`\`\`diff\n${diff}\n\`\`\``;

  let response;
  try {
    response = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "x-api-key": apiKey,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
      },
      body: JSON.stringify({
        model,
        max_tokens: 1024,
        system: SYSTEM_PROMPT,
        messages: [{ role: "user", content: userMessage }],
        tools: [
          {
            name: "submit_review",
            description: "Submit the structured code review",
            input_schema: REVIEW_JSON_SCHEMA,
          },
        ],
        tool_choice: { type: "tool", name: "submit_review" },
      }),
    });
  } catch {
    console.error("ERROR: Network request to Anthropic API failed");
    process.exit(1);
  }

  if (!response.ok) {
    console.error(`ERROR: Anthropic API returned HTTP ${response.status}`);
    process.exit(1);
  }

  let data;
  try {
    data = await response.json();
  } catch {
    console.error("ERROR: Could not parse Anthropic API response as JSON");
    process.exit(1);
  }

  // Extract the tool_use block — forced tool_choice guarantees this is first content item
  const toolBlock = data.content && data.content.find((b) => b.type === "tool_use");
  if (!toolBlock || !toolBlock.input) {
    console.error("ERROR: Expected a tool_use block in the response");
    process.exit(1);
  }

  const review = toolBlock.input;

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
