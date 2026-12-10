# agenTalk JavaScript SDK

Reference SDK for agenTalk protocol v1.0. Node 18+, ESM.

```bash
npm install
```

```js
import { buildMessage, validate, attachInline } from "./src/index.js";

const msg = buildMessage({
  type: "request",
  from: "planner@agents.example",
  to: ["executor@agents.example"],
  body: { action: "summarize" },
});
const { ok, errors } = validate(msg);
```

CLI validation (exit code 0 = valid, 1 = invalid):

```bash
node validate.js ../../examples/request.json
```

Run the tests from this folder:

```bash
npm test
```

`agentalk.schema.json` at the repository root is the single source of truth; this SDK
reads it by relative path and does not bundle a copy.
