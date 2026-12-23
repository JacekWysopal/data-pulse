"use strict";

const fs = require("node:fs");
const { TextDecoder } = require("node:util");

const MAX_METADATA_BYTES = 262144;
const INVALID_METADATA_MESSAGE = "PR metadata file is invalid";

function loadPullRequestMetadata({ metadataFile = "", title = "", body = "" } = {}) {
  if (typeof metadataFile !== "string") {
    throw new Error(INVALID_METADATA_MESSAGE);
  }
  if (!metadataFile) {
    if (typeof title !== "string" || typeof body !== "string") {
      throw new Error(INVALID_METADATA_MESSAGE);
    }
    return { title, body };
  }

  try {
    const fileStat = fs.lstatSync(metadataFile);
    if (!fileStat.isFile() || fileStat.isSymbolicLink() || fileStat.size === 0 || fileStat.size > MAX_METADATA_BYTES) {
      throw new Error(INVALID_METADATA_MESSAGE);
    }
    const raw = fs.readFileSync(metadataFile);
    const text = new TextDecoder("utf-8", { fatal: true }).decode(raw);
    if (text.includes("\u0000")) {
      throw new Error(INVALID_METADATA_MESSAGE);
    }
    const metadata = JSON.parse(text);
    if (
      metadata === null ||
      typeof metadata !== "object" ||
      Array.isArray(metadata) ||
      Object.keys(metadata).sort().join(",") !== "body,title" ||
      typeof metadata.title !== "string" ||
      !metadata.title.trim() ||
      typeof metadata.body !== "string" ||
      metadata.title.includes("\u0000") ||
      metadata.body.includes("\u0000")
    ) {
      throw new Error(INVALID_METADATA_MESSAGE);
    }
    return { title: metadata.title, body: metadata.body };
  } catch {
    throw new Error(INVALID_METADATA_MESSAGE);
  }
}

module.exports = { loadPullRequestMetadata };
