// Cevaplardan öğrenme akışı (sahte API, sözleşme §3 "Cevaplardan öğrenme", §4 bilinmeyen_konu):
//   öğrenme kapalıyken hiçbir şey eklenmez → açılır → katalogda olmayan ürünün fiyatı sorulur → talep detayında
//   "Profilde yok" notu → esnaf fiyatlı cevap gönderir → katalog + SSS kaydı ve "Öğrenildi" toast'ı → Geri al iki
//   eklemeyi de kaldırır → yeniden gönderilir → profil ekranında "Öğrenildi · T-…" etiketleri (tıklayınca talep açılır)
//   → aynı soru ikinci kez gelince modele giden sistem isteminde yeni ürün ve fiyatı var, cevap önerisi fiyatı içerir →
//   Test Ölçümü kaydında profilOzeti → dışa/içe aktarmada kaynak/ogrenildi alanları taşınır.
import fs from "node:fs";
import path from "node:path";
import { sunucu, tarayici, hataTopla, acVeKur, bekle, check, sonuc, ciktiKlasoru } from "./ortam.mjs";
import { sahteApiKur } from "./sahte-api.mjs";

const OUT = ciktiKlasoru("ogrenme-akisi");
const srv = await sunucu(8797);
const { browser, ctx } = await tarayici({ viewport: { width: 1440, height: 900 } });
const api = await sahteApiKur(ctx, { mod: "ok", gecikmeMs: 300 });
const page = await ctx.newPage();
const hatalar = [];
hataTopla(page, hatalar);
const SORU = "Merhaba, fıstıklı pasta yapıyor musunuz? Fiyatı ne kadar?";
const CEVAP = "Merhaba Elif Hanım,\nFıstıklı pastamız 8 kişilik 950 TL, en az 2 gün önceden sipariş alıyoruz.\nTarçın Sokak Pastanesi";
const toastKapat = () => page.evaluate(() => document.querySelectorAll(".toast").forEach((t) => t.remove()));
/** Yeni müşteri ve mesaj (arayüz akışı uctan-uca.mjs'de denenir); analiz bitince talebi döndürür. */
async function soruGonder(ad) {
  const id = await page.evaluate(([ad, metin]) => {
    const m = musteriEkle(aktifProfil().id, ad);
    return mesajGonder(m.id, metin).talep.id;
  }, [ad, SORU]);
  await bekle(page, (id) => !AI.calisan.has(id) && !!talepById(id).ai, id);
  return page.evaluate((id) => talepById(id), id);
}
const profilSayilari = () => page.evaluate(() => ({ k: aktifProfil().katalog.length, s: aktifProfil().sss.length, log: Store.db.gunluk.filter((g) => g.islem === "profil-ogrendi").length }));
try {
  await acVeKur(page, srv.url, "ornek");
  await page.evaluate(async () => {
    AI.anahtarlar = await Store.anahtarYaz("gemini", "AIzaSy-sahte-ogrenme");
    aktifProfilSec("pastane");
  });
  const bas = await profilSayilari();
  check(await page.evaluate(() => aktifProfil().ogrenme === undefined && !aktifProfil().katalog.some((k) => /fıstıklı/i.test(k.ad))), `Pastane profilinde 'ogrenme' alanı yok (açık sayılır), katalogda fıstıklı pasta yok (${bas.k} ürün, ${bas.s} SSS)`);

  // 1) Öğrenme kapalı: not görünmez, gönderilen cevap profile eklenmez
  await page.evaluate(() => goTab("profil"));
  check(await page.locator("#pr-ogrenme").isChecked(), "Profil ekranında 'Cevaplardan öğren' varsayılan açık");
  check(/ayrıca onaylayarak/.test(await page.locator(".ogrenme-ayar").innerText()), "Anahtarın açıklaması görünüyor");
  await page.locator('.ogrenme-ayar label[for="pr-ogrenme"]').click();
  await bekle(page, () => aktifProfil().ogrenme === false);
  const t0 = await soruGonder("Ayşe K.");
  check(t0.ai.bilinmeyen_konu === "Fıstıklı pasta fiyatı" && t0.bilgiler.urun === "Fıstıklı pasta", `Asistan çıktısında bilinmeyen_konu: "${t0.ai.bilinmeyen_konu}", ürün: ${t0.bilgiler.urun}`);
  await page.evaluate((id) => goTab("talepler", id), t0.id);
  await page.locator("[data-cevap]").waitFor();
  check(!(await page.locator("[data-ogrenme-not]").count()), "Öğrenme kapalı: 'Profilde yok' notu gösterilmedi");
  await page.locator("[data-cevap]").fill(CEVAP.replace("Elif", "Ayşe"));
  await page.getByRole("button", { name: "Onayla ve Gönder" }).click();
  await bekle(page, (id) => talepById(id).durum !== "yeni", t0.id);
  await page.waitForTimeout(200);
  const s0 = await profilSayilari();
  check(s0.k === bas.k && s0.s === bas.s && s0.log === 0 && !(await page.locator(".toast", { hasText: "Öğrenildi" }).count()), "ogrenme: false → profil değişmedi, günlükte profil-ogrendi yok");
  await page.evaluate(() => goTab("profil"));
  await page.locator('.ogrenme-ayar label[for="pr-ogrenme"]').click();
  await bekle(page, () => aktifProfil().ogrenme === true);
  check(true, "'Cevaplardan öğren' yeniden açıldı (p.ogrenme true)");

  // 2) Katalogda olmayan ürünün fiyatı sorulur → talep detayında "Profilde yok" notu
  const t1 = await soruGonder("Elif D.");
  await page.evaluate((id) => goTab("talepler", id), t1.id);
  const not = page.locator("[data-ogrenme-not]");
  await not.waitFor();
  const notMetin = (await not.innerText()).trim();
  check(notMetin.includes("Profilde yok: Fıstıklı pasta fiyatı.") && !(await page.locator("[data-ogren-onay]").isChecked()), "Talep detayında not: " + notMetin);
  check(/kontrol edip/.test(await page.locator("[data-cevap]").inputValue()), "Cevap önerisi bilgi uydurmuyor, kontrol edip dönüleceğini söylüyor");
  await toastKapat();
  await page.screenshot({ path: path.join(OUT, "01-profilde-yok-notu.png") });

  // 3) Esnaf fiyatlı cevap yazıp gönderir → katalog + SSS, toast ve Geri al
  await page.locator("[data-cevap]").fill("Teslimat 80 TL, pasta 950 TL.");
  check((await not.innerText()).includes("Katalog değişmez"), "Çoklu fiyat için otomatik katalog işlemi yok");
  await page.locator("[data-cevap]").fill(CEVAP);
  check((await not.innerText()).includes("950 TL"), "Tek fiyat onaydan önce gösterilir");
  await page.locator("[data-ogren-onay]").check();
  await page.getByRole("button", { name: "Onayla ve Gönder" }).click();
  const ogrToast = page.locator(".toast", { hasText: "Öğrenildi" });
  await ogrToast.waitFor();
  const toastMetin = (await ogrToast.innerText()).trim();
  check(/Öğrenildi: 'Fıstıklı pasta: 950 TL' kataloğa eklendi/.test(toastMetin) && (await ogrToast.locator(".toast-btn", { hasText: "Geri al" }).count()) === 1, "Bilgi toast'ı ve Geri al düğmesi: " + toastMetin.replace(/\s+/g, " "));
  await page.screenshot({ path: path.join(OUT, "02-ogrenildi-toast.png") });
  let s1 = await profilSayilari();
  check(s1.k === bas.k + 1 && s1.s === bas.s + 1 && s1.log === 1, `Katalog ${bas.k} → ${s1.k}, SSS ${bas.s} → ${s1.s}, günlükte profil-ogrendi`);
  // Geri al: iki ekleme de kalkar
  await ogrToast.locator(".toast-btn").click();
  await bekle(page, (n) => aktifProfil().katalog.length === n.k && aktifProfil().sss.length === n.s, bas);
  const geri = await page.evaluate(() => ({ kat: aktifProfil().katalog.some((k) => k.kaynak), sss: aktifProfil().sss.some((s) => s.kaynak), log: Store.db.gunluk.at(-1) }));
  check(!geri.kat && !geri.sss && /öğrenme geri alındı/.test(geri.log.detay), "Geri al: katalog ve SSS eklemelerinin ikisi de kaldırıldı; günlük: " + geri.log.detay);
  check(await page.locator("[data-ogrenme-not]").isVisible(), "Geri alınınca not yeniden görünüyor (sonraki cevap öğrenilecek)");
  // Yeniden gönder → öğrenilir
  await toastKapat();
  await page.locator("[data-cevap]").fill("Teslimat 80 TL, pasta 950 TL.");
  check((await not.innerText()).includes("Katalog değişmez"), "Çoklu fiyat için otomatik katalog işlemi yok");
  await page.locator("[data-cevap]").fill(CEVAP);
  check((await not.innerText()).includes("950 TL"), "Tek fiyat onaydan önce gösterilir");
  await page.locator("[data-ogren-onay]").check();
  await page.getByRole("button", { name: "Onayla ve Gönder" }).click();
  await ogrToast.waitFor();
  s1 = await profilSayilari();
  const ogr = await page.evaluate(() => ({ k: aktifProfil().katalog.at(-1), s: aktifProfil().sss.at(-1), log: Store.db.gunluk.filter((g) => g.islem === "profil-ogrendi").at(-1) }));
  check(s1.k === bas.k + 1 && s1.s === bas.s + 1, "Yeniden gönderilince öğrenildi");
  check(ogr.k.ad === "Fıstıklı pasta" && ogr.k.fiyat === "950 TL" && ogr.k.aciklama === "" && ogr.k.secenekler === "" && ogr.k.kaynak === t1.id && !!ogr.k.ogrenildi, "Katalog kaydı: " + JSON.stringify(ogr.k));
  check(ogr.s.soru === "Fıstıklı pasta fiyatı" && ogr.s.cevap === "Fıstıklı pastamız 8 kişilik 950 TL, en az 2 gün önceden sipariş alıyoruz." && ogr.s.kaynak === t1.id, "SSS kaydı (selamlama, ad, imza temizlendi): " + JSON.stringify(ogr.s));
  check(!/Elif/.test(JSON.stringify(await page.evaluate(() => aktifProfil()))), "KVKK: profile müşteri adı yazılmadı");
  check(ogr.log.detay.startsWith(t1.id) && /katalog eklendi: Fıstıklı pasta 950 TL/.test(ogr.log.detay), "Günlük profil-ogrendi: " + ogr.log.detay);
  check(!(await page.locator("[data-ogrenme-not]").count()), "Öğrenildikten sonra not kalktı");
  const sonMesaj = await page.evaluate((id) => talepMesajlari(talepById(id)).at(-1), t1.id);
  check(sonMesaj.yon === "giden" && sonMesaj.metin.includes("Elif Hanım"), "Müşteriye giden cevap esnafın yazdığı gibi (ad ve imza yalnız profilde temizlendi)");
  // Sonraki "teşekkürler" cevabı öğrenilen bilgiyi ezmez
  await toastKapat();
  await page.locator("[data-cevap]").fill("Rica ederiz, siparişinizi bekleriz.");
  await page.getByRole("button", { name: "Onayla ve Gönder" }).click();
  await page.waitForTimeout(250);
  const s2 = await page.evaluate(() => aktifProfil().sss.at(-1).cevap);
  check(s2 === ogr.s.cevap && (await profilSayilari()).log === 2, "Aynı mesaja ikinci cevap öğrenilen SSS'yi ezmedi");

  // 4) Profil ekranı: "Öğrenildi · T-…" etiketleri; tıklayınca talep açılır
  await page.evaluate(() => goTab("profil"));
  const etiket = `Öğrenildi · ${t1.id.toUpperCase()}`;
  const katSatir = page.locator('[data-bolum="katalog"] tbody tr.ogrenilen');
  const sssKart = page.locator('[data-bolum="sss"] .qa.ogrenilen');
  check((await katSatir.count()) === 1 && (await katSatir.locator(".ogr-etiket").innerText()).trim() === etiket && (await katSatir.locator('input[data-k="fiyat"]').inputValue()) === "950 TL", `Katalog satırında etiket: "${etiket}"`);
  check((await sssKart.count()) === 1 && (await sssKart.locator(".ogr-etiket").innerText()).trim() === etiket, "SSS kartında etiket: " + etiket);
  check(/1 öğrenilen kayıt|2 öğrenilen kayıt/.test(await page.locator(".profil-head small").innerText()), "Profil başlığında öğrenilen kayıt sayısı");
  await katSatir.scrollIntoViewIfNeeded();
  await page.locator('[data-bolum="katalog"]').screenshot({ path: path.join(OUT, "03-katalog-ogrenildi.png") });
  await sssKart.scrollIntoViewIfNeeded();
  await page.locator('[data-bolum="sss"]').screenshot({ path: path.join(OUT, "04-sss-ogrenildi.png") });
  // Esnaf düzenler: etiket kalır
  await katSatir.locator('input[data-k="aciklama"]').fill("Antep fıstıklı, 8 kişilik");
  await page.waitForTimeout(100);
  check(await page.evaluate(() => { const k = aktifProfil().katalog.at(-1); return k.aciklama === "Antep fıstıklı, 8 kişilik" && !!k.kaynak; }), "Esnaf düzenleyince kayıt 'kaynak' alanını korudu (etiket kalır)");
  await katSatir.locator("button.ogr-etiket").click();
  await bekle(page, (id) => UI.tab === "talepler" && UI.param === id, t1.id);
  check(true, "Etikete tıklayınca kaynak talep açıldı");

  // 5) Aynı soru ikinci kez: sistem isteminde yeni ürün ve fiyatı, cevap fiyatı içerir, bilinmeyen konu yok
  const n0 = api.analizler.length;
  const t2 = await soruGonder("Can T.");
  const ist = api.analizler.at(-1);
  check(api.analizler.length === n0 + 1 && ist.sistem.includes("- Fıstıklı pasta | Fiyat: 950 TL | Antep fıstıklı, 8 kişilik") && ist.sistem.includes("- S: Fıstıklı pasta fiyatı\n  C: Fıstıklı pastamız 8 kişilik 950 TL"), "İkinci soruda modele giden sistem isteminde öğrenilen katalog satırı ve SSS var");
  check(t2.ai.bilinmeyen_konu === null && /950 TL/.test(t2.cevapOnerisi) && t2.bilgiler.urun === "Fıstıklı pasta", "İkinci talepte bilinmeyen konu yok, cevap önerisi fiyatı içeriyor: " + t2.cevapOnerisi.split("\n")[0]);
  await page.evaluate((id) => goTab("talepler", id), t2.id);
  await page.locator("[data-cevap]").waitFor();
  check(!(await page.locator("[data-ogrenme-not]").count()), "İkinci talepte 'Profilde yok' notu yok");
  await toastKapat();
  await page.screenshot({ path: path.join(OUT, "05-ikinci-soru-fiyatli.png") });

  // 6) Test Ölçümü profili değiştirmez; kayıtta profilOzeti
  const olc = await page.evaluate(async () => {
    const p = aktifProfil();
    const once = JSON.stringify(p);
    const k = await olcumCalistir({ client: AI.client(), profil: p, testSeti: { ornekler: GOMULU.testSeti.pastane.ornekler.slice(0, 1) }, ayarlar: AI.ayarlar() });
    return { oz: k.profilOzeti, k: p.katalog.length, s: p.sss.length, ayni: once === JSON.stringify(p) };
  });
  check(olc.oz && olc.oz.katalog === olc.k && olc.oz.sss === olc.s && olc.ayni, `Ölçüm kaydında profilOzeti ${JSON.stringify(olc.oz)}; ölçüm profili değiştirmedi`);

  // 7) Dışa / içe aktarma: kaynak ve ogrenildi alanları taşınır
  await page.evaluate(() => goTab("profil"));
  const [dl] = await Promise.all([page.waitForEvent("download"), page.click("#pr-disa")]);
  const yol = path.join(OUT, dl.suggestedFilename());
  await dl.saveAs(yol);
  const disa = JSON.parse(fs.readFileSync(yol, "utf8"));
  const dk = disa.katalog.find((k) => k.kaynak), ds = disa.sss.find((s) => s.kaynak);
  check(dk?.kaynak === t1.id && !!dk.ogrenildi && ds?.kaynak === t1.id && !!ds.ogrenildi && disa.ogrenme === true, "Dışa aktarılan profilde kaynak, ogrenildi ve ogrenme alanları var");
  const np = await page.evaluate(() => Store.db.profiller.length);
  await page.setInputFiles("#pr-ice", yol);
  await page.getByRole("button", { name: "Kopya Ekle" }).click();
  await bekle(page, (n) => Store.db.profiller.length === n + 1, np);
  const ice = await page.evaluate(() => aktifProfil());
  check(ice.id !== "pastane" && ice.katalog.some((k) => k.kaynak === t1.id && k.ogrenildi) && ice.sss.some((s) => s.kaynak === t1.id && s.ogrenildi), `İçe aktarılan kopyada (${ice.id}) öğrenilen kayıtlar etiketleriyle geldi`);
  await page.evaluate(() => Store.saveNow());
  const dosya = JSON.parse(await page.evaluate(async () => (await Store.readText("veritabani.json")).text));
  check(dosya.profiller.find((p) => p.id === "pastane").katalog.some((k) => k.kaynak === t1.id), "Öğrenilen kayıt veritabani.json'a yazıldı");
} catch (e) {
  check(false, "Beklenmeyen hata: " + e.message);
  await page.screenshot({ path: path.join(OUT, "hata.png") }).catch(() => {});
}
check(hatalar.length === 0, "Konsolda JS hatası yok" + (hatalar.length ? ": " + hatalar.join(" | ") : ""));
await browser.close();
srv.kapat();
process.exit(sonuc() ? 0 : 1);
