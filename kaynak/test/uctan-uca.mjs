// Uçtan uca (sahte API), sağlayıcı başına: node uctan-uca.mjs gemini | anthropic
// Anahtar gir → bağlantı testi (Gemini: model listesi) → müşteri mesajı → talep oluşur ve sınıflanır → detayda onayla →
// cevap müşteri ekranına düşer. Ayrıca: istek gövdesi/başlıkları, İşlenemedi + Yeniden Dene, ret/SAFETY, 429,
// Test Ölçümü (Gemini: hız sınırı, 429 sonrası bekleyip yeniden deneme, yarıda kesme + Devam Et), dosya ve yedek.
import fs from "node:fs";
import path from "node:path";
import { sunucu, tarayici, hataTopla, acVeKur, bekle, check, sonuc, ciktiKlasoru } from "./ortam.mjs";
import { sahteApiKur, SAHTE_GEMINI_MODELLER } from "./sahte-api.mjs";

const SAG = process.argv[2] === "anthropic" ? "anthropic" : "gemini";
const GEM = SAG === "gemini";
const ANAHTAR = GEM ? "AIzaSy-sahte-test-anahtari-0000000000000" : "sk-ant-test-sahte-anahtar-0000";
const OUT = ciktiKlasoru("uctan-uca-" + SAG);
const srv = await sunucu(GEM ? 8795 : 8791);
const { browser, ctx } = await tarayici({ viewport: { width: 1440, height: 900 } });
const api = await sahteApiKur(ctx, { mod: "ok", gecikmeMs: 900 });
const page = await ctx.newPage();
const hatalar = [];
hataTopla(page, hatalar);
const DEMO_MESAJ = "Cumartesi 15 kişilik çikolatalı pasta istiyorum, üstüne 'İyi ki doğdun Ece' yazılsın.";
// Analiz istekleri (Gemini'de bağlantı testinin şemasız küçük generateContent'i hariç)
const analizIstekleri = () => api.istekler.filter((x) => (GEM ? /:generateContent$/.test(x.yol) && !!x.govde?.generationConfig?.responseJsonSchema : x.yol === "/v1/messages"));
const sonGunluk = (page) => page.evaluate(() => Store.db.gunluk.filter((g) => g.islem === "baglanti-testi").at(-1)?.detay || "");
const GEMINI_SEMA_ANAHTARLARI = new Set(["type", "title", "description", "properties", "required", "additionalProperties", "enum", "format", "minimum", "maximum", "items", "prefixItems", "minItems", "maxItems"]);
function semaAnahtarlari(s, out = new Set()) {
  if (Array.isArray(s)) s.forEach((x) => semaAnahtarlari(x, out));
  else if (s && typeof s === "object")
    for (const [k, v] of Object.entries(s)) {
      out.add(k);
      if (k === "properties") Object.values(v).forEach((x) => semaAnahtarlari(x, out));
      else if (k === "items" || (k === "additionalProperties" && typeof v === "object")) semaAnahtarlari(v, out);
    }
  return out;
}
console.log(`  [sağlayıcı: ${SAG}]`);
try {
  await acVeKur(page, srv.url, "ornek");
  const ilkAyar = await page.evaluate(() => ({ ...Store.db.ayarlar }));
  check(ilkAyar.saglayici === "gemini" && ilkAyar.model === "", "Yeni veritabanında varsayılan sağlayıcı Gemini, model boş (listeden seçilecek)");
  check(await page.evaluate(() => Store.db.profiller.length >= 2 && Store.db.talepler.length > 0), "Örnek verilerle veritabanı kuruldu");

  // 1) Admin: sağlayıcı seçimi + anahtar (anahtar.json'da sağlayıcı alanına)
  await page.evaluate(() => goTab("admin"));
  if (!GEM) {
    await page.click('[data-sag-sec="anthropic"]');
    await bekle(page, () => Store.db.ayarlar.saglayici === "anthropic");
    check(await page.evaluate(() => Store.db.ayarlar.model === "claude-opus-5-5" && !document.querySelector("#gemini-not")), "Claude seçildi: model claude-opus-5-5, Gemini veri notu gizli");
  } else {
    const not = await page.locator("#gemini-not").innerText();
    check(/ürün geliştirmede kullanılabilir/.test(not) && /uydurma\/anonim/.test(not), "Gemini veri kullanımı notu görünüyor");
  }
  await page.fill(`#key-${SAG}`, ANAHTAR);
  await page.click(`[data-kaydet="${SAG}"]`);
  await bekle(page, () => !!AI.anahtar);
  const anahtarDosyasi = JSON.parse(await page.evaluate(async () => (await Store.readText("anahtar.json"))?.text));
  check(anahtarDosyasi[SAG] === ANAHTAR && Object.keys(anahtarDosyasi).length === 1, "Anahtar anahtar.json'a sağlayıcı alanıyla yazıldı: " + JSON.stringify(Object.keys(anahtarDosyasi)));
  await page.click("#key-test");
  await page.locator("#key-sonuc .tone-success").waitFor();
  check(true, "Bağlantıyı Test Et: " + (await page.locator("#key-sonuc").innerText()).trim());
  if (GEM) {
    const ls = api.istekler.find((x) => x.saglayici === "gemini" && x.yontem === "GET");
    check(ls && /^\/v1beta\/models\?pageSize=/.test(ls.yol) && ls.basliklar["x-goog-api-key"] === ANAHTAR && !ls.url.includes(ANAHTAR), "Model listesi: GET /v1beta/models, anahtar başlıkta, URL'de değil");
    const sec = await page.$$eval("#ai-model option", (o) => o.map((x) => x.value));
    check(sec.includes("gemini-3.8-flash") && sec.includes("gemini-3.5-flash-lite") && !sec.includes("gemini-embedding-2"), "Model listesi yalnız generateContent destekleyenler: " + sec.filter(Boolean).join(", "));
    const kt = await page.locator("#key-sonuc").innerText();
    check(/gemini-3\.5-flash-lite yanıt veriyor/.test(kt), "Bağlantı testi modele küçük generateContent gönderdi: 'gemini-3.5-flash-lite yanıt veriyor'");
    const ping = api.istekler.find((x) => x.yol === "/v1beta/models/gemini-3.5-flash-lite:generateContent" && !x.govde?.generationConfig?.responseJsonSchema);
    check(ping && ping.govde.generationConfig.maxOutputTokens === 16, "Bağlantı testi isteği küçük (maxOutputTokens 16, şemasız)");
    check(/gemini-3\.5-flash-lite/.test(await sonGunluk(page)), "Günlükte test edilen model: " + (await sonGunluk(page)));
    // Seçili model yoğun (503) → "Bağlantı tamam, model şu an yoğun"; günlükte önerilen değil seçili model
    await page.selectOption("#ai-model", "gemini-4-hydrogen");
    await bekle(page, () => Store.db.ayarlar.model === "gemini-4-hydrogen");
    api.yogunModeller = ["gemini-4-hydrogen"];
    await page.click("#key-test");
    await page.locator("#key-sonuc .tone-warning").waitFor();
    const yt = (await page.locator("#key-sonuc").innerText()).trim();
    check(/Bağlantı tamam, model şu an yoğun \(503\)/.test(yt) && /gemini-4-hydrogen şu an yoğun/.test(yt), "Seçili model yoğun: " + yt);
    const yg = await sonGunluk(page);
    check(/gemini-4-hydrogen/.test(yg) && !/gemini-3\.5-flash-lite/.test(yg), "Günlükte seçili model yazıyor (önerilen değil): " + yg);
    await page.locator("#adm-anahtar").screenshot({ path: path.join(OUT, "00b-model-yogun.png") });
    api.yogunModeller = [];
    await page.selectOption("#ai-model", "gemini-3.6-flash");
    await bekle(page, () => Store.db.ayarlar.model === "gemini-3.6-flash");
    check(true, "Listeden seçilen model ayarlar.model'e yazıldı (gemini-3.6-flash)");
    await page.selectOption("#ai-model", "");
    await bekle(page, () => Store.db.ayarlar.model === "");
  }
  await page.locator("#adm-anahtar").screenshot({ path: path.join(OUT, "00-saglayici.png") });

  // 2) Pastane profili, Müşteri Ekranı: yeni müşteri + mesaj
  await page.evaluate(() => (aktifProfilSec("pastane"), goTab("musteri")));
  await page.click("#yeni-mus");
  await page.fill("#prompt-in", "Ece'nin Annesi D.");
  await page.getByRole("button", { name: "Ekle" }).click();
  await page.locator(".phone textarea").fill(DEMO_MESAJ);
  await page.screenshot({ path: path.join(OUT, "01-mesaj-yaziliyor.png") });
  await page.locator(".phone .send").click();
  await bekle(page, () => document.querySelectorAll(".phone .bubble.out").length === 1);
  check(true, "Mesaj telefonda görünüyor");
  await bekle(page, () => AI.calisan.size === 1);
  await page.screenshot({ path: path.join(OUT, "02-analiz-ediliyor.png") });
  await bekle(page, () => AI.calisan.size === 0);
  const t = await page.evaluate(() => Store.db.talepler.at(-1));
  check(t.tur === "siparis" && t.bilgiler.urun === "Çikolatalı Yaş Pasta" && t.bilgiler.adet === 1 && t.bilgiler.tarih === "2026-12-05", `Talep sınıflandı: ${t.tur}, ürün katalog adıyla eşlendi (${t.bilgiler.urun}), adet ${t.bilgiler.adet}, tarih ${t.bilgiler.tarih}`);
  check(t.eksikBilgiler.includes("saat") && t.durum === "yeni" && t.ai?.saglayici === SAG && t.ai.sureMs > 0, `Eksik bilgi: ${t.eksikBilgiler.join(", ")}; durum ${t.durum}; ai ${t.ai?.saglayici} ${t.ai?.model} ${t.ai?.sureMs} ms ${t.ai?.girdiToken}/${t.ai?.ciktiToken} token`);

  // 3) İstek gövdesi ve başlıkları
  const ist = analizIstekleri()[0];
  if (GEM) {
    const g = ist.govde;
    fs.writeFileSync(path.join(OUT, "gemini-istek-govdesi.json"), JSON.stringify({ url: ist.url, basliklar: { "x-goog-api-key": "(gizlendi)", "content-type": ist.basliklar["content-type"] }, govde: g }, null, 2));
    check(ist.yol === "/v1beta/models/gemini-3.5-flash-lite:generateContent" && ist.yontem === "POST", "Otomatik model (öneri, en yeni flash-lite) kullanıldı: " + ist.yol);
    check(await page.evaluate(() => Store.db.ayarlar.model === "gemini-3.5-flash-lite"), "Önerilen model ayarlar.model'e yazıldı");
    check(ist.basliklar["x-goog-api-key"] === ANAHTAR && !ist.url.includes(ANAHTAR) && !/[?&]key=/.test(ist.url), "Anahtar x-goog-api-key başlığında; URL'de anahtar yok");
    check(JSON.stringify(Object.keys(g).sort()) === '["contents","generationConfig","systemInstruction"]', "Gövde alanları: systemInstruction, contents, generationConfig");
    check(g.generationConfig.responseMimeType === "application/json" && g.generationConfig.responseJsonSchema?.type === "object" && Object.keys(g.generationConfig).length === 2, "generationConfig: responseMimeType application/json + responseJsonSchema (başka ayar yok)");
    const s = g.generationConfig.responseJsonSchema;
    const anahtarlar = [...semaAnahtarlari(s)];
    check(anahtarlar.every((k) => GEMINI_SEMA_ANAHTARLARI.has(k) || /^[a-z_]+$/.test(k)), "Şemada yalnız Gemini'nin desteklediği anahtarlar: " + anahtarlar.filter((k) => GEMINI_SEMA_ANAHTARLARI.has(k)).join(", "));
    check(s.properties.tur.enum.includes("tadim_randevusu") && ["urun", "adet", "tarih", "saat", "kisi_sayisi"].every((a) => a in s.properties.bilgiler.properties) && s.required.length === 8 && s.required.includes("hitap") && s.required.includes("bilinmeyen_konu"), "Şema: tur enum profil kodları, bilgiler profil + standart alanlar, 8 zorunlu alan (hitap ve bilinmeyen_konu dahil)");
    check(/İŞLETME PROFİLİ/.test(g.systemInstruction.parts[0].text) && /Talep türü seçimi/.test(g.systemInstruction.parts[0].text), "systemInstruction: ortak sistem istemi (Ek A kuralları + profil)");
    check(g.contents.length === 1 && g.contents[0].role === "user" && /Mesaj zamanı: \d{4}-\d{2}-\d{2}/.test(g.contents[0].parts[0].text) && /<yeni_mesaj>/.test(g.contents[0].parts[0].text), "contents: tek user içeriği (mesaj zamanı + takvim + yeni mesaj)");
    check(t.ai.girdiToken === 2050 && t.ai.ciktiToken === 240 && t.ai.model === "gemini-3.5-flash-lite" && !t.ai.yedekModel, "Token usageMetadata'dan: promptTokenCount 2050, candidatesTokenCount 240");
  } else {
    const g = ist.govde;
    check(g.model === "claude-opus-5-5", "model: " + g.model);
    check(g.output_config?.effort === "low" && g.output_config?.format?.type === "json_schema", "output_config: effort low + format json_schema");
    check(!("thinking" in g) && !("temperature" in g) && !("top_p" in g), "thinking / temperature / top_p gönderilmedi");
    check(g.messages.length === 1 && g.messages[0].role === "user", "Prefill yok (tek user mesajı)");
    check(g.fallbacks === "default" && /server-side-fallback-2026-07-01/.test(ist.basliklar["anthropic-beta"] || ""), "Ret yedeği: fallbacks default + beta başlığı " + ist.basliklar["anthropic-beta"]);
    check(!("betas" in g), "betas gövdeye değil başlığa yazıldı (beta uç noktası: " + ist.yol + ")");
    check(g.system?.[0]?.cache_control?.type === "ephemeral" && /İŞLETME PROFİLİ/.test(g.system[0].text), "Sistem istemi profilden kuruldu ve önbelleğe işaretli");
    const s = g.output_config.format.schema;
    check(s.additionalProperties === false && s.properties.bilgiler.additionalProperties === false && s.properties.bilgiler.required.length === Object.keys(s.properties.bilgiler.properties).length, "Şema: additionalProperties false, tüm bilgi alanları required");
    check(s.properties.tur.enum.includes("tadim_randevusu") && ["urun", "adet", "tarih", "saat", "kisi_sayisi"].every((a) => a in s.properties.bilgiler.properties), "Şema: tur enum profil kodları, bilgiler profil alanları + standart alanlar");
    check(/Mesaj zamanı: \d{4}-\d{2}-\d{2}/.test(g.messages[0].content) && /<yeni_mesaj>/.test(g.messages[0].content), "Değişken bölüm sonda: mesaj zamanı + takvim + yeni mesaj");
    check(ist.basliklar["anthropic-dangerous-direct-browser-access"] === "true", "Tarayıcı erişim başlığı (dangerouslyAllowBrowser)");
  }
  // İki sağlayıcıda istem ve şema aynı kaynaktan: sistem istemi ve şema profil fonksiyonlarıyla birebir
  const ortak = await page.evaluate(() => { const p = profilById("pastane"); return { sistem: sistemIstemi(p), sema: JSON.stringify(geminiSemasi(ciktiSemasi(p))), semaHam: JSON.stringify(ciktiSemasi(p)) }; });
  check(api.analizler[0].sistem === ortak.sistem && JSON.stringify(api.analizler[0].sema) === (GEM ? ortak.sema : ortak.semaHam), "Gönderilen istem ve şema ortak fonksiyonlardan (sistemIstemi, ciktiSemasi)");

  // 4) Gelen Talepler → Talep Detayı → Onayla ve Gönder
  await page.evaluate(() => goTab("talepler"));
  await page.locator(`tr[data-talep="${t.id}"]`).waitFor();
  check((await page.locator(`tr[data-talep="${t.id}"]`).innerText()).includes("Eksik"), "Listede eksik bilgi uyarısı var");
  await page.screenshot({ path: path.join(OUT, "03-gelen-talepler.png") });
  await page.locator(`tr[data-talep="${t.id}"]`).click();
  await page.locator("[data-cevap]").waitFor();
  check((await page.locator("[data-cevap]").inputValue()).includes("saat kaçta"), "Cevap önerisi eksik saati soruyor");
  check(await page.locator('.kv.eksik input[data-alan="saat"]').isVisible(), "Eksik alan (saat) vurgulu");
  await page.screenshot({ path: path.join(OUT, "04-talep-detayi.png") });
  await page.locator("[data-cevap]").fill((await page.locator("[data-cevap]").inputValue()) + " 🎂");
  await page.getByRole("button", { name: "Onayla ve Gönder" }).click();
  await bekle(page, (id) => Store.db.talepler.find((x) => x.id === id).durum === "yanitlandi", t.id);
  check(true, "Talep durumu Yanıtlandı");
  // Siparişin varsayılan birimi (mutfak) var ama zorunlu "saat" eksik: aktarım diyaloğu açılmaz, talep "Bilgi bekleniyor"
  await page.locator("[data-bilgi-bekliyor]").waitFor();
  check(!(await page.locator(".modal #ak-birim").count()) && (await page.evaluate((id) => bilgiBekliyor(talepById(id)) && aktarimEksikleri(talepById(id)).join() === "saat", t.id)), "Saat eksik: aktarım diyaloğu açılmadı, talep 'Bilgi bekleniyor' (saat)");
  check(!(await page.locator("[data-aktar]").count()), "Bilgi eksikken 'Birime Aktar' butonu yok");
  check((await page.evaluate((id) => aktarimDialog(id).then((r) => r === null && !document.querySelector(".modal #ak-birim")), t.id)), "Bilgi eksikken aktarım diyaloğu açılmıyor (uyarı veriliyor)");
  // Esnaf saati (ör. telefonda öğrendi) Bilgiler bölümüne girer → "Aktarım bekliyor" + Birime Aktar → diyalog önceden dolu
  await page.locator('input[data-alan="saat"]').fill("14:00");
  await page.locator('input[data-alan="saat"]').dispatchEvent("change");
  await page.locator("[data-aktarim-bekliyor] [data-aktar]").click();
  await page.locator(".modal #ak-birim").waitFor();
  const dlg = await page.evaluate(() => ({ birim: $("#ak-birim").value, baslik: $("#ak-baslik").value, tarih: $("#ak-tarih").value, saat: $("#ak-saat").value }));
  check(dlg.birim === "mutfak" && /Çikolatalı Yaş Pasta/.test(dlg.baslik) && dlg.tarih === "2026-12-05" && dlg.saat === "14:00", `Saat girilince aktarım diyaloğu önceden dolu: ${dlg.birim}, "${dlg.baslik}", ${dlg.tarih} ${dlg.saat}`);
  await page.getByRole("button", { name: "Vazgeç" }).click();
  await page.locator("[data-aktarim-bekliyor]").waitFor();
  check(await page.evaluate((id) => aktarimBekliyor(talepById(id)) && !bilgiBekliyor(talepById(id)) && !talepGorevleri(id).length, t.id), "'Vazgeç' → görev açılmadı, talep 'Aktarım bekliyor'");

  // 5) Cevap müşteri ekranına düştü
  await page.evaluate(() => goTab("musteri"));
  await page.locator(".phone .bubble.in").last().waitFor();
  const gelen = await page.locator(".phone .bubble.in").last().innerText();
  check(gelen.includes("İyi ki doğdun Ece") && gelen.includes("🎂"), "Onaylanan (düzenlenmiş) cevap müşteri telefonunda");
  await page.screenshot({ path: path.join(OUT, "05-cevap-musteride.png") });

  // 6) Müşteri saati yanıtlar → aynı talebe eklenir, yeniden analiz
  await page.locator(".phone textarea").fill("Saat 14:00 olsun lütfen");
  await page.locator(".phone .send").click();
  await bekle(page, () => AI.calisan.size === 0 && Store.db.mesajlar.at(-1).yon === "gelen");
  await bekle(page, () => AI.calisan.size === 0);
  const t2 = await page.evaluate((id) => Store.db.talepler.find((x) => x.id === id), t.id);
  check(t2.mesajIdleri.length === 3 && t2.durum === "yeni", `Yanıt aynı talebe eklendi (${t2.mesajIdleri.length} mesaj), durum yeniden Yeni`);
  check(/<onceki_konusma>[\s\S]*çikolatalı pasta[\s\S]*saat kaçta/.test(api.analizler.at(-1).kullanici), "İkinci analizde önceki konuşma istemde");

  // 7) Yapay zeka hatası (geçersiz anahtar) → rozet + Yeniden Dene → başarı
  api.mod = GEM ? "anahtar" : "401";
  await page.locator(".phone textarea").fill("Glutensiz pastanız var mı?");
  await page.locator(".phone .send").click();
  await bekle(page, () => AI.calisan.size === 0 && !!Store.db.talepler.find((x) => x.ai?.hata));
  const hataT = await page.evaluate(() => Store.db.talepler.find((x) => x.ai?.hata));
  check((GEM ? /Gemini API anahtarı geçersiz/ : /API anahtarı geçersiz/).test(hataT.ai.hata) && hataT.durum === "yeni" && hataT.ai.saglayici === SAG, `${GEM ? "400 API_KEY_INVALID" : "401"} → Türkçe hata, durum yeni: ${hataT.ai.hata}`);
  await page.evaluate(() => goTab("talepler"));
  check((await page.locator(`tr[data-talep="${hataT.id}"]`).innerText()).includes("İşlenemedi"), "Listede 'İşlenemedi' rozeti");
  await page.locator(`tr[data-talep="${hataT.id}"]`).click();
  await page.screenshot({ path: path.join(OUT, "07-ai-hatasi.png") });
  if (GEM) {
    // 429: ücretsiz katman sınırı → retryDelay'li Türkçe ileti
    api.mod = "ok";
    api.kota429 = 1;
    api.retryDelay = "37s";
    await page.getByRole("button", { name: "Yeniden Dene" }).click();
    await bekle(page, (id) => !AI.calisan.size && /sınırına/.test(Store.db.talepler.find((y) => y.id === id).ai.hata || ""), hataT.id);
    const h429 = await page.evaluate((id) => Store.db.talepler.find((y) => y.id === id).ai.hata, hataT.id);
    check(h429 === "Ücretsiz kullanım sınırına ulaşıldı, 37 sn sonra tekrar deneyin.", "429 → " + h429);
    await page.locator(".callout.tone-danger").waitFor();
    await page.screenshot({ path: path.join(OUT, "07b-429.png") });
  }
  api.mod = "ok";
  await page.getByRole("button", { name: "Yeniden Dene" }).click();
  await bekle(page, (id) => { const x = Store.db.talepler.find((y) => y.id === id); return !AI.calisan.size && x.tur && !x.ai.hata; }, hataT.id);
  check(true, "Yeniden Dene sonrası talep analiz edildi");

  // 8) Ret (Claude: refusal; Gemini: finishReason SAFETY) → anlaşılır hata
  api.mod = GEM ? "safety" : "refusal";
  await page.getByRole("button", { name: "Yeniden Analiz Et" }).click();
  await bekle(page, (id) => !AI.calisan.size && !!Store.db.talepler.find((y) => y.id === id).ai.hata, hataT.id);
  const retH = await page.evaluate((id) => Store.db.talepler.find((y) => y.id === id).ai.hata, hataT.id);
  check(/güvenlik nedeniyle/.test(retH), `${GEM ? "finishReason SAFETY" : "stop_reason refusal"} → ${retH}`);
  api.mod = "ok";

  if (GEM) {
    // 8b) Seçili model 503 (yoğun) → aynı istek sıradaki modelle; başarılı model ai.model'e, detayda not
    const listeOnce = api.istekler.filter((x) => x.yontem === "GET").length;
    api.gecikmeMs = 150;
    api.yogunModeller = ["gemini-3.5-flash-lite"];
    const once8b = analizIstekleri().length;
    await page.getByRole("button", { name: "Yeniden Analiz Et" }).click();
    await bekle(page, (id) => { const x = Store.db.talepler.find((y) => y.id === id); return !AI.calisan.size && !x.ai.hata && x.ai.yedekModel; }, hataT.id, { timeout: 30000 });
    const yt = await page.evaluate((id) => Store.db.talepler.find((y) => y.id === id), hataT.id);
    const yollar = analizIstekleri().slice(once8b).map((x) => x.yol.replace("/v1beta/models/", "").replace(":generateContent", ""));
    check(yt.ai.model === "gemini-flash-lite-latest" && yt.ai.istenenModel === "gemini-3.5-flash-lite" && /503 yoğun/.test(yt.ai.yedekNedeni) && yt.tur, `İlk model 503 → ikinci model 200: ai.model ${yt.ai.model}, istenen ${yt.ai.istenenModel}, neden "${yt.ai.yedekNedeni}"`);
    check(JSON.stringify(yollar) === JSON.stringify(["gemini-3.5-flash-lite", "gemini-3.5-flash-lite", "gemini-flash-lite-latest"]), "İstek sırası (5xx'te bir kısa yeniden deneme, sonra yedek): " + yollar.join(" → "));
    check(api.istekler.filter((x) => x.yontem === "GET").length === listeOnce, "Model listesi yeniden çekilmedi (oturum önbelleği)");
    check(await page.evaluate(() => Store.db.ayarlar.model === "gemini-3.5-flash-lite"), "Seçili model ayarı değişmedi (yedek yalnız bu istek için)");
    const not = (await page.locator(".yedek-not").innerText()).trim();
    check(/Yedek model kullanıldı: gemini-flash-lite-latest \(gemini-3\.5-flash-lite yoğundu/.test(not), "Talep detayında not: " + not);
    await page.screenshot({ path: path.join(OUT, "07c-yedek-model.png") });
    // 8c) Tüm modeller 503 → en çok 4 model denenir, anlaşılır ileti
    api.yogunModeller = SAHTE_GEMINI_MODELLER.map((m) => m.name.replace("models/", ""));
    const once8c = analizIstekleri().length;
    await page.getByRole("button", { name: "Yeniden Analiz Et" }).click();
    await bekle(page, (id) => !AI.calisan.size && !!Store.db.talepler.find((y) => y.id === id).ai.hata, hataT.id, { timeout: 40000 });
    const hy = await page.evaluate((id) => Store.db.talepler.find((y) => y.id === id).ai, hataT.id);
    const denenen = [...new Set(analizIstekleri().slice(once8c).map((x) => x.yol.replace("/v1beta/models/", "").replace(":generateContent", "")))];
    check(hy.hataKodu === "yogun" && hy.hata.startsWith("Gemini modelleri şu an yoğun (denenen: gemini-3.5-flash-lite (503 yoğun), gemini-flash-lite-latest (503 yoğun), gemini-3.8-flash (503 yoğun), gemini-3.6-flash (503 yoğun)).") && /Yeniden Dene'ye basın ya da Admin'den Claude'a geçin/.test(hy.hata), "Tüm modeller 503 → " + hy.hata);
    check(denenen.length === 4 && !denenen.some((m) => /pro|preview|tts|hydrogen/.test(m)), "En çok 4 model denendi (pro/preview/tts yok): " + denenen.join(", "));
    await page.locator(".callout.tone-danger").waitFor();
    await page.screenshot({ path: path.join(OUT, "07d-hepsi-yogun.png") });
    api.yogunModeller = [];
    api.gecikmeMs = 900;
    await page.getByRole("button", { name: "Yeniden Dene" }).click();
    await bekle(page, (id) => { const x = Store.db.talepler.find((y) => y.id === id); return !AI.calisan.size && !x.ai.hata; }, hataT.id);
    check(await page.evaluate((id) => !Store.db.talepler.find((y) => y.id === id).ai.yedekModel, hataT.id), "Model yeniden yanıt verince yedek notu kalkar");
  }

  // 9) Test Ölçümü
  await page.evaluate(() => goTab("admin"));
  await page.selectOption("#olc-profil", "pastane");
  api.gecikmeMs = 150;
  if (!GEM) {
    await page.fill("#olc-limit", "6");
    await page.locator("#olc-limit").dispatchEvent("change");
    await page.click("#olc-basla");
    await bekle(page, () => !OLCUM.calisiyor && Store.db.olcumler.length > 0, null, { timeout: 30000 });
    const olc = await page.evaluate(() => Store.db.olcumler.at(-1));
    check(olc.ornekSayisi === 6 && Math.abs(olc.siniflandirmaDogrulugu - 5 / 6) < 1e-9 && olc.bilgiDogrulugu === 1 && olc.tahminiMaliyetUsd > 0, `Ölçüm: ${olc.ornekSayisi} örnek, sınıflandırma ${(olc.siniflandirmaDogrulugu * 100).toFixed(1)}%, bilgi ${(olc.bilgiDogrulugu * 100).toFixed(1)}%, ${olc.toplamGirdiToken}/${olc.toplamCiktiToken} token, $${olc.tahminiMaliyetUsd?.toFixed(4)}`);
  } else {
    // a) Hız sınırı (dakikada 30 → 2 sn arayla) + bir 429 (retryDelay 1 sn) → bekleyip aynı örneği yeniden dener
    await page.fill("#olc-limit", "4");
    await page.locator("#olc-limit").dispatchEvent("change");
    await page.fill("#olc-rpm", "30");
    await page.locator("#olc-rpm").dispatchEvent("change");
    api.kota429 = 1;
    api.retryDelay = "1s";
    const once = analizIstekleri().length;
    await page.click("#olc-basla");
    await page.locator("#olc-durum").filter({ hasText: /sn/ }).waitFor({ timeout: 10000 });
    const durumMetni = await page.locator("#olc-durum").innerText();
    await bekle(page, () => !OLCUM.calisiyor && Store.db.olcumler.length > 0, null, { timeout: 40000 });
    const olc = await page.evaluate(() => Store.db.olcumler.at(-1));
    const istler = analizIstekleri().slice(once);
    const araliklar = istler.slice(1).map((x, i) => x.zaman - istler[i].zaman);
    check(olc.ornekSayisi === 4 && !olc.kismi && Math.abs(olc.siniflandirmaDogrulugu - 3 / 4) < 1e-9 && olc.bilgiDogrulugu === 1, `Ölçüm: ${olc.ornekSayisi}/${olc.toplamOrnek} örnek, sınıflandırma ${(olc.siniflandirmaDogrulugu * 100).toFixed(1)}%, bilgi ${(olc.bilgiDogrulugu * 100).toFixed(1)}%`);
    check(istler.length === 5, `429 alan örnek bekleyip yeniden denendi: 4 örnek için ${istler.length} istek`);
    check(araliklar.every((ms) => ms >= 950) && araliklar.filter((ms) => ms >= 1900).length >= 3, "Hız sınırı: istek aralıkları " + araliklar.map((ms) => (ms / 1000).toFixed(1) + " sn").join(", ") + " (dakikada 30 = 2 sn; 429 sonrası retryDelay 1 sn)");
    check(/sn/.test(durumMetni), "Bekleme durumu ekranda: " + durumMetni.trim());
    check(olc.saglayici === "gemini" && olc.model === "gemini-3.5-flash-lite" && olc.sonuclar.every((s) => s.model === "gemini-3.5-flash-lite") && olc.efor === null && olc.tahminiMaliyetUsd === 0 && olc.ucretsizKatman === true, `Ölçüm kaydı: saglayici ${olc.saglayici}, model ${olc.model} (sonuclar[].model dolu), maliyet ${olc.tahminiMaliyetUsd} (ücretsiz katman)`);
    check((await page.locator("#olc-gecmis").innerText()).includes("0 $ (ücretsiz katman)"), "Önceki ölçümler tablosunda maliyet '0 $ (ücretsiz katman)'");
    // b) Yarıda kesme → kısmi kayıt veritabanında → Devam Et ile tamamlanır (biten örnekler yeniden gönderilmez)
    await page.fill("#olc-limit", "5");
    await page.locator("#olc-limit").dispatchEvent("change");
    await page.fill("#olc-rpm", "60");
    await page.locator("#olc-rpm").dispatchEvent("change");
    const n0 = await page.evaluate(() => Store.db.olcumler.length);
    await page.click("#olc-basla");
    await bekle(page, (n) => Store.db.olcumler.length === n + 1 && Store.db.olcumler.at(-1).ornekSayisi >= 2, n0, { timeout: 20000 });
    await page.click("#olc-dur");
    await bekle(page, () => !OLCUM.calisiyor, null, { timeout: 20000 });
    await page.evaluate(() => Store.saveNow());
    const kismi = JSON.parse(await page.evaluate(async () => (await Store.readText("veritabani.json")).text)).olcumler.at(-1);
    check(kismi.kismi === true && kismi.ornekSayisi >= 2 && kismi.ornekSayisi < 5 && kismi.toplamOrnek === 5, `Durdurulan ölçüm kısmi kaydedildi (dosyada): ${kismi.ornekSayisi}/${kismi.toplamOrnek}`);
    await page.locator(`[data-olc-devam="${kismi.id}"]`).waitFor();
    await page.locator("#adm-olcum").screenshot({ path: path.join(OUT, "08a-kismi-olcum.png") });
    const onceDevam = analizIstekleri().length;
    await page.click(`[data-olc-devam="${kismi.id}"]`);
    await bekle(page, (id) => !OLCUM.calisiyor && Store.db.olcumler.find((x) => x.id === id)?.kismi === false, kismi.id, { timeout: 30000 });
    const tam = await page.evaluate((id) => Store.db.olcumler.find((x) => x.id === id), kismi.id);
    const devamIstek = analizIstekleri().length - onceDevam;
    check(tam.ornekSayisi === 5 && tam.sonuclar.length === 5 && devamIstek === 5 - kismi.ornekSayisi && (await page.evaluate((n) => Store.db.olcumler.length === n + 1, n0)), `Devam Et: aynı kayıt tamamlandı (${tam.ornekSayisi}/5), yalnız kalan ${devamIstek} örnek gönderildi`);
  }
  const olc = await page.evaluate(() => Store.db.olcumler.at(-1));
  check(olc.deneme && !olc.nihai && olc.setBoyutu > olc.ornekSayisi && olc.sonuclar[0].alanlar.length > 0, "Sınırlı ölçüm deneme olarak kaydedildi, alan ayrıntıları saklandı");
  check(["id", "zaman", "profilId", "saglayici", "model", "efor", "ornekSayisi", "siniflandirmaDogrulugu", "bilgiDogrulugu", "ortSureMs", "toplamGirdiToken", "toplamCiktiToken", "sonuclar"].every((k) => k in olc) && ["id", "beklenenTur", "bulunanTur", "dogruAlan", "beklenenAlan", "sureMs", "model"].every((k) => k in olc.sonuclar[0]), "Ölçüm kaydı sözleşme §5 alanlarını içeriyor (saglayici, sonuclar[].model dahil)");
  await page.locator("#adm-olcum").scrollIntoViewIfNeeded();
  await page.locator("#adm-olcum").screenshot({ path: path.join(OUT, "08-test-olcumu.png") });

  // 10) Veritabanı dosyası diskte, anahtar veritabanında yok
  await page.evaluate(() => Store.saveNow());
  const dosya = await page.evaluate(async () => JSON.parse((await Store.readText("veritabani.json")).text));
  check(dosya.uygulama === "esnaf-asistani" && dosya.ayarlar.saglayici === SAG && dosya.talepler.length === (await page.evaluate(() => Store.db.talepler.length)), `veritabani.json güncel (ayarlar.saglayici ${dosya.ayarlar.saglayici}, model ${dosya.ayarlar.model})`);
  check(!JSON.stringify(dosya).includes(ANAHTAR), "API anahtarı veritabanına yazılmadı");
  check(!JSON.stringify(dosya).includes('"_yeni"'), "Oturum içi alanlar dosyaya yazılmadı");

  // 11) Yedek al → yedek/ klasöründe; dosya adında Windows'ta geçersiz karakter yok
  await page.click("#yedek-al");
  await bekle(page, () => [...document.querySelectorAll("#yedek-liste [data-geri]")].some((b) => b.dataset.geri.endsWith("-elle.json")));
  const yedekler = await page.evaluate(async () => (await Store.yedekler()).map((y) => y.ad));
  check(yedekler.some((a) => a.endsWith("-elle.json")) && yedekler.every((a) => !/[<>:"/\\|?*]/.test(a)), "Elle yedek alındı, adlarda Windows'ta geçersiz karakter yok: " + yedekler[0]);
  const yedekIcerik = await page.evaluate(async (ad) => Store.yedekOku(ad), yedekler.find((a) => a.endsWith("-elle.json")));
  check(!yedekIcerik.includes(ANAHTAR), "Anahtar yedekte yok");

  // 12) Yedekleme başarısız olduğunda örnek yükleme ve sıfırlama mevcut kayıtları korur.
  const korunan = await page.evaluate(() => {
    Store.backup = async () => { throw new Error("Deneme yedekleme hatası"); };
    return JSON.stringify(Store.db.talepler);
  });
  for (const [dugme, baslik] of [["#ornek-yukle", "Yükleme durdu"], ["#sifirla", "Sıfırlama durdu"]]) {
    await page.click(dugme);
    await page.click(".modal-foot button:last-child");
    await page.getByRole("dialog", { name: baslik }).waitFor({timeout:5000});
    check(await page.evaluate(() => JSON.stringify(Store.db.talepler)) === korunan, baslik + ", talepler korundu");
    await page.click(".modal-foot button:last-child");
  }
} catch (e) {
  check(false, "Beklenmeyen hata: " + e.message);
  await page.screenshot({ path: path.join(OUT, "hata.png") }).catch(() => {});
}
check(hatalar.length === 0, "Konsolda JS hatası yok" + (hatalar.length ? ": " + hatalar.join(" | ") : ""));
await browser.close();
srv.kapat();
process.exit(sonuc() ? 0 : 1);
