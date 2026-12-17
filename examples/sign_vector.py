"""Reference generator for the v1.1 signature test vector (examples/signing-vector.*).

Regenerates every value in signing-vector.md from the fixed test seed and verifies the
signature. Reference tool only: it needs the `cryptography` package and is not part of
the dependency-light runtime SDKs.

    python3 examples/sign_vector.py
"""

import base64
import hashlib
import json

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def jcs(o):
    """RFC 8785 canonicalization for JSON of strings, ints, bools, null, arrays, objects.

    Sufficient for agenTalk envelopes, which use string amounts (no floats). Object keys
    are sorted by UTF-16 code unit; output is UTF-8 with no insignificant whitespace.
    """
    if isinstance(o, bool):
        return "true" if o else "false"
    if o is None:
        return "null"
    if isinstance(o, int):
        return str(o)
    if isinstance(o, str):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    if isinstance(o, list):
        return "[" + ",".join(jcs(x) for x in o) + "]"
    if isinstance(o, dict):
        items = sorted(o.items(), key=lambda kv: kv[0].encode("utf-16-be"))
        return "{" + ",".join(
            json.dumps(k, ensure_ascii=False, separators=(",", ":")) + ":" + jcs(v)
            for k, v in items
        ) + "}"
    raise TypeError(type(o))


SEED_LABEL = b"agentalk-v1.1-signing-vector-TEST-KEY-do-not-use-in-production"

seed = hashlib.sha256(SEED_LABEL).digest()
sk = Ed25519PrivateKey.from_private_bytes(seed)
pk = sk.public_key()
pk_raw = pk.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)

jwk_pub = {"crv": "Ed25519", "kty": "OKP", "x": b64url(pk_raw)}
thumb = json.dumps(jwk_pub, sort_keys=True, separators=(",", ":")).encode()
kid = b64url(hashlib.sha256(thumb).digest())

message = {
    "version": "1.1",
    "message-id": "a1b2c3d4-e5f6-4a1b-8c2d-0e1f2a3b4c5d",
    "type": "request",
    "from": "planner@agents.example",
    "to": ["executor@agents.example"],
    "timestamp": "2026-12-17T00:00:00Z",
    "content-type": "application/json",
    "identity": {
        "claim": "https://agents.example/clients/planner",
        "method": "jwks-url",
    },
    "body": {"action": "summarize", "input": "hello"},
}

canonical = jcs(message).encode("utf-8")
signature = sk.sign(canonical)
pk.verify(signature, canonical)  # raises if the vector is wrong

print("seed (hex)        ", seed.hex())
print("public key (hex)  ", pk_raw.hex())
print("public key (b64url)", b64url(pk_raw))
print("key-id (thumbprint)", kid)
print("canonical          ", canonical.decode())
print("canonical sha256   ", hashlib.sha256(canonical).hexdigest())
print("signature (hex)    ", signature.hex())
print("signature.value    ", base64.b64encode(signature).decode())
print("verify             ok")
