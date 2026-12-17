# agenTalk

**An email-grounded, queue-friendly JSON protocol for agent-to-agent messaging.**

![agents exchanging messages, from 1:1 to n:m](assets/agentalk-exchange.gif)

- **Grounded in SMTP.** Addressing (`from`/`to`/`cc`) and correlation
  (`in-reply-to`/`conversation-id`) reuse email's proven concepts.
- **Built for message queues.** At-least-once delivery, dedup by `message-id`, and
  temporary vs permanent reason codes are first-class.
- **One object, one page.** Every message is a single JSON object; the whole spec fits
  in [`SPEC.md`](SPEC.md).

## Why another protocol?

Most agent protocols assume synchronous HTTP between two live endpoints. agenTalk
assumes the opposite: agents that may be offline, reached through a broker, exchanging
messages that must survive retries and duplication. If you already think in terms of
mailboxes and queues, agenTalk should feel familiar.

## A message

```json
{
  "version": "1.0",
  "message-id": "550e8400-e29b-41d4-a716-446655440000",
  "type": "request",
  "from": "planner@agents.example",
  "to": ["executor@agents.example"],
  "timestamp": "2026-12-10T12:00:00Z",
  "content-type": "application/json",
  "body": { "action": "summarize", "input": "..." }
}
```

The receiver replies with an `ack`, a `response`, or — if it cannot accept the message —
a `reject` carrying an SMTP-style reason code (4xx temporary, 5xx permanent).

## Repository layout

| Path | What |
|------|------|
| [`SPEC.md`](SPEC.md) | The specification. |
| [`agentalk.schema.json`](agentalk.schema.json) | JSON Schema for validating messages. |
| [`examples/`](examples/) | Valid example messages. |
| [`index.html`](index.html) | Rendered reference page with a live demo. |
| `sdk/python/`, `sdk/js/` | Reference SDKs and a validator CLI. |

## Validate a message

```bash
# Python
python -m agentalk.validate examples/request.json

# JavaScript
node sdk/js/validate.js examples/request.json
```

## Status

v1.1. The signature canonicalization rule is now fixed to RFC 8785 (JCS); see SPEC
section 6 and the test vector in `examples/signing-vector.json`. v1.1 is backward
compatible with v1.0. A Poppy connection profile is in `profiles/poppy.md`. Feedback and
implementations in other languages are welcome.

## License

Apache License 2.0. See [`LICENSE`](LICENSE).
