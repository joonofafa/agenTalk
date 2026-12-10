"""Message construction for the agenTalk protocol."""

import uuid
from datetime import datetime, timezone

VERSION = "1.0"


def build_message(type, from_, to, body=None, **optional) -> dict:
    """Build a message envelope with message-id and timestamp filled in.

    Optional envelope keys (cc, expires, in-reply-to, ...) are passed as keyword
    arguments and merged into the envelope verbatim.
    """
    message = {
        "version": VERSION,
        "message-id": str(uuid.uuid4()),
        "type": type,
        "from": from_,
        "to": to,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "content-type": "application/json",
    }
    if body is not None:
        message["body"] = body
    message.update(optional)
    return message
