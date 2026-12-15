// Pure validation helpers, shared by the Worker and the tests.
// Nothing here touches the network, storage or the request itself.

export const MAX_TEXT_CHARS = 2000;
export const MAX_IMAGE_BYTES = 5 * 1024 * 1024;

const SCAM_ANSWERS = ["yes", "no", "unsure"] as const;
const CHANNELS = ["sms", "whatsapp", "other"] as const;
const LOST_MONEY_ANSWERS = ["yes", "no", "prefer_not"] as const;
const SENDERS = ["name", "phone_number", "unknown"] as const;

export type ScamAnswer = (typeof SCAM_ANSWERS)[number];
export type Channel = (typeof CHANNELS)[number];
export type LostMoney = (typeof LOST_MONEY_ANSWERS)[number];
export type Sender = (typeof SENDERS)[number];

/** Error codes returned to the page, which translates them into EN/FR. */
export type ErrorCode =
  | "missing_content"
  | "text_too_long"
  | "invalid_scam"
  | "invalid_channel"
  | "invalid_lost_money"
  | "invalid_sender"
  | "invalid_flagged"
  | "image_too_large"
  | "image_type";

export type Result<T> = { ok: true; value: T } | { ok: false; error: ErrorCode };

export interface Fields {
  text: string | null;
  submitter_says_scam: ScamAnswer;
  channel: Channel;
  lost_money: LostMoney | null;
  /** Whether it came from a name (like "OrangeMoney") or a phone number. Never the number itself. */
  sender: Sender | null;
  /** 1 when the person pressed "Send anyway" after a relevance warning. */
  flagged: 0 | 1;
}

/** Raw form values as they come out of FormData (a File for a text field is treated as invalid). */
export interface RawFields {
  text: unknown;
  submitter_says_scam: unknown;
  channel: unknown;
  lost_money: unknown;
  sender?: unknown;
  flagged?: unknown;
  hasImage: boolean;
}

function isOneOf<T extends string>(value: unknown, allowed: readonly T[]): value is T {
  return typeof value === "string" && (allowed as readonly string[]).includes(value);
}

/**
 * Normalise line endings, drop invisible control characters (keeping tab and
 * newline) and trim. Returns null when nothing is left.
 */
export function cleanText(value: unknown): string | null {
  if (typeof value !== "string") return null;
  const cleaned = value
    .replace(/\r\n?/g, "\n")
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "")
    .trim();
  return cleaned === "" ? null : cleaned;
}

/** Length in Unicode code points, so an emoji counts as one character, as in the browser counter. */
export function charCount(text: string): number {
  return [...text].length;
}

export function validateFields(raw: RawFields): Result<Fields> {
  const text = cleanText(raw.text);
  if (text === null && !raw.hasImage) return { ok: false, error: "missing_content" };
  if (text !== null && charCount(text) > MAX_TEXT_CHARS) return { ok: false, error: "text_too_long" };

  if (!isOneOf(raw.submitter_says_scam, SCAM_ANSWERS)) return { ok: false, error: "invalid_scam" };
  if (!isOneOf(raw.channel, CHANNELS)) return { ok: false, error: "invalid_channel" };

  // Optional: missing or empty means "not answered" and is stored as NULL.
  let lostMoney: LostMoney | null = null;
  if (raw.lost_money !== null && raw.lost_money !== undefined && raw.lost_money !== "") {
    if (!isOneOf(raw.lost_money, LOST_MONEY_ANSWERS)) return { ok: false, error: "invalid_lost_money" };
    lostMoney = raw.lost_money;
  }

  // Optional, like lost_money.
  let sender: Sender | null = null;
  if (raw.sender !== null && raw.sender !== undefined && raw.sender !== "") {
    if (!isOneOf(raw.sender, SENDERS)) return { ok: false, error: "invalid_sender" };
    sender = raw.sender;
  }

  // Optional: missing, empty or "0" means not flagged.
  let flagged: 0 | 1 = 0;
  if (raw.flagged === "1") flagged = 1;
  else if (raw.flagged !== null && raw.flagged !== undefined && raw.flagged !== "" && raw.flagged !== "0") {
    return { ok: false, error: "invalid_flagged" };
  }

  return {
    ok: true,
    value: {
      text,
      submitter_says_scam: raw.submitter_says_scam,
      channel: raw.channel,
      lost_money: lostMoney,
      sender,
      flagged,
    },
  };
}

export interface ImageKind {
  ext: "jpg" | "png" | "webp";
  contentType: "image/jpeg" | "image/png" | "image/webp";
}

function startsWith(bytes: Uint8Array, signature: number[], offset = 0): boolean {
  if (bytes.length < offset + signature.length) return false;
  return signature.every((b, i) => bytes[offset + i] === b);
}

/**
 * Identify an image by its first bytes ("magic bytes"), ignoring whatever
 * file name or MIME type the client claimed. Returns null for anything that
 * is not JPEG, PNG or WebP.
 */
export function sniffImage(bytes: Uint8Array): ImageKind | null {
  if (startsWith(bytes, [0xff, 0xd8, 0xff])) return { ext: "jpg", contentType: "image/jpeg" };
  if (startsWith(bytes, [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) {
    return { ext: "png", contentType: "image/png" };
  }
  // WebP is a RIFF container: "RIFF" <4-byte size> "WEBP".
  if (startsWith(bytes, [0x52, 0x49, 0x46, 0x46]) && startsWith(bytes, [0x57, 0x45, 0x42, 0x50], 8)) {
    return { ext: "webp", contentType: "image/webp" };
  }
  return null;
}

export function validateImage(bytes: Uint8Array): Result<ImageKind> {
  if (bytes.byteLength > MAX_IMAGE_BYTES) return { ok: false, error: "image_too_large" };
  const kind = sniffImage(bytes);
  if (!kind) return { ok: false, error: "image_type" };
  return { ok: true, value: kind };
}

/** Today's date as YYYY-MM-DD in Cameroon time. Only the date is ever stored. */
export function submissionDate(now: Date = new Date()): string {
  // en-CA formats dates as YYYY-MM-DD.
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Africa/Douala",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(now);
}
