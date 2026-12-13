// Quick, offline check: does a text look like it is about mobile money or
// money at all? It only triggers a warning, never a block, so it is generous:
// one matching word or pattern is enough.
"use strict";

(function (root) {
  // Lowercase, without accents ("envoyé" -> "envoye"). Whole words only.
  const WORDS = [
    // Operators and services
    "momo", "mtn", "orange", "om", "mobile money", "orange money", "express union", "wave", "yup",
    // English
    "money", "cash", "transfer", "transferred", "send", "sent", "receive", "received", "withdraw",
    "withdrawal", "withdrawn", "deposit", "balance", "account", "pin", "code", "otp", "password",
    "prize", "won", "win", "winner", "bonus", "promo", "promotion", "reward", "lottery", "gift",
    "refund", "mistake", "wrong number", "blocked", "suspended", "agent", "customer service",
    "airtime", "credit", "recharge", "bundle", "payment", "pay", "paid", "fee", "fees", "loan",
    "invest", "investment", "transaction", "wallet", "dial", "bank", "amount", "salary", "job",
    // French
    "argent", "transfert", "transferer", "envoi", "envoye", "envoyer", "recu", "recevoir", "retrait",
    "retirer", "depot", "solde", "compte", "mot de passe", "gagne", "gagnant", "gagner", "cadeau",
    "remboursement", "rembourser", "erreur", "bloque", "suspendu", "paiement", "payer", "paye",
    "frais", "forfait", "montant", "tirage", "felicitations", "banque", "carte", "pret", "numero",
    "service client", "composez", "francs",
    // Pidgin
    "moni", "don send", "don sen", "sen am", "send am", "pay back", "chop", "njangi",
  ];

  const PATTERNS = [
    /\d[\d\s.,]*\s?(f|fcfa|cfa|xaf|frs?|francs?)\b/, // amounts: 5000F, 25 000 FCFA, 1.500 frs
    /\b(fcfa|cfa|xaf)\b/,
    /[*#]\d{2,}/, // short codes: *126#, #150*
    /\b\d{4,}\b/, // amounts, references and phone numbers
  ];

  function normalise(text) {
    return text.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  }

  function escape(s) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  const WORD_RE = new RegExp("(^|[^a-z])(" + WORDS.map(escape).join("|") + ")(?![a-z])");

  /** True when the text mentions money, mobile money or typical scam words. */
  function looksLikeMoneyMessage(text) {
    const t = normalise(text || "");
    return WORD_RE.test(t) || PATTERNS.some((re) => re.test(t));
  }

  root.ScamShieldRelevance = { looksLikeMoneyMessage };
})(typeof window !== "undefined" ? window : globalThis);
