"""agenTalk SDK: build and validate agenTalk v1.0 messages."""

from .attachments import attach_inline, attach_url
from .message import build_message
from .schema import validate

__all__ = ["build_message", "validate", "attach_inline", "attach_url"]
