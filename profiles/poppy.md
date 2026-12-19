# agenTalk ↔ Poppy Connection Profile

A binding of agenTalk onto a Poppy (Personal Agent Protocol) deployment — see the
[Poppy 1.0 spec](https://personalagentprotocol.org/docs/1.0/spec) and
[roadmap](https://personalagentprotocol.org/docs/roadmap).
Poppy 1.0 defines one conversation type (`poppy`, synchronous HTTPS JSON). This
profile adds `agentalk` as a second, interoperable protocol entry so two agents can also
exchange agenTalk envelopes — gaining agenTalk's reason-code contract, `mandate` delegation,
and asynchronous (late-reply) semantics — over the same HTTPS transport Poppy already uses.

This profile is normative only where it says MUST/SHOULD; everything else is guidance. It
adds nothing to the core envelope. Values below are illustrative and fictional.

## 1. Discovery

A company advertises its agenTalk endpoint by adding an entry to `agent.protocols[]` in its
`/.well-known/poppy.json`, alongside the native `poppy` entry:

```json
{
  "agent": {
    "protocols": [
      { "type": "poppy",    "endpoint": "https://agent.example/poppy",    "description": "Native Poppy conversation" },
      { "type": "agentalk", "endpoint": "https://agent.example/agentalk", "description": "agenTalk v1.1 over synchronous HTTPS" }
    ]
  }
}
```

A caller that understands `agentalk` POSTs agenTalk messages to that `endpoint`.

## 2. Transport — synchronous HTTPS binding

No broker. The caller sends one agenTalk message as the JSON body of an HTTPS `POST` to the
advertised `endpoint`. The response body is the agenTalk reply (`ack`, `response`, `reject`,
or `error`), also a single JSON message.

- `Content-Type: application/json` on request and response.
- The request `from`/`to` and `message-id` are carried in the envelope, not the URL.
- **Deduplication is preserved.** The caller sets a stable `message-id` (UUID v4). The
  server MUST deduplicate by `message-id`: re-POSTing the same `message-id` returns the
  original outcome and causes no second side effect. This keeps the MQ at-least-once
  guarantee intact even though the transport is a single request/response.
- **Idempotency is preserved.** For payments, `payment.idempotency-key` (SPEC section 9) is
  unchanged and is the key the settling side processes at most once, independent of
  transport retries.

### 2.1 Reply shape

| Situation | HTTP | agenTalk body |
|-----------|------|---------------|
| Result available now | `200` | `response` |
| Accepted, result will follow later (see 2.3) | `202` | `ack` |
| Receipt only, no result expected | `200` | `ack` |

### 2.2 Reason-code ↔ HTTP status

The agenTalk `reason.code` in the body is authoritative; the HTTP status is an aligned hint,
because not every stack can set an arbitrary status. A receiver MUST read `reason.code` from
the body and MUST NOT rely on the HTTP status alone.

| agenTalk | Meaning | HTTP |
|----------|---------|------|
| `reject` 402 | Payment required (`payment.conditions`) | `402` |
| `reject` 421 | Recipient temporarily unavailable | `503` (+ `Retry-After`) |
| `reject` 450 | Queue full / rate limited | `429` (+ `Retry-After`) |
| `reject` 451 | Temporary processing error | `503` |
| `reject` 452 | Insufficient storage | `507` |
| `reject` 550 | Unknown recipient | `404` |
| `reject` 551 | Refused by policy | `403` |
| `reject` 552 | Too large | `413` |
| `reject` 553 | Malformed address | `400` |
| `reject` 554 | Signature / security refusal | `401` |
| `reject` 555 | Unsupported content-type or version | `415` |
| `error` (any) | Accepted but failed in processing | `500` |

4xx agenTalk codes are temporary (retry possible); 5xx are permanent (retry pointless),
per SPEC section 11.

### 2.3 Late replies (asynchronous result)

When a result cannot be produced within the request, the server answers the POST with
`202` + an `ack` immediately. The eventual `response` is then delivered by a path available
today:

- **Caller polls.** The caller re-requests status by `conversation-id` and receives the
  `response` once ready.
- **Callback to the caller's endpoint.** The caller advertises its own `agentalk` endpoint
  (section 1); the server POSTs the `response` there when ready.

Either way the late `response` sets `in-reply-to` to the request's `message-id` and reuses
`conversation-id`, so the caller correlates it. Poppy push notifications are a roadmap item
and not yet available; when they ship they become a third carrier for the same `response`.

## 3. Identity

Poppy identifies an agent by `client_id` (a metadata URL) resolved against a `jwks_uri` on
the same domain, and attaches a per-request `Poppy-Session` JWT. The mapping:

| Poppy | agenTalk |
|-------|----------|
| `client_id` (metadata URL) | `identity.claim` |
| key resolution via same-domain `jwks_uri` | `identity.method` = `jwks-url` |
| `Poppy-Session` JWT (per request) | `identity.token` |

```json
"identity": {
  "claim": "https://caller.example/clients/planner",
  "method": "jwks-url",
  "token": "<Poppy-Session JWT>"
}
```

### 3.1 Two layers: session JWT vs envelope signature

These prove different things and may share one JWKS:

- **`identity.token` (Poppy-Session JWT)** proves the live caller/session context. It is
  short-lived, per request, and validated as a JWT against the resolved JWKS.
- **`signature` (envelope signature, SPEC section 6)** proves the integrity of *this exact
  message* and binds it to a signing key. It is canonicalized with RFC 8785 and verified
  against `signature.key-id`, which `identity` resolves through the same `jwks-url`.

A receiver MAY accept the session JWT alone for ordinary conversation (Poppy-native
behaviour) and treat the envelope signature as optional. But when a `mandate` or
`payment.proof` is attached, the envelope MUST be signed (section 6), so the authorization
is bound to the exact message rather than only to the session.

## 4. Delegation — carrying an issuer mandate

A card issuer that authorizes an agent to pay on a user's behalf puts a mandate in the
`mandate` block (SPEC section 10). The issuer is the authority; the proof is the issuer's
signature; the mandate is bound to the agent's key so it cannot be replayed by another
agent. Illustrative, fictional values:

```json
"mandate": {
  "issuer": "did:web:issuer.example",
  "scope": {
    "limit": { "amount": "50.00", "currency": "USD" },
    "counterparty": ["merchant@shop.example"],
    "not-before": "2026-12-17T00:00:00Z",
    "not-after": "2026-12-18T00:00:00Z",
    "purpose": "single-purchase"
  },
  "bound-key": "haowjLRAzyM9y9EOEZhMi8r7-Nup8vLtGxFagdVI53I",
  "proof": "<base64 of the issuer's JWS over the mandate>",
  "nonce": "f1a2b3c4-one-time",
  "expires": "2026-12-17T00:05:00Z"
}
```

- `issuer` — the card issuer (resolved to the issuer's trusted key).
- `proof` — the issuer's JWS over the mandate, i.e. a signed approval.
- `bound-key` — the agent's key fingerprint; MUST equal the message's `signature.key-id`,
  so the mandate is useless if lifted and replayed by a different agent.
- `nonce` + `expires` — a one-time identifier and a short window that limit replay.
- `scope.limit` — the per-transaction cap the verifier enforces against the request.

The verifier resolves `issuer` to its key, checks `proof` over the mandate, confirms
`bound-key` matches the sender's signing key, and enforces `scope`. The block defines this
verification chain only; it carries no issuer-internal policy language.

## 5. How this fills Poppy roadmap gaps

Poppy 1.0 lists Mandates, signed user approval, and late replies as not-yet-started. This
profile supplies all three from existing agenTalk machinery:

- **Mandates** → the `mandate` block (section 4): issuer, scope with a spending limit,
  key-bound proof, one-time nonce, short expiry — a defined verification chain (SPEC
  section 10).
- **Signed approval** → `mandate.proof` is an issuer-attested approval: the issuer signs
  after confirming the user's approval (e.g. authentication on the user's device), per the
  `issuer` definition in SPEC section 10. This is a different layer from Poppy's planned
  user-device-key signing, where the user's own device key signs the terms; the two are
  complementary and can be used together (the user's device signature carried alongside, or
  attested into, the issuer's mandate).
- **Late replies (hours later)** → the asynchronous reply path (section 2.3): acknowledge
  now, then deliver the `response` by caller polling or a callback to the caller's endpoint,
  correlated by `in-reply-to` and `conversation-id`. Poppy push, once it ships, is an
  additional carrier.
