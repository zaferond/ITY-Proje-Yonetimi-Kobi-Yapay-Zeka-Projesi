"use strict";
/* Veri katmanı: masaüstündeki klasöre erişim (File System Access API; yalnız Chrome/Edge), veritabani.json
   okuma/yazma, gecikmeli otomatik kayıt, yedek/ klasörüne düzenli yedek, anahtar.json (API anahtarı).
   Rapor Sistemi'nin Store'undan sadeleştirildi: tek yazar kilidi, erişim takibi ve çoklu kullanıcı yoktur. */

const CONFIG = {
  varsayilanKlasor: "Masaüstü › KobiYapayZekaProjesi", // yalnız gösterim; Mac ve Windows için aynı (tarayıcı yolu bilmez, kullanıcı seçer)
  beklenenKlasorAdi: "KobiYapayZekaProjesi",
  htmlDosya: "esnafasistani.html", // build.py OUT_NAME ile aynı
  dbDosya: "veritabani.json",
  anahtarDosya: "anahtar.json", // API anahtarı: veritabanına ve yedeklere girmez
  yedekKlasor: "yedek",
  sema: 2, // 2: görevler (birime aktarım) eklendi
  kayitGecikmeMs: 700,
  yedekAraligiMs: 30 * 60000, // olağan kayıtlarda en sık yedek aralığı
  yedekSayisi: 40, // yedek/ klasöründe tutulan en fazla otomatik yedek
  gunlukLimit: 2000,
  okumaZamanAsimiMs: 30000,
  surumDenetimMs: 60000, // klasördeki HTML'in sürüm denetimi (Sistem güncellemesi bildirimi)
  surumDenetimZamanAsimiMs: 15000,
};

/* ---------- IndexedDB: klasör tutamacını hatırlamak için ---------- */
const IDB = {
  _db: null,
  open() {
    if (this._db) return Promise.resolve(this._db);
    return withTimeout(
      new Promise((res, rej) => {
        const r = indexedDB.open(APP.kimlik, 1);
        r.onupgradeneeded = () => r.result.createObjectStore("kv");
        r.onsuccess = () => res((this._db = r.result));
        r.onerror = () => rej(r.error);
      }),
      6000,
      "Tarayıcı belleği",
    );
  },
  async get(k) {
    try {
      const db = await this.open();
      return await new Promise((res, rej) => {
        const q = db.transaction("kv").objectStore("kv").get(k);
        q.onsuccess = () => res(q.result);
        q.onerror = () => rej(q.error);
      });
    } catch {
      return undefined;
    }
  },
  async set(k, v) {
    try {
      const db = await this.open();
      await new Promise((res, rej) => {
        const t = db.transaction("kv", "readwrite");
        if (v === undefined) t.objectStore("kv").delete(k);
        else t.objectStore("kv").put(v, k);
        t.oncomplete = res;
        t.onerror = () => rej(t.error);
      });
    } catch {
      /* hatırlanamazsa bir sonraki açılışta yeniden seçilir */
    }
  },
};

/** "1.22.1" biçimli sürümleri karşılaştırır (a > b → pozitif). */
function versionCmp(a, b) {
  const p = (s) => String(s || "0").split(".").map((n) => parseInt(n, 10) || 0);
  const x = p(a), y = p(b);
  for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0);
  return 0;
}

class DbError extends Error {
  constructor(code, message, cause) {
    super(message);
    this.code = code;
    this.cause = cause;
  }
}

/* ---------- Veritabanı şekli (VERI_SOZLESMESI.md §3) ---------- */
function bosDB() {
  return {
    uygulama: APP.kimlik,
    sema: CONFIG.sema,
    olusturma: nowIso(),
    // Yeni veritabanında Gemini (ücretsiz katman); model Admin'deki listeden seçilir (boşsa ilk çağrıda önerilen)
    ayarlar: { aktifProfil: null, saglayici: VARSAYILAN_SAGLAYICI, model: "", efor: AI_VARSAYILAN.efor },
    profiller: [],
    musteriler: [],
    mesajlar: [],
    talepler: [],
    gorevler: [],
    olcumler: [],
    gunluk: [],
  };
}
/** Yeni veritabanı: "bos" → hazır profiller, müşteri/talep yok; "ornek" → ayrıca örnek konuşmalar (§6). */
function yeniDB(tur) {
  const db = bosDB();
  db.profiller = kopya(GOMULU.profiller || []);
  if (tur === "ornek") ornekVeriEkle(db);
  db.ayarlar.aktifProfil = db.profiller[0]?.id || null;
  db.gunluk.push({ zaman: nowIso(), islem: "veritabani-olusturuldu", detay: tur === "ornek" ? "örnek verilerle" : "boş" });
  return db;
}
/* ---------- Örnek veri ve tarih kaydırma (sözleşme §6) ---------- */
const ORNEK_DIZILER = ["musteriler", "mesajlar", "talepler", "gorevler"];
/** Örnek verinin kaç gün kaydırılacağı: en son örnek mesaj, yükleme gününden bir önceki güne düşer. */
function ornekKaydirmaGun(simdi = new Date()) {
  const o = GOMULU.ornekKonusmalar || {};
  const zamanlar = (o.mesajlar || []).map((m) => m.zaman).concat((o.talepler || []).map((t) => t.olusturma)).filter((z) => isoParcala(z));
  if (!zamanlar.length) return 0;
  const son = zamanlar.reduce((a, b) => (Date.parse(b) > Date.parse(a) ? b : a));
  const dun = new Date(simdi.getFullYear(), simdi.getMonth(), simdi.getDate() - 1);
  return gunFarki(isoParcala(son).tarih, ymd(dun));
}
const GECERLI_TARIH = /^\d{4}-\d{2}-\d{2}$/;
function talepTarihKaydir(t, gun, { guncelleme = true } = {}) {
  t.olusturma = tarihKaydir(t.olusturma, gun);
  if (guncelleme) t.guncelleme = tarihKaydir(t.guncelleme, gun);
  if (t.bilgiler && GECERLI_TARIH.test(t.bilgiler.tarih || "")) t.bilgiler.tarih = tarihKaydir(t.bilgiler.tarih, gun);
}
function gorevTarihKaydir(g, gun) {
  for (const k of ["sonTarih", "olusturma", "guncelleme", "tamamlanma"]) if (g[k]) g[k] = tarihKaydir(g[k], gun);
  for (const h of g.gecmis || []) h.zaman = tarihKaydir(h.zaman, gun);
}
// Yalnız gömülü Aralık 2026 senaryosuna uygulanır. Metin ve yapılandırılmış tarih aynı gün kayar.
function ornekMetinKaydir(metin, gun) {
  if (!gun || !metin) return metin;
  const hafta = ["pazar", "pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi"];
  return metin.replace(/(?<![\p{L}\d])(?:(\d{1,2}) Aralık|pazartesi|salı|çarşamba|perşembe|cumartesi|cuma|pazar)(?!\p{L})/giu, (s, ayGunu) => {
    if (ayGunu) return new Date(2026, 11, Number(ayGunu) + gun).toLocaleDateString("tr-TR", { day: "numeric", month: "long" });
    const yeni = hafta[(hafta.indexOf(s.toLocaleLowerCase("tr-TR")) + gun % 7 + 7) % 7];
    return s[0] === s[0].toLocaleUpperCase("tr-TR") ? yeni[0].toLocaleUpperCase("tr-TR") + yeni.slice(1) : yeni;
  });
}
/** Gömülü örnek verinin yükleme gününe kaydırılmış kopyası. */
function ornekVeriKopyasi(simdi = new Date()) {
  const o = kopya(GOMULU.ornekKonusmalar || {});
  const gun = ornekKaydirmaGun(simdi);
  for (const ad of ORNEK_DIZILER) if (!Array.isArray(o[ad])) o[ad] = [];
  for (const m of o.mesajlar) {
    m.zaman = tarihKaydir(m.zaman, gun);
    m.metin = ornekMetinKaydir(m.metin, gun);
  }
  for (const t of o.talepler) {
    talepTarihKaydir(t, gun);
    for (const k of ["ozet", "cevapOnerisi", "gonderilenCevap"]) if (t[k]) t[k] = ornekMetinKaydir(t[k], gun);
    if (!Array.isArray(t.gorevIdleri)) t.gorevIdleri = o.gorevler.filter((g) => g.talepId === t.id).map((g) => g.id);
  }
  for (const g of o.gorevler) gorevTarihKaydir(g, gun);
  return { veri: o, gun };
}
/** Bir tek kimlik bile çakışırsa hiçbir diziye dokunma. Eski örneklerle kullanıcı kayıtları ayırt edilemez. */
function ornekVeriEkle(db, simdi = new Date()) {
  const { veri } = ornekVeriKopyasi(simdi);
  for (const ad of ORNEK_DIZILER) {
    const ids = new Set((db[ad] || []).map((x) => x.id));
    if (veri[ad].some((x) => ids.has(x.id))) return false;
  }
  for (const ad of ORNEK_DIZILER) (db[ad] ||= []).push(...veri[ad]);
  // Örnek veride olup veritabanında olmayan profiller de eklenir
  const pids = new Set(db.profiller.map((p) => p.id));
  for (const p of GOMULU.profiller || []) if (!pids.has(p.id)) db.profiller.push(kopya(p));
  return true;
}
/** Önceden (kaydırma yokken) kurulmuş veritabanındaki örnek kayıtları bir kez kaydırır.
    Kimliği, metni ve zamanı gömülü örnekle birebir aynı olan (henüz kaydırılmamış) örnek kayıtların HEPSİ aynı gün
    sayısıyla kayar: yalnız ileri tarihlileri kaydırmak, tarihi geçmiş örnekleri yerinde bırakıp sırayı karıştırıyordu
    (en son örnek mesaj dünden ileri düşüyordu). Örnek talepler (ve bu mesajlardan açılmış talepler) görevleriyle birlikte
    kayar. Kullanıcının yazdığı mesajlara dokunulmaz. Kaydırılan kayıtlar artık gömülü zamanla eşleşmediği için ikinci
    açılışta yeniden kaymaz. Kaydırılan sayıları döndürür. */
function ornekTarihOnar(db, simdi = new Date()) {
  const o = GOMULU.ornekKonusmalar || {};
  const gun = ornekKaydirmaGun(simdi);
  const sonuc = { gun, mesaj: 0, talep: 0, gorev: 0 };
  if (gun >= 0) return sonuc; // örnekler zaten geçmişte
  const ileri = (z) => Date.parse(z) > simdi.getTime();
  const gomM = new Map((o.mesajlar || []).map((m) => [m.id, m]));
  const ornekZaman = new Set((o.mesajlar || []).map((m) => m.zaman));
  const kayanM = new Set();
  for (const m of db.mesajlar) {
    const g = gomM.get(m.id);
    if (g && g.metin === m.metin && g.zaman === m.zaman) {
      m.zaman = tarihKaydir(m.zaman, gun);
      kayanM.add(m.id);
    }
  }
  const gomT = new Map((o.talepler || []).map((t) => [t.id, t]));
  const kayanT = new Set();
  for (const t of db.talepler) {
    const gt = gomT.get(t.id);
    const ornek = gt?.olusturma === t.olusturma;
    // Uygulamanın örnek (işlenmemiş) mesajlardan açtığı talep: oluşturma zamanı o örnek mesajın zamanıdır
    const ornektenAcilmis = (t.mesajIdleri || []).some((id) => kayanM.has(id)) && ornekZaman.has(t.olusturma);
    if (!(ornek || ornektenAcilmis)) continue;
    // guncelleme kullanıcının işlemiyle bugüne çekilmişse kalır; örnekteki değeri ya da ileri tarihliyse kayar
    talepTarihKaydir(t, gun, { guncelleme: (gt && gt.guncelleme === t.guncelleme) || ileri(t.guncelleme) });
    kayanT.add(t.id);
  }
  const gomG = new Map((o.gorevler || []).map((g) => [g.id, g]));
  for (const g of db.gorevler || []) {
    if (gomG.get(g.id)?.olusturma === g.olusturma) {
      gorevTarihKaydir(g, gun);
      sonuc.gorev++;
    }
  }
  sonuc.mesaj = kayanM.size;
  sonuc.talep = kayanT.size;
  return sonuc;
}
function foreignApp(obj) {
  return obj && obj.uygulama && obj.uygulama !== APP.kimlik ? obj.uygulama : null;
}
function dbShapeError(o) {
  if (!o || typeof o !== "object" || Array.isArray(o)) return "nesne değil";
  for (const k of ["profiller", "musteriler", "mesajlar", "talepler", "gorevler"]) if (o[k] !== undefined && !Array.isArray(o[k])) return k + " dizi değil";
  return null;
}
function migrateDB(o) {
  const d = Object.assign(bosDB(), o);
  d.uygulama = APP.kimlik;
  // Geriye uyum: saglayici alanı olmayan eski veritabanı Claude ile oluşturulmuştur (sözleşme §3)
  d.ayarlar = Object.assign({ aktifProfil: null, saglayici: "anthropic", efor: AI_VARSAYILAN.efor }, o.ayarlar || {});
  if (!SAGLAYICILAR[d.ayarlar.saglayici]) d.ayarlar.saglayici = "anthropic";
  if (d.ayarlar.model == null) d.ayarlar.model = d.ayarlar.saglayici === "anthropic" ? AI_VARSAYILAN.model : "";
  for (const k of ["profiller", "musteriler", "mesajlar", "talepler", "gorevler", "olcumler", "gunluk"]) if (!Array.isArray(d[k])) d[k] = [];
  if (!d.profiller.some((p) => p.id === d.ayarlar.aktifProfil)) d.ayarlar.aktifProfil = d.profiller[0]?.id || null;
  // Sema 1 → 2 (sözleşme §3): görevler dizisi ve her talepte gorevIdleri
  const eskiSema = Number(o.sema) || 1;
  for (const t of d.talepler) if (!Array.isArray(t.gorevIdleri)) t.gorevIdleri = d.gorevler.filter((g) => g.talepId === t.id).map((g) => g.id);
  if (eskiSema < 2) {
    const eklenen = profilBirimleriniTamamla(d);
    d.gunluk.push({ zaman: nowIso(), islem: "veritabani-goc", detay: `sema ${eskiSema} → ${CONFIG.sema}: görevler eklendi${eklenen.length ? "; birimler gömülü profilden: " + eklenen.join(", ") : ""}` });
  }
  d.sema = CONFIG.sema;
  // Profil bilgi alanları: standart alanlar her profilde görünür, eş anlamlı alanlar (ör. "miktar") standart alana
  // (adet) birleşir; talepteki değerler taşınır, eksik bilgiler yeniden hesaplanır (sözleşme §2)
  for (const p of d.profiller) {
    const { birlesen } = profilAlanlariniDuzenle(p);
    if (!Object.keys(birlesen).length) continue;
    const n = talepAlanlariniBirlestir(d.talepler, p, birlesen);
    d.gunluk.push({ zaman: nowIso(), islem: "profil-alan-birlestirildi", detay: `${p.id}: ${Object.entries(birlesen).map(([e, k]) => e + " → " + k).join(", ")}; ${n} talep güncellendi` });
  }
  // Kaydırma yokken kurulmuş örnek veriler (ileri tarihli) bir kez bugüne çekilir (sözleşme §6)
  const onarim = ornekTarihOnar(d);
  if (onarim.mesaj || onarim.talep || onarim.gorev)
    d.gunluk.push({ zaman: nowIso(), islem: "ornek-tarih-onarildi", detay: `${onarim.gun} gün: ${onarim.mesaj} mesaj, ${onarim.talep} talep, ${onarim.gorev} görev` });
  return d;
}
/** Birimi olmayan profile, aynı kimlikli gömülü profilin birimlerini ve tür → birim eşlemesini ekler (kullanıcı
    verisinin üzerine yazmaz; yalnız eksik alanı doldurur). Gömülü karşılığı olmayan profil "Genel" birimiyle çalışır. */
function profilBirimleriniTamamla(d) {
  const eklenen = [];
  for (const p of d.profiller) {
    if (Array.isArray(p.birimler) && p.birimler.length) continue;
    const g = (GOMULU.profiller || []).find((x) => x.id === p.id);
    if (!g || !Array.isArray(g.birimler) || !g.birimler.length) continue;
    p.birimler = kopya(g.birimler);
    for (const t of p.talepTurleri || []) {
      const gt = (g.talepTurleri || []).find((x) => x.kod === t.kod);
      if (!("birim" in t) && gt && gt.birim) t.birim = gt.birim;
    }
    eklenen.push(p.id);
  }
  return eklenen;
}
/** "_" ile başlayan alanlar yalnız oturum içi işarettir (ör. yeni talep türünün kodu adından türetilsin), dosyaya yazılmaz. */
function serializeDB(db) {
  return JSON.stringify(db, (k, v) => (k.startsWith("_") ? undefined : v), 2);
}
/** Önekli sıralı kimlik: ("t", 6) → t-000124. */
function yeniId(db, liste, onek, hane) {
  let max = 0;
  for (const x of db[liste]) {
    const m = String(x.id || "").match(/-(\d+)$/);
    if (m && x.id.startsWith(onek + "-")) max = Math.max(max, +m[1]);
  }
  return onek + "-" + String(max + 1).padStart(hane, "0");
}
function addLog(islem, detay = "") {
  if (!Store.db) return null;
  const g = { zaman: nowIso(), islem, detay: String(detay ?? "") };
  Store.db.gunluk.push(g);
  if (Store.db.gunluk.length > CONFIG.gunlukLimit) Store.db.gunluk.splice(0, Store.db.gunluk.length - CONFIG.gunlukLimit);
  return g;
}

const Store = {
  dir: null, // FileSystemDirectoryHandle
  db: null,
  saveState: "idle", // idle | pending | saving | saved | error
  lastSavedAt: null,
  lastBackupAt: 0,
  _saveTimer: null,
  _chain: Promise.resolve(),
  listeners: new Set(),

  on(fn) {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  },
  emit(type, detail) {
    for (const fn of this.listeners) {
      try {
        fn(type, detail);
      } catch (e) {
        console.error(e);
      }
    }
  },

  /* ---------- Klasör ---------- */
  supported() {
    return typeof window.showDirectoryPicker === "function";
  },
  async rememberedFolder() {
    return (await IDB.get("klasor")) || null;
  },
  async pickFolder() {
    const h = await window.showDirectoryPicker({ id: APP.kimlik + "-db", mode: "readwrite", startIn: "desktop" });
    await IDB.set("klasor", h);
    this.dir = h;
    return h;
  },
  async forgetFolder() {
    await IDB.set("klasor", undefined);
    this.dir = null;
    this.db = null;
  },
  async permission(handle, request = false) {
    const opts = { mode: "readwrite" };
    if (!handle.queryPermission) return "granted";
    let p = await withTimeout(handle.queryPermission(opts), 5000, "Klasör izni sorgusu");
    if (p !== "granted" && request) p = await handle.requestPermission(opts);
    return p;
  },
  locationLabel() {
    return this.dir ? this.dir.name : "";
  },

  /* ---------- Dosya yardımcıları ---------- */
  async readText(name, dir = this.dir) {
    try {
      const fh = await dir.getFileHandle(name);
      const f = await fh.getFile();
      return { text: await f.text(), stamp: f.lastModified, size: f.size };
    } catch (e) {
      if (e && (e.name === "NotFoundError" || e.name === "TypeError")) return null;
      throw e;
    }
  },
  async writeText(name, text, dir = this.dir) {
    const fh = await dir.getFileHandle(name, { create: true });
    const w = await fh.createWritable();
    try {
      await w.write(text);
      await w.close();
    } catch (e) {
      try {
        await w.abort();
      } catch {
        /* asıl yazma hatasını koru */
      }
      throw e;
    }
  },

  /* ---------- Veritabanı ---------- */
  /** Klasördeki veritabanını okur. Dosya yoksa {missing:true}. */
  async loadDB() {
    let r;
    try {
      r = await withTimeout(this.readText(CONFIG.dbDosya), CONFIG.okumaZamanAsimiMs, "Klasördeki veritabanı");
    } catch (e) {
      throw new DbError("ACCESS", "Veritabanı klasörüne erişilemiyor.", e);
    }
    if (!r) return { missing: true };
    let obj;
    try {
      obj = JSON.parse(r.text);
    } catch (e) {
      throw new DbError("CORRUPT", "Veritabanı dosyası okunamadı (bozuk JSON).", e);
    }
    const other = foreignApp(obj);
    if (other) throw new DbError("FOREIGN", "Bu klasördeki veritabanı başka bir uygulamaya ait (" + other + ").");
    const bad = dbShapeError(obj);
    if (bad) throw new DbError("CORRUPT", "Veritabanı dosyası beklenen yapıda değil: " + bad);
    this.db = migrateDB(obj);
    this.emit("data");
    return { ok: true, size: r.size };
  },
  async createDB(db) {
    if (await this.readText(CONFIG.dbDosya)) throw new DbError("EXISTS", "Bu klasörde zaten bir veritabanı var.");
    await this.writeText(CONFIG.dbDosya, serializeDB(db));
    try {
      await this.dir.getDirectoryHandle(CONFIG.yedekKlasor, { create: true });
    } catch {
      /* yedek klasörü sonra da oluşturulabilir */
    }
    this.db = db;
    this.lastSavedAt = nowIso();
    this.emit("data");
  },
  /** Değişiklik sonrası çağrılır; kısa gecikmeyle kaydeder. */
  touch(logAction, logDetail) {
    if (!this.db) return null;
    const log = logAction ? addLog(logAction, logDetail) : null;
    this.saveState = "pending";
    this.emit("save");
    clearTimeout(this._saveTimer);
    this._saveTimer = setTimeout(() => this.saveNow(), CONFIG.kayitGecikmeMs);
    return log;
  },
  /** Hemen kaydeder; hiç reddetmez: yazıldıysa true, yazılamadıysa false. */
  saveNow({ backup = false } = {}) {
    clearTimeout(this._saveTimer);
    this._chain = this._chain.then(() => this._save(backup)).catch(() => false);
    return this._chain;
  },
  hasPending() {
    return this.saveState === "pending" || this.saveState === "saving";
  },
  /* Sistem güncellemesi bildirimi (Rapor Sistemi'ndeki gibi; kullanıcı kararı 03.12.2026): veritabanı klasöründeki
     HTML yenilenince eski sürümü açık olan pencereye "Sistem güncellemesi yapılmıştır" uyarısı. İki kaynak: (1) klasördeki
     esnafasistani.html'in başındaki generator etiketindeki sürüm dakikada bir okunur (varsa esas alınır); (2) yeni sürümü
     açan ilk oturum veritabanına sistemSurumu yazar. */
  newerVersion: null,
  _htmlVersion: null,
  _htmlCheckedAt: 0,
  _verBusy: false,
  /** Dakikada bir (surumDenetimMs), üst üste binmez, kendi zaman aşımıyla çalışır. zorla: pencereye dönüşte beklemeden. */
  versionTick(zorla = false) {
    const aralik = window.__TEST_SURUM_MS || CONFIG.surumDenetimMs; // testler denetim aralığını kısaltır
    if (this._verBusy || (!zorla && Date.now() - this._htmlCheckedAt < aralik)) return;
    this._verBusy = true;
    withTimeout(this.checkAppVersion({ html: true }), CONFIG.surumDenetimZamanAsimiMs, "Sürüm denetimi")
      .catch(() => {})
      .finally(() => (this._verBusy = false));
  },
  async checkAppVersion({ html = false } = {}) {
    if (!this.db) return;
    if (html && this.dir) {
      this._htmlCheckedAt = Date.now();
      try {
        const f = await (await this.dir.getFileHandle(CONFIG.htmlDosya)).getFile();
        const m = /<meta name="generator" content="[^"]*?(\d+\.\d+\.\d+)/.exec(await f.slice(0, 8192).text());
        this._htmlVersion = m ? m[1] : null;
      } catch {
        this._htmlVersion = null; // HTML veritabanı klasöründe değil: yalnız veritabanındaki sürüm bilgisi
      }
    }
    const latest = this._htmlVersion || this.db.sistemSurumu;
    const v = latest && versionCmp(latest, APP.surum) > 0 ? latest : null;
    if (v !== this.newerVersion) {
      this.newerVersion = v;
      this.emit("update", v);
    }
  },
  /** Bu sürüm veritabanındaki sürümden yeniyse yazar (eski sürümü açık kalan pencere denetimde görür). */
  markAppVersion() {
    if (!this.db || versionCmp(APP.surum, this.db.sistemSurumu) <= 0) return;
    this.db.sistemSurumu = APP.surum;
    this.saveNow();
  },
  _surumZamanlayici: null,
  /** Açılışta bir kez hemen; sonra bağımsız zamanlayıcıyla ve pencereye dönüşte denetler. */
  surumDenetimiBaslat() {
    this.versionTick(true);
    if (this._surumZamanlayici) return;
    this._surumZamanlayici = setInterval(() => this.versionTick(), Math.min(window.__TEST_SURUM_MS || CONFIG.surumDenetimMs, 15000));
    const uyan = () => document.visibilityState === "visible" && this.versionTick(true);
    document.addEventListener("visibilitychange", uyan);
    window.addEventListener("focus", uyan);
  },
  async _save(forceBackup) {
    if (!this.db || !this.dir) return false;
    this.saveState = "saving";
    this.emit("save");
    try {
      const metin = serializeDB(this.db);
      if (forceBackup || Date.now() - this.lastBackupAt > CONFIG.yedekAraligiMs) await this.backup("otomatik").catch((e) => console.warn("Yedek alınamadı", e));
      await this.writeText(CONFIG.dbDosya, metin);
      this.saveState = "saved";
      this.lastSavedAt = nowIso();
      this.emit("save");
      return true;
    } catch (e) {
      console.error(e);
      this.saveState = "error";
      this.emit("save");
      toast("Kayıt yapılamadı: " + (e.message || e), "err", 7000);
      return false;
    }
  },

  /* ---------- Yedek ---------- */
  async yedekKlasoru() {
    return this.dir.getDirectoryHandle(CONFIG.yedekKlasor, { create: true });
  },
  /** Diskteki son kaydı yedek/ klasörüne kopyalar (yoksa bellektekini). anahtar.json yedeğe girmez. */
  async backup(neden = "elle") {
    const d = await this.yedekKlasoru();
    const disk = await this.readText(CONFIG.dbDosya);
    const metin = disk ? disk.text : serializeDB(this.db);
    const t = new Date();
    const ad = `veritabani-${ymd(t).replace(/-/g, "")}-${pad2(t.getHours())}${pad2(t.getMinutes())}${pad2(t.getSeconds())}-${neden}.json`;
    await this.writeText(ad, metin, d);
    this.lastBackupAt = Date.now();
    // Eski otomatik yedekler budanır (elle alınanlar kalır)
    const oto = (await this.yedekler()).filter((y) => y.ad.endsWith("-otomatik.json"));
    for (const y of oto.slice(CONFIG.yedekSayisi)) await d.removeEntry(y.ad).catch(() => {});
    return ad;
  },
  async yedekler() {
    if (!this.dir) return [];
    const d = await this.yedekKlasoru();
    const out = [];
    for await (const [ad, h] of d.entries()) {
      if (h.kind !== "file" || !ad.endsWith(".json")) continue;
      const f = await h.getFile();
      out.push({ ad, boyut: f.size, zaman: f.lastModified });
    }
    return out.sort((a, b) => b.ad.localeCompare(a.ad));
  },
  async yedekOku(ad) {
    const r = await this.readText(ad, await this.yedekKlasoru());
    if (!r) throw new Error("Yedek bulunamadı");
    return r.text;
  },
  /** JSON metninden geri yükler: önce mevcut durumun yedeği alınır. */
  async geriYukle(metin, kaynak) {
    let obj;
    try {
      obj = JSON.parse(metin);
    } catch {
      throw new DbError("CORRUPT", "Dosya okunamadı (bozuk JSON).");
    }
    if (foreignApp(obj)) throw new DbError("FOREIGN", "Bu yedek başka bir uygulamaya ait.");
    const bad = dbShapeError(obj);
    if (bad) throw new DbError("CORRUPT", "Yedek beklenen yapıda değil: " + bad);
    await this.backup("geri-yukleme-oncesi");
    this.db = migrateDB(obj);
    addLog("yedek-geri-yuklendi", kaynak);
    await this.saveNow();
    this.emit("data");
  },

  /* ---------- API anahtarı (anahtar.json) ---------- */
  /** anahtar.json → { anthropic, gemini } (ikisi de isteğe bağlı; sözleşme §3). */
  async anahtarOku() {
    const bos = { anthropic: "", gemini: "" };
    if (!this.dir) return bos;
    try {
      const r = await this.readText(CONFIG.anahtarDosya);
      const o = r ? JSON.parse(r.text) : {};
      return { anthropic: String(o.anthropic || ""), gemini: String(o.gemini || "") };
    } catch {
      return bos;
    }
  },
  /** Bir sağlayıcının anahtarını yazar; diğerine dokunmaz. Boş anahtar alanı siler. */
  async anahtarYaz(saglayici, k) {
    const o = await this.anahtarOku();
    o[saglayici] = k || "";
    const yaz = Object.fromEntries(Object.entries(o).filter(([, v]) => v));
    await this.writeText(CONFIG.anahtarDosya, JSON.stringify(yaz, null, 2));
    return o;
  },
};
