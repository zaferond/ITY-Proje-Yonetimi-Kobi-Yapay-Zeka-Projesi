// Birim testleri (Node, tarayıcısız): 03-asistan.js'in DOM'suz çekirdeği gerçek profil ve test setleriyle.
// İstem kurma, JSON şema, yanıt doğrulama, ölçüm karşılaştırması (sözleşme §5), SDK'sız hata eşleme ve Gemini REST
// istemcisi (sahte fetch ile: gövde, başlık, hata kodları, 429, hız sınırı, yarıda kalan ölçüme devam).
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { PROJ, check, sonuc } from "./ortam.mjs";

const JS = path.join(PROJ, "kaynak", "js");
const ctx = vm.createContext({ console, Intl, Date, JSON, Math, Set, Map, Promise, setTimeout, clearTimeout, AbortController, DOMException: class extends Error {}, globalThis: {} });
vm.runInContext(["01-util.js", "03-asistan.js", "046-ogrenme.js"].map((f) => fs.readFileSync(path.join(JS, f), "utf8")).join("\n") + "\n;globalThis.T = { profilAlanlariniDuzenle, talepAlanlariniBirlestir, zorunluAlanlar, profilAlanlari, ciktiSemasi, sistemIstemi, kullaniciIcerigi, istekParametreleri, sonucDogrula, olcumKarsilastir, yanitMetni, zorunluAlanlar, maliyetUsd, katalogEsle, olcumCalistir, olcumKaydi, AI_VARSAYILAN, GEMINI, geminiSemasi, geminiGovde, geminiModelOner, geminiYedekSirasi, geminiIstemci, claudeIstemci, hataAcikla, istemciOlustur, fiyatBul, cevapTemizle, katalogdaVar, profileOgren, ogrenmeyiGeriAl, ogrenmeOzeti, profilOzetiAl };", ctx);
const T = ctx.globalThis.T;
const oku = (p) => JSON.parse(fs.readFileSync(path.join(PROJ, p), "utf8"));
const pastane = oku("veri/profiller/pastane.json");
const butik = oku("veri/profiller/butik.json");
const kuafor = fs.existsSync(path.join(PROJ, "veri/profiller/kuafor-taslak.json")) ? oku("veri/profiller/kuafor-taslak.json") : null;

// Eş anlamlı alan birleştirme (sözleşme §2): "miktar" standart "adet"e birleşir (gerçek hata: 1 adet yazıldı,
// yapay zeka adet'e yazdı, zorunlu "miktar" boş kaldı, talep "Bilgi bekleniyor"da takıldı)
{
  const kp = { id: "kahve", toplanacakBilgiler: [
    { alan: "urun", etiket: "Ürün / hizmet", turler: ["siparis"], zorunlu: true },
    { alan: "tarih", etiket: "Tarih", turler: ["siparis"], zorunlu: true },
    { alan: "saat", etiket: "Saat", turler: ["siparis"], zorunlu: true },
    { alan: "miktar", etiket: "Miktar", turler: ["siparis"], zorunlu: true },
    { alan: "boy", etiket: "Boy", turler: ["siparis"], zorunlu: false },
  ] };
  const { birlesen, degisti } = T.profilAlanlariniDuzenle(kp);
  check(degisti && JSON.stringify(birlesen) === '{"miktar":"adet"}' && JSON.stringify(kp.toplanacakBilgiler.map((b) => b.alan)) === '["urun","adet","tarih","saat","boy"]', "Profil: miktar → adet birleşti, standart alanlar başta: " + kp.toplanacakBilgiler.map((b) => b.alan).join(","));
  const adet = kp.toplanacakBilgiler[1];
  check(adet.etiket === "Miktar" && adet.zorunlu && JSON.stringify(adet.turler) === '["siparis"]', "Adet satırı Miktar'ın etiketini, türünü ve zorunluluğunu aldı");
  const tl = [
    { profilId: "kahve", tur: "siparis", bilgiler: { urun: "White mocha", adet: 1, tarih: "2026-12-11", saat: "15:00", miktar: null }, eksikBilgiler: ["miktar"] },
    { profilId: "kahve", tur: "siparis", bilgiler: { urun: "Latte", adet: null, tarih: null, saat: null, miktar: "3" }, eksikBilgiler: ["miktar", "tarih"] },
  ];
  const n = T.talepAlanlariniBirlestir(tl, kp, birlesen);
  check(n === 2 && !("miktar" in tl[0].bilgiler) && tl[0].eksikBilgiler.length === 0, "Talep: adet 1 dolu → eksik bilgi kalmadı (aktarılabilir)");
  check(tl[1].bilgiler.adet === 3 && JSON.stringify(tl[1].eksikBilgiler.sort()) === '["saat","tarih"]', "Talep: miktar değeri adet'e taşındı (tam sayı), eksikler yeniden hesaplandı: " + tl[1].eksikBilgiler.join(","));
  const ikinci = T.profilAlanlariniDuzenle(kp);
  check(!ikinci.degisti && !Object.keys(ikinci.birlesen).length, "Düzenleme ikinci kez çalışınca değişiklik yok (idempotent)");
  const pk = JSON.parse(JSON.stringify(pastane));
  check(!Object.keys(T.profilAlanlariniDuzenle(pk).birlesen).length && JSON.stringify(T.profilAlanlari(pk)) === JSON.stringify(T.profilAlanlari(pastane)), "Pastane profilinde birleşecek alan yok; yapay zekaya giden alanlar değişmedi");
}

// Şema
for (const p of [pastane, butik, kuafor].filter(Boolean)) {
  const s = T.ciktiSemasi(p);
  const b = s.properties.bilgiler;
  check(s.additionalProperties === false && b.additionalProperties === false, `${p.id}: additionalProperties false`);
  check(s.required.length === 8 && s.required.includes("hitap") && JSON.stringify(s.properties.hitap.type) === '["string","null"]' && s.required.includes("bilinmeyen_konu") && JSON.stringify(s.properties.bilinmeyen_konu.type) === '["string","null"]' && b.required.length === Object.keys(b.properties).length, `${p.id}: tüm alanlar required (bilinmeyen_konu dahil, string|null)`);
  check(JSON.stringify(s.properties.tur.enum) === JSON.stringify(p.talepTurleri.map((t) => t.kod)), `${p.id}: tur enum = profil kodları`);
  check(["urun", "adet", "tarih", "saat"].every((a) => a in b.properties) && p.toplanacakBilgiler.every((x) => x.alan in b.properties), `${p.id}: bilgiler = standart + profil alanları (${Object.keys(b.properties).join(", ")})`);
  check(JSON.stringify(b.properties.adet.type) === '["integer","null"]' && JSON.stringify(b.properties.tarih.type) === '["string","null"]', `${p.id}: bilinmeyen değer null olabilir`);
}
// İstem
const ist = T.sistemIstemi(pastane);
check(/sorunu bildirimi[\s\S]*"sikayet"/.test(ist) && /yetişir mi/.test(ist) && /tadim_randevusu/.test(ist), "Sistem istemi Ek A tür kurallarını içeriyor (pastane)");
check(/başka beden VEYA rengiyle/.test(T.sistemIstemi(butik)) && !/başka beden VEYA rengiyle/.test(ist), "Butiğe özgü beden_degisimi kuralı yalnız butik isteminde");
check(/haftaya salı/.test(ist) && /Geçmiş tarihler/.test(ist) && /uydurma/.test(ist), "İstem: göreli tarih, geçmiş tarih ve 'uydurma' kuralları");
check(ist.includes(pastane.katalog[0].ad) && ist.includes(pastane.kurallar[0]) && ist.includes(pastane.imza), "İstem profil kataloğu, kuralları ve imzayı içeriyor");
check(!/\d{4}-\d{2}-\d{2}T/.test(ist), "Sabit istemde zaman damgası yok (önbellek bozulmaz)");
const ki = T.kullaniciIcerigi({ metin: "cumartesi pasta", zaman: "2026-12-03T10:15:00+03:00" });
check(/Mesaj zamanı: 2026-12-03 10:15, Perşembe/.test(ki) && /2026-12-05 Cumartesi/.test(ki), "Mesaj zamanı örnekten gelir (gerçek saat değil) ve takvim doğru");
const prm = T.istekParametreleri(pastane, { metin: "x", zaman: "2026-12-03T10:15:00+03:00" }, {});
check(prm.model === "claude-opus-5-5" && prm.output_config.effort === "low" && !("thinking" in prm) && !("temperature" in prm), "İstek: claude-opus-5-5, effort low, thinking/temperature yok");

// Yanıt doğrulama
const d = T.sonucDogrula(JSON.stringify({ tur: "bilinmeyen", ozet: "x", bilgiler: { urun: "çikolatalı yaş pasta", adet: "2 adet", tarih: "2026-12-5", saat: "14.30", kisi_sayisi: "15" }, eksik_bilgiler: ["olmayan_alan"], aciliyet: "acil", cevap_onerisi: "Merhaba" }), pastane);
check(d.tur === "diger" && d.aciliyet === "orta", "Geçersiz tür/aciliyet onarıldı");
check(d.bilgiler.urun === "Çikolatalı Yaş Pasta" && d.bilgiler.adet === 2 && d.bilgiler.tarih === "2026-12-05" && d.bilgiler.saat === "14:30" && d.bilgiler.kisi_sayisi === 15, "Alan normalizasyonu: katalog adı, sayı, tarih, saat");
check(!d.eksik_bilgiler.includes("olmayan_alan"), "Bilinmeyen eksik alan atıldı");
const d2 = T.sonucDogrula({ tur: "siparis", ozet: "", bilgiler: { urun: "pasta" }, eksik_bilgiler: [], aciliyet: "orta", cevap_onerisi: "" }, pastane);
check(d2.bilgiler.urun === "pasta", "Genel sözcük ('pasta') katalogdaki bir ürüne zorla eşlenmedi (Ek A kural 7)");
check(JSON.stringify(d2.eksik_bilgiler) === JSON.stringify(T.zorunluAlanlar(pastane, "siparis").filter((a) => a !== "urun")), "Zorunlu boş alanlar belirleyici olarak eksik: " + d2.eksik_bilgiler.join(", "));
try {
  T.yanitMetni({ content: [], stop_reason: "refusal", stop_details: { category: "cyber" } });
  check(false, "refusal yakalanmalıydı");
} catch (e) {
  check(e.kod === "ret", "stop_reason refusal → AsistanHatasi(ret)");
}
try {
  T.yanitMetni({ content: [{ type: "thinking", thinking: "" }], stop_reason: "max_tokens" });
  check(false, "max_tokens yakalanmalıydı");
} catch (e) {
  check(e.kod === "uzunluk", "stop_reason max_tokens → AsistanHatasi(uzunluk)");
}
check(T.yanitMetni({ content: [{ type: "thinking", thinking: "" }, { type: "text", text: '{"a":1}' }], stop_reason: "end_turn" }) === '{"a":1}', "Thinking blokları atlanıp metin alınıyor");

// Ölçüm karşılaştırması (§5): ürün adı eşitliği, adet sayısal, tarih dize; saat ölçülmez
const k = T.olcumKarsilastir({ tur: "siparis", bilgiler: { urun: "Çikolatalı Yaş Pasta", adet: 1, tarih: "2026-12-05", saat: "14:00" } }, { tur: "siparis", bilgiler: { urun: "CIKOLATALI YAS PASTA (16 kişilik)", adet: "1", tarih: "2026-12-05", saat: null } });
check(k.turDogru && k.dogruAlan === 3 && k.beklenenAlan === 3, `Karşılaştırma: 3/3, saat ölçülmedi (${k.dogruAlan}/${k.beklenenAlan})`);
const k2 = T.olcumKarsilastir({ tur: "soru", bilgiler: { adet: 2 } }, { tur: "siparis", bilgiler: { adet: null } });
check(!k2.turDogru && k2.dogruAlan === 0 && k2.beklenenAlan === 1, "Yanlış tür ve null adet yanlış sayıldı");
check(Math.abs(T.maliyetUsd("claude-opus-5-5", { girdiToken: 1_000_000, ciktiToken: 100_000 }) - 6) < 1e-9, "Maliyet varsayımı: 1M girdi + 100K çıktı = $6");

// Test setleri sözleşmeye uygun mu (ölçüm buna dayanır)
for (const p of [pastane, butik]) {
  const t = oku(`veri/test-seti/${p.id}.json`);
  const kodlar = new Set(p.talepTurleri.map((x) => x.kod));
  check(t.ornekler.length >= 30 && t.ornekler.every((o) => kodlar.has(o.beklenen.tur) && /^\d{4}-\d{2}-\d{2}T/.test(o.zaman)), `${p.id} test seti: ${t.ornekler.length} örnek, türler profilde, her örnekte zaman var`);
}

// olcumCalistir mesaj zamanını örnekten verir (sahte istemciyle)
const gorulen = [];
const sahteClient = {
  beta: { messages: { create: async (prm) => (gorulen.push(prm.messages[0].content), { model: prm.model, stop_reason: "end_turn", usage: { input_tokens: 10, output_tokens: 5 }, content: [{ type: "text", text: JSON.stringify({ tur: "siparis", ozet: "", bilgiler: {}, eksik_bilgiler: [], aciliyet: "orta", cevap_onerisi: "" }) }] }) } },
};
const set = oku("veri/test-seti/pastane.json");
const olc = await T.olcumCalistir({ client: T.claudeIstemci(sahteClient), profil: pastane, testSeti: { ornekler: set.ornekler.slice(0, 3) }, ayarlar: {} });
check(set.ornekler.slice(0, 3).every((o, i) => gorulen.some((g) => g.includes("Mesaj zamanı: " + o.zaman.slice(0, 10) + " " + o.zaman.slice(11, 16)))), "Ölçümde her örneğin kendi zamanı modele verildi");
check(olc.ornekSayisi === 3 && olc.toplamGirdiToken === 30 && olc.saglayici === "anthropic" && olc.tahminiMaliyetUsd > 0 && "sonuclar" in olc, "olcumCalistir kayıt üretti (Claude: maliyet tahmini > 0)");

// ---------- Gemini ----------
const girdi0 = { metin: "Cumartesi 15 kişilik pasta", zaman: "2026-12-03T10:15:00+03:00" };
const gv = T.geminiGovde(pastane, girdi0);
check(JSON.stringify(Object.keys(gv)) === '["systemInstruction","contents","generationConfig"]' && gv.generationConfig.responseMimeType === "application/json", "Gemini gövdesi: systemInstruction, contents, generationConfig.responseMimeType application/json");
check(gv.systemInstruction.parts[0].text === T.sistemIstemi(pastane) && gv.contents[0].parts[0].text === T.kullaniciIcerigi(girdi0), "Gemini istemi Claude ile aynı (sistemIstemi + kullaniciIcerigi)");
check(JSON.stringify(gv.generationConfig.responseJsonSchema) === JSON.stringify(T.ciktiSemasi(pastane)), "Ortak şema Gemini alt kümesine zaten uyuyor (temizleme bir şey atmadı)");
const kirli = { type: "object", $schema: "x", additionalProperties: false, properties: { a: { type: ["string", "null"], pattern: "^x", default: "y", description: "d" } }, required: ["a"], anyOf: [] };
check(JSON.stringify(T.geminiSemasi(kirli)) === '{"type":"object","additionalProperties":false,"properties":{"a":{"type":["string","null"],"description":"d"}},"required":["a"]}', "geminiSemasi desteklenmeyen anahtarları atar ($schema, pattern, default, anyOf), alan adlarına dokunmaz");
check(T.geminiModelOner(["gemini-2.5-flash", "gemini-3.8-flash-lite", "gemini-3.8-flash-preview-tts", "gemini-flash-latest", "gemini-3.8-flash", "gemini-4-hydrogen", "gemini-3.8-flash-preview"]) === "gemini-3.8-flash-lite", "Model önerisi: en yeni flash-lite (lite dışlanmaz; preview/tts değil)");
{
  // 03.12.2026 gerçek liste örneği: yedek sırası lite önce, sonra flash; her grupta en yeni sürüm önce; pro/preview/tts/image/embedding/live/robotics/computer-use yok
  const liste = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash", "gemini-flash-latest", "gemini-4-hydrogen", "gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-3.9-pro", "gemini-3.8-flash-preview", "gemini-3.8-flash-preview-tts", "gemini-3.8-flash-image", "gemini-embedding-2", "gemini-3.8-flash-live", "gemini-robotics-er-3.5-flash", "gemini-3.6-flash-computer-use"];
  const sira = T.geminiYedekSirasi(liste);
  check(JSON.stringify(sira) === JSON.stringify(["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-flash-lite-latest", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-flash-latest"]), "Yedek sırası (lite → flash, yeni sürüm önce, uygunsuzlar hariç): " + sira.join(", "));
  check(T.geminiModelOner(liste) === "gemini-3.5-flash-lite" && T.geminiModelOner(["gemini-3.6-flash", "gemini-3.8-flash"]) === "gemini-3.8-flash", "Öneri: listede flash-lite varsa en yenisi, yoksa en yeni flash");
}

/** Sahte fetch: yanitlar sırayla döner; istekler kaydedilir. */
function sahteFetch(yanitlar) {
  const kayit = [];
  const fn = async (url, opt) => {
    kayit.push({ url, opt, govde: opt.body ? JSON.parse(opt.body) : null, zaman: Date.now() });
    const y = typeof yanitlar === "function" ? yanitlar(url, opt, kayit.length) : yanitlar.shift();
    if (y instanceof Error) throw y;
    return { ok: y.status < 400, status: y.status, headers: { get: () => null }, text: async () => JSON.stringify(y.body) };
  };
  fn.kayit = kayit;
  return fn;
}
const tamam = (obj, ek = {}) => ({ status: 200, body: { candidates: [{ content: { parts: [{ text: JSON.stringify(obj) }] }, finishReason: "STOP" }], usageMetadata: { promptTokenCount: 1900, candidatesTokenCount: 120, thoughtsTokenCount: 50 }, modelVersion: "gemini-3.8-flash", ...ek } });
const SONUC = { tur: "siparis", ozet: "pasta", bilgiler: { urun: "çikolatalı yaş pasta", adet: 1, tarih: "2026-12-05" }, eksik_bilgiler: [], aciliyet: "orta", cevap_onerisi: "Merhaba" };
const hataY = (status, durumAdi, mesaj, details = []) => ({ status, body: { error: { code: status, message: mesaj, status: durumAdi, details } } });
const ANAHTAR = "AIzaSy-birim-test";
// Model listesi önbelleği anahtar başına (modül düzeyi); testler birbirini etkilemesin diye her denemede ayrı anahtar
let anahtarNo = 0;
async function dene(yanitlar, ayar = { model: "gemini-3.8-flash" }) {
  const f = sahteFetch(yanitlar);
  const ist = T.geminiIstemci(ANAHTAR + "-" + ++anahtarNo, { fetchFn: f, bekle: async () => {} });
  try {
    const r = await ist.uret(pastane, girdi0, ayar);
    return { r, f };
  } catch (e) {
    return { e, h: T.hataAcikla(e), f };
  }
}
{
  const { r, f } = await dene([tamam(SONUC)]);
  const k = f.kayit[0];
  check(k.url === "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent" && k.opt.method === "POST", "generateContent URL ve POST");
  check(k.opt.headers["x-goog-api-key"].startsWith(ANAHTAR) && !k.url.includes(ANAHTAR) && k.opt.headers["content-type"] === "application/json", "Anahtar x-goog-api-key başlığında, URL'de yok");
  check(r.meta.girdiToken === 1900 && r.meta.ciktiToken === 120 && r.meta.model === "gemini-3.8-flash", "Token: promptTokenCount → girdi, candidatesTokenCount → çıktı");
  check(T.sonucDogrula(r.metin, pastane).bilgiler.urun === "Çikolatalı Yaş Pasta", "Gemini yanıtı da ortak doğrulayıcıdan geçer (katalog eşleme)");
}
{
  const { h } = await dene([hataY(400, "INVALID_ARGUMENT", "API key not valid. Please pass a valid API key.", [{ "@type": "type.googleapis.com/google.rpc.ErrorInfo", reason: "API_KEY_INVALID" }])]);
  check(h.kod === "anahtar" && /Gemini API anahtarı geçersiz/.test(h.mesaj), "400 API_KEY_INVALID → " + h.mesaj);
  const { h: h3 } = await dene([hataY(403, "PERMISSION_DENIED", "Permission denied on the service.")]);
  check(h3.kod === "anahtar" && /403/.test(h3.mesaj), "403 → " + h3.mesaj);
  const { h: h4 } = await dene([hataY(404, "NOT_FOUND", "models/x is not found"), { status: 200, body: { models: [] } }]);
  check(h4.kod === "model", "404 (listede yedek yok) → " + h4.mesaj);
  const { h: h429, f: f429 } = await dene([hataY(429, "RESOURCE_EXHAUSTED", "quota", [{ "@type": "type.googleapis.com/google.rpc.RetryInfo", retryDelay: "36.4s" }])]);
  check(h429.kod === "kota" && h429.bekleSn === 37 && h429.mesaj === "Ücretsiz kullanım sınırına ulaşıldı, 37 sn sonra tekrar deneyin.", "429 + retryDelay 36.4s → " + h429.mesaj);
  check(f429.kayit.length === 1, "429 (kota) yedek modele geçmez: tek istek");
  const { h: hGun } = await dene([hataY(429, "RESOURCE_EXHAUSTED", "quota", [{ "@type": "type.googleapis.com/google.rpc.QuotaFailure", violations: [{ quotaId: "GenerateRequestsPerDayPerProjectPerModel-FreeTier" }] }])]);
  check(hGun.kod === "kota" && hGun.gunluk && /Günlük/.test(hGun.mesaj), "429 günlük kota → " + hGun.mesaj);
  const { h: hS } = await dene([{ status: 200, body: { candidates: [{ finishReason: "SAFETY" }] } }]);
  const { h: hR } = await dene([{ status: 200, body: { candidates: [{ finishReason: "RECITATION", content: { parts: [] } }] } }]);
  const { h: hB } = await dene([{ status: 200, body: { promptFeedback: { blockReason: "PROHIBITED_CONTENT" } } }]);
  const { h: hE } = await dene([{ status: 200, body: { candidates: [{ content: { parts: [{ text: "  " }] }, finishReason: "STOP" }] } }]);
  check(hS.kod === "ret" && hR.kod === "ret" && /RECITATION/.test(hR.mesaj) && hB.kod === "ret" && hE.kod === "yanit", `SAFETY / RECITATION / blockReason / boş yanıt → ${[hS, hR, hB, hE].map((x) => x.kod).join(", ")}`);
  const { h: hN } = await dene([new TypeError("Failed to fetch")]);
  check(hN.kod === "baglanti" && /İnternet bağlantısı/.test(hN.mesaj), "Ağ hatası → " + hN.mesaj);
  const { r: r5, f: f5 } = await dene([hataY(503, "UNAVAILABLE", "overloaded"), tamam(SONUC)]);
  check(!!r5 && f5.kayit.length === 2 && !r5.meta.yedekModelKullanildi && r5.meta.model === "gemini-3.8-flash", "503 bir kez → kısa bekleyişle aynı model yeniden denendi, başarılı (yedeğe geçilmedi)");
  const { f: f400 } = await dene([hataY(400, "INVALID_ARGUMENT", "API key not valid.", [{ reason: "API_KEY_INVALID" }])]);
  check(f400.kayit.length === 1, "400 (anahtar) yedek modele geçmez: tek istek");
}
/* ---------- Otomatik model yedeği (Gemini) ---------- */
const YOGUN = () => hataY(503, "UNAVAILABLE", "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.");
const LISTE = { status: 200, body: { models: ["gemini-3.8-flash", "gemini-4-hydrogen", "gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-3.6-flash", "gemini-3.9-pro", "gemini-3.8-flash-preview-tts", "gemini-2.5-flash"].map((id) => ({ name: "models/" + id, supportedGenerationMethods: ["generateContent"] })) } };
const modelOf = (url) => (url.match(/models\/([^:?]+):generateContent/) || [])[1] || null;
/** generateContent'te modele göre yanıt veren sahte API; liste isteği LISTE döner. */
const modelFetch = (tablo) => sahteFetch((url) => (url.includes("/models?") ? LISTE : (tablo[modelOf(url)] || (() => tamam(SONUC)))()));
{
  // İlk model 503 → ikinci model 200
  const f = modelFetch({ "gemini-4-hydrogen": YOGUN });
  const ist = T.geminiIstemci(ANAHTAR + "-yedek", { fetchFn: f, bekle: async () => {} });
  const r = await ist.uret(pastane, girdi0, { model: "gemini-4-hydrogen" });
  const sira = f.kayit.map((k) => modelOf(k.url) || "LISTE");
  check(JSON.stringify(sira) === JSON.stringify(["gemini-4-hydrogen", "gemini-4-hydrogen", "LISTE", "gemini-3.5-flash-lite"]), "İlk model 503 (kısa yeniden denemeden sonra) → liste → sıradaki model: " + sira.join(" → "));
  check(r.meta.model === "gemini-3.5-flash-lite" && r.meta.istenenModel === "gemini-4-hydrogen" && r.meta.yedekModelKullanildi === true && JSON.stringify(r.meta.denenenModeller) === '[{"model":"gemini-4-hydrogen","neden":"503 yoğun"}]', `meta: model ${r.meta.model}, istenen ${r.meta.istenenModel}, denenen ${JSON.stringify(r.meta.denenenModeller)}`);
  check(f.kayit.filter((k) => modelOf(k.url)).every((k) => JSON.stringify(k.govde) === JSON.stringify(f.kayit[0].govde)), "Yedek modele aynı istek gövdesi gönderildi");
  // Önbellek: aynı anahtarla yeni istemci (Admin testi / yeni oturum içi istemci) listeyi yeniden çekmez
  const f2 = modelFetch({ "gemini-4-hydrogen": YOGUN });
  await T.geminiIstemci(ANAHTAR + "-yedek", { fetchFn: f2, bekle: async () => {} }).uret(pastane, girdi0, { model: "gemini-4-hydrogen" });
  check(f2.kayit.every((k) => !k.url.includes("/models?")), "Model listesi oturum önbelleğinden (ikinci istekte GET /models yok)");
}
{
  // Tüm modeller 503 → en çok 4 model, anlaşılır ileti
  const f = sahteFetch((url) => (url.includes("/models?") ? LISTE : YOGUN()));
  const ist = T.geminiIstemci(ANAHTAR + "-hepsi", { fetchFn: f, bekle: async () => {} });
  let e = null;
  try { await ist.uret(pastane, girdi0, { model: "gemini-4-hydrogen" }); } catch (x) { e = x; }
  const h = T.hataAcikla(e);
  const modeller = [...new Set(f.kayit.map((k) => modelOf(k.url)).filter(Boolean))];
  check(h.kod === "yogun" && h.mesaj === "Gemini modelleri şu an yoğun (denenen: gemini-4-hydrogen (503 yoğun), gemini-3.5-flash-lite (503 yoğun), gemini-flash-lite-latest (503 yoğun), gemini-3.8-flash (503 yoğun)). Birkaç dakika sonra Yeniden Dene'ye basın ya da Admin'den Claude'a geçin.", "Tümü 503 → " + h.mesaj);
  check(modeller.length === 4 && f.kayit.filter((k) => modelOf(k.url)).length === 8, `En çok ${T.GEMINI.enCokModel} model (model başına 1 kısa yeniden deneme): ${modeller.join(", ")}`);
}
{
  // Zaman aşımı ve 404 de yedeğe geçirir (model başına zaman aşımı GEMINI.modelZamanAsimiMs; testte kısaltıldı)
  const eski = T.GEMINI.modelZamanAsimiMs;
  T.GEMINI.modelZamanAsimiMs = 60;
  const kayit = [];
  const f = async (url, opt) => {
    kayit.push(url);
    if (url.includes("/models?")) return { ok: true, status: 200, headers: { get: () => null }, text: async () => JSON.stringify(LISTE.body) };
    const m = modelOf(url);
    if (m === "gemini-3.5-flash-lite") return new Promise((_, red) => opt.signal.addEventListener("abort", () => red(Object.assign(new Error("aborted"), { name: "AbortError" }))));
    if (m === "gemini-2.5-flash") return { ok: false, status: 404, headers: { get: () => null }, text: async () => JSON.stringify(hataY(404, "NOT_FOUND", "models/gemini-2.5-flash is no longer available to new users").body) };
    return { ok: true, status: 200, headers: { get: () => null }, text: async () => JSON.stringify(tamam(SONUC).body) };
  };
  const r = await T.geminiIstemci(ANAHTAR + "-zaman", { fetchFn: f, bekle: async () => {} }).uret(pastane, girdi0, { model: "gemini-2.5-flash" });
  T.GEMINI.modelZamanAsimiMs = eski;
  check(r.meta.model === "gemini-flash-lite-latest" && JSON.stringify(r.meta.denenenModeller.map((d) => d.neden)) === '["404 bulunamadı","zaman aşımı"]', "404 ve zaman aşımı → yedek: " + r.meta.denenenModeller.map((d) => `${d.model} (${d.neden})`).join(", ") + " → " + r.meta.model);
}
{
  // Bağlantı testi: liste + seçili modele küçük generateContent; yoğun/yanıt veriyor ayrımı; test edilen model seçili olan
  const f = modelFetch({ "gemini-4-hydrogen": YOGUN });
  const ist = T.geminiIstemci(ANAHTAR + "-bt", { fetchFn: f });
  const bt = await ist.baglantiTest({ model: "gemini-4-hydrogen" });
  const ping = f.kayit.find((k) => modelOf(k.url));
  check(bt.model === "gemini-4-hydrogen" && bt.modelDurumu === "yogun" && /^\d+ model listelendi, ama gemini-4-hydrogen şu an yoğun \(503\)/.test(bt.mesaj), "Seçili model 503 → " + bt.mesaj);
  check(ping.govde.generationConfig.maxOutputTokens === 16 && !ping.govde.generationConfig.responseJsonSchema && f.kayit.filter((k) => modelOf(k.url)).length === 1, "Test isteği küçük (16 token, şemasız) ve tek");
  const bt2 = await ist.baglantiTest({ model: "" });
  check(bt2.model === "gemini-3.5-flash-lite" && bt2.oneri === "gemini-3.5-flash-lite" && bt2.modelDurumu === "ok" && /gemini-3\.5-flash-lite yanıt veriyor/.test(bt2.mesaj), "Model boş → önerilen test edildi: " + bt2.mesaj);
}
{
  // Ölçüm: sonuclar[].model örneği yanıtlayan model; tüm modeller yoğunsa bekleyip yeniden dener
  const eskiBekle = T.GEMINI.yogunBekleSn;
  T.GEMINI.yogunBekleSn = 0.05;
  // 1. örnek seçili modelle; 2. örnekte önce "tüm modeller yoğun", beklemeden sonra yedek model yanıtlar
  const Hata = vm.runInContext("AsistanHatasi", ctx); // hataAcikla instanceof ile tanır: vm içindeki sınıf
  let n = 0;
  const istemci = {
    saglayici: "gemini",
    async uret() {
      n++;
      if (n === 2) throw new Hata("yogun", "Gemini modelleri şu an yoğun (denenen: x).");
      const yedek = n === 3;
      return { metin: JSON.stringify(SONUC), meta: { model: yedek ? "gemini-flash-lite-latest" : "gemini-3.5-flash-lite", istenenModel: "gemini-3.5-flash-lite", yedekModelKullanildi: yedek, sureMs: 5, girdiToken: 1, ciktiToken: 1 } };
    },
  };
  const durumlar = [];
  const k = await T.olcumCalistir({ client: istemci, profil: pastane, testSeti: { ornekler: set.ornekler.slice(0, 2) }, ayarlar: { model: "gemini-3.5-flash-lite" }, eszamanli: 1, durum: (m) => m && durumlar.push(m) });
  T.GEMINI.yogunBekleSn = eskiBekle;
  check(k.ornekSayisi === 2 && k.hataSayisi === 0 && !k.kismi && durumlar.some((m) => /Gemini modelleri yoğun/.test(m)), "Ölçümde 'tüm modeller yoğun' → bekleyip aynı örnek yeniden denendi: " + durumlar.find((m) => /yoğun/.test(m)));
  check(k.model === "gemini-3.5-flash-lite" && JSON.stringify(k.sonuclar.map((s) => s.model)) === '["gemini-3.5-flash-lite","gemini-flash-lite-latest"]', "sonuclar[].model örnek başına yanıtlayan model: " + k.sonuclar.map((s) => s.model).join(", "));
}
{
  // Model seçilmemişse: GET /models → generateContent destekleyenlerden öneri → modelSecildi
  let secilen = null;
  const f = sahteFetch((url) =>
    url.includes("/models?")
      ? { status: 200, body: { models: [{ name: "models/gemini-3.6-flash", supportedGenerationMethods: ["generateContent"] }, { name: "models/gemini-3.8-flash", supportedGenerationMethods: ["generateContent"] }, { name: "models/gemini-embedding-2", supportedGenerationMethods: ["embedContent"] }] } }
      : tamam(SONUC),
  );
  const ist = T.geminiIstemci(ANAHTAR, { fetchFn: f, modelSecildi: (id) => (secilen = id) });  // ANAHTAR yalnız burada (önbellek temiz)
  const bt = await ist.baglantiTest();
  check(bt.modeller.length === 2 && bt.oneri === "gemini-3.8-flash" && f.kayit[0].opt.method === "GET" && f.kayit[0].opt.headers["x-goog-api-key"] === ANAHTAR, "Bağlantı testi: GET /models, yalnız generateContent destekleyenler, öneri gemini-3.8-flash");
  await ist.uret(pastane, girdi0, { model: "" });
  check(secilen === "gemini-3.8-flash" && f.kayit.at(-1).url.endsWith("/models/gemini-3.8-flash:generateContent"), "Model boşken önerilen model kullanıldı ve bildirildi");
}
{
  // Ölçüm: hız sınırı (dakikada 600 → 100 ms ara), 429 sonrası bekleyip aynı örneği yeniden deneme, maliyet 0
  const set5 = { ornekler: set.ornekler.slice(0, 4) };
  let sayac = 0;
  const f = sahteFetch(() => (++sayac === 2 ? hataY(429, "RESOURCE_EXHAUSTED", "quota", [{ "@type": "type.googleapis.com/google.rpc.RetryInfo", retryDelay: "1s" }]) : tamam(SONUC)));
  const ist = T.geminiIstemci(ANAHTAR, { fetchFn: f });
  const durumlar = [];
  const k = await T.olcumCalistir({ client: ist, profil: pastane, testSeti: set5, ayarlar: { model: "gemini-3.8-flash" }, dakikaIstek: 600, durum: (m) => m && durumlar.push(m) });
  const ara = f.kayit.slice(1).map((x, i) => x.zaman - f.kayit[i].zaman);
  check(k.ornekSayisi === 4 && !k.kismi && f.kayit.length === 5 && k.hataSayisi === 0, `429 sonrası yeniden deneme: 4 örnek, ${f.kayit.length} istek, hata ${k.hataSayisi}`);
  check(ara.every((ms) => ms >= 95), "Hız sınırı: istekler sırayla ve aralıklı: " + ara.join(", ") + " ms");
  check(durumlar.some((m) => /Ücretsiz kullanım sınırı: \d+ sn bekleniyor/.test(m)), "Bekleme durumu bildirildi: " + durumlar.find((m) => /sınırı/.test(m)));
  check(k.saglayici === "gemini" && k.tahminiMaliyetUsd === 0 && k.ucretsizKatman === true && k.efor === null && k.model === "gemini-3.8-flash" && k.sonuclar.every((s) => s.model === "gemini-3.8-flash"), "Gemini ölçüm kaydı: maliyet 0 (ücretsiz katman), efor null, sonuclar[].model dolu");
  // Günlük kota → durur, kısmi kayıt; sonra "Devam Et" yalnız kalanları gönderir
  let n2 = 0;
  const f2 = sahteFetch(() => (++n2 === 3 ? hataY(429, "RESOURCE_EXHAUSTED", "quota", [{ "@type": "type.googleapis.com/google.rpc.QuotaFailure", violations: [{ quotaId: "GenerateRequestsPerDayPerProjectPerModel-FreeTier" }] }]) : tamam(SONUC)));
  const yarim = await T.olcumCalistir({ client: T.geminiIstemci(ANAHTAR, { fetchFn: f2 }), profil: pastane, testSeti: set5, ayarlar: { model: "gemini-3.8-flash" }, dakikaIstek: 600 });
  check(yarim.kismi && yarim.ornekSayisi === 2 && yarim.hataSayisi === 1 && /Günlük/.test(yarim.durdurmaNedeni || ""), `Günlük kota: ölçüm durdu, kısmi kayıt ${yarim.ornekSayisi}/${yarim.toplamOrnek} (${yarim.durdurmaNedeni})`);
  const f3 = sahteFetch(() => tamam(SONUC));
  const devam = await T.olcumCalistir({ client: T.geminiIstemci(ANAHTAR, { fetchFn: f3 }), profil: pastane, testSeti: set5, ayarlar: {}, onceki: JSON.parse(JSON.stringify(yarim)), dakikaIstek: 600 });
  check(devam.id === yarim.id && devam.ornekSayisi === 4 && !devam.kismi && f3.kayit.length === 2 && devam.sonuclar.map((s) => s.id).join() === set5.ornekler.map((o) => o.id).join(), `Devam Et: aynı kayıt (${devam.id}), yalnız kalan ${f3.kayit.length} örnek gönderildi, sıra korundu`);
}
// Cevaplardan öğrenme (sözleşme §3, §4 bilinmeyen_konu; 046-ogrenme.js)
{
  // Şema ve istem
  const ist2 = T.sistemIstemi(pastane);
  check(/bilinmeyen_konu alanına kısa bir ad öbeği/.test(ist2) && /Fıstıklı pasta fiyatı/.test(ist2) && /SSS'de aynı ya da çok benzer bir soru varsa/.test(ist2), "İstem: bilinmeyen konu kuralı ve SSS'ye dayanma kuralı");
  const gs = T.geminiSemasi(T.ciktiSemasi(pastane));
  check(JSON.stringify(gs.properties.bilinmeyen_konu.type) === '["string","null"]' && gs.required.includes("bilinmeyen_konu"), "Gemini responseJsonSchema'da bilinmeyen_konu (string|null, zorunlu)");
  const dk = (v) => T.sonucDogrula({ tur: "soru", ozet: "", bilgiler: {}, eksik_bilgiler: [], aciliyet: "dusuk", cevap_onerisi: "x", bilinmeyen_konu: v }, pastane).bilinmeyen_konu;
  check(dk("  Fıstıklı pasta fiyatı. ") === "Fıstıklı pasta fiyatı" && dk(null) === null && dk("null") === null && dk("") === null && dk(5) === null && dk(undefined) === null, "sonucDogrula: bilinmeyen_konu kırpıldı; null/'null'/boş/sayı/yok → null");

  // Fiyat bulma: 5 biçim + çoklu fiyat + fiyat yok
  const fb = [["Fıstıklı pasta 950 TL", "950 TL"], ["Fiyatı 1.250 TL'dir", "1.250 TL"], ["Sadece 950₺", "950 TL"], ["950 liraya hazırlıyoruz", "950 TL"], ["Fiyat: ₺950", "950 TL"], ["1250TL", "1.250 TL"], ["8 kişilik 950 TL, 12 kişilik 1.300 TL", null], ["12.12.2026 için 15 kişilik", null], ["Fiyatı 950,50 TL", "950,50 TL"]];
  const fbYanlis = fb.filter(([m, b]) => T.fiyatBul(m) !== b).map(([m, b]) => `${m} → ${T.fiyatBul(m)} (beklenen ${b})`);
  check(!fbYanlis.length, `Fiyat bulma: "950 TL", "1.250 TL", "950₺", "950 lira", "₺950", birden çoksa kayıt yok, fiyat yoksa null${fbYanlis.length ? ": " + fbYanlis.join(" | ") : ""}`);

  // Selamlama, müşteri adı ve imza temizleme
  const ops = { musteriAdi: "Ayşe K.", imza: "Tarçın Sokak Pastanesi", isletmeAdi: "Tarçın Sokak Pastanesi" };
  const tc = [
    ["Merhaba Ayşe Hanım,\nFıstıklı pastamız 950 TL.\nTarçın Sokak Pastanesi", "Fıstıklı pastamız 950 TL."],
    ["Merhaba, fıstıklı pasta 950 TL, 8 kişilik.\n\nSevgiler,\nTarçın Sokak Pastanesi", "Fıstıklı pasta 950 TL, 8 kişilik."],
    ["Selam Ayşe! Fıstıklı pasta 950 TL. Ayşe Hanım, siparişinizi bekleriz. Tarçın Sokak Pastanesi", "Fıstıklı pasta 950 TL. Siparişinizi bekleriz."],
    ["Merhaba\nFıstıklı pasta 950 TL.\n- Tarçın Sokak Pastanesi", "Fıstıklı pasta 950 TL."],
    ["İyi günler Ayşe K. Hanım, fıstıklı pasta 950 lira.\nTeşekkürler, Tarçın Sokak Pastanesi", "Fıstıklı pasta 950 lira."],
    ["Fıstıklı pasta 950 TL; Ayşe Hanım'ın siparişi için de geçerli.", "Fıstıklı pasta 950 TL; siparişi için de geçerli."],
    ["Merhaba fıstıklı pasta 950 TL", "Fıstıklı pasta 950 TL"],
  ];
  const tcYanlis = tc.map(([g, b]) => [g, b, T.cevapTemizle(g, ops)]).filter(([, b, c]) => c !== b);
  check(!tcYanlis.length, "Temizleme: selamlama satırı, müşteri adı (hitap ve ekle), kapanış ve imza çıkarıldı" + (tcYanlis.length ? ": " + tcYanlis.map(([g, b, c]) => JSON.stringify(c) + " ≠ " + JSON.stringify(b)).join(" | ") : ""));
  check(tc.every(([g]) => !/Ayşe/.test(T.cevapTemizle(g, ops))), "KVKK: temizlenen cevapta müşteri adı kalmadı");

  // Katalogda var / yok
  check(T.katalogdaVar(pastane, "Çikolatalı Yaş Pasta") && T.katalogdaVar(pastane, "çikolatali yas pasta") && T.katalogdaVar(pastane, "pasta") && !T.katalogdaVar(pastane, "Fıstıklı pasta"), "Katalog eşleme: aynı ad (harf duyarsız) ve genel ad 'pasta' var; 'Fıstıklı pasta' yok");

  // profileOgren: SSS + katalog eklenir
  const p = JSON.parse(JSON.stringify(pastane));
  const n0 = { k: p.katalog.length, s: p.sss.length };
  const cevap = "Merhaba Ayşe Hanım,\nFıstıklı pastamız 8 kişilik 950 TL, 2 gün önceden sipariş alıyoruz.\nTarçın Sokak Pastanesi";
  const r = T.profileOgren(p, { talepId: "t-000123", konu: "Fıstıklı pasta fiyatı", urun: "Fıstıklı pasta", cevap, musteriAdi: "Ayşe K.", zaman: "2026-12-10T12:00:00+03:00" });
  const ks = p.katalog.at(-1), ss = p.sss.at(-1);
  check(r && r.sss.yeni && r.katalog.yeni && p.katalog.length === n0.k + 1 && p.sss.length === n0.s + 1, "Öğrenme: SSS ve katalog kaydı eklendi");
  check(JSON.stringify(ks) === JSON.stringify({ ad: "Fıstıklı pasta", fiyat: "950 TL", aciklama: "", secenekler: "", kaynak: "t-000123", ogrenildi: "2026-12-10T12:00:00+03:00" }), "Katalog kaydı sözleşme şeklinde: " + JSON.stringify(ks));
  check(ss.soru === "Fıstıklı pasta fiyatı" && ss.cevap === "Fıstıklı pastamız 8 kişilik 950 TL, 2 gün önceden sipariş alıyoruz." && ss.kaynak === "t-000123" && !!ss.ogrenildi, "SSS kaydı: soru bilinmeyen_konu, cevap temiz (selamlama, ad, imza yok): " + JSON.stringify(ss.cevap));
  check(T.ogrenmeOzeti(r) === "Öğrenildi: 'Fıstıklı pasta: 950 TL' kataloğa eklendi, cevap SSS'ye eklendi.", "Toast metni: " + T.ogrenmeOzeti(r));
  check(T.sistemIstemi(p).includes("- Fıstıklı pasta | Fiyat: 950 TL") && T.sistemIstemi(p).includes("S: Fıstıklı pasta fiyatı"), "Öğrenilenler sonraki sistem istemine giriyor (katalog ve SSS)");
  check(JSON.stringify(T.profilOzetiAl(p)) === JSON.stringify({ katalog: n0.k + 1, sss: n0.s + 1 }), "Ölçüm profilOzeti katalog/sss sayısı: " + JSON.stringify(T.profilOzetiAl(p)));
  // Aynı kaynakla güncelleme: SSS güncellenir (yeni kayıt yok), öğrenilmiş katalog fiyatı güncellenir
  const r2 = T.profileOgren(p, { talepId: "t-000123", konu: "Fıstıklı pasta fiyatı", urun: "Fıstıklı pasta", cevap: "Düzeltme: fıstıklı pasta 1.050 TL.", musteriAdi: "Ayşe K." });
  check(r2 && !r2.sss.yeni && r2.katalog && !r2.katalog.yeni && p.sss.length === n0.s + 1 && p.katalog.length === n0.k + 1 && ss.cevap === "Düzeltme: fıstıklı pasta 1.050 TL." && ks.fiyat === "1.050 TL", "Aynı kaynak: SSS ve öğrenilmiş katalog kaydı güncellendi, yeni kayıt eklenmedi");
  check(T.ogrenmeyiGeriAl(p, r2) === 2 && ks.fiyat === "950 TL" && ss.cevap.startsWith("Fıstıklı pastamız"), "Güncellemeyi geri alma: eski değerler döndü");
  check(T.ogrenmeyiGeriAl(p, r) === 2 && p.katalog.length === n0.k && p.sss.length === n0.s, "Geri alma iki eklemeyi de kaldırdı");
  // Katalogda olan ürün tekrar eklenmez (SSS yine eklenir)
  const r3 = T.profileOgren(p, { talepId: "t-000200", konu: "Çikolatalı pasta 16 kişilik fiyatı", urun: "Çikolatalı Yaş Pasta", cevap: "16 kişilik 2.400 TL." });
  check(r3 && r3.sss && !r3.katalog && p.katalog.length === n0.k, "Katalogda var: ürün tekrar eklenmedi, yalnız SSS");
  T.ogrenmeyiGeriAl(p, r3);
  // Fiyat yok: yalnız SSS
  const r4 = T.profileOgren(p, { talepId: "t-000201", konu: "Fıstıklı pasta glutensiz mi", urun: "Fıstıklı pasta", cevap: "Merhaba, fıstıklı pastamız glutensiz yapılabiliyor." });
  check(r4 && r4.sss && !r4.katalog && p.katalog.length === n0.k, "Cevapta fiyat yok: yalnız SSS eklendi");
  T.ogrenmeyiGeriAl(p, r4);
  // Erteleme cevabı öğrenilmez; ürün boşsa katalog yok
  check(T.profileOgren(p, { talepId: "t-000202", konu: "Fıstıklı pasta fiyatı", urun: "Fıstıklı pasta", cevap: "Merhaba, kontrol edip size dönüş yapacağız.\nTarçın Sokak Pastanesi" }) === null, "Yalnız erteleyen cevap ('kontrol edip dönüş yapacağız') öğrenilmedi");
  const r5 = T.profileOgren(p, { talepId: "t-000203", konu: "Kapıda ödeme", urun: null, cevap: "Kapıda ödeme 50 TL ek ücretle yapılır." });
  check(r5 && r5.sss && !r5.katalog, "Ürün yoksa yalnız SSS (fiyat geçse de katalog eklenmez)");
  T.ogrenmeyiGeriAl(p, r5);
  // ogrenme: false → hiçbir şey eklenmez
  p.ogrenme = false;
  check(T.profileOgren(p, { talepId: "t-000204", konu: "Fıstıklı pasta fiyatı", urun: "Fıstıklı pasta", cevap: "950 TL" }) === null && p.katalog.length === n0.k && p.sss.length === n0.s, "ogrenme: false → profil değişmedi");
  delete p.ogrenme;
  check(T.profileOgren(p, { talepId: "t-000205", konu: "", urun: "Fıstıklı pasta", cevap: "950 TL" }) === null, "bilinmeyen_konu boşsa öğrenme yok");
  // Ölçüm kaydına profilOzeti yazılır
  const ok = T.olcumKaydi({ id: "o-x", zaman: "", profilId: "pastane", saglayici: "gemini", model: "m", toplamOrnek: 0, satirlar: [], profilOzeti: { katalog: 12, sss: 10 } });
  check(ok.profilOzeti?.katalog === 12 && ok.profilOzeti?.sss === 10, "olcumler[].profilOzeti yazılıyor");
}
process.exit(sonuc() ? 0 : 1);
