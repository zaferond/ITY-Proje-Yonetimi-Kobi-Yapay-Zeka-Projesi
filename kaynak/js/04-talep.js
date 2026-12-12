"use strict";
/* Talep akışı: müşteri mesajı → talep → yapay zeka analizi → esnaf onayı → giden mesaj.
   Veritabanı işlemleri burada; ekranlar yalnız bu fonksiyonları çağırır. */

const AI = {
  anahtarlar: { anthropic: "", gemini: "" }, // anahtar.json'dan okunur; yalnız bellekte ve klasörde durur
  calisan: new Set(), // analizi süren talep kimlikleri (ekranda "Analiz ediliyor")
  geminiModeller: null, // Admin > Bağlantıyı Test Et ile alınan liste (oturum içi)
  _client: null,
  _clientKey: null,
  saglayici() {
    const s = Store.db?.ayarlar?.saglayici;
    return SAGLAYICILAR[s] ? s : VARSAYILAN_SAGLAYICI;
  },
  /** Seçili sağlayıcının anahtarı. */
  get anahtar() {
    return this.anahtarlar[this.saglayici()] || "";
  },
  set anahtar(v) {
    this.anahtarlar[this.saglayici()] = v || "";
  },
  client() {
    const s = this.saglayici();
    const k = s + "|" + this.anahtar;
    if (!this._client || this._clientKey !== k) {
      this._client = istemciOlustur(s, this.anahtar, { modelSecildi: (id) => this.modelSecildi(s, id) });
      this._clientKey = k;
    }
    return this._client;
  },
  /** Gemini'de model seçilmemişken önerilen model kullanıldıysa ayara yazılır (esnaf Admin'den değiştirebilir). */
  modelSecildi(s, id) {
    const a = Store.db?.ayarlar;
    if (!a || a.saglayici !== s || a.model) return;
    a.model = id;
    Store.touch("ayar-model", `${s}: ${id} (önerilen)`);
  },
  ayarlar() {
    const a = Store.db?.ayarlar || {};
    const s = this.saglayici();
    return { saglayici: s, model: a.model || (s === "anthropic" ? AI_VARSAYILAN.model : ""), efor: a.efor || AI_VARSAYILAN.efor };
  },
};
/** Bir talebin ya da AI durumunun değiştiğini ekranlara bildirir. */
function talepDegisti(id) {
  Store.emit("talep", id);
}

/* ---------- Sorgular ---------- */
const profilById = (id) => Store.db?.profiller.find((p) => p.id === id) || null;
function aktifProfil() {
  const db = Store.db;
  if (!db) return null;
  return profilById(db.ayarlar.aktifProfil) || db.profiller[0] || null;
}
function aktifProfilSec(id) {
  if (!profilById(id) || Store.db.ayarlar.aktifProfil === id) return;
  Store.db.ayarlar.aktifProfil = id;
  Store.touch("profil-secildi", id);
  Store.emit("profil");
}
const musteriById = (id) => Store.db?.musteriler.find((m) => m.id === id) || null;
const talepById = (id) => Store.db?.talepler.find((t) => t.id === id) || null;
const mesajById = (id) => Store.db?.mesajlar.find((m) => m.id === id) || null;
function profilMusterileri(pid) {
  return Store.db.musteriler.filter((m) => m.profilId === pid);
}
/** Müşterinin mesajları eskiden yeniye (en yenisi sonda; sohbet görünümlerinde altta). Eşit zamanda dizideki sıra. */
function musteriMesajlari(mid) {
  return Store.db.mesajlar.filter((m) => m.musteriId === mid).sort(zamanSirasi);
}
function profilTalepleri(pid) {
  return Store.db.talepler.filter((t) => t.profilId === pid).sort((a, b) => String(b.olusturma).localeCompare(String(a.olusturma)));
}
function talepMesajlari(t) {
  return (t.mesajIdleri || []).map(mesajById).filter(Boolean).sort(zamanSirasi);
}
const MUSTERI_RENKLERI = ["#6b8afd", "#e07a5f", "#3d9970", "#b5838d", "#f2a541", "#5c7aea", "#2a9d8f", "#9b5de5"];
function musteriEkle(pid, ad) {
  const db = Store.db;
  const m = { id: yeniId(db, "musteriler", "c", 3), profilId: pid, ad: ad.trim(), renk: MUSTERI_RENKLERI[db.musteriler.length % MUSTERI_RENKLERI.length] };
  db.musteriler.push(m);
  Store.touch("musteri-eklendi", m.id + " " + m.ad);
  return m;
}

/* ---------- Mesaj ve talep ---------- */
/* Müşterinin açık (yeni, yanıtlandı ya da işlemde; tamamlanmamış) ve son 24 saatte güncellenmiş talebi varsa yeni
   mesaj ona eklenir (ör. esnafın sorduğu teslim saatini müşteri yanıtlar); yoksa yeni talep açılır. */
const DEVAM_SURESI_MS = 24 * 3600 * 1000;
function acikTalep(pid, mid) {
  const t = Store.db.talepler
    .filter((x) => x.profilId === pid && x.musteriId === mid && x.durum !== "tamamlandi")
    .sort((a, b) => String(b.guncelleme).localeCompare(String(a.guncelleme)))[0];
  if (!t) return null;
  return Date.now() - new Date(t.guncelleme).getTime() < DEVAM_SURESI_MS ? t : null;
}
/** Gelen mesajları müşterinin açık talebine ekler ya da yeni talep açar; talebi döndürür. */
function talebeBagla(mus, mesajlar) {
  const db = Store.db;
  const zaman = mesajlar.at(-1).zaman;
  let t = acikTalep(mus.profilId, mus.id);
  if (t) {
    t.guncelleme = nowIso();
    t.cevapOnerisi = "";
    if (typeof UI !== "undefined" && UI.pageState.cevapTaslak) delete UI.pageState.cevapTaslak[t.id];
    // Müşteri yazdı: esnafın yeniden bakması gerekir (açık görevler sürer; sözleşme §3)
    if (t.durum === "yanitlandi" || t.durum === "islemde") t.durum = "yeni";
  } else {
    t = {
      id: yeniId(db, "talepler", "t", 6), profilId: mus.profilId, musteriId: mus.id, mesajIdleri: [],
      tur: null, ozet: "", bilgiler: {}, eksikBilgiler: [], aciliyet: "orta", durum: "yeni",
      gorevIdleri: [], cevapOnerisi: "", gonderilenCevap: null, olusturma: mesajlar[0].zaman || zaman, guncelleme: nowIso(), ai: null,
    };
    db.talepler.push(t);
  }
  for (const m of mesajlar) {
    if (!t.mesajIdleri.includes(m.id)) t.mesajIdleri.push(m.id);
    m.talepId = t.id;
  }
  return t;
}
/** Talebe bağlanmamış gelen mesajlar (sözleşme §3: işlenmemiş gelen mesajda talepId null). */
function islenmemisMesajlar(pid) {
  return Store.db.mesajlar.filter((m) => m.profilId === pid && m.yon === "gelen" && !m.talepId);
}
/** Müşteri adına gelen mesaj: mesaj ve talep kaydı hemen oluşur, analiz arka planda çalışır.
    Müşterinin önceden işlenmemiş mesajları da aynı talebe bağlanır. */
function mesajGonder(musteriId, metin) {
  const db = Store.db;
  const mus = musteriById(musteriId);
  if (!mus || !metin.trim()) return null;
  const mesaj = { id: yeniId(db, "mesajlar", "m", 6), profilId: mus.profilId, musteriId, yon: "gelen", metin: metin.trim(), zaman: nowIso(), talepId: null };
  db.mesajlar.push(mesaj);
  const bekleyen = islenmemisMesajlar(mus.profilId).filter((m) => m.musteriId === musteriId);
  const t = talebeBagla(mus, bekleyen);
  Store.touch("mesaj-alindi", `${mesaj.id} → ${t.id}`);
  talepDegisti(t.id);
  talepAnalizEt(t.id);
  return { mesaj, talep: t };
}
/** Profildeki işlenmemiş mesajları müşteri başına talebe dönüştürür ve analiz eder. */
function islenmemisleriIsle(pid) {
  const grup = new Map();
  for (const m of islenmemisMesajlar(pid).sort(zamanSirasi)) {
    if (!grup.has(m.musteriId)) grup.set(m.musteriId, []);
    grup.get(m.musteriId).push(m);
  }
  const idler = [];
  for (const [mid, mesajlar] of grup) {
    const mus = musteriById(mid);
    if (mus) idler.push(talebeBagla(mus, mesajlar).id);
  }
  if (!idler.length) return [];
  Store.touch("islenmemis-mesajlar-islendi", idler.join(", "));
  for (const id of idler) {
    talepDegisti(id);
    talepAnalizEt(id);
  }
  return idler;
}
/** Talebi yapay zekayla (yeniden) analiz eder. Hata olursa talep durum "yeni" kalır, ai.hata dolar; listede "İşlenemedi" rozeti görünür. */
async function talepAnalizEt(talepId) {
  const t = talepById(talepId);
  if (!t || AI.calisan.has(talepId)) return;
  const profil = profilById(t.profilId);
  const mesajlar = talepMesajlari(t);
  const gelenler = mesajlar.filter((m) => m.yon === "gelen");
  const son = gelenler.at(-1);
  if (!profil || !son) return;
  // Önceki konuşma: müşterinin bu profildeki son mesajları (en çok 12), yeni mesaj hariç
  const gecmis = musteriMesajlari(t.musteriId).filter((m) => m.id !== son.id && m.zaman <= son.zaman).slice(-12);
  const guncel = () => talepById(talepId) === t && talepMesajlari(t).filter((m) => m.yon === "gelen").at(-1) === son;
  AI.calisan.add(talepId);
  talepDegisti(talepId);
  const ayar = AI.ayarlar();
  // Esnafın düzelttiği hitap (musteriler[].hitapElle) modele verilir ve modelin önerisi onu ezmez (sözleşme §3)
  const mus = musteriById(t.musteriId);
  const elleHitap = mus?.hitapElle && mus.hitap ? mus.hitap : null;
  try {
    const { sonuc, meta } = await analizEt(AI.client(), profil, { metin: son.metin, zaman: son.zaman, gecmis, musteriAdi: mus?.ad, hitap: elleHitap }, ayar);
    if (!guncel()) return;
    const g = t;
    const hitap = elleHitap || sonuc.hitap || null;
    // Cevap her zaman hitapla başlar; model başka hitap yazdıysa düzeltilmiş hitapla değiştirilir
    const cevap = hitapliCevap(hitapDegistir(sonuc.cevap_onerisi, sonuc.hitap, hitap), hitap);
    if (mus && !mus.hitapElle && sonuc.hitap) mus.hitap = sonuc.hitap;
    Object.assign(g, {
      tur: sonuc.tur, ozet: sonuc.ozet, bilgiler: sonuc.bilgiler, eksikBilgiler: sonuc.eksik_bilgiler,
      aciliyet: sonuc.aciliyet, cevapOnerisi: cevap, guncelleme: nowIso(),
      ai: { saglayici: meta.saglayici, model: meta.model, efor: meta.efor ?? undefined, sureMs: meta.sureMs, girdiToken: meta.girdiToken, ciktiToken: meta.ciktiToken, onbellekOkunan: meta.onbellekOkunan,
        // Gemini yedek model: seçili model yoğun/yanıtsızsa başka model yanıtladı
        yedekModel: meta.yedekModelKullanildi || undefined,
        istenenModel: meta.yedekModelKullanildi ? meta.istenenModel : undefined,
        yedekNedeni: meta.yedekModelKullanildi ? (meta.denenenModeller || []).map((d) => `${d.model}: ${d.neden}`).join("; ") : undefined,
        // Profilde cevabı olmayan konu: esnafın cevabı profile eklenir (cevaplardan öğrenme, 046-ogrenme.js)
        bilinmeyen_konu: sonuc.bilinmeyen_konu,
        hitap,
        hata: null },
    });
    Store.touch("talep-analiz-edildi", `${talepId} ${sonuc.tur} (${meta.sureMs} ms)${meta.yedekModelKullanildi ? ` yedek model ${meta.model}` : ""}`);
  } catch (e) {
    if (!guncel()) return;
    const h = hataAcikla(e);
    console.warn("Analiz hatası", talepId, e);
    const g = talepById(talepId);
    if (g) {
      g.ai = { ...(g.ai || {}), saglayici: ayar.saglayici, model: ayar.model || g.ai?.model || null, hata: h.mesaj, hataKodu: h.kod, hataZamani: nowIso() };
      // Önceki başarılı analizin yedek model notu hatalı denemede kalmasın
      delete g.ai.yedekModel;
      delete g.ai.istenenModel;
      delete g.ai.yedekNedeni;
      Store.touch("talep-ai-hatasi", `${talepId}: ${h.mesaj}`);
    }
    if (typeof toast === "function") toast(h.mesaj, "err", 7000);
  } finally {
    AI.calisan.delete(talepId);
    // Birden fazla mesaj gelmişse tek çağrıda son mesajı ve güncel geçmişi işle.
    if (talepById(talepId) === t && !guncel()) await talepAnalizEt(talepId);
    else talepDegisti(talepId);
  }
}
/** Esnaf cevabı onaylar: giden mesaj oluşur, müşteri ekranına düşer. Talep profilde cevabı olmayan bir konu
    içeriyorsa (ai.bilinmeyen_konu) ve esnaf ayrıca izin verdiyse profil öğrenir (cevaptanOgren, 046-ogrenme.js). Durum: açık görevi varsa "işlemde", görevleri
    bitmişse "tamamlandı", yoksa "yanıtlandı"; tamamlanmış talebe giden bildirim ("siparişiniz hazır") durumu değiştirmez (sözleşme §3). */
function talepOnayla(talepId, metin, profilOnayi = false) {
  const t = talepById(talepId);
  if (!t || AI.calisan.has(talepId) || !metin.trim()) return null;
  const zaman = nowIso();
  const m = { id: yeniId(Store.db, "mesajlar", "m", 6), profilId: t.profilId, musteriId: t.musteriId, yon: "giden", metin: metin.trim(), zaman, talepId: t.id };
  // Tamamlanan talebe giden mesaj müşteriye bildirimdir ("siparişiniz hazır"); talep durumu değişmez (sözleşme §3)
  if (t.durum === "tamamlandi") Object.assign(m, { tur: "bildirim", asama: "tamamlandi" });
  Store.db.mesajlar.push(m);
  t.mesajIdleri.push(m.id);
  t.gonderilenCevap = m.metin;
  // Cevaplardan öğrenme: bildirim değilse ve talep öğrenme bekliyorsa (046-ogrenme.js)
  const ogren = profilOnayi && m.tur !== "bildirim" && ogrenmeBekliyor(t);
  if (m.tur !== "bildirim") t.cevapOnerisi = m.metin;
  // Durum cevapla yeniden belirlenir: açık görev → işlemde; görevler bitmiş → tamamlandı; yoksa yanıtlandı
  if (t.durum !== "tamamlandi") {
    const gs = talepGorevleri(t.id);
    t.durum = gs.some(gorevAcik) ? "islemde" : gs.some((g) => g.durum === "tamamlandi") ? "tamamlandi" : "yanitlandi";
  }
  t.guncelleme = zaman;
  Store.touch(m.tur === "bildirim" ? "talep-bildirim-gonderildi" : "talep-onaylandi", t.id);
  if (ogren) cevaptanOgren(t, m);
  talepDegisti(t.id);
  return m;
}
/** Esnafın onayladığı durum bildirimi (iş başladı / tamamlandı): giden mesaj (tur "bildirim", asama) müşteri ekranına
    düşer; talep durumu ve "gönderilen cevap" değişmez (sözleşme §3). */
function bildirimGonder(talepId, asama, metin) {
  const t = talepById(talepId);
  if (!t || !String(metin || "").trim()) return null;
  const zaman = nowIso();
  const m = { id: yeniId(Store.db, "mesajlar", "m", 6), profilId: t.profilId, musteriId: t.musteriId, yon: "giden", metin: String(metin).trim(), zaman, talepId: t.id, tur: "bildirim", asama };
  Store.db.mesajlar.push(m);
  t.mesajIdleri.push(m.id);
  t.guncelleme = zaman;
  Store.touch("talep-bildirim-gonderildi", `${t.id} ${asama}`);
  talepDegisti(t.id);
  return m;
}
/** Talep durumunu elle değiştirir. Elle tamamlanan talebin açık görevleri de tamamlanır. */
function talepDurum(talepId, durum) {
  const t = talepById(talepId);
  if (!t || !DURUM_AD[durum]) return;
  if (durum === "tamamlandi") for (const g of talepGorevleri(t.id).filter(gorevAcik)) gorevKapat(g, "tamamlandi", "Talep elle tamamlandı");
  t.durum = durum;
  t.guncelleme = nowIso();
  Store.touch(durum === "tamamlandi" ? "talep-tamamlandi" : "talep-durum", `${t.id} ${durum}`);
  talepDegisti(t.id);
}
/** Talebin müşterisine hitap: esnafın düzelttiği (müşteride hitapElle) > talebin analizi > müşterinin son bilinen hitabı. */
function musteriHitabi(t) {
  const m = t && musteriById(t.musteriId);
  return (m?.hitapElle && m.hitap) || t?.ai?.hitap || m?.hitap || null;
}
/** Esnaf hitabı talep detayında düzeltir: değer müşteriye kaydedilir (hitapElle: true; sonraki analizlerde model ezmez),
    talebin ai.hitap'ı ve cevap önerisindeki eski hitap da güncellenir. Boş değer otomatik hitaba döner. { eski, yeni } döndürür. */
function talepHitapGuncelle(talepId, deger) {
  const t = talepById(talepId);
  if (!t) return null;
  const m = musteriById(t.musteriId);
  const eski = musteriHitabi(t);
  const yeni = hitapNormal(String(deger ?? ""));
  if (m) {
    m.hitap = yeni;
    if (yeni) m.hitapElle = true;
    else delete m.hitapElle;
  }
  if (t.ai) t.ai.hitap = yeni;
  if (t.cevapOnerisi) t.cevapOnerisi = hitapliCevap(hitapDegistir(t.cevapOnerisi, eski, yeni), yeni);
  t.guncelleme = nowIso();
  Store.touch("talep-duzeltildi", `${t.id} hitap: ${yeni || "(otomatik)"}${m ? " → " + m.id : ""}`);
  return { eski, yeni };
}
/** Esnafın elle düzelttiği bilgi alanı; eksik bilgi listesi yeniden hesaplanır. */
function talepBilgiGuncelle(talepId, alan, deger) {
  const t = talepById(talepId);
  const profil = t && profilById(t.profilId);
  if (!t || !profil) return;
  if (alan === "tur" || alan === "aciliyet") t[alan] = deger;
  else {
    let v = deger === "" ? null : deger;
    if (alan === "adet" && v !== null) {
      v = pozitifAdet(v);
      if (v === null) return false;
    } else if (v !== null && sayisalAlan(alan)) v = Number.isFinite(parseInt(v, 10)) ? parseInt(v, 10) : null;
    t.bilgiler = { ...t.bilgiler, [alan]: v };
  }
  const eksik = new Set((t.eksikBilgiler || []).filter((a) => t.bilgiler[a] === null || t.bilgiler[a] === undefined));
  if (alan === "adet") eksik.delete("adet");
  for (const a of zorunluAlanlar(profil, t.tur)) if (t.bilgiler[a] === null || t.bilgiler[a] === undefined) eksik.add(a);
  t.eksikBilgiler = [...eksik];
  t.guncelleme = nowIso();
  Store.touch("talep-duzeltildi", `${t.id} ${alan}`);
}
function bekleyenSayisi(pid) {
  return Store.db.talepler.filter((t) => t.profilId === pid && t.durum === "yeni").length;
}
