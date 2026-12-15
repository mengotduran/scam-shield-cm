import { classifyImage } from "./relevance";
import { verifyTurnstile } from "./turnstile";
import { MAX_IMAGE_BYTES, submissionDate, validateFields, validateImage, type ImageKind } from "./validate";

export interface Env {
  AI: Ai;
  ASSETS: Fetcher;
  DB: D1Database;
  IMAGES: R2Bucket;
  SUBMIT_LIMITER: RateLimit;
  CHECK_LIMITER: RateLimit;
  TURNSTILE_SITE_KEY: string;
  TURNSTILE_SECRET_KEY: string;
  RATE_LIMIT_SALT: string;
}

// The image limit plus generous room for the text fields and multipart framing.
const MAX_BODY_BYTES = MAX_IMAGE_BYTES + 512 * 1024;

// Applied to the HTML page. Turnstile is the only third-party origin allowed.
const PAGE_HEADERS: Record<string, string> = {
  "Content-Security-Policy": [
    "default-src 'self'",
    "script-src 'self' https://challenges.cloudflare.com",
    "frame-src https://challenges.cloudflare.com",
    "connect-src 'self'",
    "img-src 'self' blob:",
    "style-src 'self' 'unsafe-inline'",
    "base-uri 'none'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; "),
  "Referrer-Policy": "no-referrer",
  "X-Content-Type-Options": "nosniff",
};

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });
}

const fail = (error: string, status = 400) => json({ ok: false, error }, status);

/**
 * Rate limit key derived from the client IP without keeping the IP: an HMAC
 * with a secret salt and today's date. The IP only exists in memory for this
 * call; the key can't be reversed, and changes every day so it can't be
 * linked across days. Nothing here is stored or logged.
 */
async function rateLimitKey(request: Request, salt: string): Promise<string> {
  const ip = request.headers.get("cf-connecting-ip") ?? "unknown";
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey("raw", enc.encode(salt), { name: "HMAC", hash: "SHA-256" }, false, [
    "sign",
  ]);
  const mac = await crypto.subtle.sign("HMAC", key, enc.encode(`${ip}|${submissionDate()}`));
  return [...new Uint8Array(mac)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function handleSubmit(request: Request, env: Env): Promise<Response> {
  // Fail closed if the Worker was deployed without its secrets.
  if (!env.TURNSTILE_SECRET_KEY || !env.RATE_LIMIT_SALT) return fail("server_error", 500);

  // Check the declared size before reading the body.
  const length = Number(request.headers.get("content-length"));
  if (!length) return fail("bad_request", 411);
  if (length > MAX_BODY_BYTES) return fail("image_too_large", 413);

  const { success } = await env.SUBMIT_LIMITER.limit({ key: await rateLimitKey(request, env.RATE_LIMIT_SALT) });
  if (!success) return fail("rate_limited", 429);

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return fail("bad_request");
  }

  if (!(await verifyTurnstile(form.get("cf-turnstile-response"), env.TURNSTILE_SECRET_KEY))) {
    return fail("captcha", 403);
  }

  // A text value (or nothing) in the image field means "no image".
  const imageEntry = form.get("image");
  const imageFile = imageEntry instanceof File && imageEntry.size > 0 ? imageEntry : null;

  const fields = validateFields({
    text: form.get("text"),
    submitter_says_scam: form.get("submitter_says_scam"),
    channel: form.get("channel"),
    lost_money: form.get("lost_money"),
    sender: form.get("sender"),
    flagged: form.get("flagged"),
    hasImage: imageFile !== null,
  });
  if (!fields.ok) return fail(fields.error);

  let image: { bytes: Uint8Array; kind: ImageKind } | null = null;
  if (imageFile) {
    // Check the size before buffering, then the real type from the bytes.
    if (imageFile.size > MAX_IMAGE_BYTES) return fail("image_too_large", 413);
    const bytes = new Uint8Array(await imageFile.arrayBuffer());
    const checked = validateImage(bytes);
    if (!checked.ok) return fail(checked.error);
    image = { bytes, kind: checked.value };
  }

  const id = crypto.randomUUID();
  const imageKey = image ? `${id}.${image.kind.ext}` : null;

  if (image && imageKey) {
    // Only the content type is set; the client's file name is never kept.
    await env.IMAGES.put(imageKey, image.bytes, { httpMetadata: { contentType: image.kind.contentType } });
  }

  const { text, submitter_says_scam, channel, lost_money, sender, flagged } = fields.value;
  try {
    await env.DB.prepare(
      `INSERT INTO submissions (id, created_date, text, image_key, submitter_says_scam, channel, lost_money, sender, flagged)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`,
    )
      .bind(id, submissionDate(), text, imageKey, submitter_says_scam, channel, lost_money, sender, flagged)
      .run();
  } catch {
    // Don't leave an orphaned screenshot behind.
    if (imageKey) await env.IMAGES.delete(imageKey);
    return fail("server_error", 500);
  }

  return json({ ok: true });
}

/**
 * Check whether a screenshot looks like a message or mobile money screen, so
 * the page can warn before sending. The image is only held in memory for the
 * AI call: nothing is stored or logged. No Turnstile here (its tokens are
 * single use and needed for the real submission); the rate limit guards the
 * AI quota instead, and if the quota runs out the answer is just "unknown".
 */
async function handleCheckImage(request: Request, env: Env): Promise<Response> {
  const length = Number(request.headers.get("content-length"));
  if (!length) return fail("bad_request", 411);
  if (length > MAX_BODY_BYTES) return fail("image_too_large", 413);
  if (!env.RATE_LIMIT_SALT) return fail("server_error", 500);

  const { success } = await env.CHECK_LIMITER.limit({ key: await rateLimitKey(request, env.RATE_LIMIT_SALT) });
  if (!success) return json({ ok: true, relevant: null });

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return fail("bad_request");
  }
  const file = form.get("image");
  if (!(file instanceof File) || file.size === 0) return fail("missing_content");
  if (file.size > MAX_IMAGE_BYTES) return fail("image_too_large", 413);

  const bytes = new Uint8Array(await file.arrayBuffer());
  const checked = validateImage(bytes);
  if (!checked.ok) return fail(checked.error);

  return json({ ok: true, relevant: await classifyImage(env.AI, bytes, checked.value.contentType) });
}

/** Serve the page with the Turnstile site key filled in and strict security headers. */
async function servePage(request: Request, env: Env): Promise<Response> {
  const asset = await env.ASSETS.fetch(request);
  if (!asset.headers.get("content-type")?.includes("text/html")) return asset;

  const rewritten = new HTMLRewriter()
    .on('meta[name="turnstile-sitekey"]', {
      element(el) {
        el.setAttribute("content", env.TURNSTILE_SITE_KEY);
      },
    })
    .transform(asset);

  const response = new Response(rewritten.body, rewritten);
  for (const [name, value] of Object.entries(PAGE_HEADERS)) response.headers.set(name, value);
  return response;
}

export default {
  async fetch(request, env): Promise<Response> {
    const { pathname } = new URL(request.url);

    if (pathname === "/api/submit") {
      if (request.method !== "POST") return fail("method_not_allowed", 405);
      return handleSubmit(request, env);
    }
    if (pathname === "/api/check-image") {
      if (request.method !== "POST") return fail("method_not_allowed", 405);
      return handleCheckImage(request, env);
    }
    if (pathname.startsWith("/api/")) return fail("not_found", 404);

    return servePage(request, env);
  },
} satisfies ExportedHandler<Env>;
