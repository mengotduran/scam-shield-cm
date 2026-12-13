const SITEVERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify";

// Turnstile tokens are at most 2048 characters.
const MAX_TOKEN_LENGTH = 2048;

/**
 * Ask Cloudflare whether a Turnstile token is valid. Tokens are single use and
 * expire after 5 minutes. We deliberately do not send `remoteip`, so the
 * visitor's IP is never passed along by us.
 */
export async function verifyTurnstile(token: unknown, secret: string): Promise<boolean> {
  if (typeof token !== "string" || token === "" || token.length > MAX_TOKEN_LENGTH) return false;

  const body = new FormData();
  body.append("secret", secret);
  body.append("response", token);

  try {
    const res = await fetch(SITEVERIFY_URL, { method: "POST", body });
    if (!res.ok) return false;
    const data = (await res.json()) as { success?: boolean };
    return data.success === true;
  } catch {
    // Network failure: treat as not verified rather than letting the submission through.
    return false;
  }
}
