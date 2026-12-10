import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import Ajv2020 from "ajv/dist/2020.js";
import addFormats from "ajv-formats";

const SCHEMA_PATH = path.resolve(
  fileURLToPath(import.meta.url),
  "../../../..",
  "agentalk.schema.json",
);

// Ajv2020 is required: the schema declares Draft 2020-12, which the default
// Ajv (draft-07) cannot even load.
const ajv = new Ajv2020({ allErrors: true });
addFormats(ajv);

const validateSchema = ajv.compile(
  JSON.parse(readFileSync(SCHEMA_PATH, "utf8")),
);

export function validate(message) {
  const valid = validateSchema(message);
  if (valid) return { ok: true, errors: [] };
  const errors = validateSchema.errors.map(
    (e) => `${e.instancePath || "<root>"}: ${e.message}`,
  );
  return { ok: false, errors };
}
