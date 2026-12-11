// Sistem güncellemesi bildirimi: klasördeki esnafasistani.html'in generator sürümü ya da veritabanındaki sistemSurumu
// açık sürümden yeniyse "Sistem Güncellemesi" penceresi; kapatılınca üstte Yenile bandı; Yenile bekleyen kaydı yazar,
// sayfayı yeniler ve aynı ekrana (Görevler + süzgeç) döner. Sayfa, veritabanı klasöründeki dosya gibi
// /KobiYapayZekaProjesi/esnafasistani.html yolundan açılır (route ile derlenmiş dosya verilir).
import fs from "node:fs";
import path from "node:path";
import { sunucu, tarayici, hataTopla, acVeKur, bekle, check, sonuc, ciktiKlasoru, PROJ, HTML } from "./ortam.mjs";

const OUT = ciktiKlasoru("surum-guncelleme");
const srv = await sunucu(8796);
const KLASOR_URL = srv.url.replace(/\/[^/]+$/, `/KobiYapayZekaProjesi/${HTML}`);
const DERLENMIS = fs.readFileSync(path.join(PROJ, HTML));
const hatalar = [];
const { browser, ctx } = await tarayici({ viewport: { width: 1366, height: 768 } });
await ctx.addInitScript(() => (window.__TEST_SURUM_MS = 400)); // denetim aralığı testte kısa
await ctx.route("**/KobiYapayZekaProjesi/" + HTML, (r) => r.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: DERLENMIS }));
const page = await ctx.newPage();
hataTopla(page, hatalar);

/** OPFS'teki veritabanı klasörüne dosya yazar (klasördeki esnafasistani.html'in yerine). */
const klasoreYaz = (ad, metin) =>
  page.evaluate(
    async ([ad, metin]) => {
      const d = await (await navigator.storage.getDirectory()).getDirectoryHandle("KobiYapayZekaProjesi", { create: true });
      const w = await (await d.getFileHandle(ad, { create: true })).createWritable();
      await w.write(metin);
      await w.close();
    },
    [ad, metin],
  );
const surumluHtml = (v) => `<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="generator" content="Esnaf Asistanı ${v} · 2026-12-03 12:00 · @anthropic-ai/sdk 1.16.0"></head><body></body></html>`;
const pencere = () => page.locator(".modal #update-popup");

try {
  await acVeKur(page, KLASOR_URL, "ornek");
  const acik = await page.evaluate(() => APP.surum);
  await bekle(page, () => Store.db.sistemSurumu === APP.surum && Store.saveState !== "pending");
  check(true, `Açılışta veritabanına sistemSurumu = ${acik} yazıldı (markAppVersion)`);
  check(await page.evaluate(() => klasordekiDosyaMi()), "Açık sayfa veritabanı klasöründeki dosya sayılıyor (/KobiYapayZekaProjesi/esnafasistani.html)");

  // Eşit ve eski sürüm: uyarı yok
  await klasoreYaz(HTML, surumluHtml(acik));
  await page.waitForTimeout(1200);
  const esit = await page.evaluate(() => [Store._htmlVersion, Store.newerVersion]);
  await klasoreYaz(HTML, surumluHtml("0.3.9"));
  await page.waitForTimeout(1200);
  const eski = await page.evaluate(() => [Store._htmlVersion, Store.newerVersion]);
  check(esit[0] === acik && esit[1] === null && eski[0] === "0.3.9" && eski[1] === null && !(await page.locator(".modal").count()) && !(await page.locator("#update-banner").count()), `Klasördeki sürüm eşit (${esit[0]}) ya da eski (${eski[0]}): uyarı yok`);

  // Daha yeni sürüm: dakikalık denetim (testte 0,4 sn) pencereyi açar
  await klasoreYaz(HTML, surumluHtml("0.5.0"));
  await pencere().waitFor({ timeout: 8000 });
  const p = await page.evaluate(() => {
    const m = document.querySelector(".modal");
    return { baslik: m.querySelector(".modal-head h2, .modal-head h3, h2, h3")?.textContent.trim(), metin: m.querySelector("#update-popup").innerText.replace(/\s+/g, " ").trim(), butonlar: [...m.querySelectorAll(".modal-foot button")].map((b) => b.textContent.trim()), kopya: !!m.querySelector("#update-kopya") };
  });
  check(p.baslik === "Sistem Güncellemesi", `Pencere başlığı: ${p.baslik}`);
  check(p.metin === `Sistem güncellemesi yapılmıştır, lütfen Yenile butonuna basınız. Açık sürüm ${acik} · yeni sürüm 0.5.0`, `Pencere metni: "${p.metin}"`);
  check(JSON.stringify(p.butonlar) === '["Yenile"]' && !p.kopya, `Tek eylem "Yenile" (${p.butonlar.join(", ")}); klasördeki dosyada "başka kopya" satırı yok`);
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(OUT, "11-guncelleme-uyarisi.png") });

  // Analiz sürerken Yenile: önce onay; Vazgeç → yenilenmez
  await page.evaluate(() => AI.calisan.add("t-000001"));
  await page.locator(".modal-foot").getByRole("button", { name: "Yenile" }).click();
  await page.locator(".modal .confirm-text", { hasText: "Analiz sürüyor, yenilemek analizi yarıda keser. Yine de yenilensin mi?" }).waitFor();
  check(true, 'Analiz sürerken Yenile → "Analiz sürüyor, yenilemek analizi yarıda keser. Yine de yenilensin mi?" onayı');
  await page.locator(".modal-foot").last().getByRole("button", { name: "Vazgeç" }).click();
  await page.waitForTimeout(300);
  const vazgec = await page.evaluate(() => ({ pencere: !!document.querySelector("#update-popup"), etkin: !document.querySelector(".modal-foot button").disabled, sayfa: typeof Store !== "undefined" && !!Store.db }));
  check(vazgec.pencere && vazgec.etkin && vazgec.sayfa, "Vazgeç → sayfa yenilenmedi, güncelleme penceresi açık ve Yenile yeniden etkin");

  // Pencere kapatılınca üstte bant kalır; aynı sürüm için pencere bir daha açılmaz
  await page.keyboard.press("Escape");
  await page.locator("#update-banner").waitFor();
  const bant = await page.evaluate(() => ({ metin: document.querySelector("#update-banner .txt").innerText.replace(/\s+/g, " ").trim(), buton: document.querySelector("#update-banner button").textContent.trim() }));
  check(bant.metin === `Sistem güncellemesi yapılmıştır. Lütfen Yenile butonuna basınız. (Açık sürüm ${acik}, yeni sürüm 0.5.0)` && bant.buton === "Yenile", `Bant: "${bant.metin}" + [${bant.buton}]`);
  await page.waitForTimeout(1200);
  check(!(await pencere().count()), "Aynı sürüm için pencere yeniden açılmadı (denetim sürse de)");

  // Görevler + birim süzgeci; bekleyen değişiklik ve süren analiz varken bant üzerinden Yenile
  await page.evaluate(() => (aktifProfilSec("pastane"), (UI.pageState.gorevFiltre = null), goTab("gorevler")));
  await page.locator('.bcip[data-birim="mutfak"]').click();
  const gid = await page.evaluate(() => {
    const g = Store.db.gorevler.find((x) => x.profilId === "pastane" && gorevAcik(x));
    gorevNotEkle(g.id, "Yenile öncesi not");
    AI.calisan.add(g.talepId);
    return g.id;
  });
  const talepId = await page.evaluate((id) => gorevById(id).talepId, gid);
  check(await page.evaluate(() => Store.hasPending()), "Yenile öncesi bekleyen kayıt var");
  await page.screenshot({ path: path.join(OUT, "11b-guncelleme-bandi.png") });
  const yuklendi = page.waitForEvent("load");
  await page.locator("#update-reload").click();
  await page.locator(".modal .confirm-text").waitFor();
  await page.locator(".modal-foot").last().getByRole("button", { name: "Yenile" }).click();
  await yuklendi;
  await page.locator("#side-nav").waitFor();
  await bekle(page, () => UI.tab === "gorevler");
  const sonra = await page.evaluate(
    ([gid, tid]) => ({
      tab: UI.tab,
      birim: UI.pageState.gorevFiltre?.birim,
      cipOn: document.querySelector(".bcip.on")?.dataset.birim,
      not: (gorevById(gid).notlar || []).some((n) => (n.metin || n) === "Yenile öncesi not") || JSON.stringify(gorevById(gid)).includes("Yenile öncesi not"),
      ai: talepById(tid).ai?.hataKodu,
      kayit: sessionStorage.getItem(APP.kimlik + "-yenileme"),
    }),
    [gid, talepId],
  );
  check(sonra.tab === "gorevler" && sonra.birim === "mutfak" && sonra.cipOn === "mutfak", `Yenile sonrası aynı ekran: ${sonra.tab}, süzgeç ${sonra.birim}`);
  check(sonra.not, "Yenile öncesi girilen not kaydedilmiş (saveNow)");
  check(sonra.ai === "yarida", 'Yarıda kalan analiz talepte "İşlenemedi" (Yeniden Dene) olarak kaldı');
  check(sonra.kayit === "null" || sonra.kayit === null, "Ekran kaydı bir kez kullanıldı (oturum belleğinde kalmadı)");
  // Klasördeki dosya hala 0.5.0: yeni açılışta da hemen uyarır
  await pencere().waitFor({ timeout: 8000 });
  check(true, "Açılışta hemen denetim: klasördeki daha yeni sürüm pencereyi açtı");
  await page.keyboard.press("Escape");

  // sistemSurumu yolu: klasörde sürüm etiketi yoksa veritabanındaki sistemSurumu esas alınır (eski kopya açılınca)
  await klasoreYaz(HTML, "<!DOCTYPE html><html><head></head><body></body></html>");
  await page.evaluate(async () => {
    Store.db.sistemSurumu = "0.9.0";
    await Store.saveNow();
  });
  await page.reload();
  await page.locator("#side-nav").waitFor();
  await pencere().waitFor({ timeout: 8000 });
  const db = await page.evaluate(() => ({ metin: document.querySelector("#update-popup").innerText, kayitli: Store.db.sistemSurumu }));
  check(db.metin.includes("yeni sürüm 0.9.0") && db.kayitli === "0.9.0", "Veritabanındaki sistemSurumu (0.9.0) daha yeni → uyarı; markAppVersion eski sürümle üzerine yazmadı");
  await page.keyboard.press("Escape");
  // Eşit sistemSurumu → uyarı yok
  await page.evaluate(async () => {
    Store.db.sistemSurumu = APP.surum;
    await Store.saveNow();
  });
  await page.reload();
  await page.locator("#side-nav").waitFor();
  await page.waitForTimeout(1500);
  check(!(await page.locator(".modal").count()) && !(await page.locator("#update-banner").count()), "sistemSurumu eşit ve klasörde sürüm etiketi yok → uyarı yok");

  // Başka bir kopyadan açılmış sayfa (proje kökündeki HTML): pencerede güncel sürümün yeri yazılır
  await klasoreYaz(HTML, surumluHtml("0.5.0"));
  await page.goto(srv.url);
  await page.locator("#side-nav").waitFor();
  await pencere().waitFor({ timeout: 8000 });
  const kopya = await page.evaluate(() => document.querySelector("#update-kopya")?.innerText.trim());
  check(kopya === "Güncel sürüm: Masaüstü › KobiYapayZekaProjesi › esnafasistani.html. Bu pencere başka bir kopyadan açılmış; güncel sürümü kısayoldan açın.", `Başka kopyadan açılınca: "${kopya}"`);
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(OUT, "11c-guncelleme-baska-kopya.png") });
} catch (e) {
  check(false, "beklenmeyen hata: " + e.message);
  await page.screenshot({ path: path.join(OUT, "hata.png") }).catch(() => {});
}
await browser.close();
check(hatalar.length === 0, "Konsolda JS hatası yok" + (hatalar.length ? ": " + hatalar.join(" | ") : ""));
srv.kapat();
process.exit(sonuc() ? 0 : 1);
