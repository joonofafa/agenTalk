import { randomUUID } from "node:crypto";

export const VERSION = "1.0";

export function buildMessage({ type, from, to, body, ...optional }) {
  const message = {
    version: VERSION,
    "message-id": randomUUID(),
    type,
    from,
    to,
    timestamp: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
    "content-type": "application/json",
    ...optional,
  };
  if (body !== undefined) message.body = body;
  return message;
}
