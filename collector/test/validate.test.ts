import { describe, expect, it } from "vitest";
import {
  MAX_IMAGE_BYTES,
  MAX_TEXT_CHARS,
  cleanText,
  sniffImage,
  submissionDate,
  validateFields,
  validateImage,
  type RawFields,
} from "../src/validate";

/** Build a byte array that starts with `head` and is padded to `size`. */
function bytes(head: number[], size = 64): Uint8Array {
  const out = new Uint8Array(Math.max(size, head.length));
  out.set(head);
  return out;
}
const ascii = (s: string) => [...s].map((c) => c.charCodeAt(0));

const JPEG = [0xff, 0xd8, 0xff, 0xe0];
const PNG = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
const WEBP = [...ascii("RIFF"), 0x24, 0x00, 0x00, 0x00, ...ascii("WEBPVP8 ")];

describe("sniffImage", () => {
  it("accepts JPEG, PNG and WebP by signature", () => {
    expect(sniffImage(bytes(JPEG))).toEqual({ ext: "jpg", contentType: "image/jpeg" });
    expect(sniffImage(bytes(PNG))).toEqual({ ext: "png", contentType: "image/png" });
    expect(sniffImage(bytes(WEBP))).toEqual({ ext: "webp", contentType: "image/webp" });
  });

  it("rejects other formats", () => {
    expect(sniffImage(bytes(ascii("GIF89a")))).toBeNull();
    expect(sniffImage(bytes(ascii("%PDF-1.7")))).toBeNull();
    expect(sniffImage(bytes(ascii("<!DOCTYPE html>")))).toBeNull();
    expect(sniffImage(bytes(ascii("<svg xmlns=")))).toBeNull();
    // A Windows executable renamed to photo.jpg still starts with "MZ".
    expect(sniffImage(bytes([0x4d, 0x5a, 0x90, 0x00]))).toBeNull();
    // RIFF but not WebP (a WAV file).
    expect(sniffImage(bytes([...ascii("RIFF"), 0, 0, 0, 0, ...ascii("WAVE")]))).toBeNull();
  });

  it("rejects empty and truncated input", () => {
    expect(sniffImage(new Uint8Array(0))).toBeNull();
    expect(sniffImage(new Uint8Array([0xff, 0xd8]))).toBeNull();
    expect(sniffImage(new Uint8Array(PNG.slice(0, 7)))).toBeNull();
    expect(sniffImage(new Uint8Array(ascii("RIFF")))).toBeNull();
  });
});

describe("validateImage", () => {
  it("accepts an image at exactly the size limit", () => {
    expect(validateImage(bytes(JPEG, MAX_IMAGE_BYTES))).toMatchObject({ ok: true });
  });

  it("rejects images over 5 MB", () => {
    expect(validateImage(bytes(JPEG, MAX_IMAGE_BYTES + 1))).toEqual({ ok: false, error: "image_too_large" });
  });

  it("rejects unknown types", () => {
    expect(validateImage(bytes(ascii("GIF89a")))).toEqual({ ok: false, error: "image_type" });
  });
});

describe("cleanText", () => {
  it("trims, normalises newlines and strips control characters", () => {
    expect(cleanText("  hello\r\nworld\u0000\u0007 ")).toBe("hello\nworld");
    expect(cleanText("a\tb")).toBe("a\tb");
  });

  it("returns null for empty or non-string input", () => {
    expect(cleanText("   \n ")).toBeNull();
    expect(cleanText(null)).toBeNull();
    expect(cleanText(undefined)).toBeNull();
    expect(cleanText(new Blob(["x"]))).toBeNull();
  });
});

describe("validateFields", () => {
  const base: RawFields = {
    text: "Bonjour, j'ai envoyé 25000 FCFA par erreur sur votre compte",
    submitter_says_scam: "yes",
    channel: "sms",
    lost_money: "",
    hasImage: false,
  };

  it("accepts a valid text submission and stores empty lost_money as null", () => {
    expect(validateFields(base)).toEqual({
      ok: true,
      value: { text: base.text, submitter_says_scam: "yes", channel: "sms", lost_money: null, sender: null, flagged: 0 },
    });
  });

  it("reads the optional flagged field strictly", () => {
    expect(validateFields({ ...base, flagged: "1" })).toMatchObject({ ok: true, value: { flagged: 1 } });
    expect(validateFields({ ...base, flagged: "0" })).toMatchObject({ ok: true, value: { flagged: 0 } });
    expect(validateFields({ ...base, flagged: undefined })).toMatchObject({ ok: true, value: { flagged: 0 } });
    expect(validateFields({ ...base, flagged: "yes" })).toEqual({ ok: false, error: "invalid_flagged" });
  });

  it("accepts the optional sender type and nothing else", () => {
    for (const v of ["name", "phone_number", "unknown"]) {
      expect(validateFields({ ...base, sender: v })).toMatchObject({ ok: true, value: { sender: v } });
    }
    expect(validateFields({ ...base, sender: "" })).toMatchObject({ ok: true, value: { sender: null } });
    // An actual number is never accepted, only the type.
    expect(validateFields({ ...base, sender: "+237670000000" })).toEqual({ ok: false, error: "invalid_sender" });
    expect(validateFields({ ...base, sender: "OrangeMoney" })).toEqual({ ok: false, error: "invalid_sender" });
  });

  it("accepts an image-only submission", () => {
    const r = validateFields({ ...base, text: "  ", hasImage: true });
    expect(r).toMatchObject({ ok: true, value: { text: null } });
  });

  it("requires text or an image", () => {
    expect(validateFields({ ...base, text: "" })).toEqual({ ok: false, error: "missing_content" });
    expect(validateFields({ ...base, text: null })).toEqual({ ok: false, error: "missing_content" });
  });

  it("limits text to 2000 characters, counting emoji as one", () => {
    expect(validateFields({ ...base, text: "a".repeat(MAX_TEXT_CHARS) })).toMatchObject({ ok: true });
    expect(validateFields({ ...base, text: "😀".repeat(MAX_TEXT_CHARS) })).toMatchObject({ ok: true });
    expect(validateFields({ ...base, text: "a".repeat(MAX_TEXT_CHARS + 1) })).toEqual({
      ok: false,
      error: "text_too_long",
    });
  });

  it("only accepts the listed answers", () => {
    expect(validateFields({ ...base, submitter_says_scam: "maybe" })).toEqual({ ok: false, error: "invalid_scam" });
    expect(validateFields({ ...base, submitter_says_scam: undefined })).toEqual({ ok: false, error: "invalid_scam" });
    expect(validateFields({ ...base, channel: "email" })).toEqual({ ok: false, error: "invalid_channel" });
    expect(validateFields({ ...base, channel: "SMS" })).toEqual({ ok: false, error: "invalid_channel" });
    expect(validateFields({ ...base, lost_money: "sometimes" })).toEqual({ ok: false, error: "invalid_lost_money" });
  });

  it("accepts every valid answer", () => {
    for (const s of ["yes", "no", "unsure"]) {
      for (const c of ["sms", "whatsapp", "other"]) {
        for (const l of ["yes", "no", "prefer_not", undefined]) {
          const r = validateFields({ ...base, submitter_says_scam: s, channel: c, lost_money: l });
          expect(r.ok).toBe(true);
        }
      }
    }
  });
});

describe("submissionDate", () => {
  it("formats as YYYY-MM-DD in Cameroon time (UTC+1)", () => {
    expect(submissionDate(new Date("2026-12-13T10:00:00Z"))).toBe("2026-12-13");
    // 23:30 UTC is already the next day in Douala.
    expect(submissionDate(new Date("2026-12-13T23:30:00Z"))).toBe("2026-12-14");
  });
});
