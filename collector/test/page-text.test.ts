import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// The page must never use em dashes (U+2014) or en dashes (U+2013).
const PUBLIC_DIR = join(__dirname, "..", "public");

describe("page text", () => {
  for (const file of readdirSync(PUBLIC_DIR)) {
    it(`${file} has no em or en dashes`, () => {
      const lines = readFileSync(join(PUBLIC_DIR, file), "utf8").split("\n");
      const offending = lines
        .map((line, i) => ({ line: i + 1, text: line.trim() }))
        .filter(({ text }) => /[–—]/.test(text));
      expect(offending).toEqual([]);
    });
  }
});
