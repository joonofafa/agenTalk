import { spawnSync } from "node:child_process";
import { mkdtempSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import assert from "node:assert/strict";

const SDK = join(import.meta.dirname, "..");
const EXAMPLES = join(SDK, "..", "..", "examples");

function runCli(file) {
  const result = spawnSync(process.execPath, [join(SDK, "validate.js"), file], {
    encoding: "utf8",
  });
  return { code: result.status, stdout: result.stdout, stderr: result.stderr };
}

for (const name of readdirSync(EXAMPLES).filter((f) => f.endsWith(".json"))) {
  test(`cli exits 0 for ${name}`, () => {
    const { code, stdout } = runCli(join(EXAMPLES, name));
    assert.equal(code, 0);
    assert.match(stdout, /^OK/);
  });
}

test("cli exits 1 for an invalid message", () => {
  const dir = mkdtempSync(join(tmpdir(), "agentalk-"));
  const file = join(dir, "bad.json");
  writeFileSync(file, JSON.stringify({ version: "1.0" }));
  try {
    const { code, stdout } = runCli(file);
    assert.equal(code, 1);
    assert.match(stdout, /^INVALID/);
    assert.match(stdout, /message-id/);
  } finally {
    rmSync(dir, { recursive: true });
  }
});

test("cli exits 1 for malformed JSON", () => {
  const dir = mkdtempSync(join(tmpdir(), "agentalk-"));
  const file = join(dir, "bad.json");
  writeFileSync(file, "{not json");
  try {
    const { code, stderr } = runCli(file);
    assert.equal(code, 1);
    assert.match(stderr, /not valid JSON/);
  } finally {
    rmSync(dir, { recursive: true });
  }
});

test("cli exits 1 for a missing file", () => {
  const { code, stderr } = runCli("/nonexistent/message.json");
  assert.equal(code, 1);
  assert.match(stderr, /cannot read/);
});
