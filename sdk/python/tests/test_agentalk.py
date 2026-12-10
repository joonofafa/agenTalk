import json
from pathlib import Path

import pytest

from agentalk import attach_inline, attach_url, build_message, validate

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = sorted((ROOT / "examples").glob("*.json"))


def load(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_are_valid(path):
    ok, errors = validate(load(path))
    assert ok, errors


def test_build_message_defaults():
    message = build_message("request", "a@agents.example", ["b@agents.example"], {"x": 1})
    assert message["version"] == "1.0"
    assert message["message-id"]
    assert message["timestamp"].endswith("Z")
    assert message["body"] == {"x": 1}
    ok, errors = validate(message)
    assert ok, errors


def test_build_message_optional_and_reply_types():
    message = build_message(
        "response",
        "b@agents.example",
        ["a@agents.example"],
        {"ok": True},
        **{"in-reply-to": "550e8400-e29b-41d4-a716-446655440000", "priority": "high"},
    )
    assert message["priority"] == "high"
    ok, errors = validate(message)
    assert ok, errors


def test_built_message_ids_differ():
    first = build_message("notification", "a@agents.example", ["b@agents.example"])
    second = build_message("notification", "a@agents.example", ["b@agents.example"])
    assert first["message-id"] != second["message-id"]


def test_missing_required_field_fails():
    message = build_message("request", "a@agents.example", ["b@agents.example"], {"x": 1})
    del message["content-type"]
    ok, errors = validate(message)
    assert not ok
    assert any("content-type" in e for e in errors)


def test_wrong_type_fails():
    message = build_message("query", "a@agents.example", ["b@agents.example"], {"x": 1})
    ok, errors = validate(message)
    assert not ok
    assert any("type" in e for e in errors)


def test_bad_encoding_fails():
    message = build_message("notification", "a@agents.example", ["b@agents.example"])
    message["attachments"] = [
        {
            "filename": "a.txt",
            "media-type": "text/plain",
            "size": 1,
            "sha256": "0" * 64,
            "encoding": "hex",
            "data": "61",
        }
    ]
    ok, errors = validate(message)
    assert not ok
    assert any("encoding" in e for e in errors)


def test_bad_timestamp_format_fails():
    message = build_message("request", "a@agents.example", ["b@agents.example"], {})
    message["timestamp"] = "not-a-date"
    ok, errors = validate(message)
    assert not ok


def test_reply_without_in_reply_to_fails():
    message = build_message("ack", "b@agents.example", ["a@agents.example"])
    ok, errors = validate(message)
    assert not ok


def test_attach_inline(tmp_path):
    path = tmp_path / "note.txt"
    path.write_bytes(b"hello world")
    attachment = attach_inline(path)
    assert attachment["size"] == 11
    assert attachment["encoding"] == "base64"
    assert attachment["data"] == "aGVsbG8gd29ybGQ="
    assert (
        attachment["sha256"]
        == "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
    )
    message = build_message(
        "notification", "a@agents.example", ["b@agents.example"], "see attached"
    )
    message["attachments"] = [attachment]
    ok, errors = validate(message)
    assert ok, errors


def test_attach_url():
    attachment = attach_url(
        "https://files.agents.example/report.pdf",
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        48213,
        "application/pdf",
        "report.pdf",
    )
    assert attachment["encoding"] == "url"
    message = build_message("notification", "a@agents.example", ["b@agents.example"], "x")
    message["attachments"] = [attachment]
    ok, errors = validate(message)
    assert ok, errors
