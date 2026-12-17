# Signature Test Vector (v1.1)

A cross-implementation test vector for the finalized signature rule (SPEC section 6).
Ed25519 is deterministic (RFC 8032), so any correct implementation that canonicalizes
with RFC 8785 (JCS) and signs with the same key produces the **exact same** signature
value shown here. Use this to confirm interoperability.

The signed message is [`signing-vector.json`](signing-vector.json).

## Test key — DO NOT USE IN PRODUCTION

A fixed key so the vector is reproducible. The 32-byte Ed25519 seed is derived as:

```
seed = SHA-256("agentalk-v1.1-signing-vector-TEST-KEY-do-not-use-in-production")
```

| Field | Value |
|-------|-------|
| Seed (hex) | `f888f4f6abd32962305117ce9e1be508120ace1084ae74ccca2b3bedc597c87f` |
| Public key (hex) | `ad3bf10f153062cfce641cdee29385eb996b25365ef683dd59422b8b4559267d` |
| Public key (base64url) | `rTvxDxUwYs_OZBze4pOF65lrJTZe9oPdWUIri0VZJn0` |
| `key-id` (RFC 7638 JWK thumbprint) | `haowjLRAzyM9y9EOEZhMi8r7-Nup8vLtGxFagdVI53I` |

The `key-id` is the SHA-256 JWK Thumbprint (RFC 7638, base64url, unpadded) of the public
JWK. A `jwks-url` resolver would return this JWKS, whose `kid` equals `key-id`:

```json
{ "keys": [ { "kty": "OKP", "crv": "Ed25519", "x": "rTvxDxUwYs_OZBze4pOF65lrJTZe9oPdWUIri0VZJn0", "kid": "haowjLRAzyM9y9EOEZhMi8r7-Nup8vLtGxFagdVI53I" } ] }
```

## Signing input (JCS canonical form)

Take the message, remove the entire `signature` member, canonicalize the rest with
RFC 8785. The result is one line of UTF-8 (no spaces, keys sorted):

```
{"body":{"action":"summarize","input":"hello"},"content-type":"application/json","from":"planner@agents.example","identity":{"claim":"https://agents.example/clients/planner","method":"jwks-url"},"message-id":"a1b2c3d4-e5f6-4a1b-8c2d-0e1f2a3b4c5d","timestamp":"2026-12-17T00:00:00Z","to":["executor@agents.example"],"type":"request","version":"1.1"}
```

| Field | Value |
|-------|-------|
| Canonical bytes, SHA-256 (hex) | `7a318c06cff83ce7a2dc1ed5f5cd76471ac9f76ea3020f1ed29fb51a3a2dee72` |
| Signature (hex) | `d94a5e38b53333d8c7f677dc5e5932a4bf270c9f3c96719b6a62c297ce0ee2f5ec30ebd924558871576a76375ba2b8bc9b5c5ff990d76d8bbe115a0af90c4d0e` |
| `signature.value` (standard Base64, padded) | `2UpeOLUzM9jH9nfcXlkypL8nDJ88lnGbamLCl84O4vXsMOvZJFWIcVdqdjdbori8m1xf+ZDXbYu+EVoK+QxNDg==` |

The SHA-256 of the canonical bytes is shown for debugging only; Ed25519 signs the
canonical bytes directly (PureEdDSA, no pre-hash).

## Reproduce / verify

[`sign_vector.py`](sign_vector.py) regenerates every value above from the seed and
verifies the signature. It needs the `cryptography` package (reference generator only;
the runtime SDKs stay dependency-light):

```
python3 examples/sign_vector.py
```
