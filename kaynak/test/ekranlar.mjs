// Ekran görüntüleri: açılış → klasör seç → örnek verilerle kur → her ekran açık/koyu tema, 1366×768 ve 1920×1080.
// Çıktı kaynak/test/cikti-ekranlar/ (sunum ajanı kullanır). Sahte API ile bir talep işlenir ki detay ekranı dolu görünsün.
import path from "node:path";
import { sunucu, tarayici, hataTopla, acVeKur, bekle, check, sonuc, ciktiKlasoru } from "./ortam.mjs";
import { sahteApiKur } from "./sahte-api.mjs";

const OUT = ciktiKlasoru("ekranlar");
const srv = await sunucu(8792);
const BOYUTLAR = [
  { ad: "1366x768", w: 1366, h: 768 },
  { ad: "1920x1080", w: 1920, h: 1080 },
];
const hatalar = [];
for (const b of BOYUTLAR) {
  const { browser, ctx } = await tarayici({ viewport: { width: b.w, height: b.h } });
  await sahteApiKur(ctx, { mod: "ok", gecikmeMs: 300 });
  const page = await ctx.newPage();
  hataTopla(page, hatalar);
  try {
    await page.goto(srv.url);
    await page.locator("#btn-klasor").waitFor();
    await page.screenshot({ path: path.join(OUT, `00-acilis-${b.ad}.png`) });
    await acVeKur(page, srv.url, "ornek");
    // Anahtar (sahte) ve pastane profilinde demo mesajı: detay ekranında yapay zeka çıktısı görünsün
    await page.evaluate(async () => {
      // Varsayılan sağlayıcı Gemini (sahte); model listesi Admin ekranında görünsün diye önceden alınır
      AI.anahtarlar = await Store.anahtarYaz("gemini", "AIzaSy-sahte-ekran");
      AI.geminiModeller = await istemciOlustur("gemini", AI.anahtar).modeller();
      aktifProfilSec("pastane");
      const m = musteriEkle("pastane", "Ece'nin Annesi D.");
      mesajGonder(m.id, "Cumartesi 15 kişilik çikolatalı pasta istiyorum, üstüne 'İyi ki doğdun Ece' yazılsın.");
    });
    await bekle(page, () => AI.calisan.size === 0 && Store.db.talepler.at(-1).tur === "siparis");
    const talepId = await page.evaluate(() => Store.db.talepler.at(-1).id);
    // Görevler panosu dolu görünsün: yalnız bu test veritabanında ek görevler (örnek veri değişmez)
    await page.evaluate(() => {
      const gun = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
      const tl = Store.db.talepler.filter((t) => t.profilId === "pastane").map((t) => t.id);
      const ek = [
        ["mutfak", "Doğum günü pastası için krema rengi denemesi", "yuksek", 0, "16:00", "basla"],
        ["mutfak", "Glutensiz tart için un siparişini kontrol et", "dusuk", 2, null, null],
        ["paket_teslimat", "Kadıköy adresine kutulu teslimat planla", "orta", 1, "11:30", null],
        ["satis", "Kapora ödemesini teyit et ve fişi ekle", "orta", 0, "18:00", "basla"],
        ["yonetim", "Toplu sipariş indirimi için onay ver", "yuksek", -1, "17:00", null],
        ["mutfak", "Mini kurabiye kutusu 30 adet hazırla", "orta", 3, null, null],
        ["satis", "Müşteriye yazı fontu seçeneklerini gönder", "dusuk", null, null, "tamamla"],
        ["paket_teslimat", "Soğuk zincir çantalarını hazırla", "orta", 1, "09:00", null],
      ];
      ek.forEach(([birim, baslik, oncelik, g, saat, islem], i) => {
        const x = gorevOlustur(tl[i % tl.length], { birim, baslik, oncelik, sonTarih: g == null ? null : gun(g), sonSaat: saat });
        if (x && islem) gorevDurum(x.id, islem);
      });
    });
    const ekranlar = [
      ["01-musteri", () => ((Store.db.ayarlar.saglayici = "gemini"), (Store.db.ayarlar.model = "gemini-3.5-flash-lite"), goTab("musteri"))],
      ["02-gelen-talepler", () => goTab("talepler")],
      ["03-talep-detayi", (id) => goTab("talepler", id)],
      // Birimden birime aktarılmış görev zinciri olan örnek talep (iş takibi bölümü dolu)
      ["03b-talep-is-takibi", () => goTab("talepler", Store.db.gorevler.find((g) => g.oncekiGorevId && g.profilId === "pastane")?.talepId || Store.db.talepler[0].id)],
      ["09-gorevler", () => ((UI.pageState.gorevFiltre = null), goTab("gorevler"))],
      ["04-isletme-profili", () => goTab("profil")],
      ["05-demo", () => ((UI.pageState.demo = { talepId: null }), goTab("demo"))],
      ["06-demo-detay", (id) => ((UI.pageState.demo = { talepId: id }), goTab("demo"))],
      ["07-admin", () => goTab("admin")],
      // Aynı Admin ekranı Claude seçiliyken (efor ayarı görünür, Gemini veri notu gizli)
      ["08-admin-claude", () => ((Store.db.ayarlar.saglayici = "anthropic"), (Store.db.ayarlar.model = "claude-opus-5-5"), goTab("admin"))],
    ];
    for (const tema of ["light", "dark"]) {
      await page.evaluate((t) => Theme.set(t), tema);
      for (const [ad, fn] of ekranlar) {
        await page.evaluate(fn, talepId);
        await page.waitForTimeout(250);
        await page.evaluate(() => document.querySelectorAll(".toast").forEach((t) => t.remove()));
        await page.screenshot({ path: path.join(OUT, `${ad}-${tema === "light" ? "acik" : "koyu"}-${b.ad}.png`) });
      }
    }
    // Aktarım diyaloğu (Onayla ve Gönder sonrası kendiliğinden açılan hali) her iki temada.
    // Aktarım için cevap gönderilmiş ve zorunlu bilgiler (tarih, saat) tam olmalı: saat girilir, cevap onaylanır.
    await page.evaluate((id) => {
      talepBilgiGuncelle(id, "saat", "14:00");
      talepOnayla(id, talepById(id).cevapOnerisi || "Siparişinizi aldık, teşekkürler.");
    }, talepId);
    for (const tema of ["light", "dark"]) {
      await page.evaluate((t) => Theme.set(t), tema);
      await page.evaluate((id) => {
        Store.db.ayarlar.saglayici = "gemini";
        Store.db.ayarlar.model = "gemini-3.5-flash-lite";
        goTab("talepler", id);
        aktarimDialog(id, { otomatik: true });
      }, talepId);
      await page.locator(".modal #ak-birim").waitFor();
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(OUT, `10-aktarim-diyalogu-${tema === "light" ? "acik" : "koyu"}-${b.ad}.png`) });
      await page.keyboard.press("Escape");
      await page.waitForTimeout(250);
    }
    // Görevler panosu: sürükleme sırasında vurgulu birim çipleri (09b) ve çipe bırakınca aktarım onayı (09c)
    for (const tema of ["light", "dark"]) {
      const ek = `${tema === "light" ? "acik" : "koyu"}-${b.ad}`;
      await page.evaluate((t) => (Theme.set(t), (UI.pageState.gorevFiltre = null), goTab("gorevler")), tema);
      await page.waitForTimeout(250);
      const kart = page.locator('.pano-sutun[data-drop-durum="bekliyor"] .gk').first();
      const kb = await kart.boundingBox();
      await page.mouse.move(kb.x + 40, kb.y + 20);
      await page.mouse.down();
      await page.mouse.move(kb.x + 80, kb.y + 60, { steps: 4 });
      const kendi = await kart.getAttribute("data-gorev");
      const hedefKod = await page.evaluate((id) => [...document.querySelectorAll(".bcip[data-drop-birim]")].map((c) => c.dataset.dropBirim).filter((k) => k !== gorevById(id).birim).at(-1), kendi);
      const hb = await page.locator(`.bcip[data-drop-birim="${hedefKod}"]`).boundingBox();
      await page.mouse.move(hb.x + hb.width / 2, hb.y + hb.height / 2, { steps: 10 });
      // Chromium dragover olaylarını seyreltir: hedefte birkaç aralıklı küçük hareket
      for (const dx of [2, 4]) await page.waitForTimeout(120), await page.mouse.move(hb.x + hb.width / 2 + dx, hb.y + hb.height / 2);
      await page.waitForTimeout(150);
      const vurgu = await page.evaluate(() => !!document.querySelector(".gorev-sayfa.surukleniyor .bcip.drop-on") && !!document.querySelector(".bcip.pasif"));
      check(vurgu, `${ek} sürüklerken hedef çip vurgulu, kendi birimi pasif`);
      await page.screenshot({ path: path.join(OUT, `09b-gorevler-surukle-${ek}.png`) });
      await page.mouse.up();
      await page.locator(".modal .aktar-yol").waitFor();
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(OUT, `09c-gorev-aktarim-onayi-${ek}.png`) });
      await page.keyboard.press("Escape");
      await page.waitForTimeout(250);
    }
    // Sistem güncellemesi penceresi (11) ve pencere kapatılınca kalan bant (11b): veritabanında daha yeni sistemSurumu
    for (const tema of ["light", "dark"]) {
      const ek = `${tema === "light" ? "acik" : "koyu"}-${b.ad}`;
      await page.evaluate(async (t) => {
        Theme.set(t);
        UI.updateShown = UI.updateDismissed = null;
        goTab("talepler");
        Store.db.sistemSurumu = "0.5.0";
        await Store.checkAppVersion();
      }, tema);
      await page.locator(".modal #update-popup").waitFor();
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(OUT, `11-guncelleme-uyarisi-${ek}.png`) });
      await page.keyboard.press("Escape");
      await page.locator("#update-banner").waitFor();
      await page.waitForTimeout(250);
      await page.screenshot({ path: path.join(OUT, `11b-guncelleme-bandi-${ek}.png`) });
      await page.evaluate(async () => {
        Store.db.sistemSurumu = APP.surum;
        await Store.checkAppVersion();
      });
      check(!(await page.locator("#update-banner").count()), `${ek} güncelleme penceresi ve bandı; sürüm eşitlenince bant kalktı`);
    }
    await page.evaluate(() => Theme.set("light"));
    // Demo detayında telefon, açılan talebin müşterisini gösterir
    await page.evaluate((id) => ((UI.pageState.demo = { talepId: id }), goTab("demo")), talepId);
    const esle = await page.evaluate((id) => $("#demo-tel select")?.value === talepById(id).musteriId, talepId);
    check(esle, `${b.ad} demo detayı: telefon talebin müşterisinde`);
    // Yatay taşma denetimi (sayfa gövdesi pencereden geniş olmamalı)
    for (const [ad, fn] of ekranlar) {
      await page.evaluate(fn, talepId);
      await page.waitForTimeout(150);
      const tasma = await page.evaluate(() => {
        const p = document.getElementById("page");
        return document.documentElement.scrollWidth > window.innerWidth + 1 || p.scrollWidth > p.clientWidth + 1;
      });
      check(!tasma, `${b.ad} ${ad}: yatay taşma yok`);
    }
  } catch (e) {
    check(false, `${b.ad}: beklenmeyen hata: ${e.message}`);
    await page.screenshot({ path: path.join(OUT, `hata-${b.ad}.png`) }).catch(() => {});
  }
  await browser.close();
}
check(hatalar.length === 0, "Konsolda JS hatası yok" + (hatalar.length ? ": " + hatalar.join(" | ") : ""));
srv.kapat();
console.log("  Ekran görüntüleri: " + OUT);
process.exit(sonuc() ? 0 : 1);
