import { createHash, randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";
import { basename, extname } from "node:path";

const MEDIA_TYPES = {
  ".txt": "text/plain",
  ".json": "application/json",
  ".pdf": "application/pdf",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".html": "text/html",
  ".csv": "text/csv",
  ".xml": "application/xml",
  ".zip": "application/zip",
};

export function attachInline(filePath) {
  const data = readFileSync(filePath);
  return {
    filename: basename(filePath),
    "media-type": mediaType(filePath),
    size: data.length,
    sha256: createHash("sha256").update(data).digest("hex"),
    encoding: "base64",
    data: data.toString("base64"),
  };
}

export function attachUrl({ url, sha256, size, mediaType, filename }) {
  return {
    filename,
    "media-type": mediaType,
    size,
    sha256,
    encoding: "url",
    url,
  };
}

function mediaType(filePath) {
  return MEDIA_TYPES[extname(filePath).toLowerCase()] || "application/octet-stream";
}
