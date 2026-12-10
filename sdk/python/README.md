# agenTalk Python SDK

Reference SDK for agenTalk protocol v1.0. Requires Python 3.10+.

```bash
pip install -r requirements.txt
```

```python
from agentalk import build_message, validate, attach_inline

msg = build_message("request", "planner@agents.example", ["executor@agents.example"],
                    {"action": "summarize"})
ok, errors = validate(msg)
```

CLI validation (exit code 0 = valid, 1 = invalid):

```bash
python -m agentalk.validate ../../examples/request.json
```

Run the tests from this folder:

```bash
PYTHONPATH=. pytest
```

`agentalk.schema.json` at the repository root is the single source of truth; this SDK
reads it by relative path and does not bundle a copy.
