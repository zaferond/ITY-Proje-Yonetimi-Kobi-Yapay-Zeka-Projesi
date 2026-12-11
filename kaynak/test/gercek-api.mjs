// Gerçek ağ (sahte yanıt YOK): geçersiz anahtarla Gemini (generativelanguage.googleapis.com) ve Claude
// (api.anthropic.com) uç noktalarına tarayıcıdan gerçek istek. İstekler CSP'ye takılmadan gider, CORS geçer, beklenen
// hata kodu (Gemini 400 API_KEY_INVALID, Claude 401) Türkçe iletiye dönüşür. Gemini gövde alanları önce doğrulandığı
// için (anahtardan önce) "API_KEY_INVALID" yanıtı, gönderdiğimiz alan adlarının gerçek API'ce tanındığını da gösterir.
// Başka adrese istek CSP ile engellenir.
// Ayrıca uygulama file:// ile açılınca açılış ekranı hatasız çizilir. İnternet gerektirir.
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { PROJ, HTML, sunucu, tarayici, hataTopla, acVeKur, bekle, check, sonuc, ciktiKlasoru } from "./ortam.mjs";

const OUT = ciktiKlasoru("gercek-api");
const srv = await sunucu(8793);
const { browser, ctx } = await tarayici();
const page = await ctx.newPage();
const hatalar = [];
hataTopla(page, hatalar);
const csp = [];
page.on("console", (m) => /Content Security Policy/i.test(m.text()) && csp.push(m.text()));
const yanitlar = [];
const geminiYanitlar = [];
page.on("response", async (r) => {
  if (r.url().startsWith("https://api.anthropic.com")) yanitlar.push(`${r.request().method()} ${new URL(r.url()).pathname} → ${r.status()}`);
  if (r.url().startsWith("https://generativelanguage.googleapis.com") && r.request().method() !== "OPTIONS") {
    const u = new URL(r.url());
    geminiYanitlar.push({ istek: `${r.request().method()} ${u.pathname}${u.search}`, anahtarUrldeMi: r.url().includes("AIzaSy"), status: r.status(), govde: await r.json().catch(() => null) });
  }
});
try {
  await acVeKur(page, srv.url, "ornek");
  await page.evaluate(() => goTab("admin"));

  // --- Gemini (varsayılan sağlayıcı) ---
  await page.fill("#key-gemini", "AIzaSy-gecersiz-test-anahtari-000000000");
  await page.click('[data-kaydet="gemini"]');
  await bekle(page, () => AI.anahtarlar.gemini !== "");
  await page.click("#key-test");
  // Bu ağda Google uç noktasına ilk bağlantı bir kez 30 sn'yi aştı (aralıklı); uygulamanın kendi zaman aşımı 120 sn
  await page.locator("#key-sonuc .tone-danger, #key-sonuc .tone-success, #key-sonuc .tone-warning").waitFor({ timeout: 120000 });
  const gt = (await page.locator("#key-sonuc").innerText()).trim();
  check(/Gemini API anahtarı geçersiz/.test(gt), "Gemini bağlantı testi (gerçek GET /v1beta/models): " + gt);
  await page.locator("#adm-anahtar").screenshot({ path: path.join(OUT, "gemini-baglanti-testi-400.png") });
  // Model adı listeden seçilemediği için (anahtar geçersiz) elle verilir; anahtar denetimi model çözümünden önce yapılır
  await page.evaluate(() => {
    Store.db.ayarlar.model = "gemini-flash-latest";
    aktifProfilSec("pastane");
    const m = musteriEkle("pastane", "Test G.");
    mesajGonder(m.id, "Cumartesi 12 kişilik meyveli pasta istiyorum");
  });
  await bekle(page, () => AI.calisan.size === 0 && !!Store.db.talepler.at(-1).ai?.hata, null, { timeout: 40000 });
  const gtl = await page.evaluate(() => Store.db.talepler.at(-1));
  check(gtl.durum === "yeni" && gtl.ai.saglayici === "gemini" && /Gemini API anahtarı geçersiz/.test(gtl.ai.hata), `Gemini analiz (gerçek POST generateContent): durum ${gtl.durum}, ai.hata "${gtl.ai.hata}"`);
  const gc = geminiYanitlar.find((x) => /:generateContent$/.test(x.istek));
  const gm = geminiYanitlar.find((x) => /^GET \/v1beta\/models\?/.test(x.istek));
  const neden = (y) => y?.govde?.error?.details?.find((d) => d.reason)?.reason;
  check(gm?.status === 400 && neden(gm) === "API_KEY_INVALID", `Gerçek yanıt: ${gm?.istek} → ${gm?.status} ${neden(gm)}`);
  check(gc?.status === 400 && neden(gc) === "API_KEY_INVALID" && !/Unknown name|Invalid JSON payload/.test(gc?.govde?.error?.message || ""), `Gerçek yanıt: ${gc?.istek} → ${gc?.status} ${neden(gc)} (gövde alanları reddedilmedi: systemInstruction, contents, generationConfig.responseMimeType/responseJsonSchema)`);
  check(geminiYanitlar.every((x) => !x.anahtarUrldeMi), "Gerçek isteklerde anahtar URL'de yok (x-goog-api-key başlığında)");
  fs.writeFileSync(path.join(OUT, "gemini-gercek-yanitlar.json"), JSON.stringify(geminiYanitlar, null, 2));

  // --- Claude ---
  await page.evaluate(() => goTab("admin"));
  await page.click('[data-sag-sec="anthropic"]');
  await bekle(page, () => Store.db.ayarlar.saglayici === "anthropic");
  await page.fill("#key-anthropic", "sk-ant-gecersiz-test-anahtari");
  await page.click('[data-kaydet="anthropic"]');
  await bekle(page, () => !!AI.anahtar);
  await page.click("#key-test");
  await page.locator("#key-sonuc .tone-danger, #key-sonuc .tone-success").waitFor({ timeout: 30000 });
  const t = (await page.locator("#key-sonuc").innerText()).trim();
  check(/API anahtarı geçersiz/.test(t), "Bağlantı testi (gerçek istek): " + t);
  await page.locator("#adm-anahtar").screenshot({ path: path.join(OUT, "baglanti-testi-401.png") });

  // Mesaj → gerçek messages çağrısı → 401 → talep durum "yeni" + ai.hata, "İşlenemedi" rozeti
  await page.evaluate(() => {
    aktifProfilSec("pastane");
    const m = musteriEkle("pastane", "Test K.");
    mesajGonder(m.id, "Yarın 12 kişilik meyveli pasta istiyorum");
  });
  await bekle(page, () => AI.calisan.size === 0 && !!Store.db.talepler.at(-1).ai?.hata, null, { timeout: 40000 });
  const tl = await page.evaluate(() => Store.db.talepler.at(-1));
  check(tl.durum === "yeni" && /API anahtarı geçersiz/.test(tl.ai.hata), `Analiz 401: durum ${tl.durum}, ai.hata "${tl.ai.hata}"`);
  await page.evaluate((id) => goTab("talepler", id), tl.id);
  await page.locator(".callout.tone-danger").waitFor();
  await page.screenshot({ path: path.join(OUT, "islenemedi-401.png") });
  check(yanitlar.some((x) => /GET \/v1\/models\/claude-opus-5-5 → 401/.test(x)) && yanitlar.some((x) => /POST \/v1\/messages → 401/.test(x)), "Gerçek yanıtlar: " + yanitlar.join("; "));

  // CSP: başka adrese istek engellenir
  const baska = await page.evaluate(async () => {
    try {
      await fetch("https://example.com/");
      return "gitti";
    } catch (e) {
      return "engellendi: " + e.message;
    }
  });
  check(baska.startsWith("engellendi") && csp.some((x) => /example\.com/.test(x) && /connect-src/.test(x)), "CSP başka adrese isteği engelledi (" + baska + ")");
  check(!csp.some((x) => /(Connecting to|cannot load) '?https:\/\/(api\.anthropic\.com|generativelanguage\.googleapis\.com)/.test(x)), "api.anthropic.com ve generativelanguage.googleapis.com istekleri CSP'ye takılmadı");
} catch (e) {
  check(false, "Beklenmeyen hata: " + e.message);
  await page.screenshot({ path: path.join(OUT, "hata.png") }).catch(() => {});
}
const beklenmeyen = hatalar.filter((x) => !/example\.com/.test(x));
check(beklenmeyen.length === 0, "Konsolda (bilerek yapılan example.com CSP denemesi dışında) JS hatası yok" + (beklenmeyen.length ? ": " + beklenmeyen.join(" | ") : ""));

// file:// ile açılış (kullanıcının gerçek kullanımı): açılış ekranı çizilir, betikler CSP özetleriyle çalışır
const p2 = await ctx.newPage();
const h2 = [];
hataTopla(p2, h2);
await p2.goto(pathToFileURL(path.join(PROJ, HTML)).href);
await p2.locator("#btn-klasor").waitFor({ timeout: 10000 }).catch(() => {});
check(await p2.locator("#btn-klasor").isVisible(), "file:// açılış: 'Klasörü Seç' ekranı çizildi");
check(h2.length === 0, "file:// açılışta JS/CSP hatası yok" + (h2.length ? ": " + h2.join(" | ") : ""));
await p2.screenshot({ path: path.join(OUT, "file-acilis.png") });
await browser.close();
srv.kapat();
process.exit(sonuc() ? 0 : 1);
