// Giriş ekranı butonları ("Klasörü Seç", "İzin Ver ve Aç", "Başka Klasör Seç"):
//  A) Yavaş klasör seçicisi: tıklayınca butonlar kilitlenir, durum satırı görünür; çift tıklama seçiciyi ikinci kez
//     açmaz; akış kabuğa ulaşır.
//  B) "Seçici zaten açık" hatası ekranı yeniden çizmez, hata göstermez; butonlar yeniden açılır. İptal (AbortError) de.
//  C) İzin akışı: requestPermission tıklamayla aynı anda (taze kullanıcı etkileşimi varken) çağrılır; çift tıklama
//     ikinci istek yapmaz; izin gelince veritabanı bir kez açılır.
//  D) İzin reddi: açıklayıcı hata, butonlar kullanılabilir. SecurityError: "yeniden tıklayın" uyarısı.
//  E) Butonların üstünü hiçbir öğe kapatmaz (çeşitli pencere boyutları).
import { sunucu, tarayici, hataTopla, bekle, check, sonuc } from "./ortam.mjs";

const srv = await sunucu(8802);
const hatalar = [];
const { browser, ctx } = await tarayici({ viewport: { width: 1366, height: 768 } });
const page = await ctx.newPage();
hataTopla(page, hatalar);
const durum = () =>
  page.evaluate(() => ({
    kilitli: [...document.querySelectorAll(".auth-actions button")].map((b) => b.disabled),
    durum: document.querySelector("#auth-durum")?.hidden === false ? document.querySelector("#auth-durum").textContent.trim() : null,
    hata: document.querySelector(".auth-inner .callout.tone-danger")?.textContent.trim() || null,
    kabuk: !!document.querySelector("#side-nav"),
  }));
try {
  /* ---------- A) Yavaş seçici + çift tıklama ---------- */
  await page.goto(srv.url);
  await page.locator("#btn-klasor").waitFor();
  await page.evaluate(() => {
    window.__seciciSayisi = 0;
    const asil = window.showDirectoryPicker;
    window.showDirectoryPicker = async (o) => {
      window.__seciciSayisi++;
      await new Promise((r) => setTimeout(r, 1200));
      return asil(o);
    };
  });
  await page.locator("#btn-klasor").click();
  const a1 = await durum();
  check(a1.kilitli.every(Boolean) && /Klasör seçme penceresi açılıyor/.test(a1.durum || ""), `Tıklayınca butonlar kilitlenir ve durum yazılır ("${a1.durum}")`);
  await page.locator("#btn-klasor").click({ force: true }).catch(() => {});
  await page.locator("#btn-klasor").dispatchEvent("click");
  await page.locator(".modal, #side-nav").first().waitFor();
  if (await page.locator(".modal").count()) {
    await page.locator("input[name=db-tur][value=ornek]").check();
    await page.getByRole("button", { name: "Oluştur" }).click();
  }
  await page.locator("#side-nav").waitFor();
  const sayi = await page.evaluate(() => window.__seciciSayisi);
  await page.waitForTimeout(400);
  const yeniPencere = await page.evaluate(() => document.querySelectorAll(".modal").length);
  if (yeniPencere) console.log("açık pencere:", await page.evaluate(() => [...document.querySelectorAll(".modal")].map((m) => m.textContent.trim().slice(0, 80))));
  const oturum = await page.evaluate(() => Store.db.gunluk.filter((g) => g.islem === "oturum-acildi").length);
  check(sayi === 1 && yeniPencere === 0 && oturum === 1, `Çift tıklama: seçici bir kez açıldı (${sayi}), veritabanı bir kez açıldı (oturum kaydı ${oturum}), kabuk açık`);

  /* ---------- B) "Seçici zaten açık" ve iptal ---------- */
  await page.evaluate(() => showFolderScreen());
  await page.evaluate(() => {
    window.showDirectoryPicker = async () => {
      throw new DOMException("Failed to execute 'showDirectoryPicker' on 'Window': File picker already active.", "NotAllowedError");
    };
  });
  await page.locator("#btn-klasor").click();
  await bekle(page, () => !document.querySelector("#btn-klasor").disabled);
  const b1 = await durum();
  check(!b1.hata && b1.kilitli.every((x) => !x) && b1.durum === null, "'Seçici zaten açık' hatası: ekran yeniden çizilmez, hata gösterilmez, butonlar yeniden açılır");
  await page.evaluate(() => {
    window.showDirectoryPicker = async () => {
      throw new DOMException("The user aborted a request.", "AbortError");
    };
  });
  await page.locator("#btn-klasor").click();
  await bekle(page, () => !document.querySelector("#btn-klasor").disabled);
  const b2 = await durum();
  check(!b2.hata && b2.kilitli.every((x) => !x), "Seçici kapatılınca (AbortError) butonlar yeniden kullanılabilir");

  /* ---------- C) İzin akışı: taze etkileşimle istek, çift tıklama ---------- */
  const izinKur = (cevap, gecikmeMs = 800, hataAdi = null) =>
    page.evaluate(
      ([cevap, gecikmeMs, hataAdi]) => {
        const gercek = Store.dir;
        window.__izin = { sayi: 0, taze: [] };
        Store.dir = new Proxy(gercek, {
          get(t, k) {
            if (k === "requestPermission")
              return async () => {
                window.__izin.sayi++;
                window.__izin.taze.push(navigator.userActivation ? navigator.userActivation.isActive : true);
                await new Promise((r) => setTimeout(r, gecikmeMs));
                if (hataAdi) throw new DOMException("User activation is required to request permissions.", hataAdi);
                return cevap;
              };
            const v = Reflect.get(t, k, t);
            return typeof v === "function" ? v.bind(t) : v;
          },
        });
        showFolderScreen({ yenidenIzin: true });
      },
      [cevap, gecikmeMs, hataAdi],
    );
  await izinKur("granted");
  await page.locator("#btn-izin").click();
  const c1 = await durum();
  check(c1.kilitli.every(Boolean) && /izin penceresi bekleniyor/.test(c1.durum || ""), `İzin Ver ve Aç: butonlar kilitli, durum yazılı ("${c1.durum}")`);
  await page.locator("#btn-izin").dispatchEvent("click");
  await page.locator("#side-nav").waitFor();
  const c2 = await page.evaluate(() => ({ ...window.__izin, oturum: Store.db.gunluk.filter((g) => g.islem === "oturum-acildi").length }));
  check(c2.sayi === 1 && c2.taze[0] === true, `requestPermission bir kez ve tıklamayla aynı anda çağrıldı (taze etkileşim: ${c2.taze[0]}, çağrı ${c2.sayi})`);
  check(c2.oturum === 2, `İzin gelince veritabanı bir kez açıldı (toplam oturum kaydı ${c2.oturum})`);

  /* ---------- D) Ret ve SecurityError ---------- */
  await izinKur("denied", 100);
  await page.locator("#btn-izin").click();
  await page.locator(".auth-inner .callout.tone-danger").waitFor();
  const d1 = await durum();
  check(/İzin verilmedi/.test(d1.hata || "") && d1.kilitli.every((x) => !x) && !d1.kabuk, "İzin reddi: açıklayıcı hata, butonlar kullanılabilir, kabuk açılmaz");
  await izinKur("granted", 50, "SecurityError");
  await page.locator("#btn-izin").click();
  await page.locator(".auth-inner .callout.tone-danger").waitFor();
  const d2 = await durum();
  check(/yeniden tıklayın/.test(d2.hata || "") && (await page.locator("#btn-izin").isEnabled()), "SecurityError: 'Butona yeniden tıklayın' uyarısı, İzin Ver ve Aç yine kullanılabilir");

  /* ---------- E) Butonların üstü kapalı değil ---------- */
  const kapali = [];
  for (const [w, h] of [[1920, 1080], [1366, 768], [1280, 720], [1024, 700], [800, 600], [600, 800], [1366, 500]]) {
    await page.setViewportSize({ width: w, height: h });
    for (const iz of [false, true]) {
      await page.evaluate((x) => showFolderScreen({ yenidenIzin: x }), iz);
      const r = await page.evaluate(() =>
        [...document.querySelectorAll(".auth-actions button")].filter((b) => {
          b.scrollIntoView({ block: "center" });
          const k = b.getBoundingClientRect();
          const e = document.elementFromPoint(k.left + k.width / 2, k.top + k.height / 2);
          return !(e === b || b.contains(e));
        }).map((b) => b.id),
      );
      if (r.length) kapali.push(`${w}x${h} ${iz ? "izin" : "seç"}: ${r.join(",")}`);
    }
  }
  check(!kapali.length, "Butonların üstünü hiçbir öğe kapatmıyor (7 pencere boyutu × 2 ekran)" + (kapali.length ? ": " + kapali.join("; ") : ""));
  check(!hatalar.length, "Konsolda JS hatası yok" + (hatalar.length ? ": " + hatalar.join(" | ") : ""));
} catch (e) {
  check(false, "Beklenmeyen hata: " + (e.stack || e));
} finally {
  await browser.close();
  srv.kapat();
}
process.exit(sonuc() ? 0 : 1);
