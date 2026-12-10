import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync, readdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { attachInline, attachUrl, buildMessage, validate } from "../src/index.js";

const ROOT = path.resolve(fileURLToPath(import.meta.url), "../../../..");
const EXAMPLES = path.join(ROOT, "examples");

for (const name of readdirSync(EXAMPLES).filter((f) => f.endsWith(".json"))) {
  test(`examples/${name} is valid`, () => {
    const { ok, errors } = validate(JSON.parse(readFileSync(path.join(EXAMPLES, name), "utf8")));
    assert.ok(ok, errors.join("\n"));
  });
}

test("buildMessage fills envelope defaults and validates", () => {
  const message = buildMessage({
    type: "request",
    from: "a@agents.example",
    to: ["b@agents.example"],
    body: { x: 1 },
  });
  assert.equal(message.version, "1.0");
  assert.match(message["message-id"], /^[0-9a-f-]{36}$/);
  assert.match(message.timestamp, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/);
  assert.equal(message["content-type"], "application/json");
  const { ok, errors } = validate(message);
  assert.ok(ok, errors.join("\n"));
});

test("buildMessage keeps optional envelope keys", () => {
  const message = buildMessage({
    type: "response",
    from: "b@agents.example",
    to: ["a@agents.example"],
    body: { ok: true },
    "in-reply-to": "550e8400-e29b-41d4-a716-446655440000",
    priority: "high",
  });
  assert.equal(message.priority, "high");
  const { ok, errors } = validate(message);
  assert.ok(ok, errors.join("\n"));
});

test("built message ids are unique", () => {
  const first = buildMessage({ type: "notification", from: "a@agents.example", to: ["b@agents.example"] });
  const second = buildMessage({ type: "notification", from: "a@agents.example", to: ["b@agents.example"] });
  assert.notEqual(first["message-id"], second["message-id"]);
});

test("missing required field fails", () => {
  const message = buildMessage({ type: "request", from: "a@agents.example", to: ["b@agents.example"] });
  delete message["content-type"];
  const { ok, errors } = validate(message);
  assert.equal(ok, false);
  assert.ok(errors.some((e) => e.includes("content-type")));
});

test("wrong type fails", () => {
  const message = buildMessage({ type: "query", from: "a@agents.example", to: ["b@agents.example"] });
  const { ok, errors } = validate(message);
  assert.equal(ok, false);
  assert.ok(errors.some((e) => e.includes("type")));
});

test("bad encoding fails", () => {
  const message = buildMessage({ type: "notification", from: "a@agents.example", to: ["b@agents.example"] });
  message.attachments = [{
    filename: "a.txt", "media-type": "text/plain", size: 1,
    sha256: "0".repeat(64), encoding: "hex", data: "61",
  }];
  const { ok, errors } = validate(message);
  assert.equal(ok, false);
  assert.ok(errors.some((e) => e.includes("encoding")));
});

test("bad timestamp format fails", () => {
  const message = buildMessage({ type: "request", from: "a@agents.example", to: ["b@agents.example"] });
  message.timestamp = "not-a-date";
  const { ok } = validate(message);
  assert.equal(ok, false);
});

test("reply type without in-reply-to fails", () => {
  const message = buildMessage({ type: "ack", from: "b@agents.example", to: ["a@agents.example"] });
  const { ok } = validate(message);
  assert.equal(ok, false);
});

test("attachInline matches known hash and validates", () => {
  const dir = mkdtempSync(path.join(tmpdir(), "agentalk-"));
  const file = path.join(dir, "note.txt");
  writeFileSync(file, "hello world");
  const attachment = attachInline(file);
  assert.equal(attachment.size, 11);
  assert.equal(attachment.encoding, "base64");
  assert.equal(attachment.data, "aGVsbG8gd29ybGQ=");
  assert.equal(attachment.sha256, "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9");
  const message = buildMessage({ type: "notification", from: "a@agents.example", to: ["b@agents.example"], body: "see attached" });
  message.attachments = [attachment];
  const { ok, errors } = validate(message);
  assert.ok(ok, errors.join("\n"));
});

test("attachUrl validates", () => {
  const attachment = attachUrl({
    url: "https://files.agents.example/report.pdf",
    sha256: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    size: 48213,
    mediaType: "application/pdf",
    filename: "report.pdf",
  });
  assert.equal(attachment.encoding, "url");
  const message = buildMessage({ type: "notification", from: "a@agents.example", to: ["b@agents.example"], body: "x" });
  message.attachments = [attachment];
  const { ok, errors } = validate(message);
  assert.ok(ok, errors.join("\n"));
});
