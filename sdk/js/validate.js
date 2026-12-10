#!/usr/bin/env node
import { readFileSync } from "node:fs";
import { validate } from "./src/schema.js";

const file = process.argv[2];
if (!file) {
  console.error("Usage: node validate.js <file.json>");
  process.exit(1);
}

let message;
try {
  message = JSON.parse(readFileSync(file, "utf8"));
} catch (error) {
  const reason = error instanceof SyntaxError ? "not valid JSON" : "cannot read";
  console.error(`ERROR: ${reason}: ${file}: ${error.message}`);
  process.exit(1);
}

const { ok, errors } = validate(message);
if (ok) {
  console.log("OK: valid agenTalk message");
  process.exit(0);
}

console.log(`INVALID: ${errors.length} error(s)`);
for (const error of errors) console.log(`  - ${error}`);
process.exit(1);
