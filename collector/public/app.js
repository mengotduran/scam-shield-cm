// Submission page logic. Plain JS, no build step, no dependencies.
"use strict";

const MAX_CHARS = 2000;
const MAX_SIDE = 1600; // longest side of the re-encoded screenshot, in pixels
const MAX_BYTES = 5 * 1024 * 1024;

const STRINGS = {
  en: {
    title: "Help me fight mobile money scams",
    intro1: "I'm building ScamShield CM, a free tool that detects mobile money scam messages in English, French and Pidgin.",
    intro2: "Paste a suspicious SMS or WhatsApp message you received, or add a screenshot: fake \"wrong transfer\" refunds, fake promos or prizes, requests for your PIN or a code, threats that your account will be blocked. Real transaction messages help too.",
    intro3: "This form is anonymous: we don't ask who you are and we don't store your IP address. Please remove names and phone numbers if you can.",
    noscript: "This form needs JavaScript to be turned on.",
    requiredNote: "Required",
    textLabel: "The message",
    textPlaceholder: "Paste the message here",
    imageLabel: "Screenshot (optional)",
    removeImage: "Remove screenshot",
    oneRequired: "Add the message, a screenshot, or both.",
    desktopHint: "On a computer you can also paste a screenshot (Ctrl+V) or drag it onto this page.",
    scamQ: "Is this message a scam?",
    scamYes: "Yes",
    scamNo: "No, it's a real message",
    scamUnsure: "I'm not sure",
    channelQ: "Where did you receive it?",
    other: "Other",
    senderQ: "Who was it from? (optional)",
    senderName: "A name, like MobileMoney or OrangeMoney",
    senderNumber: "A phone number",
    senderUnknown: "I don't know",
    lostQ: "Did you lose money because of it? (optional)",
    yes: "Yes",
    no: "No",
    preferNot: "Prefer not to say",
    submit: "Send",
    sending: "Sending...",
    sendAnyway: "Send anyway",
    checking: "Checking the screenshot...",
    textWarning: "This doesn't look like a mobile money or money message. If it is, press Send anyway.",
    imageWarning: "This picture doesn't look like a screenshot of a message or a mobile money screen. If it is, press Send anyway.",
    thanksTitle: "Thank you!",
    thanksBody: "Your message was received. It will help protect people from mobile money scams.",
    again: "Submit another message",
    errors: {
      missing_content: "Please paste the message or add a screenshot.",
      text_too_long: "The message is too long. The limit is 2000 characters.",
      invalid_scam: "Please answer: is this message a scam?",
      invalid_channel: "Please say where you received the message.",
      invalid_lost_money: "Please choose an answer about losing money, or leave it empty.",
      invalid_sender: "Please choose who the message was from, or leave it empty.",
      image_too_large: "This screenshot is too large. Please try a smaller one.",
      image_type: "This file can't be used. Please add a JPEG, PNG or WebP screenshot.",
      captcha: "The security check did not pass. Please wait for it to finish and try again.",
      rate_limited: "Too many messages in a short time. Please wait a minute and try again.",
      network: "Could not send. Check your connection and try again.",
      default: "Something went wrong. Please try again.",
    },
  },
  fr: {
    title: "Aidez-moi à combattre les arnaques mobile money",
    intro1: "Je développe ScamShield CM, un outil gratuit qui détecte les messages d'arnaque mobile money en anglais, en français et en pidgin.",
    intro2: "Collez un SMS ou un message WhatsApp suspect que vous avez reçu, ou ajoutez une capture d'écran : faux remboursements de « transfert par erreur », fausses promos ou faux gains, demandes de votre code PIN ou d'un code, menaces de blocage de votre compte. Les vrais messages de transaction aident aussi.",
    intro3: "Ce formulaire est anonyme : nous ne demandons pas qui vous êtes et nous ne conservons pas votre adresse IP. Si possible, retirez les noms et les numéros de téléphone.",
    noscript: "Ce formulaire a besoin de JavaScript pour fonctionner.",
    requiredNote: "Obligatoire",
    textLabel: "Le message",
    textPlaceholder: "Collez le message ici",
    imageLabel: "Capture d'écran (facultatif)",
    removeImage: "Retirer la capture",
    oneRequired: "Ajoutez le message, une capture d'écran, ou les deux.",
    desktopHint: "Sur ordinateur, vous pouvez aussi coller une capture (Ctrl+V) ou la glisser sur cette page.",
    scamQ: "Ce message est-il une arnaque ?",
    scamYes: "Oui",
    scamNo: "Non, c'est un vrai message",
    scamUnsure: "Je ne sais pas",
    channelQ: "Où l'avez-vous reçu ?",
    other: "Autre",
    senderQ: "Qui l'a envoyé ? (facultatif)",
    senderName: "Un nom, comme MobileMoney ou OrangeMoney",
    senderNumber: "Un numéro de téléphone",
    senderUnknown: "Je ne sais pas",
    lostQ: "Avez-vous perdu de l'argent à cause de ce message ? (facultatif)",
    yes: "Oui",
    no: "Non",
    preferNot: "Je préfère ne pas répondre",
    submit: "Envoyer",
    sending: "Envoi en cours...",
    sendAnyway: "Envoyer quand même",
    checking: "Vérification de la capture...",
    textWarning: "Ce message ne semble pas concerner le mobile money ou l'argent. Si c'est bien le cas, appuyez sur Envoyer quand même.",
    imageWarning: "Cette image ne ressemble pas à une capture d'un message ou d'un écran mobile money. Si c'en est une, appuyez sur Envoyer quand même.",
    thanksTitle: "Merci !",
    thanksBody: "Votre message a bien été reçu. Il aidera à protéger les gens contre les arnaques mobile money.",
    again: "Envoyer un autre message",
    errors: {
      missing_content: "Collez le message ou ajoutez une capture d'écran.",
      text_too_long: "Le message est trop long. La limite est de 2000 caractères.",
      invalid_scam: "Merci de répondre : ce message est-il une arnaque ?",
      invalid_channel: "Merci d'indiquer où vous avez reçu le message.",
      invalid_lost_money: "Choisissez une réponse sur la perte d'argent, ou laissez vide.",
      invalid_sender: "Choisissez qui a envoyé le message, ou laissez vide.",
      image_too_large: "Cette capture est trop lourde. Essayez une image plus petite.",
      image_type: "Ce fichier n'est pas utilisable. Ajoutez une capture JPEG, PNG ou WebP.",
      captcha: "La vérification de sécurité a échoué. Attendez qu'elle se termine et réessayez.",
      rate_limited: "Trop de messages en peu de temps. Attendez une minute et réessayez.",
      network: "Envoi impossible. Vérifiez votre connexion et réessayez.",
      default: "Une erreur est survenue. Merci de réessayer.",
    },
  },
};

const $ = (id) => document.getElementById(id);

let lang = pickLanguage();
let cleanImage = null; // re-encoded JPEG Blob, or null
let previewUrl = null;
let lastError = null; // error code currently shown, so it can be re-translated
let widgetId = null;
let imageRelevant = null; // AI answer for the current screenshot: true, false, or null (unknown)
let imageCheck = null; // pending check for the current screenshot
let warned = false; // warnings were shown; the next press of the button sends anyway

// ?lang=fr or ?lang=en wins (handy for sharing links), then the browser language.
function pickLanguage() {
  const param = new URLSearchParams(location.search).get("lang");
  if (param === "fr" || param === "en") return param;
  return (navigator.language || "en").toLowerCase().startsWith("fr") ? "fr" : "en";
}

function applyLanguage() {
  const t = STRINGS[lang];
  document.documentElement.lang = lang;
  document.title = t.title;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t[el.dataset.i18n];
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    el.placeholder = t[el.dataset.i18nPlaceholder];
  });
  document.querySelectorAll(".lang button").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.lang === lang));
  });
  if (lastError) showError(lastError);
  renderTurnstile(); // the widget has its own text, so redraw it in the new language
}

// Where each error is shown: right below the part of the form it is about,
// so people on a phone see it without hunting. Anything else goes above Send.
const ERROR_PLACES = {
  missing_content: "oneRequired",
  image_type: "oneRequired",
  image_too_large: "oneRequired",
  text_too_long: "counter",
  invalid_scam: "scamField",
  invalid_channel: "channelField",
  invalid_lost_money: "lostField",
  invalid_sender: "senderField",
};

function showError(code) {
  lastError = code;
  const errors = STRINGS[lang].errors;
  const el = $("error");
  const wasHidden = el.hidden;
  el.textContent = errors[code] || errors.default;
  const anchor = $(ERROR_PLACES[code] || "turnstile");
  // In a fieldset, add it as the last line inside; otherwise right after the anchor.
  if (anchor.tagName === "FIELDSET") anchor.appendChild(el);
  else anchor.after(el);
  el.hidden = false;
  // Not when only re-translating an error that's already on screen.
  if (wasHidden) el.scrollIntoView({ behavior: "smooth", block: "center" });
}

function clearError() {
  lastError = null;
  $("error").hidden = true;
}

// Counted in Unicode characters (an emoji is one), matching the server.
function charCount(s) {
  return [...s].length;
}

function updateCounter() {
  const n = charCount($("text").value.trim());
  $("count").textContent = n;
  $("count").parentElement.classList.toggle("over", n > MAX_CHARS);
}

// ---- Turnstile -------------------------------------------------------------

// Called by the Turnstile script once it has loaded (see ?onload= in index.html).
window.onTurnstileLoad = renderTurnstile;

function renderTurnstile() {
  if (!window.turnstile) return;
  if (widgetId !== null) window.turnstile.remove(widgetId);
  widgetId = window.turnstile.render("#turnstile", {
    sitekey: document.querySelector('meta[name="turnstile-sitekey"]').content,
    language: lang,
    // We add the token to the request ourselves.
    "response-field": false,
  });
}

function turnstileToken() {
  return window.turnstile && widgetId !== null ? window.turnstile.getResponse(widgetId) || "" : "";
}

function resetTurnstile() {
  // Tokens are single use, so get a fresh one after every attempt.
  if (window.turnstile && widgetId !== null) window.turnstile.reset(widgetId);
}

// ---- Screenshot cleaning ---------------------------------------------------

function decodeWithImg(file) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const url = URL.createObjectURL(file);
    img.onload = () => { URL.revokeObjectURL(url); resolve(img); };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("decode")); };
    img.src = url;
  });
}

// An <img> works in every browser, applies the photo's EXIF rotation, and on
// iPhone also opens HEIC photos. createImageBitmap is only a fallback, and is
// called without options: older iOS throws on imageOrientation: "from-image".
async function decode(file) {
  try {
    return await decodeWithImg(file);
  } catch {
    if ("createImageBitmap" in window) return createImageBitmap(file);
    throw new Error("decode");
  }
}

/**
 * Redraw the picture on a canvas and export a fresh JPEG. The new file only
 * contains pixels: EXIF data such as GPS location, phone model and the time
 * the photo was taken is dropped. Large images are scaled down to MAX_SIDE.
 */
async function cleanScreenshot(file) {
  const source = await decode(file);
  const w = source.naturalWidth || source.width;
  const h = source.naturalHeight || source.height;
  if (!w || !h) throw new Error("decode");
  const scale = Math.min(1, MAX_SIDE / Math.max(w, h));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(w * scale));
  canvas.height = Math.max(1, Math.round(h * scale));
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#fff"; // JPEG has no transparency
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(source, 0, 0, canvas.width, canvas.height);
  if (source.close) source.close();

  for (const quality of [0.85, 0.7, 0.5]) {
    const blob = await new Promise((r) => canvas.toBlob(r, "image/jpeg", quality));
    if (!blob) throw new Error("decode"); // the browser could not encode this image
    if (blob.size <= MAX_BYTES) return blob;
  }
  throw new Error("too_large");
}

// Every way of adding a screenshot (file picker, paste, drag and drop) ends
// here, so they all get the same cleaning.
async function useImageFile(file) {
  clearError();
  setImage(null);
  if (!file) return;
  try {
    setImage(await cleanScreenshot(file));
  } catch (e) {
    $("image").value = "";
    showError(e.message === "too_large" ? "image_too_large" : "image_type");
  }
}

function firstImage(files) {
  return [...(files || [])].find((f) => f.type.startsWith("image/")) || null;
}

// Paste a screenshot from the clipboard anywhere on the page (Ctrl+V).
// Pasting plain text into the message box still works as normal.
function onPaste(event) {
  if ($("form").hidden) return;
  const file = firstImage(event.clipboardData && event.clipboardData.files);
  if (!file) return;
  $("image").value = "";
  useImageFile(file);
}

// Drag and drop an image file anywhere on the page. Without preventDefault
// the browser would leave our page and open the dropped file instead.
function isFileDrag(event) {
  return event.dataTransfer && [...event.dataTransfer.types].includes("Files");
}

function onDragOver(event) {
  if (!isFileDrag(event)) return;
  event.preventDefault();
  event.dataTransfer.dropEffect = $("form").hidden ? "none" : "copy";
  $("imageField").classList.add("dragging");
}

function onDragEnd() {
  $("imageField").classList.remove("dragging");
}

function onDrop(event) {
  if (!isFileDrag(event)) return;
  event.preventDefault();
  onDragEnd();
  if ($("form").hidden) return;
  const files = event.dataTransfer.files;
  if (!files.length) return;
  $("image").value = "";
  // A non-image file goes through anyway, so the person gets the "can't be used" message.
  useImageFile(firstImage(files) || files[0]);
}

function setImage(blob) {
  cleanImage = blob;
  imageRelevant = null;
  imageCheck = blob ? checkImage(blob) : null;
  hideWarning("imageWarning");
  if (blob) clearMissing("textField", "imageField");
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = blob ? URL.createObjectURL(blob) : null;
  $("previewImg").src = previewUrl || "";
  $("preview").hidden = !blob;
}

// ---- Relevance warnings ----------------------------------------------------
// Warn (never block) when a message or screenshot doesn't look like it is
// about mobile money. Text is checked here with keywords (relevance.js);
// screenshots are checked by the server with Workers AI as soon as they are
// added, so the answer is usually ready by the time the person presses Send.

async function checkImage(blob) {
  const body = new FormData();
  body.append("image", blob, "screenshot.jpg");
  let relevant = null;
  try {
    const res = await fetch("/api/check-image", { method: "POST", body });
    const data = await res.json();
    if (data.ok && typeof data.relevant === "boolean") relevant = data.relevant;
  } catch {
    // Offline or server problem: no warning.
  }
  // Ignore the answer if the person has replaced or removed the screenshot meanwhile.
  if (cleanImage === blob) {
    imageRelevant = relevant;
    if (relevant === false) showWarning("imageWarning");
  }
  return relevant;
}

function showWarning(id) {
  const el = $(id);
  el.dataset.i18n = id; // so a language switch re-translates it
  el.textContent = STRINGS[lang][id];
  el.hidden = false;
}

function hideWarning(id) {
  $(id).hidden = true;
  resetWarned();
}

function resetWarned() {
  warned = false;
  setButtonLabel("submit");
}

function setButtonLabel(key) {
  const button = $("submit");
  button.dataset.i18n = key;
  button.textContent = STRINGS[lang][key];
}

/** Wait for the screenshot check, but never longer than a few seconds. */
function waitForImageCheck() {
  if (!imageCheck) return Promise.resolve();
  return Promise.race([imageCheck, new Promise((r) => setTimeout(r, 8000))]);
}

/** Show any warnings. Returns true when the person should look before sending. */
async function relevanceWarnings(text) {
  if (cleanImage && imageRelevant === null && imageCheck) {
    setButtonLabel("checking");
    $("submit").disabled = true;
    await waitForImageCheck();
    $("submit").disabled = false;
    setButtonLabel("submit");
  }
  const textLooksOff = Boolean(text) && !window.ScamShieldRelevance.looksLikeMoneyMessage(text);
  // A short caption next to a good screenshot ("see this") is fine.
  const warnText = textLooksOff && imageRelevant !== true;
  const warnImage = Boolean(cleanImage) && imageRelevant === false;

  if (warnText) showWarning("textWarning");
  if (warnImage) showWarning("imageWarning");
  return warnText || warnImage;
}

// ---- Submit ----------------------------------------------------------------

function checked(name) {
  const el = document.querySelector(`input[name="${name}"]:checked`);
  return el ? el.value : "";
}

// Same rules as the server, so nothing is sent until the required answers are
// there. Every missing required part is highlighted; the message names the first.
function localCheck(text) {
  const problems = [];
  const missingContent = !text && !cleanImage;
  if (missingContent) problems.push("missing_content");
  if (charCount(text) > MAX_CHARS) problems.push("text_too_long");
  const missingScam = !checked("submitter_says_scam");
  if (missingScam) problems.push("invalid_scam");
  const missingChannel = !checked("channel");
  if (missingChannel) problems.push("invalid_channel");

  $("textField").classList.toggle("missing", missingContent);
  $("imageField").classList.toggle("missing", missingContent);
  $("scamField").classList.toggle("missing", missingScam);
  $("channelField").classList.toggle("missing", missingChannel);
  return problems[0] || null;
}

// Remove the red highlight as soon as the person fixes that part.
function clearMissing(...ids) {
  ids.forEach((id) => $(id).classList.remove("missing"));
}

async function onSubmit(event) {
  event.preventDefault();
  clearError();
  const text = $("text").value.trim();
  const problem = localCheck(text);
  if (problem) return showError(problem);

  // First press: if something looks off, show the warning and turn the button
  // into "Send anyway". The second press sends it, marked as flagged.
  if (!warned && (await relevanceWarnings(text))) {
    warned = true;
    setButtonLabel("sendAnyway");
    const first = [$("textWarning"), $("imageWarning")].find((el) => !el.hidden);
    first.scrollIntoView({ behavior: "smooth", block: "center" });
    return;
  }
  const flagged = warned;

  // Built by hand so the original (uncleaned) file input is never included.
  const body = new FormData();
  body.append("text", text);
  if (cleanImage) body.append("image", cleanImage, "screenshot.jpg");
  body.append("submitter_says_scam", checked("submitter_says_scam"));
  body.append("channel", checked("channel"));
  body.append("lost_money", checked("lost_money"));
  body.append("sender", checked("sender"));
  body.append("flagged", flagged ? "1" : "0");
  body.append("cf-turnstile-response", turnstileToken());

  const button = $("submit");
  button.disabled = true;
  button.textContent = STRINGS[lang].sending;
  try {
    const res = await fetch("/api/submit", { method: "POST", body });
    const data = await res.json().catch(() => ({}));
    if (res.ok && data.ok) {
      resetWarned();
      $("form").hidden = true;
      $("thanks").hidden = false;
      $("thanks").focus();
      window.scrollTo(0, 0);
    } else {
      showError(data.error || "default");
    }
  } catch {
    showError("network");
  } finally {
    button.disabled = false;
    button.textContent = STRINGS[lang][button.dataset.i18n];
    resetTurnstile();
  }
}

function startOver() {
  $("form").reset();
  document.querySelectorAll(".missing").forEach((el) => el.classList.remove("missing"));
  setImage(null);
  hideWarning("textWarning");
  updateCounter();
  clearError();
  $("thanks").hidden = true;
  $("form").hidden = false;
  $("text").focus();
}

// ---- Wire up ---------------------------------------------------------------

document.querySelectorAll(".lang button").forEach((b) => {
  b.addEventListener("click", () => {
    if (b.dataset.lang === lang) return;
    lang = b.dataset.lang;
    applyLanguage();
  });
});
$("text").addEventListener("input", () => {
  updateCounter();
  if (!$("textWarning").hidden) hideWarning("textWarning");
  if ($("text").value.trim()) clearMissing("textField", "imageField");
});
$("scamField").addEventListener("change", () => clearMissing("scamField"));
$("channelField").addEventListener("change", () => clearMissing("channelField"));
$("image").addEventListener("change", () => useImageFile($("image").files[0]));
document.addEventListener("paste", onPaste);
document.addEventListener("dragover", onDragOver);
document.addEventListener("dragleave", (e) => {
  // Only when the pointer leaves the window, not when it moves between elements.
  if (!e.relatedTarget) onDragEnd();
});
document.addEventListener("drop", onDrop);
$("removeImage").addEventListener("click", () => {
  $("image").value = "";
  setImage(null);
});
$("form").addEventListener("submit", onSubmit);
$("again").addEventListener("click", startOver);

applyLanguage();
