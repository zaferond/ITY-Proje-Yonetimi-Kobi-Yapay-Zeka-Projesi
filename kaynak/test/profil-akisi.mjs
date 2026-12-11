// Profil akışı (sahte API): örnek verideki işlenmemiş mesajlar "Şimdi İşle" ile talebe dönüşür → İşletme Profili
// ekranından sıfırdan kuaför profili kurulur (süre ölçülür; hedef < 15 dk) → yeni tür/alan istem şemasına girer →
// profil JSON olarak dışa aktarılır, geri içe aktarılır (çakışmada "Kopya Ekle"), analistin kuaför taslağı içe
// aktarılır → sayfa yenilenince hatırlanan klasörden her şey geri gelir.
import fs from "node:fs";
import path from "node:path";
import { PROJ, sunucu, tarayici, hataTopla, acVeKur, bekle, check, sonuc, ciktiKlasoru } from "./ortam.mjs";
import { sahteApiKur } from "./sahte-api.mjs";

const OUT = ciktiKlasoru("profil-akisi");
const srv = await sunucu(8794);
const { browser, ctx } = await tarayici({ viewport: { width: 1440, height: 900 } });
const api = await sahteApiKur(ctx, { mod: "ok", gecikmeMs: 200 });
const page = await ctx.newPage();
const hatalar = [];
hataTopla(page, hatalar);
try {
  await acVeKur(page, srv.url, "ornek");
  await page.evaluate(async () => {
    AI.anahtarlar = await Store.anahtarYaz("gemini", "AIzaSy-sahte-profil");
  });

  // 1) İşlenmemiş gelen mesajlar (talepId null) → Şimdi İşle
  const once = await page.evaluate(() => ({ pid: aktifProfil().id, n: islenmemisMesajlar(aktifProfil().id).length, t: Store.db.talepler.length }));
  await page.evaluate(() => goTab("talepler"));
  check(once.n > 0 && (await page.locator("#islenmemis-isle").isVisible()), `${once.pid}: ${once.n} işlenmemiş mesaj için "Şimdi İşle" görünüyor`);
  await page.screenshot({ path: path.join(OUT, "01-islenmemis.png") });
  await page.click("#islenmemis-isle");
  await bekle(page, (pid) => AI.calisan.size === 0 && islenmemisMesajlar(pid).length === 0, once.pid);
  const sonra = await page.evaluate((pid) => ({ t: Store.db.talepler.length, bagsiz: Store.db.mesajlar.filter((m) => m.profilId === pid && m.yon === "gelen" && !m.talepId).length, analizli: Store.db.talepler.filter((t) => t.profilId === pid && t.ai && !t.ai.hata).length }), once.pid);
  check(sonra.t > once.t && sonra.bagsiz === 0, `İşlenmemiş mesajlar talebe bağlandı (${once.t} → ${sonra.t} talep, bağsız gelen mesaj ${sonra.bagsiz})`);
  check(!(await page.locator("#islenmemis-isle").count()), "İşledikten sonra uyarı kalktı");

  // 2) Sıfırdan kuaför profili (yalnız arayüzle) — süre ölçülür
  const t0 = Date.now();
  await page.evaluate(() => goTab("profil"));
  await page.click("#pr-yeni");
  await page.fill("#np-ad", "Makas Kuaför");
  await page.fill("#np-sektor", "Kuaför");
  await page.getByRole("button", { name: "Oluştur" }).click();
  await page.locator(".profil-head h2", { hasText: "Makas Kuaför" }).waitFor();
  const kat = page.locator('[data-bolum="katalog"]');
  for (const [ad, fiyat] of [["Kadın Saç Kesimi", "450 TL"], ["Fön", "250 TL"], ["Dip Boya", "900 TL"]]) {
    await page.click('[data-ekle="katalog"]');
    const satir = kat.locator("tbody tr[data-i]").last();
    await satir.locator('input[data-k="ad"]').fill(ad);
    await satir.locator('input[data-k="fiyat"]').fill(fiyat);
  }
  await page.click('[data-ekle="turler"]');
  await page.locator('[data-bolum="turler"] tbody tr[data-i]').last().locator('input[data-k="ad"]').fill("Randevu");
  await page.click('[data-ekle="bilgiler"]');
  const bilgi = page.locator('[data-bolum="bilgiler"] tbody tr[data-i]').last();
  await bilgi.locator('input[data-k="etiket"]').fill("Hizmet");
  await bilgi.locator(".chip-check", { hasText: "Randevu" }).locator("span").click();
  // Tür adı sonradan değişince kodu ve bilgi tablosundaki seçimi (yeniden çizilmeden) birlikte güncellenir
  await page.locator('[data-bolum="turler"] tbody tr[data-i]').last().locator('input[data-k="ad"]').fill("Randevu Talebi");
  const chip = await bilgi.locator(".chip-check input:checked").evaluateAll((x) => x.map((c) => c.value + "|" + c.nextElementSibling.textContent));
  check(JSON.stringify(chip) === JSON.stringify(["randevu_talebi|Randevu Talebi"]), "Tür yeniden adlandırılınca bilgi tablosundaki seçim güncellendi: " + chip.join(", "));
  // Standart bilgiyle aynı yeni alan ("Miktar" = Adet) ayrı alan olarak açılmaz, Adet satırına birleşir
  check(!(await page.locator('[data-bolum="bilgiler"] tbody tr[data-i]').filter({ has: page.locator("code", { hasText: /^adet$/ }) }).locator("[data-sil]").count()), "Standart Adet satırı profilde görünür ve silinemez");
  await page.click('[data-ekle="bilgiler"]');
  const miktar = page.locator('[data-bolum="bilgiler"] tbody tr[data-i]').last();
  await miktar.locator('input[data-k="zorunlu"]').evaluate((c) => { c.checked = true; c.dispatchEvent(new Event("change")); });
  await miktar.locator('input[data-k="etiket"]').fill("Miktar");
  await miktar.locator('input[data-k="etiket"]').dispatchEvent("change");
  await page.waitForTimeout(200);
  const mk = await page.evaluate(() => aktifProfil().toplanacakBilgiler.map((b) => b.alan + (b.zorunlu ? "*" : "")));
  check(!mk.some((a) => a.startsWith("miktar")) && mk.includes("adet*"), "'Miktar' adında yeni alan Adet'e birleşti, Adet zorunlu oldu: " + mk.join(", "));
  // Müşteri bildirimleri: tür başına şablon; randevuda "iş başladı" boş (önerilmez), siparişte dolu; düzenleme kaydedilir
  const bd = page.locator('[data-bolum="bildirimler"]');
  const rv = bd.locator("tbody tr", { hasText: "Randevu Talebi" });
  check((await rv.locator('textarea[data-asama="basladi"]').inputValue()) === "" && /randevunuz oluşturuldu/.test(await rv.locator('textarea[data-asama="tamamlandi"]').inputValue()), "Bildirimler: randevuda 'iş başladı' boş, 'iş bitince' randevu metni");
  const sp = bd.locator("tbody tr", { hasText: "Sipariş" }).first();
  await sp.locator('textarea[data-asama="basladi"]').fill("Merhaba {ad}, [{urun} ]siparişiniz için çalışmaya başladık.");
  const kayit = await page.evaluate(() => aktifProfil().talepTurleri.find((t) => t.kod === "siparis").bildirim);
  check(kayit?.basladi === "Merhaba {ad}, [{urun} ]siparişiniz için çalışmaya başladık." && /hazır/.test(kayit?.tamamlandi || ""), "Bildirim şablonu düzenlenince profile yazıldı (diğer aşama varsayılanıyla)");
  await page.click('[data-ekle="kurallar"]');
  await page.locator('[data-bolum="kurallar"] .rule input').last().fill("Randevular en az 1 saat önceden alınır; pazartesi kapalıyız.");
  await page.click('[data-ekle="sss"]');
  const qa = page.locator('[data-bolum="sss"] .qa').last();
  await qa.locator('[data-k="soru"]').fill("Pazar açık mısınız?");
  await qa.locator('[data-k="cevap"]').fill("Pazar 10:00-18:00 arası açığız.");
  await page.evaluate(() => Store.saveNow());
  const sure = (Date.now() - t0) / 1000;
  const kp = await page.evaluate(() => aktifProfil());
  check(kp.ad === "Makas Kuaför" && kp.katalog.length === 3 && kp.talepTurleri.some((t) => t.kod === "randevu_talebi" && t.ad === "Randevu Talebi"), `Kuaför profili kuruldu: ${kp.katalog.length} hizmet, türler ${kp.talepTurleri.map((t) => t.kod).join(", ")}`);
  const hz = kp.toplanacakBilgiler.find((b) => b.alan === "hizmet");
  check(hz && JSON.stringify(hz.turler) === '["randevu_talebi"]', "Yeni alan 'hizmet' yeni türe bağlı: " + JSON.stringify(hz?.turler));
  check(sure < 15 * 60, `Arayüzle kurulum süresi (otomasyon, yazma süresi hariç): ${sure.toFixed(1)} sn — insan için hedef < 15 dk, ayrıca canlı denenmeli`);
  await page.evaluate(() => (document.querySelectorAll(".toast").forEach((t) => t.remove()), ($("#page").scrollTop = 0)));
  await page.screenshot({ path: path.join(OUT, "02-kuafor-profili.png"), fullPage: false });

  // 3) Yeni profil hemen kullanılabilir: istem ve şema yeni tür/alanı içerir
  await page.evaluate(() => {
    const m = musteriEkle(aktifProfil().id, "Selin T.");
    mesajGonder(m.id, "Cumartesi öğleden sonra fön için yer var mı?");
  });
  await bekle(page, () => AI.calisan.size === 0 && !!Store.db.talepler.at(-1).ai);
  const son = api.analizler.at(-1);
  const sema = son.sema;
  check(son.saglayici === "gemini" && sema.properties.tur.enum.includes("randevu_talebi") && "hizmet" in sema.properties.bilgiler.properties && /Makas Kuaför/.test(son.sistem) && /pazartesi kapalıyız/.test(son.sistem), "Kuaför talebinin isteği (Gemini): şemada randevu_talebi + hizmet, istemde profil ve kural");

  // 4) Dışa aktar → içe aktar (aynı kimlik: Kopya Ekle) → analistin kuaför taslağını içe aktar
  const [dl] = await Promise.all([page.waitForEvent("download"), page.click("#pr-disa")]);
  const disaYol = path.join(OUT, dl.suggestedFilename());
  await dl.saveAs(disaYol);
  const disa = JSON.parse(fs.readFileSync(disaYol, "utf8"));
  check(disa.id === kp.id && disa.talepTurleri.length === kp.talepTurleri.length && !/"_yeni"/.test(fs.readFileSync(disaYol, "utf8")), `Dışa aktarıldı: ${dl.suggestedFilename()} (iç bayraklar yok)`);
  const n0 = await page.evaluate(() => Store.db.profiller.length);
  await page.setInputFiles("#pr-ice", disaYol);
  await page.getByRole("button", { name: "Kopya Ekle" }).click();
  await bekle(page, (n) => Store.db.profiller.length === n + 1, n0);
  const kopyaP = await page.evaluate(() => aktifProfil());
  check(kopyaP.id !== kp.id && kopyaP.ad === kp.ad && kopyaP.talepTurleri.some((t) => t.kod === "randevu_talebi"), `İçe aktarma (çakışma → Kopya Ekle): yeni kimlik ${kopyaP.id}`);
  const taslak = path.join(PROJ, "veri", "profiller", "kuafor-taslak.json");
  if (fs.existsSync(taslak)) {
    await page.setInputFiles("#pr-ice", taslak);
    await bekle(page, (n) => Store.db.profiller.length === n + 2, n0);
    const k = await page.evaluate(() => aktifProfil());
    check(k.id === "kuafor" && k.talepTurleri.some((t) => t.kod === "randevu"), `Analistin kuaför taslağı içe aktarıldı: ${k.ad} (${k.talepTurleri.map((t) => t.kod).join(", ")})`);
  }

  // 5) Yenile: hatırlanan klasörden aynı veri
  await page.evaluate(() => Store.saveNow());
  const ozet = await page.evaluate(() => JSON.stringify({ p: Store.db.profiller.map((p) => p.id), t: Store.db.talepler.length, m: Store.db.mesajlar.length }));
  await page.reload();
  const ilk = await Promise.race([page.locator("#side-nav").waitFor().then(() => "kabuk"), page.locator("#btn-izin").waitFor().then(() => "izin")]);
  if (ilk === "izin") await page.click("#btn-izin");
  await page.locator("#side-nav").waitFor();
  const ozet2 = await page.evaluate(() => JSON.stringify({ p: Store.db.profiller.map((p) => p.id), t: Store.db.talepler.length, m: Store.db.mesajlar.length }));
  check(ozet === ozet2, `Yenileme sonrası veri aynı (${ilk === "kabuk" ? "klasör hatırlandı, doğrudan açıldı" : "izin yeniden istendi"}): ${ozet2}`);
} catch (e) {
  check(false, "Beklenmeyen hata: " + e.message);
  await page.screenshot({ path: path.join(OUT, "hata.png") }).catch(() => {});
}
check(hatalar.length === 0, "Konsolda JS hatası yok" + (hatalar.length ? ": " + hatalar.join(" | ") : ""));
await browser.close();
srv.kapat();
process.exit(sonuc() ? 0 : 1);
