// Download new submissions into ../data/raw/ and mark them as exported.
//
//   npm run export              # from the live D1 database and R2 bucket
//   npm run export -- --local   # from the local `wrangler dev` state, for testing
//   npm run export -- --out DIR # write somewhere other than ../data/raw
//
// Uses your own `wrangler login`; no API tokens are stored anywhere.
// Rows are only marked exported after the CSV and images are safely on disk,
// so if anything fails half way the remaining rows are simply exported next time.

import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, renameSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";

const DATABASE = "scamshield-collector";
const BUCKET = "scamshield-screenshots";
const COLLECTOR_DIR = resolve(import.meta.dirname, "..");
const outFlag = process.argv.indexOf("--out");
const RAW_DIR = outFlag > 0 ? resolve(process.argv[outFlag + 1]) : resolve(COLLECTOR_DIR, "..", "data", "raw");
const IMAGES_DIR = join(RAW_DIR, "images");

const target = process.argv.includes("--local") ? "--local" : "--remote";

interface Row {
  id: string;
  created_date: string;
  text: string | null;
  image_key: string | null;
  submitter_says_scam: string;
  channel: string;
  lost_money: string | null;
  sender: string | null;
  flagged: number;
}

// Our ids are UUIDs and image keys are "<uuid>.<ext>". Checking this before
// using them in SQL or file paths rules out injection and path tricks.
const ID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const KEY_RE = /^[0-9a-f-]{36}\.(jpg|png|webp)$/;

function wrangler(args: string[]): string {
  return execFileSync("npx", ["wrangler", ...args], {
    cwd: COLLECTOR_DIR,
    encoding: "utf8",
    maxBuffer: 512 * 1024 * 1024,
    env: { ...process.env, WRANGLER_HIDE_BANNER: "true" },
    stdio: ["ignore", "pipe", "inherit"],
  });
}

function d1(sql: string): Row[] {
  const out = wrangler(["d1", "execute", DATABASE, target, "--json", "--command", sql]);
  // Output is [{ results: [...], success, meta }], one entry per statement.
  const parsed = JSON.parse(out.slice(out.indexOf("["))) as { results: Row[]; success: boolean }[];
  if (!parsed.every((r) => r.success)) throw new Error("D1 query failed");
  return parsed.flatMap((r) => r.results);
}

/** RFC 4180: quote every field, double any quotes inside. Newlines stay inside the quotes. */
function csvRow(values: (string | null)[]): string {
  return values.map((v) => `"${(v ?? "").replace(/"/g, '""')}"`).join(",") + "\r\n";
}

/** submissions_YYYY-MM-DD.csv, or _2, _3... if that file already exists. Never overwrites. */
function csvPath(): string {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  const date = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  for (let n = 1; ; n++) {
    const path = join(RAW_DIR, `submissions_${date}${n === 1 ? "" : `_${n}`}.csv`);
    if (!existsSync(path)) return path;
  }
}

function main() {
  console.log(`Reading unexported submissions (${target.slice(2)})...`);
  const rows = d1(
    "SELECT id, created_date, text, image_key, submitter_says_scam, channel, lost_money, sender, flagged " +
      "FROM submissions WHERE exported = 0 ORDER BY created_date, id",
  );
  if (rows.length === 0) {
    console.log("Nothing new to export.");
    return;
  }

  mkdirSync(IMAGES_DIR, { recursive: true });

  const exported: Row[] = [];
  const failed: string[] = [];
  for (const row of rows) {
    if (!ID_RE.test(row.id) || (row.image_key !== null && !KEY_RE.test(row.image_key))) {
      failed.push(row.id);
      continue;
    }
    if (row.image_key) {
      try {
        wrangler(["r2", "object", "get", `${BUCKET}/${row.image_key}`, target, "--file", join(IMAGES_DIR, row.image_key)]);
      } catch {
        // Leave this row unexported; it will be retried next time.
        failed.push(row.id);
        continue;
      }
    }
    exported.push(row);
  }

  if (exported.length > 0) {
    // UTF-8 BOM so Excel shows accents (é, à) correctly.
    let csv = "﻿" + csvRow(["id", "created_date", "text", "image_file", "submitter_says_scam", "channel", "lost_money", "sender", "flagged"]);
    for (const r of exported) {
      const imageFile = r.image_key ? `images/${r.image_key}` : null;
      csv += csvRow([
        r.id, r.created_date, r.text, imageFile, r.submitter_says_scam, r.channel, r.lost_money, r.sender, String(r.flagged),
      ]);
    }
    // Write to a temp file and rename, so a crash never leaves a half-written CSV.
    const path = csvPath();
    writeFileSync(`${path}.tmp`, csv, "utf8");
    renameSync(`${path}.tmp`, path);

    // Mark as exported in batches, only for the rows that are now on disk.
    for (let i = 0; i < exported.length; i += 50) {
      const ids = exported.slice(i, i + 50).map((r) => `'${r.id}'`).join(",");
      d1(`UPDATE submissions SET exported = 1 WHERE id IN (${ids})`);
    }

    const withImages = exported.filter((r) => r.image_key).length;
    console.log(`Exported ${exported.length} submission(s), ${withImages} with a screenshot, to ${path}`);
  }

  if (failed.length > 0) {
    console.error(`${failed.length} submission(s) could not be exported and will be retried next time.`);
    process.exitCode = 1;
  }
}

main();
