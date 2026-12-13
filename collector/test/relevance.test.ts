import { beforeAll, describe, expect, it } from "vitest";
import { parseRelevance, toBase64 } from "../src/relevance";

describe("parseRelevance", () => {
  const reply = (content: unknown) => ({ choices: [{ message: { content } }] });

  it("reads the model's JSON answer", () => {
    expect(parseRelevance(reply('{"relevant": true}'))).toBe(true);
    expect(parseRelevance(reply('{"relevant":false}'))).toBe(false);
    expect(parseRelevance({ response: { relevant: true } })).toBe(true);
  });

  it("returns null (no warning) for anything unexpected", () => {
    expect(parseRelevance(reply("yes"))).toBeNull();
    expect(parseRelevance(reply('{"relevant": "yes"}'))).toBeNull();
    expect(parseRelevance(reply(null))).toBeNull();
    expect(parseRelevance({})).toBeNull();
    expect(parseRelevance(undefined)).toBeNull();
  });
});

describe("toBase64", () => {
  it("matches Node's encoder, including for large inputs", () => {
    const small = new Uint8Array([0xff, 0xd8, 0xff, 0x00, 0x10]);
    expect(toBase64(small)).toBe(Buffer.from(small).toString("base64"));
    const big = new Uint8Array(200_000).map((_, i) => i % 256);
    expect(toBase64(big)).toBe(Buffer.from(big).toString("base64"));
  });
});

describe("looksLikeMoneyMessage (public/relevance.js)", () => {
  let looks: (text: string) => boolean;
  beforeAll(async () => {
    // @ts-expect-error plain browser script without types
    await import("../public/relevance.js");
    looks = (globalThis as any).ScamShieldRelevance.looksLikeMoneyMessage;
  });

  it("recognises mobile money messages in English, French and Pidgin", () => {
    expect(looks("I sent you 25000 by mistake, please send it back")).toBe(true);
    expect(looks("Félicitations! Vous avez gagné un bonus. Composez *126# pour le recevoir")).toBe(true);
    expect(looks("Transfert de 5 000 FCFA reçu de [NAME]. Nouveau solde: 12 500 FCFA")).toBe(true);
    expect(looks("Massa I don send the moni, check am")).toBe(true);
    expect(looks("Votre compte sera bloqué, envoyez votre code PIN")).toBe(true);
    expect(looks("Dial #150*47# to claim")).toBe(true);
  });

  it("flags text that has nothing to do with money", () => {
    expect(looks("hello how are you")).toBe(false);
    expect(looks("Bonne nuit, on se voit demain à l'école")).toBe(false);
    expect(looks("lol")).toBe(false);
  });

  it("does not match keywords inside other words", () => {
    // "om" must not match "home", "pin" must not match "spinach".
    expect(looks("going home to cook spinach")).toBe(false);
  });
});
