// Sahte yapay zeka API'leri (Playwright route): Anthropic (api.anthropic.com) ve Google Gemini
// (generativelanguage.googleapis.com). Bu makinede gerçek anahtar yok; uçtan uca akış bununla doğrulanır.
// Her istek kaydedilir (URL, başlıklar, gövde) ki uygulamanın gönderdiği parametreler denetlenebilsin. Ayrıca her
// analiz isteği sağlayıcıdan bağımsız biçimde durum.analizler'e yazılır: { saglayici, sistem, kullanici, sema, zaman }.
//
// durum.mod: "ok" | "401" (Anthropic) / "anahtar" (Gemini 400 API_KEY_INVALID) | "refusal" (Anthropic) / "safety" (Gemini)
// durum.kota429: Gemini generateContent'te sıradaki bu kadar isteğe 429 (RetryInfo retryDelay = durum.retryDelay, "2s")
// durum.gunluk429: true ise 429 günlük kota (PerDay) olarak döner
// durum.yogunModeller: bu modellere generateContent 503 UNAVAILABLE ("high demand") döner (gerçek kullanımdaki durum)
// Bağlantı testindeki küçük generateContent (şemasız) analiz sayılmaz; "tamam" döner.
import fs from "node:fs";
import path from "node:path";
import { PROJ } from "./ortam.mjs";

const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "GET, POST, OPTIONS",
  "access-control-allow-headers": "*",
};
/** Sahte Gemini model listesi (generateContent destekleyen ve desteklemeyenler karışık). Öneri en yeni flash-lite
    "gemini-3.5-flash-lite"; yedek sırası: 3.5-flash-lite, flash-lite-latest, 3.8-flash, 3.6-flash (pro/preview/tts hariç). */
export const SAHTE_GEMINI_MODELLER = [
  { name: "models/gemini-3.5-flash-lite", displayName: "Gemini 3.5 Flash-Lite", supportedGenerationMethods: ["generateContent", "countTokens"] },
  { name: "models/gemini-3.8-flash", displayName: "Gemini 3.8 Flash", supportedGenerationMethods: ["generateContent", "countTokens"] },
  { name: "models/gemini-3.8-flash-preview-tts", displayName: "Gemini 3.8 Flash TTS", supportedGenerationMethods: ["generateContent"] },
  { name: "models/gemini-3.6-flash", displayName: "Gemini 3.6 Flash", supportedGenerationMethods: ["generateContent"] },
  { name: "models/gemini-4-hydrogen", displayName: "Gemini 4 Hydrogen", supportedGenerationMethods: ["generateContent"] },
  { name: "models/gemini-flash-lite-latest", displayName: "Gemini Flash-Lite Latest", supportedGenerationMethods: ["generateContent"] },
  { name: "models/gemini-3.9-pro", displayName: "Gemini 3.9 Pro", supportedGenerationMethods: ["generateContent"] },
  { name: "models/gemini-3.9-flash-preview", displayName: "Gemini 3.9 Flash Preview", supportedGenerationMethods: ["generateContent"] },
  { name: "models/gemini-embedding-2", displayName: "Gemini Embedding", supportedGenerationMethods: ["embedContent"] },
];
/** Test setindeki metin → beklenen etiket (ölçüm testinde sahte yanıt etiketle aynı döner; biri bilerek yanlış). */
function testEtiketleri() {
  const map = new Map();
  const dir = path.join(PROJ, "veri", "test-seti");
  if (!fs.existsSync(dir)) return map;
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".json"))) {
    const t = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
    for (const o of t.ornekler || []) map.set(o.metin.trim(), o.beklenen);
  }
  return map;
}
/** Sağlayıcıdan bağımsız sahte analiz sonucu (sözleşme §4, bilinmeyen_konu dahil). sistem: modele giden sistem istemi
    (cevaplardan öğrenme testi: katalogda "Fıstıklı pasta" varsa fiyatı cevaba yazılır, yoksa bilinmeyen konu döner). */
function sahteSonuc(metin, sema, etiketler, durumIc, sistem = "") {
  const alanlar = Object.keys(sema.properties.bilgiler.properties);
  const kodlar = sema.properties.tur.enum;
  const bilgiler = Object.fromEntries(alanlar.map((a) => [a, null]));
  const etiket = etiketler.get(metin);
  if (etiket) {
    // Ölçüm testi: etiketin aynısı; ilk örnekte tür bilerek yanlış (doğruluk %100 çıkmasın, karşılaştırma görünsün)
    Object.assign(bilgiler, etiket.bilgiler);
    let tur = etiket.tur;
    if (!durumIc.yanlisVerildi) {
      durumIc.yanlisVerildi = true;
      tur = kodlar.find((k) => k !== etiket.tur);
    }
    return { tur, ozet: metin.split(/\s+/).slice(0, 8).join(" "), bilgiler, eksik_bilgiler: etiket.eksik_bilgiler || [], aciliyet: "orta", cevap_onerisi: "Merhaba, mesajınız için teşekkürler.", bilinmeyen_konu: null };
  }
  if (/fıstıklı/i.test(metin)) {
    // Katalogda olmayan ürünün fiyatı: profilde yoksa bilinmeyen konu, öğrenildikten sonra katalogdaki fiyatla cevap
    bilgiler.urun = "Fıstıklı pasta";
    const fiyat = (String(sistem).match(/^- Fıstıklı pasta \| Fiyat: ([^|\n]+)/im) || [])[1]?.trim();
    const tur = kodlar.includes("soru") ? "soru" : kodlar[0];
    if (fiyat)
      return { tur, ozet: "Fıstıklı pasta fiyatı sorusu", bilgiler, eksik_bilgiler: [], aciliyet: "dusuk", cevap_onerisi: `Merhaba! Fıstıklı pastamızın fiyatı ${fiyat}. Sipariş vermek isterseniz tarih ve saati yazmanız yeterli.\nTarçın Sokak Pastanesi`, bilinmeyen_konu: null };
    return { tur, ozet: "Fıstıklı pasta fiyatı sorusu", bilgiler, eksik_bilgiler: [], aciliyet: "dusuk", cevap_onerisi: "Merhaba! Fıstıklı pasta fiyatını kontrol edip size en kısa sürede dönüş yapacağız.\nTarçın Sokak Pastanesi", bilinmeyen_konu: "Fıstıklı pasta fiyatı" };
  }
  if (/pasta/i.test(metin)) {
    Object.assign(bilgiler, { urun: "çikolatalı yaş pasta", adet: 1, tarih: "2026-12-05", saat: null });
    if ("kisi_sayisi" in bilgiler) bilgiler.kisi_sayisi = 15;
    if ("pasta_yazisi" in bilgiler) bilgiler.pasta_yazisi = "İyi ki doğdun Ece";
    return {
      tur: "siparis",
      ozet: "Cumartesi 15 kişilik çikolatalı pasta, yazılı",
      bilgiler,
      eksik_bilgiler: ["saat"],
      aciliyet: "orta",
      cevap_onerisi: "Merhaba! Cumartesi için 15 kişilik Çikolatalı Yaş Pasta'nızı \"İyi ki doğdun Ece\" yazısıyla hazırlayabiliriz. Pastayı saat kaçta teslim almak istersiniz?\nTarçın Sokak Pastanesi",
      bilinmeyen_konu: null,
    };
  }
  return { tur: kodlar.includes("soru") ? "soru" : kodlar[0], ozet: "Genel soru", bilgiler, eksik_bilgiler: [], aciliyet: "dusuk", cevap_onerisi: "Merhaba, kontrol edip size dönüş yapacağız.", bilinmeyen_konu: null };
}
const yeniMesaj = (icerik) => (String(icerik).match(/<yeni_mesaj>\n([\s\S]*?)\n<\/yeni_mesaj>/) || [])[1]?.trim() || "";

export async function sahteApiKur(ctx, durum = { mod: "ok", gecikmeMs: 600 }) {
  const etiketler = testEtiketleri();
  durum.istekler = [];
  durum.analizler = [];
  durum.kota429 ||= 0;
  durum.yogunModeller ||= [];
  const ic = { yanlisVerildi: false };
  const yanit = (route, status, obj, ek = {}) => route.fulfill({ status, headers: { ...CORS, "content-type": "application/json", ...ek }, body: JSON.stringify(obj) });

  /* ---------- Anthropic ---------- */
  await ctx.route("https://api.anthropic.com/**", async (route) => {
    const req = route.request();
    if (req.method() === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
    const url = new URL(req.url());
    const govde = req.postData() ? JSON.parse(req.postData()) : null;
    durum.istekler.push({ saglayici: "anthropic", url: req.url(), yol: url.pathname + url.search, yontem: req.method(), basliklar: req.headers(), govde, zaman: Date.now() });
    await new Promise((r) => setTimeout(r, durum.gecikmeMs || 0));
    const json = (status, obj) => yanit(route, status, obj, { "request-id": "req_sahte" });
    if (durum.mod === "401") return json(401, { type: "error", error: { type: "authentication_error", message: "invalid x-api-key" } });
    if (url.pathname.startsWith("/v1/models/")) {
      const id = decodeURIComponent(url.pathname.split("/").pop());
      return json(200, { type: "model", id, display_name: "Claude Opus 5.5 (sahte)", created_at: "2026-10-01T00:00:00Z" });
    }
    if (url.pathname !== "/v1/messages") return json(404, { type: "error", error: { type: "not_found_error", message: "yok" } });
    const kullanici = govde.messages.at(-1).content;
    const sema = govde.output_config.format.schema;
    durum.analizler.push({ saglayici: "anthropic", sistem: govde.system?.[0]?.text || "", kullanici, sema, zaman: Date.now() });
    const ilk = durum.istekler.filter((x) => x.saglayici === "anthropic" && x.yol === "/v1/messages").length === 1;
    const usage = { input_tokens: 412, cache_creation_input_tokens: ilk ? 1650 : 0, cache_read_input_tokens: ilk ? 0 : 1650, output_tokens: 238 };
    if (durum.mod === "refusal")
      return json(200, { id: "msg_sahte", type: "message", role: "assistant", model: govde.model, content: [], stop_reason: "refusal", stop_details: { type: "refusal", category: "cyber", explanation: null }, stop_sequence: null, usage });
    const sonuc = sahteSonuc(yeniMesaj(kullanici), sema, etiketler, ic, durum.analizler.at(-1).sistem);
    return json(200, {
      id: "msg_sahte_" + durum.istekler.length,
      type: "message",
      role: "assistant",
      model: govde.model,
      content: [
        { type: "thinking", thinking: "", signature: "sahte-imza" },
        { type: "text", text: JSON.stringify(sonuc) },
      ],
      stop_reason: "end_turn",
      stop_details: null,
      stop_sequence: null,
      usage,
    });
  });

  /* ---------- Google Gemini ---------- */
  await ctx.route("https://generativelanguage.googleapis.com/**", async (route) => {
    const req = route.request();
    if (req.method() === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
    const url = new URL(req.url());
    const govde = req.postData() ? JSON.parse(req.postData()) : null;
    durum.istekler.push({ saglayici: "gemini", url: req.url(), yol: url.pathname + url.search, yontem: req.method(), basliklar: req.headers(), govde, zaman: Date.now() });
    await new Promise((r) => setTimeout(r, durum.gecikmeMs || 0));
    const hata = (status, durumAdi, mesaj, details = []) => yanit(route, status, { error: { code: status, message: mesaj, status: durumAdi, details } });
    if (durum.mod === "anahtar" || !req.headers()["x-goog-api-key"])
      return hata(400, "INVALID_ARGUMENT", "API key not valid. Please pass a valid API key.", [{ "@type": "type.googleapis.com/google.rpc.ErrorInfo", reason: "API_KEY_INVALID", domain: "googleapis.com" }]);
    if (req.method() === "GET" && url.pathname === "/v1beta/models") return yanit(route, 200, { models: SAHTE_GEMINI_MODELLER });
    const m = url.pathname.match(/^\/v1beta\/models\/([^/:]+):generateContent$/);
    if (!m) return hata(404, "NOT_FOUND", "Not found");
    const model = decodeURIComponent(m[1]);
    if (!SAHTE_GEMINI_MODELLER.some((x) => x.name === "models/" + model)) return hata(404, "NOT_FOUND", `models/${model} is not found for API version v1beta`);
    if ((durum.yogunModeller || []).includes(model)) {
      (durum.yogunIstekler ||= []).push({ model, zaman: Date.now() });
      return hata(503, "UNAVAILABLE", "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.");
    }
    const kullanici = govde.contents.at(-1).parts.map((p) => p.text).join("");
    const sema = govde.generationConfig?.responseJsonSchema;
    if (!sema) return yanit(route, 200, { candidates: [{ content: { role: "model", parts: [{ text: "tamam" }] }, finishReason: "STOP", index: 0 }], usageMetadata: { promptTokenCount: 6, candidatesTokenCount: 1 }, modelVersion: model });
    durum.analizler.push({ saglayici: "gemini", sistem: govde.systemInstruction?.parts?.[0]?.text || "", kullanici, sema, zaman: Date.now() });
    if (durum.kota429 > 0) {
      durum.kota429--;
      const ayrinti = [
        { "@type": "type.googleapis.com/google.rpc.QuotaFailure", violations: [{ quotaMetric: "generativelanguage.googleapis.com/generate_content_free_tier_requests", quotaId: durum.gunluk429 ? "GenerateRequestsPerDayPerProjectPerModel-FreeTier" : "GenerateRequestsPerMinutePerProjectPerModel-FreeTier" }] },
        { "@type": "type.googleapis.com/google.rpc.RetryInfo", retryDelay: durum.retryDelay || "2s" },
      ];
      return hata(429, "RESOURCE_EXHAUSTED", "You exceeded your current quota, please check your plan and billing details.", ayrinti);
    }
    const usageMetadata = { promptTokenCount: 2050, candidatesTokenCount: 240, thoughtsTokenCount: 120, totalTokenCount: 2410 };
    if (durum.mod === "safety") return yanit(route, 200, { candidates: [{ finishReason: "SAFETY", index: 0, safetyRatings: [] }], usageMetadata, modelVersion: model });
    const sonuc = sahteSonuc(yeniMesaj(kullanici), sema, etiketler, ic, durum.analizler.at(-1).sistem);
    return yanit(route, 200, {
      candidates: [{ content: { role: "model", parts: [{ text: JSON.stringify(sonuc) }] }, finishReason: "STOP", index: 0 }],
      usageMetadata,
      modelVersion: model,
      responseId: "sahte-" + durum.istekler.length,
    });
  });
  return durum;
}
