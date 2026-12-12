// Birimler ve görev takibi (sahte API, sözleşme §3/§6):
//  A) Sema 1 veritabanı (ileri tarihli örnek kayıtlar + kullanıcının kendi mesajları) → göç (sema 2, gorevler, gorevIdleri,
//     birimler gömülü profilden) + bir kez tarih onarımı; kullanıcı mesajlarına dokunulmaz; yenilemede ikinci kez kaymaz;
//     mesaj sırası (en yeni altta) telefon, talep detayı ve demoda.
//  B) Örnek verilerle yeni veritabanı: tarih kaydırma, Bugün/Gecikti, aksiyon özeti sayıları, menü rozeti.
//  C) Aktarım akışı uçtan uca: mesaj → analiz → Onayla ve Gönder → aktarım diyaloğu → görev → Başla → Tamamla ve aktar →
//     Tamamla → talep tamamlandı → "Haber ver" → bildirim (tur: bildirim). Ayrıca not, birimi değiştir, iptal, geri al.
//  D) İşletme Profili: birimler bölümü, varsayılan birim, açık görevi olan birim silinmez, yeni profilin hazır birimleri.
//  E) Gecikme hesabı (sabit saatle).
import path from "node:path";
import { sunucu, tarayici, hataTopla, acVeKur, bekle, check, sonuc, ciktiKlasoru } from "./ortam.mjs";
import { sahteApiKur } from "./sahte-api.mjs";

const OUT = ciktiKlasoru("gorev-akisi");
const srv = await sunucu(8796);
const hatalar = [];
const modalBtn = (page, ad) => page.locator(".modal-foot").getByRole("button", { name: ad, exact: true });
const altta = (sel) => (page) => page.evaluate((s) => { const e = document.querySelector(s); return !!e && e.scrollHeight - e.scrollTop - e.clientHeight < 4; }, sel);

/* ---------- A) Göç + tarih onarımı + mesaj sırası ---------- */
{
  const { browser, ctx } = await tarayici({ viewport: { width: 1440, height: 900 } });
  await sahteApiKur(ctx, { mod: "ok", gecikmeMs: 100 });
  const page = await ctx.newPage();
  hataTopla(page, hatalar);
  try {
    await page.goto(srv.url);
    await page.locator("#btn-klasor").waitFor();
    // Kaydırma yokken kurulmuş (0.2.0) bir veritabanını taklit et: örnek kayıtlar dosyadaki ileri tarihleriyle, görev yok
    const kur = await page.evaluate(async () => {
      const o = kopya(GOMULU.ornekKonusmalar);
      const profiller = kopya(GOMULU.profiller).map((p) => {
        delete p.birimler;
        p.talepTurleri.forEach((t) => delete t.birim);
        return p;
      });
      const talepler = o.talepler.map((t) => {
        delete t.gorevIdleri;
        if (t.durum === "islemde") t.durum = "yanitlandi";
        return t;
      });
      const simdi = nowIso();
      // Kullanıcının kendi mesajları: biri örnek kimliğiyle çakışan (farklı metin), biri yeni; ikisi de bugün
      const cakisan = o.mesajlar.find((m) => m.musteriId === "c-001" && m.yon === "gelen");
      const mesajlar = o.mesajlar.filter((m) => m.id !== "m-000033");
      const k1 = { id: "m-000033", profilId: "pastane", musteriId: "c-001", yon: "gelen", metin: "kullanıcı mesajı (bugün)", zaman: simdi, talepId: cakisan.talepId };
      const k2 = { id: "m-000099", profilId: "pastane", musteriId: "c-001", yon: "giden", metin: "esnafın bugünkü cevabı", zaman: simdi, talepId: cakisan.talepId };
      mesajlar.push(k1, k2);
      const db = { uygulama: "esnaf-asistani", sema: 1, olusturma: "2026-12-02T19:40:00+03:00", ayarlar: { aktifProfil: "pastane", saglayici: "gemini", model: "", efor: "low" }, profiller, musteriler: o.musteriler, mesajlar, talepler, olcumler: [], gunluk: [] };
      const dir = await (await navigator.storage.getDirectory()).getDirectoryHandle("KobiYapayZekaProjesi", { create: true });
      const w = await (await dir.getFileHandle("veritabani.json", { create: true })).createWritable();
      await w.write(JSON.stringify(db, null, 2));
      await w.close();
      return { gun: ornekKaydirmaGun(), simdi, ornekSon: o.mesajlar.map((m) => m.zaman).sort().at(-1), t1: o.talepler.find((t) => t.id === "t-000001") };
    });
    await page.locator("#btn-klasor").click();
    await page.locator("#side-nav").waitFor();
    const d = await page.evaluate(() => kopya(Store.db));
    check(d.sema === 2 && Array.isArray(d.gorevler) && d.gorevler.length === 0 && d.talepler.every((t) => Array.isArray(t.gorevIdleri)), "Göç: sema 1 → 2, gorevler [], her talepte gorevIdleri");
    check(d.gunluk.some((g) => g.islem === "veritabani-goc" && /sema 1 → 2/.test(g.detay)), "Günlükte göç kaydı: " + d.gunluk.find((g) => g.islem === "veritabani-goc")?.detay);
    const pst = d.profiller.find((p) => p.id === "pastane");
    check(pst.birimler?.length >= 2 && pst.talepTurleri.find((t) => t.kod === "siparis").birim, `Göç: birimi olmayan profile gömülü profilin birimleri ve tür eşlemesi eklendi (${pst.birimler.map((b) => b.kod).join(", ")})`);
    if (kur.gun < 0) {
      const onarim = d.gunluk.find((g) => g.islem === "ornek-tarih-onarildi");
      check(!!onarim, "Tarih onarımı günlükte: " + onarim?.detay);
      const dun = await page.evaluate(() => { const n = new Date(); return ymd(new Date(n.getFullYear(), n.getMonth(), n.getDate() - 1)); });
      const ornekler = d.mesajlar.filter((m) => !["m-000033", "m-000099"].includes(m.id));
      const son = ornekler.map((m) => m.zaman).sort().at(-1);
      check(son.slice(0, 10) === dun && son.slice(10) === kur.ornekSon.slice(10), `En son örnek mesaj dünkü güne kaydı, saat korundu: ${kur.ornekSon} → ${son}`);
      check(ornekler.every((m) => Date.parse(m.zaman) < Date.now()), "Hiçbir örnek mesaj ileri tarihli değil");
      const k = d.mesajlar.filter((m) => ["m-000033", "m-000099"].includes(m.id));
      check(k.every((m) => m.zaman === kur.simdi) && k[0].metin === "kullanıcı mesajı (bugün)", "Kullanıcının mesajlarına (örnek kimliğiyle çakışan dahil) dokunulmadı");
      const t1 = d.talepler.find((t) => t.id === "t-000001");
      check(t1.olusturma === (await page.evaluate(([z, g]) => tarihKaydir(z, g), [kur.t1.olusturma, kur.gun])) && t1.bilgiler.tarih === (await page.evaluate(([z, g]) => tarihKaydir(z, g), [kur.t1.bilgiler.tarih, kur.gun])), `Örnek talep de kaydı: olusturma ${kur.t1.olusturma} → ${t1.olusturma}, teslim ${kur.t1.bilgiler.tarih} → ${t1.bilgiler.tarih}`);
    } else check(true, "Örnek tarihler zaten geçmişte (bugün ≥ örnek son günü); onarım gerekmez");

    // Mesaj sırası: telefon, talep detayı ve demoda en yeni mesaj altta, görünüm altta
    await page.evaluate(() => ((UI.pageState.musteri = { pastane: "c-001" }), goTab("musteri")));
    await page.locator(".phone .bubble").last().waitFor();
    const balonlar = await page.locator(".phone .bubble .b-text").allInnerTexts();
    check(balonlar.at(-1) === "esnafın bugünkü cevabı" && balonlar.at(-2) === "kullanıcı mesajı (bugün)", "Telefon: bugünkü mesajlar en altta (" + balonlar.length + " balon)");
    await page.waitForTimeout(100);
    check(await altta(".phone .chat-body")(page), "Telefon açılışta en alta kaydırılmış");
    const sonSatir = await page.locator('[data-mus="c-001"] small').innerText();
    check(sonSatir === "İşletme: esnafın bugünkü cevabı", "Müşteri listesinde son mesaj doğru: " + sonSatir);
    await page.screenshot({ path: path.join(OUT, "a1-telefon-sira.png") });
    const tid = d.mesajlar.find((m) => m.id === "m-000099").talepId;
    await page.evaluate((id) => goTab("talepler", id), tid);
    await page.locator(".thread .tmsg").last().waitFor();
    check((await page.locator(".thread .tmsg .tm-text").last().innerText()) === "esnafın bugünkü cevabı", "Talep detayı: en yeni mesaj altta");
    await page.waitForTimeout(100);
    check(await altta(".thread")(page), "Talep detayı sohbeti en alta kaydırılmış");
    await page.evaluate((id) => ((UI.pageState.demo = { talepId: id }), goTab("demo")), tid);
    await page.locator("#demo-tel .bubble").last().waitFor();
    check((await page.locator("#demo-tel .bubble .b-text").last().innerText()) === "esnafın bugünkü cevabı", "Demo telefonu: en yeni mesaj altta");
    // Yeni mesaj gönderilince en alta eklenir
    await page.locator("#demo-tel textarea").fill("Bir de mum ekler misiniz?");
    await page.locator("#demo-tel .send").click();
    await bekle(page, () => [...document.querySelectorAll("#demo-tel .bubble .b-text")].at(-1)?.textContent === "Bir de mum ekler misiniz?");
    check(await altta("#demo-tel .chat-body")(page), "Gönderilen mesaj en altta ve görünüm altta");

    // Yenile: ikinci kez kaydırma olmaz
    await page.evaluate(() => Store.saveNow());
    const once = await page.evaluate(() => JSON.stringify(Store.db.mesajlar.map((m) => m.zaman)));
    await page.reload();
    const ilk = await Promise.race([page.locator("#side-nav").waitFor().then(() => "kabuk"), page.locator("#btn-izin").waitFor().then(() => "izin")]);
    if (ilk === "izin") await page.click("#btn-izin");
    await page.locator("#side-nav").waitFor();
    const sonra = await page.evaluate(() => ({ z: JSON.stringify(Store.db.mesajlar.map((m) => m.zaman)), n: Store.db.gunluk.filter((g) => g.islem === "ornek-tarih-onarildi").length, goc: Store.db.gunluk.filter((g) => g.islem === "veritabani-goc").length }));
    check(once === sonra.z && sonra.n <= 1 && sonra.goc === 1, "Yeniden açılışta ikinci kaydırma/göç yok");
    const dosya = await page.evaluate(async () => JSON.parse((await Store.readText("veritabani.json")).text));
    check(dosya.sema === 2 && Array.isArray(dosya.gorevler), "Dosyada sema 2 ve gorevler");
    const yedekVar = await page.evaluate(async () => (await Store.yedekler()).length > 0);
    check(yedekVar, "Göçten önceki hal yedek/ klasöründe");
  } catch (e) {
    check(false, "A) beklenmeyen hata: " + e.message);
    await page.screenshot({ path: path.join(OUT, "hata-a.png") }).catch(() => {});
  }
  await browser.close();
}

/* ---------- B–E ---------- */
{
  const { browser, ctx } = await tarayici({ viewport: { width: 1440, height: 900 } });
  const api = await sahteApiKur(ctx, { mod: "ok", gecikmeMs: 150 });
  const page = await ctx.newPage();
  hataTopla(page, hatalar);
  try {
    await acVeKur(page, srv.url, "ornek");
    await page.evaluate(async () => {
      AI.anahtarlar = await Store.anahtarYaz("gemini", "AIzaSy-sahte-gorev");
      aktifProfilSec("pastane");
    });

    // B) Tarih kaydırma ve örnek görevler
    const b = await page.evaluate(() => {
      const n = new Date();
      const dun = ymd(new Date(n.getFullYear(), n.getMonth(), n.getDate() - 1));
      const zd = Object.fromEntries(Store.db.gorevler.map((g) => [g.id, gorevZamanDurumu(g)]));
      return { dun, sonMesaj: Store.db.mesajlar.map((m) => m.zaman).sort().at(-1), zd, ileri: Store.db.gorevler.find((g) => g.id === "g-000004")?.sonTarih, bugun: ymd(n), t5: aktarimBekliyor(talepById("t-000005")), t6: aktarimBekliyor(talepById("t-000006")), sema: Store.db.sema };
    });
    check(b.sema === 2 && b.sonMesaj.slice(0, 10) === b.dun, `Örnek verilerle kurulum: en son örnek mesaj dün (${b.sonMesaj})`);
    check(b.zd["g-000007"] === "gecikti" && b.zd["g-000006"] === "bugun" && b.zd["g-000004"] === null && b.ileri > b.bugun, `Kaydırma sonrası: g-000007 Gecikti, g-000006 Bugün, g-000004 ileri tarihli (${b.ileri})`);
    check(b.t5 && b.t6, "t-000005 ve t-000006 'Aktarım bekliyor'");

    // Aksiyon özeti: bağımsız hesapla karşılaştır
    const ozetKarsilastir = async (pid) => {
      const db = await page.evaluate(() => kopya(Store.db));
      const bugun = await page.evaluate(() => ymd(new Date()));
      const saat = await page.evaluate(() => { const n = new Date(); return pad2(n.getHours()) + ":" + pad2(n.getMinutes()); });
      const p = db.profiller.find((x) => x.id === pid);
      const acikG = (g) => g.durum === "bekliyor" || g.durum === "yapiliyor";
      const tp = db.talepler.filter((t) => t.profilId === pid);
      const gp = db.gorevler.filter((g) => g.profilId === pid && acikG(g));
      const birimVar = (t) => { const k = p.talepTurleri.find((x) => x.kod === t.tur)?.birim; return !!k && p.birimler.some((x) => x.kod === k); };
      const gec = (g) => g.sonTarih && (g.sonTarih < bugun || (g.sonTarih === bugun && g.sonSaat && g.sonSaat < saat));
      const beklenen = {
        yanitBekleyen: tp.filter((t) => t.durum === "yeni").length,
        aktarimBekleyen: tp.filter((t) => t.durum === "yanitlandi" && birimVar(t) && !db.gorevler.some((g) => g.talepId === t.id && g.durum !== "iptal")).length,
        acikIs: gp.length,
        geciken: gp.filter(gec).length,
      };
      const gercek = await page.evaluate((id) => aksiyonOzeti(id), pid);
      return { beklenen, gercek, esit: Object.keys(beklenen).every((k) => beklenen[k] === gercek[k]) };
    };
    for (const pid of ["pastane", "butik"]) {
      const r = await ozetKarsilastir(pid);
      check(r.esit, `${pid} aksiyon özeti bağımsız hesapla aynı: ${JSON.stringify(r.gercek)}`);
    }
    await page.evaluate(() => goTab("talepler"));
    await page.locator(".aksiyon-serit").waitFor();
    const serit = await page.$$eval(".aks-kart", (k) => k.map((x) => +x.querySelector("b").textContent));
    const oz = await page.evaluate(() => aksiyonOzeti("pastane"));
    check(JSON.stringify(serit) === JSON.stringify([oz.yanitBekleyen, oz.aktarimBekleyen, oz.acikIs, oz.geciken]), "Gelen Talepler aksiyon şeridi: " + serit.join(" · "));
    const rozet = await page.evaluate(() => { const r = document.querySelector('[data-tab="gorevler"] .nav-count'); return r ? { n: +r.textContent, kirmizi: r.classList.contains("danger") } : null; });
    check(rozet && rozet.n === oz.acikIs && rozet.kirmizi === oz.geciken > 0, `Menü rozeti: ${rozet?.n} açık görev${rozet?.kirmizi ? ", kırmızı (geciken var)" : ""}`);
    const t1 = await page.locator('tr[data-talep="t-000001"]').innerText();
    check(/Üretim Mutfağı · Bekliyor/.test(t1), "Satırda görev durumu: 'Üretim Mutfağı · Bekliyor'");
    check(await page.locator('[data-durum="islemde"]').count() === 1, "Durum segmentinde 'İşlemde' var");
    await page.screenshot({ path: path.join(OUT, "b1-gelen-talepler-aksiyon.png") });
    await page.click('[data-aksiyon="aktarim"]');
    const aktarimSatirlari = await page.$$eval("tr[data-talep]", (r) => r.map((x) => x.dataset.talep));
    check(aktarimSatirlari.includes("t-000005") && (await page.evaluate((ids) => ids.every((id) => aktarimBekliyor(talepById(id))), aktarimSatirlari)), "'Aktarım bekleyen' kartı filtreler: " + aktarimSatirlari.join(", "));
    check((await page.locator('tr[data-talep="t-000005"]').innerText()).includes("Aktarım bekliyor"), "Satırda 'Aktarım bekliyor' uyarısı");
    await page.click('[data-durum="islemde"]');
    const islemde = await page.$$eval("tr[data-talep]", (r) => r.map((x) => x.dataset.talep));
    check(islemde.length > 0 && (await page.evaluate((ids) => ids.every((id) => talepById(id).durum === "islemde"), islemde)), "İşlemde filtresi: " + islemde.join(", "));
    await page.click('[data-aksiyon="geciken"]');
    await page.locator(".pano").waitFor();
    const gecKart = await page.$$eval(".pano .gk", (k) => k.map((x) => x.dataset.gorev));
    check(gecKart.length === oz.geciken && gecKart.includes("g-000007"), "'Geciken' kartı → Görevler, yalnız gecikenler: " + gecKart.join(", "));
    await page.click("[data-zaman-temizle]");

    // C) Aktarım akışı uçtan uca
    await page.evaluate(() => goTab("musteri"));
    await page.click("#yeni-mus");
    await page.fill("#prompt-in", "Deniz A.");
    await modalBtn(page, "Ekle").click();
    await page.locator(".phone textarea").fill("Cumartesi 15 kişilik çikolatalı pasta istiyorum, üstüne 'İyi ki doğdun Ece' yazılsın.");
    await page.locator(".phone .send").click();
    await bekle(page, () => AI.calisan.size === 0 && Store.db.talepler.at(-1).tur === "siparis");
    const tid = await page.evaluate(() => Store.db.talepler.at(-1).id);
    await page.evaluate((id) => goTab("talepler", id), tid);
    await page.locator("[data-cevap]").waitFor();
    // Cevap gönderilmeden aktarım yok: buton yok, "Önce müşteriye cevap verin" uyarısı, diyalog açılmaz
    check(!(await page.locator("[data-aktar]").count()) && (await page.locator("[data-once-cevap]").count()) === 1, "Cevaptan önce 'Birime Aktar' yok; 'Önce müşteriye cevap verin' uyarısı var");
    check(await page.evaluate((id) => aktarimDialog(id).then((r) => r === null && !document.querySelector(".modal #ak-birim") && aktarimEngeli(talepById(id)) === "cevap"), tid), "Cevaptan önce aktarım diyaloğu açılmıyor");
    // Zorunlu saat eksik; esnaf (müşteriden öğrendiği) saati Bilgiler bölümüne girer, sonra cevabı onaylar
    await page.locator('input[data-alan="saat"]').fill("14:00");
    await page.locator('input[data-alan="saat"]').dispatchEvent("change");
    await page.getByRole("button", { name: "Onayla ve Gönder" }).click();
    await page.locator(".modal #ak-birim").waitFor();
    const f = await page.evaluate(() => ({ birim: $("#ak-birim").value, baslik: $("#ak-baslik").value, aciklama: $("#ak-aciklama").value, tarih: $("#ak-tarih").value, saat: $("#ak-saat").value, oncelik: $("#ak-oncelik").value }));
    check(f.birim === "mutfak" && f.baslik === "Çikolatalı Yaş Pasta ×1, 15 kişilik hazırla" && /İyi ki doğdun Ece/.test(f.aciklama) && f.tarih === "2026-12-05", `Diyalog önceden dolu: ${f.birim} · "${f.baslik}" · "${f.aciklama}" · ${f.tarih} ${f.saat || "(saat yok)"} · ${f.oncelik}`);
    await page.fill("#ak-saat", "14:00");
    await page.waitForTimeout(300);
    await page.evaluate(() => document.querySelectorAll(".toast").forEach((t) => t.remove()));
    await page.screenshot({ path: path.join(OUT, "c1-aktarim-diyalogu.png") });
    await modalBtn(page, "Aktar").click();
    await bekle(page, (id) => talepGorevleri(id).length === 1, tid);
    const g1 = await page.evaluate((id) => talepGorevleri(id)[0], tid);
    const t1d = await page.evaluate((id) => talepById(id), tid);
    check(g1.birim === "mutfak" && g1.sonSaat === "14:00" && g1.durum === "bekliyor" && t1d.durum === "islemde" && t1d.gorevIdleri.includes(g1.id), `Görev açıldı (${g1.id}, ${g1.birim}, ${g1.sonTarih} ${g1.sonSaat}); talep İşlemde`);
    await page.locator('[data-is-takibi] .gorev-satir').waitFor();
    await page.waitForTimeout(300);
    check(!(await page.locator("[data-aktarim-bekliyor]").count()), "Talep detayında İş takibi listesinde görev, aktarım uyarısı yok");
    await page.screenshot({ path: path.join(OUT, "c2-talep-is-takibi.png") });

    // Görevler panosu (kanban, sürükle-bırak): Bekliyor → Yapılıyor → birim çipine aktar → Tamamlandı
    await page.evaluate(() => ((UI.pageState.gorevFiltre = null), goTab("gorevler")));
    const kart = () => page.locator(`.gk[data-gorev="${g1.id}"]`);
    const sutun = (d) => `.pano-sutun[data-drop-durum="${d}"]`;
    const cipSel = (b) => `.bcip[data-drop-birim="${b}"]`;
    check((await page.locator(`${sutun("bekliyor")} .gk[data-gorev="${g1.id}"]`).count()) === 1 && (await kart().getAttribute("draggable")) === "true", "Kart Bekliyor sütununda, sürüklenebilir");
    check((await kart().locator(".btn").count()) === 0 && (await kart().locator(".gk-tutamac").count()) === 1, "Kartta büyük buton yok; sürükleme tutamacı var");
    await kart().dragTo(page.locator(sutun("yapiliyor")));
    await page.locator(`${sutun("yapiliyor")} .gk[data-gorev="${g1.id}"]`).waitFor();
    check(await page.evaluate((id) => gorevById(id).durum === "yapiliyor", g1.id), "Sürükle: Bekliyor → Yapılıyor (başla)");
    check(await page.locator(".toast", { hasText: "Yapılıyor" }).locator(".toast-btn", { hasText: "Geri al" }).isVisible(), "Bırakınca 'Geri al' eylemli toast");
    // İş başladı: müşteriye "hazırlanmaya başladı" bildirimi önerilir (profil şablonundan, onayla gider)
    await page.locator(".modal [data-bildirim-metin]").waitFor();
    const bm1 = await page.locator(".modal [data-bildirim-metin]").inputValue();
    check(/^Değerli müşterimiz, Çikolatalı Yaş Pasta siparişiniz hazırlanmaya başladı\. Teslim zamanı: .*saat 14:00\./.test(bm1) && bm1.trim().endsWith(await page.evaluate(() => profilById("pastane").imza)), "Yapılıyor → 'hazırlanmaya başladı' bildirimi önerildi: " + bm1.replace(/\n/g, " / "));
    await page.screenshot({ path: path.join(OUT, "c2b-bildirim-basladi.png") });
    await modalBtn(page, "Gönder").click();
    await bekle(page, (id) => Store.db.mesajlar.at(-1).talepId === id && Store.db.mesajlar.at(-1).asama === "basladi", tid);
    const mb = await page.evaluate((id) => ({ m: Store.db.mesajlar.at(-1), t: talepById(id) }), tid);
    check(mb.m.tur === "bildirim" && mb.m.yon === "giden" && mb.t.durum === "islemde" && mb.t.gonderilenCevap !== mb.m.metin, "Bildirim giden mesaj (tur bildirim, asama basladi); talep İşlemde, gönderilen cevap değişmedi");
    // Not ekle: "⋯" menüsünden klavyeyle
    await kart().locator("summary").focus();
    await page.keyboard.press("Enter");
    await kart().locator('[data-gk="not"]').waitFor();
    await kart().locator('[data-gk="not"]').focus();
    await page.keyboard.press("Enter");
    await page.fill("#gn-not", "Mum eklenecek.");
    await modalBtn(page, "Ekle").click();
    await bekle(page, (id) => gorevById(id).gecmis.some((h) => h.islem === "not"), g1.id);
    check((await kart().locator(".gk-not").getAttribute("title")).includes("Mum eklenecek."), "'⋯' menüsünden klavyeyle not eklendi");
    // Birim çipine bırak → onay diyaloğu (yol, iki seçenek, not) → Enter = "iş bitti, aktar"
    await kart().dragTo(page.locator(cipSel("paket_teslimat")));
    await page.locator(".modal .aktar-yol").waitFor();
    const yolMetni = (await page.locator(".modal .aktar-yol").innerText()).replace(/\s+/g, " ").trim();
    check(yolMetni === "Üretim Mutfağı Paketleme ve Teslimat" && (await page.locator('.modal input[name=ga-mod][value=tamamla]').isChecked()), "Aktarım onayı: Üretim Mutfağı → Paketleme ve Teslimat, varsayılan 'Bu birimdeki iş bitti, aktar'");
    await page.fill("#ga-not", "Pasta hazır, kutulandı.");
    await page.keyboard.press("Enter");
    await bekle(page, (id) => talepGorevleri(id).length === 2, tid);
    const [eski, yeni] = await page.evaluate((id) => talepGorevleri(id), tid);
    const gs = eski.gecmis.map((h) => h.islem);
    const sonIki = eski.gecmis.slice(-2);
    check(eski.durum === "tamamlandi" && JSON.stringify(gs) === JSON.stringify(["olusturuldu", "basladi", "not", "tamamlandi", "aktarildi"]) && sonIki[0].zaman === sonIki[1].zaman && sonIki[1].detay.includes(yeni.id), `Enter ile aktarıldı; eski görev tamamlandı; geçmiş: ${gs.join(" → ")} (aktarildi: "${sonIki[1].detay}")`);
    check(yeni.oncekiGorevId === eski.id && yeni.birim === "paket_teslimat" && yeni.durum === "bekliyor" && yeni.gecmis[0].islem === "olusturuldu" && yeni.gecmis[0].detay.includes(eski.id) && yeni.sonSaat === "14:00" && yeni.aciklama.includes("Pasta hazır, kutulandı."), `Yeni görev ${yeni.id}: oncekiGorevId ${yeni.oncekiGorevId}, notu açıklamada, olusturuldu "${yeni.gecmis[0].detay}"`);
    check(await page.evaluate((id) => talepById(id).durum === "islemde", tid), "Aktarım sırasında talep İşlemde kaldı");
    const yk = page.locator(`.gk[data-gorev="${yeni.id}"]`);
    check((await yk.locator(".gk-aktarim").innerText()).includes("Üretim Mutfağı biriminden aktarıldı"), "Kartta 'Üretim Mutfağı biriminden aktarıldı'");
    await page.waitForTimeout(300);
    await page.evaluate(() => document.querySelectorAll(".toast").forEach((t) => t.remove()));
    await page.screenshot({ path: path.join(OUT, "c3-gorevler-panosu.png") });
    // Paketleme işi Yapılıyor'a alınınca "iş başladı" ikinci kez sorulmaz (talep başına bir kez)
    await yk.dragTo(page.locator(sutun("yapiliyor")));
    await bekle(page, (id) => gorevById(id).durum === "yapiliyor", yeni.id);
    await page.waitForTimeout(300);
    check(!(await page.locator(".modal [data-bildirim-metin]").count()), "İkinci birimde iş başlayınca bildirim yeniden sorulmadı");
    await yk.dragTo(page.locator(sutun("tamamlandi")));
    await page.locator(".modal [data-bildirim-metin]").waitFor();
    check(await page.evaluate((id) => talepById(id).durum === "tamamlandi" && Store.db.gunluk.some((g) => g.islem === "talep-tamamlandi" && g.detay.startsWith(id)), tid), "Sürükle: Yapılıyor → Tamamlandı; son görev bitince talep Tamamlandı");
    const taslak = await page.locator(".modal [data-bildirim-metin]").inputValue();
    check(/^Değerli müşterimiz, Çikolatalı Yaş Pasta siparişiniz hazır\./.test(taslak) && taslak.includes("14:00") && taslak.trim().endsWith(await page.evaluate(() => profilById("pastane").imza)), "Talep tamamlandı → 'siparişiniz hazır' bildirimi önerildi (imzalı): " + taslak.replace(/\n/g, " / "));
    await page.screenshot({ path: path.join(OUT, "c4-talep-tamamlandi-bildirim.png") });
    await modalBtn(page, "Gönder").click();
    await bekle(page, (id) => Store.db.mesajlar.at(-1).talepId === id && Store.db.mesajlar.at(-1).asama === "tamamlandi", tid);
    await page.waitForTimeout(400); // kapanan modalın animasyonu
    const son = await page.evaluate((id) => ({ t: talepById(id), m: Store.db.mesajlar.at(-1) }), tid);
    check(son.t.durum === "tamamlandi" && son.m.tur === "bildirim" && !(await page.locator(".modal").count()), "Bildirim giden mesaj (tur: bildirim, asama tamamlandi); talep Tamamlandı kaldı");
    await page.evaluate((id) => goTab("talepler", id), tid);
    await page.locator("[data-haber-oneri]").waitFor();
    check((await page.locator("[data-haber-oneri]").innerText()).includes("Talep tamamlandı") && !(await page.evaluate((id) => haberBekliyor(talepById(id)), tid)), "Talep detayında haber verildi (yeniden haber önerisi yok)");
    await page.evaluate(() => goTab("musteri"));
    const baloncuk = await page.locator(".phone .bubble .b-text").allInnerTexts();
    check(baloncuk.at(-1).includes("siparişiniz hazır") && baloncuk.at(-2).includes("hazırlanmaya başladı"), "İki bildirim müşteri telefonunda sırayla, en altta");

    // Geri al → talep yeniden İşlemde; iptal → tamamlandı (diğeri tamamlanmıştı)
    await page.evaluate((id) => gorevDurum(id, "geriAl"), yeni.id);
    check(await page.evaluate((id) => talepById(id).durum === "islemde", tid), "Geri al → görev Bekliyor, talep İşlemde");
    await page.evaluate((id) => gorevDurum(id, "tamamla"), yeni.id);

    // Birimi değiştir (yanlış birim → iptal + yeni) ve hepsi iptal → yanıtlandı + aktarım bekliyor
    const t5 = "t-000005";
    const r = await page.evaluate((id) => {
      const g = gorevOlustur(id, { birim: "satis" });
      const d1 = talepById(id).durum;
      const y = gorevAktar(g.id, { birim: "mutfak", mod: "iptal", not: "Yanlış birim" });
      const eskiG = gorevById(g.id);
      const d2 = talepById(id).durum;
      gorevDurum(y.id, "iptal");
      return { d1, d2, eskiDurum: eskiG.durum, eskiGecmis: eskiG.gecmis.map((h) => h.islem), d3: talepById(id).durum, bekliyor: aktarimBekliyor(talepById(id)) };
    }, t5);
    check(r.d1 === "islemde" && r.eskiDurum === "iptal" && JSON.stringify(r.eskiGecmis) === '["olusturuldu","iptal","aktarildi"]' && r.d2 === "islemde", `Birimi değiştir: eski görev iptal (${r.eskiGecmis.join(" → ")}), yenisi açık, talep İşlemde`);
    check(r.d3 === "yanitlandi" && r.bekliyor, "Tüm görevler iptal → talep Yanıtlandı ve yeniden 'Aktarım bekliyor'");
    // Müşteri işlemdeki talebe yazınca talep Yeni olur, açık görev sürer
    const r2 = await page.evaluate(() => {
      const t = talepById("t-000001");
      t.guncelleme = nowIso();
      const once = t.durum;
      mesajGonder(t.musteriId, "Saat 12 yerine 13 olabilir mi?");
      return { once, sonra: talepById("t-000001").durum, acik: talepGorevleri("t-000001").filter(gorevAcik).length };
    });
    check(r2.once === "islemde" && r2.sonra === "yeni" && r2.acik === 1, "Müşteri İşlemdeki talebe yazdı → Yeni, açık görev sürdü");
    const gunluk = await page.evaluate(() => [...new Set(Store.db.gunluk.map((g) => g.islem))]);
    check(["gorev-olusturuldu", "gorev-basladi", "gorev-tamamlandi", "gorev-aktarildi", "gorev-iptal", "gorev-not"].every((x) => gunluk.includes(x)), "Günlükte sözleşmedeki görev kayıt adları");
    await page.evaluate(() => Store.saveNow());
    const dosya = await page.evaluate(async () => JSON.parse((await Store.readText("veritabani.json")).text));
    check(dosya.gorevler.some((g) => g.id === yeni.id) && dosya.talepler.find((t) => t.id === tid).gorevIdleri.length === 2, "Görevler veritabani.json'a yazıldı");

    // D) İşletme Profili: birimler
    await page.evaluate(() => goTab("profil"));
    await page.locator('[data-bolum="birimler"]').waitFor();
    const birimSatir = await page.locator('[data-bolum="birimler"] tbody tr').count();
    check(birimSatir === (await page.evaluate(() => aktifProfil().birimler.length)), `Birimler bölümü: ${birimSatir} birim`);
    await page.click('[data-ekle="birimler"]');
    await page.locator('[data-bolum="birimler"] tbody tr').last().locator('input[data-k="ad"]').fill("Süsleme Atölyesi");
    const yb = await page.evaluate(() => aktifProfil().birimler.at(-1));
    check(yb.kod === "susleme_atolyesi" && yb.ad === "Süsleme Atölyesi", "Yeni birimin kodu adından türedi: " + yb.kod);
    const sel = page.locator('[data-bolum="turler"] tbody tr').filter({ has: page.locator("code", { hasText: /^diger$/ }) }).locator('select[data-k="birim"]');
    check((await sel.locator("option").allInnerTexts()).includes("Süsleme Atölyesi"), "Yeni birim tür tablosundaki seçimde (yeniden çizmeden)");
    await sel.selectOption("susleme_atolyesi");
    await bekle(page, () => aktifProfil().talepTurleri.find((t) => t.kod === "diger").birim === "susleme_atolyesi");
    check(true, "Türün varsayılan birimi seçildi (diger → susleme_atolyesi)");
    await page.locator('[data-bolum="birimler"]').screenshot({ path: path.join(OUT, "d1-profil-birimler.png") });
    // Açık görevi olan birim silinmez
    const mutfakI = await page.evaluate(() => aktifProfil().birimler.findIndex((b) => b.kod === "mutfak"));
    await page.click(`[data-birim-sil="${mutfakI}"]`);
    await page.locator(".modal", { hasText: "Birim silinemez" }).waitFor();
    await modalBtn(page, "Tamam").click();
    check(await page.evaluate(() => aktifProfil().birimler.some((b) => b.kod === "mutfak")), "Açık görevi olan birim silinmedi (uyarı)");
    // Yeni profil hazır birimlerle gelir; dışa aktarma birimleri taşır
    await page.click("#pr-yeni");
    await page.fill("#np-ad", "Makas Kuaför");
    await page.getByRole("button", { name: "Oluştur" }).click();
    await page.locator(".profil-head h2", { hasText: "Makas Kuaför" }).waitFor();
    const np = await page.evaluate(() => aktifProfil());
    check(np.birimler.length >= 2 && np.talepTurleri.find((t) => t.kod === "siparis").birim && np.talepTurleri.find((t) => t.kod === "soru").birim === null, `Yeni profil hazır birimlerle: ${np.birimler.map((b) => b.ad).join(", ")}`);
    const [dl] = await Promise.all([page.waitForEvent("download"), page.click("#pr-disa")]);
    const disa = JSON.parse(await (await import("node:fs")).promises.readFile(await dl.path(), "utf8"));
    check(JSON.stringify(disa.birimler) === JSON.stringify(np.birimler) && disa.talepTurleri.some((t) => t.birim), "Dışa aktarılan profil birimleri ve tür eşlemesini taşıyor");

    // F) "yeni" önceliklidir (sözleşme §3): yeni talepte görev açma/tamamlama durumu değiştirmez; cevapla belirlenir
    await page.evaluate(() => aktifProfilSec("pastane"));
    const f1 = await page.evaluate(() => {
      const id = "t-000001"; // yukarıda müşteri yeniden yazdı: yeni, g-000004 açık
      const once = talepById(id).durum;
      if (gorevOlustur(id, { birim: "paket_teslimat" })) throw new Error("Cevapsız talep aktarıldı");
      // Daha önce açılmış ikinci bir görev ile müşterinin son mesajını bekleme durumunu sına.
      const g = { ...kopya(gorevById("g-000004")), id: "g-test-2", baslik: "Mumu ekle" };
      Store.db.gorevler.push(g);
      talepById(id).gorevIdleri.push(g.id);
      const acilinca = talepById(id).durum;
      const r1 = gorevDurum("g-000004", "tamamla");
      return { once, acilinca, sonraTek: talepById(id).durum, r1, yeniG: g.id, yb: aksiyonOzeti("pastane").yanitBekleyen };
    });
    await page.evaluate(() => goTab("gorevler"));
    await page.locator(`.gk[data-gorev="${f1.yeniG}"]`).dragTo(page.locator('.pano-sutun[data-drop-durum="tamamlandi"]'));
    await page.locator(".toast", { hasText: "Görevler bitti; müşterinin yanıt bekleyen mesajı var." }).waitFor();
    const f1b = await page.evaluate(() => ({ d: talepById("t-000001").durum, acik: talepGorevleri("t-000001").filter(gorevAcik).length, tamamToast: [...document.querySelectorAll(".toast")].some((t) => /Talep tamamlandı/.test(t.textContent)), yb: aksiyonOzeti("pastane").yanitBekleyen, log: Store.db.gunluk.some((g) => g.islem === "talep-tamamlandi" && g.detay.startsWith("t-000001")) }));
    check(f1.once === "yeni" && f1.acilinca === "yeni" && f1.sonraTek === "yeni" && !f1.r1.talepTamamlandi && f1b.d === "yeni" && f1b.acik === 0 && !f1b.tamamToast && !f1b.log && f1b.yb === f1.yb, `Yeni talepte aktarım engellendi ve mevcut görevler tamamlandı: talep 'yeni' kaldı, Yanıt bekleyen ${f1b.yb}; "Talep tamamlandı" yerine "Görevler bitti; müşterinin yanıt bekleyen mesajı var" uyarısı`);
    await page.evaluate(() => goTab("talepler", "t-000001"));
    check(await page.locator("[data-yanit-bekliyor]").isVisible(), "Talep detayında 'Görevler bitti; yanıt bekleyen mesaj var' uyarısı");
    await page.locator("[data-cevap]").fill("Mumu ekledik, saat 13:00'te hazır olacak.");
    await page.getByRole("button", { name: "Onayla ve Gönder" }).click();
    await bekle(page, () => talepById("t-000001").durum !== "yeni");
    const f2 = await page.evaluate(() => ({ d: talepById("t-000001").durum, m: Store.db.mesajlar.at(-1), modal: !!document.querySelector(".modal") }));
    check(f2.d === "tamamlandi" && f2.m.yon === "giden" && f2.m.tur !== "bildirim" && !f2.modal, "Ardından cevap gönderildi: görevler bitmiş → talep 'tamamlandi' (olağan cevap, aktarım diyaloğu yok)");

    // G) Kanban: sütunlar arası taşıma, çipe aktarım seçenekleri, Esc, ret, geri al toast'ı, klavye menüsü, kaydırma
    await page.evaluate(() => aktifProfilSec("pastane"));
    const ga = await page.evaluate(() => gorevOlustur("t-000002", { birim: "satis", baslik: "G testi: kasada paketi ayır" }).id);
    await page.evaluate(() => ((UI.pageState.gorevFiltre = null), goTab("gorevler")));
    const gk = (id = ga) => page.locator(`.gk[data-gorev="${id}"]`);
    const sut = (d) => page.locator(`.pano-sutun[data-drop-durum="${d}"]`);
    const cip = (b) => page.locator(`.bcip[data-drop-birim="${b}"]`);
    const gd = (id = ga) => page.evaluate((x) => gorevById(x), id);
    const toastGeriAl = (metin) => page.locator(".toast", { hasText: metin }).locator(".toast-btn", { hasText: "Geri al" });
    const temizToast = () => page.evaluate(() => document.querySelectorAll(".toast").forEach((t) => t.remove()));
    // Sürükleme sırasında çipler hedef olarak vurgulanır, kendi birimi pasif; sütun vurgulanır ve yer tutucu çıkar
    {
      const kb = await gk().boundingBox();
      const hb = await sut("yapiliyor").boundingBox();
      // Pano ekranı alta kadar doldurur (bant boşken sayfa ızgaranın 1fr satırında) ve sürüklerken boyu değişmez
      const panoOlc = () => page.evaluate(() => ({ pano: Math.round(document.querySelector(".pano").getBoundingClientRect().height), sayfaAlt: Math.round(document.querySelector("#page").getBoundingClientRect().bottom), vh: innerHeight }));
      const olc0 = await panoOlc();
      check(olc0.sayfaAlt === olc0.vh, `Sayfa alanı ekranın altına kadar uzanır (alt ${olc0.sayfaAlt} = pencere ${olc0.vh})`);
      await page.mouse.move(kb.x + 30, kb.y + 15);
      await page.mouse.down();
      await page.mouse.move(kb.x + 60, kb.y + 40, { steps: 4 });
      await page.mouse.move(hb.x + hb.width / 2, hb.y + hb.height / 2, { steps: 8 });
      const v = await page.evaluate(() => ({ sur: !!document.querySelector(".gorev-sayfa.surukleniyor"), pasif: [...document.querySelectorAll(".bcip.pasif")].map((c) => c.dataset.dropBirim), hedef: document.querySelector('.pano-sutun[data-drop-durum="yapiliyor"]').classList.contains("drop-on"), yer: !!document.querySelector('.pano-sutun[data-drop-durum="yapiliyor"] .gk-yer') }));
      check(v.sur && JSON.stringify(v.pasif) === '["satis"]' && v.hedef && v.yer, `Sürüklerken: çipler hedef, kendi birimi pasif (${v.pasif.join(",")}), hedef sütun vurgulu, yer tutucu var`);
      const olc1 = await panoOlc();
      check(olc1.pano === olc0.pano, `Sürüklerken yer tutucu panoyu uzatmaz (pano ${olc0.pano} → ${olc1.pano} px)`);
      await page.mouse.up();
      await bekle(page, (id) => gorevById(id).durum === "yapiliyor", ga);
    }
    // Geri al toast'ı: son işlemi (başla) geri yükler
    const gecmisOnce = (await gd()).gecmis.length;
    await toastGeriAl("Yapılıyor").click();
    await bekle(page, (id) => gorevById(id).durum === "bekliyor", ga);
    check((await gd()).gecmis.length === gecmisOnce - 1 && (await page.evaluate(() => Store.db.gunluk.at(-1).islem)) === "gorev-geri-alindi", "Toast 'Geri al': görev önceki durumuna (Bekliyor) döndü, geçmiş kaydı da geri alındı; günlükte geri alma kaydı");
    // Bekliyor → Tamamlandı → Yapılıyor (geri al + başla) → Bekliyor (beklemeye al)
    await temizToast();
    await gk().dragTo(sut("tamamlandi"));
    await bekle(page, (id) => gorevById(id).durum === "tamamlandi", ga);
    check(await page.evaluate(() => talepById("t-000002").durum === "tamamlandi"), "Sürükle: Bekliyor → Tamamlandı (tamamla); talebin son görevi → talep tamamlandı");
    await gk().dragTo(sut("yapiliyor"));
    await bekle(page, (id) => gorevById(id).durum === "yapiliyor", ga);
    const g2 = await gd();
    check(g2.gecmis.slice(-2).map((h) => h.islem).join(",") === "geri_alindi,basladi" && !g2.tamamlanma && (await page.evaluate(() => talepById("t-000002").durum)) === "islemde", "Sürükle: Tamamlandı → Yapılıyor (geri al + başla); talep yeniden İşlemde");
    await gk().dragTo(sut("bekliyor"));
    await bekle(page, (id) => gorevById(id).durum === "bekliyor", ga);
    check((await gd()).gecmis.at(-1).islem === "geri_alindi", "Sürükle: Yapılıyor → Bekliyor (beklemeye al; geçmişte geri_alindi)");
    // Çipe bırak + Esc → hiçbir şey değişmez
    const nG = await page.evaluate(() => Store.db.gorevler.length);
    await gk().dragTo(cip("mutfak"));
    await page.locator(".modal .aktar-yol").waitFor();
    await page.keyboard.press("Escape");
    await page.waitForTimeout(250);
    check((await page.evaluate(() => Store.db.gorevler.length)) === nG && (await gd()).birim === "satis" && (await gd()).durum === "bekliyor", "Aktarım onayında Esc → vazgeçildi, değişiklik yok");
    // "Yanlış birim, taşı" + not → eski görev iptal, yenisi hedefte
    await gk().dragTo(cip("mutfak"));
    await page.locator(".modal .aktar-yol").waitFor();
    await page.locator('.modal input[name=ga-mod][value=iptal]').check();
    await page.fill("#ga-not", "Bu iş mutfağa ait.");
    await modalBtn(page, "Aktar").click();
    await bekle(page, (n) => Store.db.gorevler.length === n + 1, nG);
    const tasinan = await page.evaluate((id) => ({ eski: gorevById(id), yeni: Store.db.gorevler.at(-1) }), ga);
    check(tasinan.eski.durum === "iptal" && tasinan.yeni.birim === "mutfak" && tasinan.yeni.oncekiGorevId === ga && tasinan.yeni.aciklama.includes("Bu iş mutfağa ait.") && tasinan.eski.gecmis.slice(-2).map((h) => h.islem).join(",") === "iptal,aktarildi", "'Yanlış birim, taşı': eski görev iptal (iptal → aktarildi), yeni görev Üretim Mutfağı'nda, not açıklamada");
    // Aktarımın geri alınması: açılan görev silinir, eski görev eski durumuna döner
    await toastGeriAl("taşındı").click();
    await bekle(page, (n) => Store.db.gorevler.length === n, nG);
    const geri = await gd();
    check(geri.durum === "bekliyor" && geri.birim === "satis" && !geri.gecmis.some((h) => h.islem === "aktarildi") && (await page.evaluate(() => talepById("t-000002").durum)) === "islemde", "Aktarım geri alındı: yeni görev silindi, eski görev Bekliyor, talep İşlemde");
    // Tamamlanmış kart birim çipine bırakılamaz (Tamamlandı'da birim değiştirilemez)
    await temizToast();
    await gk().dragTo(sut("tamamlandi"));
    await bekle(page, (id) => gorevById(id).durum === "tamamlandi", ga);
    const nG2 = await page.evaluate(() => Store.db.gorevler.length);
    await gk().dragTo(cip("yonetim"));
    await page.locator(".toast", { hasText: "Tamamlanmış görev başka birime aktarılamaz" }).waitFor();
    check(!(await page.locator(".modal").count()) && (await page.evaluate(() => Store.db.gorevler.length)) === nG2 && (await gd()).birim === "satis", "Tamamlanmış kartı birime bırakma reddedildi (uyarı, değişiklik yok)");
    // Klavye: "⋯" menüsünden eylem (Geri al → Bekliyor, sonra Başla)
    await gk().locator("summary").focus();
    await page.keyboard.press("Enter");
    await gk().locator('[data-gk="geriAl"]').focus();
    await page.keyboard.press("Enter");
    await bekle(page, (id) => gorevById(id).durum === "bekliyor", ga);
    await gk().locator("summary").focus();
    await page.keyboard.press("Enter");
    await gk().locator('[data-gk="basla"]').focus();
    await page.keyboard.press("Enter");
    await bekle(page, (id) => gorevById(id).durum === "yapiliyor", ga);
    check(true, "'⋯' menüsünden klavyeyle Geri al ve Başla");
    // Üstteki birim çipine bırakma: Enter ile varsayılan (iş bitti, aktar) → yeni görev hedefte Bekliyor
    await gk().dragTo(cip("yonetim"));
    await page.locator(".modal .aktar-yol").waitFor();
    await bekle(page, () => !!document.activeElement?.closest(".modal"));
    await page.keyboard.press("Enter");
    await bekle(page, (id) => gorevById(id).durum === "tamamlandi", ga);
    const yg = await page.evaluate(() => Store.db.gorevler.at(-1));
    check(yg.birim === "yonetim" && yg.durum === "bekliyor" && yg.oncekiGorevId === ga, "Birim çipine bırakıldı → İşletme Sahibi biriminde yeni görev (Bekliyor), eski görev tamamlandı");
    // Çok kart: sütun kendi içinde kayar, sayfa kaymaz, pano ekranı doldurur
    await page.evaluate(() => {
      for (let i = 1; i <= 14; i++) gorevOlustur("t-000002", { birim: "mutfak", baslik: `Kaydırma denemesi ${i}` });
    });
    await page.waitForTimeout(200);
    const k = await page.evaluate(() => {
      const kl = document.querySelector('.pano-sutun[data-drop-durum="bekliyor"] .ps-kartlar');
      const pg = document.getElementById("page");
      const pano = document.querySelector(".pano").getBoundingClientRect();
      return { sutunKayar: kl.scrollHeight > kl.clientHeight + 10, sayfaKaymaz: pg.scrollHeight <= pg.clientHeight + 1 && document.documentElement.scrollHeight <= innerHeight + 1, alt: Math.round(innerHeight - pano.bottom) };
    });
    check(k.sutunKayar && k.sayfaKaymaz && k.alt < 60, `Çok kartla: Bekliyor sütunu kendi içinde kayıyor, sayfa kaymıyor, pano ekranın altına kadar (boşluk ${k.alt} px)`);
    await temizToast();
    await page.screenshot({ path: path.join(OUT, "g1-gorevler-kaydirma.png") });

    // E) Gecikme hesabı (sabit "şimdi": 03.12.2026 12:00)
    const e = await page.evaluate(() => {
      const s = new Date(2026, 11, 3, 12, 0);
      const z = (o) => gorevZamanDurumu({ durum: "bekliyor", sonSaat: null, ...o }, s);
      return [z({ sonTarih: "2026-12-02" }), z({ sonTarih: "2026-12-03", sonSaat: "11:59" }), z({ sonTarih: "2026-12-03", sonSaat: "12:30" }), z({ sonTarih: "2026-12-03" }), z({ sonTarih: "2026-12-04" }), z({ sonTarih: null }), z({ sonTarih: "2026-12-01", durum: "tamamlandi" }), z({ sonTarih: "2026-12-01", durum: "yapiliyor" })];
    });
    check(JSON.stringify(e) === JSON.stringify(["gecikti", "gecikti", "bugun", "bugun", null, null, null, "gecikti"]), "Gecikme: dün→Gecikti, bugün saati geçmiş→Gecikti, bugün saati gelmemiş/saatsiz→Bugün, yarın/tarihsiz/kapanmış→yok: " + JSON.stringify(e));
  } catch (e) {
    check(false, "B–E) beklenmeyen hata: " + e.message);
    await page.screenshot({ path: path.join(OUT, "hata.png") }).catch(() => {});
  }
  await browser.close();
}
check(hatalar.length === 0, "Konsolda JS hatası yok" + (hatalar.length ? ": " + hatalar.join(" | ") : ""));
srv.kapat();
process.exit(sonuc() ? 0 : 1);
