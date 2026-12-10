"""CLI: validate an agenTalk message file against the canonical schema.

Usage: python -m agentalk.validate <file.json>
"""

import argparse
import json
import sys

from .schema import validate


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="agentalk.validate", description=__doc__)
    parser.add_argument("file", help="path to a JSON message file")
    args = parser.parse_args(argv)

    try:
        with open(args.file, encoding="utf-8") as f:
            message = json.load(f)
    except OSError as exc:
        print(f"ERROR: cannot read {args.file}: {exc.strerror}")
        return 1
    except json.JSONDecodeError as exc:
        print(f"ERROR: {args.file} is not valid JSON: {exc}")
        return 1

    ok, errors = validate(message)
    if ok:
        print("OK: valid agenTalk message")
        return 0

    print(f"INVALID: {len(errors)} error(s)")
    for error in errors:
        print(f"  - {error}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
