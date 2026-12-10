"""agenTalk message validation against the single canonical schema."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "agentalk.schema.json"

_validator = None


def _get_validator() -> Draft202012Validator:
    global _validator
    if _validator is None:
        with SCHEMA_PATH.open(encoding="utf-8") as f:
            _validator = Draft202012Validator(
                json.load(f), format_checker=Draft202012Validator.FORMAT_CHECKER
            )
    return _validator


def validate(message: dict) -> tuple[bool, list[str]]:
    """Validate a message against agentalk.schema.json.

    Returns (ok, errors) where errors are human-readable strings.
    """
    errors = [
        f"{_label(error.absolute_path)}: {error.message}"
        for error in _get_validator().iter_errors(message)
    ]
    return not errors, errors


def _label(path) -> str:
    return "/".join(str(part) for part in path) or "<root>"
