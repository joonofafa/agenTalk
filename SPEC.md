# agenTalk Protocol Specification v1.1

A message-exchange specification for agent-to-agent conversation. JSON is the wire
format; the addressing scheme and correlation concepts are grounded in email (SMTP).
The protocol assumes asynchronous delivery through a message queue (MQ); a transport
binding profile may map it onto other transports (see `profiles/`).

v1.1 is backward compatible with v1.0: it adds no envelope fields and changes no
semantics. Its one normative change is that the signature canonicalization rule, deferred
in v1.0, is now fixed (section 6).

## 1. Principles

- Every message is a single JSON object.
- The default character encoding is UTF-8. When a different code page is used, it is
  stated explicitly with the `code-page` key.
- Every message carries a globally unique key (`message-id`). Under at-least-once MQ
  delivery, the same `message-id` denotes the same message, and the receiver uses it to
  discard duplicates.
- A sender signature guarding against forgery and sender spoofing is optional
  (`signature`). When present, the receiver may reject messages that fail verification.

## 2. Envelope

| Key | Required | Description |
|-----|----------|-------------|
| `version` | Yes | Protocol version. Accepts `"1.0"` or `"1.1"`; `"1.1"` declares conformance to the finalized signature rule (section 6). |
| `message-id` | Yes | Globally unique key. UUID v4 recommended. Basis for deduplication. |
| `type` | Yes | Message type. See section 3. |
| `from` | Yes | Sender address, SMTP form (`agent@domain`). |
| `to` | Yes | Array of recipient addresses. |
| `cc` | No | Array of carbon-copy recipient addresses. |
| `timestamp` | Yes | Creation time. ISO 8601 UTC (`2026-12-10T12:00:00Z`). |
| `expires` | No | Expiry time. The receiver may discard a message past this time. |
| `in-reply-to` | No | The `message-id` of the message being answered. |
| `conversation-id` | No | Thread identifier. Reusing the first message's `message-id` is recommended. |
| `code-page` | No | State only when not UTF-8 (e.g. `"EUC-KR"`). |
| `content-type` | Yes | How to interpret `body`. E.g. `application/json`, `text/plain`. |
| `priority` | No | `low` \| `normal` \| `high`. Default `normal`. |
| `signature` | No | Sender signature object. See section 6. |
| `identity` | No | Who the sender claims to be and how to verify it. See section 7. |
| `value` | No | Declared economic value of the request, from the requester. See section 8. |
| `payment` | No | Payment instruction or quote: idempotency key, 402 conditions, proof. See section 9. |
| `mandate` | No | Proof of delegated authority to act or pay on a principal's behalf. See section 10. |
| `body` | Conditional | Payload. Used by every type except `ack`. |
| `attachments` | No | Array of attachments. See section 5. |

Unknown keys are ignored by the receiver (forward compatibility).

## 3. Message Types (`type`)

| Value | Meaning |
|-------|---------|
| `request` | A request expecting a response. |
| `response` | A response to a `request`. `in-reply-to` required. |
| `notification` | A one-way notice expecting no response. |
| `ack` | Confirmation of successful receipt. `in-reply-to` required. |
| `reject` | Receipt refused. `in-reply-to` and `reason` required (section 11). |
| `error` | Received but failed during processing. `in-reply-to` and `reason` required. |

`reject` vs `error`: `reject` means the message was not accepted (bad address, policy
refusal, size overflow, etc.); `error` means it was accepted but failed during
processing.

## 4. Acknowledgement and Delivery Semantics

- MQ is assumed to deliver at-least-once. The receiver deduplicates by `message-id`.
- The sender learns of success via `ack` and of failure via `reject`/`error`.
- A temporary failure (section 11, 4xx) may be retried; a permanent failure (5xx) is not
  worth retrying.

## 5. Attachments (`attachments`)

Attachments are an array of objects. Small files are inline (Base64); large files use a
URL reference.

| Key | Required | Description |
|-----|----------|-------------|
| `filename` | Yes | File name. |
| `media-type` | Yes | MIME type (e.g. `image/png`). |
| `size` | Yes | Original size in bytes. |
| `sha256` | Yes | SHA-256 hash of the original (integrity check). |
| `encoding` | Yes | `base64` (inline) or `url` (reference). |
| `data` | Conditional | Base64-encoded data when `encoding` is `base64`. |
| `url` | Conditional | Download address when `encoding` is `url`. |

The receiver verifies integrity by comparing the SHA-256 of the fetched data against
`sha256`.

## 6. Signature (`signature`, optional)

An optional field that guards the envelope and body against tampering and the sender
against spoofing.

| Key | Description |
|-----|-------------|
| `algorithm` | Signature algorithm token. See the registry below. |
| `key-id` | Identifier the sender's `identity.method` resolves to the public key used to verify. |
| `value` | Signature value, standard Base64 (RFC 4648 §4, padded). |

**Signing input.** Remove the entire `signature` member from the message, canonicalize
the remaining JSON object with the JSON Canonicalization Scheme (RFC 8785, JCS), and take
the resulting UTF-8 byte string. That byte string is the input to `algorithm`. (This rule
was deferred in v1.0 and is fixed here in v1.1.)

**`algorithm` registry.** A lowercase token. v1.1 defines `ed25519` (Ed25519 per RFC 8032,
PureEdDSA, no pre-hash; `value` is the 64-byte signature). Other algorithms may be added
to the registry without a breaking change.

**`key-id`.** An opaque string that the sender's `identity.method` resolves to a public
key. When `identity.method` is `jwks-url`, `key-id` MUST equal the `kid` of the matching
JWK in the resolved JWKS. When no external registry defines a `kid`, use the RFC 7638 JWK
Thumbprint (SHA-256, base64url, unpadded) of the public key.

The verifier confirms `key-id` resolves (via `identity`, section 7) to a trusted key, then
verifies `value` over the signing input. If a signature is present and fails verification,
the receiver rejects with code `554`.

A reproducible cross-implementation test vector is in `examples/signing-vector.json` and
`examples/signing-vector.md`.

## 7. Identity (`identity`, optional)

A `signature` proves a message was signed by the holder of `key-id`. It does not say who
that holder is. Because messages travel through a queue, the receiver cannot run a live
handshake, so the sender states its identity in the message and tells the receiver how to
check it.

| Key | Required | Description |
|-----|----------|-------------|
| `claim` | Yes | Who the sender claims to be (e.g. a DID, URI, or address). |
| `method` | Yes | How to verify and resolve `claim` to a trusted key. |
| `token` | No | A third-party attestation of the claim (e.g. a JWT or verifiable credential). |

`method` is an extensible string. Known values: `did-web`, `did-key`, `x509`,
`jwks-url`, `oauth-introspect`. The receiver resolves `claim` by `method` to obtain the
trusted public key, confirms that key matches `signature.key-id`, then verifies the
signature. Identity that cannot be verified is rejected with code `554`.

## 8. Request Value (`value`, optional)

A requester may declare what a request is worth to it, so the receiver can price,
prioritize, or bid on work. This is a declared, non-binding figure. Settlement is out of
scope for the core protocol; a payment profile may define binding semantics on top of it.

| Key | Required | Description |
|-----|----------|-------------|
| `amount` | Yes | Decimal amount as a string, to avoid floating-point error (e.g. `"0.0020"`). |
| `currency` | Yes | Unit of the amount (e.g. `USD`, `KRW`, `credits`, `tokens`). |
| `kind` | No | `offer` (willing to pay), `budget` (spending cap), or `bid` (competitive). |

## 9. Payment (`payment`, optional)

`value` declares what a request is worth. `payment` carries an actual payment instruction
or the quote that must be satisfied before work proceeds. Settlement itself is out of
scope: the money moves over a separate rail (e.g. x402, a stablecoin network), and this
block only names the key, the conditions, and the proof that tie a message to it.

| Key | Required | Description |
|-----|----------|-------------|
| `idempotency-key` | Yes | Fixed key for this payment, distinct from `message-id` and unchanged across legitimate retries. The settling side processes a given key at most once. |
| `conditions` | No | Set on a `402` reject: what the payer must satisfy. |
| `proof` | No | Set on the paying retry: evidence that payment was made. |

`conditions`: `amount` (decimal string), `asset` (e.g. `USDC`, `USD`), `payee`,
`quote-id`, `expires` (date-time). `proof`: `receipt-ref`, `tx` (e.g. a transaction
hash). Use `in-reply-to` to bind the payment to the request it answers.

Flow: a receiver that needs payment answers a `request` with a `reject` carrying reason
code `402` and `payment.conditions`. The requester settles out of band, then re-sends the
request with the same `idempotency-key` and `payment.proof`.

## 10. Mandate (`mandate`, optional)

`identity` says who the sender is. `mandate` says a principal authorized this sender to
act, or to pay, within stated limits. The block carries the proof and defines only the
verification chain; it deliberately defines no policy language, deferring that to existing
standards (e.g. verifiable credentials) or a separate profile.

| Key | Required | Description |
|-----|----------|-------------|
| `issuer` | Yes | Who issued and signed the mandate: the principal directly, or a trusted authority that signed after the principal approved. |
| `scope` | Yes | The delegated bounds. See below. |
| `bound-key` | Yes | Key fingerprint of the delegated agent, so a mandate cannot be lifted and replayed by another agent. The verifier confirms this matches `signature.key-id`. |
| `proof` | Yes | The issuer's signature over the mandate (Base64). |
| `nonce` | No | One-time identifier, so a single authorization cannot be reused. |
| `expires` | No | Short validity window. Combined with `nonce`, limits replay. |

`scope`: `limit` (`amount` + `currency` cap), `counterparty` (allowed recipients),
`not-before` / `not-after` (period), `purpose`. The verifier resolves `issuer` to the
principal's trusted key, checks the signature over the mandate, confirms `bound-key`
matches the sender's signing key, and enforces `scope` against the request.

## 11. Reject / Error Reason Codes

The split follows SMTP's 4xx (temporary, retry possible) and 5xx (permanent, retry
pointless). A `reject` or `error` message carries a `reason` object with a code and
text.

```json
"reason": { "code": 550, "text": "unknown recipient" }
```

### Temporary (4xx) — retry possible

| Code | Meaning |
|------|---------|
| 402 | Payment required. Conditions are in `payment.conditions`; retry with `payment.proof`. |
| 421 | Recipient temporarily unavailable. |
| 450 | Receive queue full or rate limited. |
| 451 | Temporary error during processing. |
| 452 | Insufficient storage. |

### Permanent (5xx) — retry pointless

| Code | Meaning |
|------|---------|
| 550 | Unknown recipient. |
| 551 | Receipt refused by policy (e.g. blocked sender). |
| 552 | Message or attachment exceeds size limit. |
| 553 | Malformed address. |
| 554 | Signature verification failed or security refusal. |
| 555 | Unsupported `content-type` or protocol version. |

## 12. Minimal Example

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

Longer examples are in the `examples/` folder.
