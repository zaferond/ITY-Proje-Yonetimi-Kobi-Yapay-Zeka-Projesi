"use strict";
/* Birimler ve görev takibi (sözleşme §2 birimler, §3 gorevler): yanıtlanan talebin işi ilgili birime aktarılır
   (ör. sipariş → mutfak), birimden birime devredilir, gecikme izlenir; son görev bitince talep tamamlanır.
   Veritabanı işlemleri burada; ekranlar (Gelen Talepler, Talep Detayı, Görevler) yalnız bu fonksiyonları çağırır.
   Görev önerisi yapay zeka çağırmadan talebin özet/bilgi/türünden üretilir. */

const GOREV_DURUM_AD = { bekliyor: "Bekliyor", yapiliyor: "Yapılıyor", tamamlandi: "Tamamlandı", iptal: "İptal" };
const GOREV_DURUM_TON = { bekliyor: "warning", yapiliyor: "info", tamamlandi: "success", iptal: "neutral" };
const ONCELIK_AD = { dusuk: "Düşük", orta: "Orta", yuksek: "Yüksek" };
const ONCELIK_SIRA = { yuksek: 0, orta: 1, dusuk: 2 };
/** Birimi tanımlanmamış (eski) profilde varsayılan birim (sözleşme §2). */
const GENEL_BIRIM = { kod: "genel", ad: "Genel", aciklama: "Tüm işler" };
const TAMAMLANAN_GUN = 7; // Görevler panosunun "Tamamlandı" sütunu: son 7 gün…
const TAMAMLANAN_EN_COK = 20; // …en çok 20 kart

const gorevAcik = (g) => g && (g.durum === "bekliyor" || g.durum === "yapiliyor");
const gorevById = (id) => Store.db?.gorevler.find((g) => g.id === id) || null;

/* ---------- Birimler ---------- */
function profilBirimleri(p) {
  return Array.isArray(p?.birimler) && p.birimler.length ? p.birimler : [GENEL_BIRIM];
}
function birimAdi(p, kod) {
  return profilBirimleri(p).find((b) => b.kod === kod)?.ad || (kod === GENEL_BIRIM.kod ? GENEL_BIRIM.ad : kod || "—");
}
/** Talep türünün varsayılan birimi (yoksa ya da birim profilde tanımlı değilse null: aktarım gerekmez). */
function turBirimi(p, tur) {
  const kod = (p?.talepTurleri || []).find((t) => t.kod === tur)?.birim;
  return kod && profilBirimleri(p).some((b) => b.kod === kod) ? kod : null;
}

/* ---------- Sorgular ---------- */
function talepGorevleri(talepId) {
  return (Store.db?.gorevler || []).filter((g) => g.talepId === talepId).sort((a, b) => String(a.olusturma).localeCompare(String(b.olusturma)));
}
function profilGorevleri(pid) {
  return Store.db.gorevler.filter((g) => g.profilId === pid);
}
/** "Aktarım bekliyor" (sözleşme §3): yanıtlanmış, türünün varsayılan birimi var, (iptal edilmemiş) görevi yok. */
function aktarimBekliyor(t) {
  if (!t || t.durum !== "yanitlandi") return false;
  if (!turBirimi(profilById(t.profilId), t.tur)) return false;
  return !talepGorevleri(t.id).some((g) => g.durum !== "iptal");
}
/** Aktarım için eksik zorunlu bilgiler: profilde bu tür için "zorunlu" işaretli olup talepte boş kalan alanlar
    (ör. siparişte teslim tarihi ve saat). Bunlar alınmadan talepten birime aktarım yapılamaz (sözleşme §2). */
function aktarimEksikleri(t) {
  const p = t && profilById(t.profilId);
  if (!p || !t.tur) return [];
  const alanlar = new Set(zorunluAlanlar(p, t.tur));
  if (t.bilgiler?.adet != null || t.eksikBilgiler?.includes("adet")) alanlar.add("adet");
  return [...alanlar].filter((a) => {
    if (a === "adet") return pozitifAdet(t.bilgiler?.adet) === null;
    const v = t.bilgiler?.[a];
    return v === null || v === undefined || String(v).trim() === "";
  });
}
/** Talepten birime aktarımı engelleyen durum (sözleşme §3): "cevap" (müşteriye henüz cevap verilmedi ya da müşteri
    yeniden yazdı), "bilgi" (zorunlu bilgi eksik) ya da null (aktarılabilir). Birimden birime devir (gorevAktar) engellenmez. */
function aktarimEngeli(t) {
  if (!t || t.durum === "yeni" || !t.gonderilenCevap) return "cevap";
  if (aktarimEksikleri(t).length) return "bilgi";
  return null;
}
/** "Bilgi bekleniyor": aktarım bekleyen talepte zorunlu bilgi eksik; müşteriden bilgi gelmeden birime aktarılamaz. */
function bilgiBekliyor(t) {
  return aktarimBekliyor(t) && aktarimEksikleri(t).length > 0;
}
/** Görevin zamana göre durumu: "gecikti" | "bugun" | null. Kapanmış görevde null.
    sonTarih geçmişse ya da bugün olup sonSaat geçmişse gecikti; bugünse (saat henüz gelmemişse) bugün. */
function gorevZamanDurumu(g, simdi = new Date()) {
  if (!gorevAcik(g) || !GECERLI_TARIH.test(g.sonTarih || "")) return null;
  const bugun = ymd(simdi);
  if (g.sonTarih < bugun) return "gecikti";
  if (g.sonTarih > bugun) return null;
  if (/^\d{2}:\d{2}$/.test(g.sonSaat || "") && g.sonSaat < pad2(simdi.getHours()) + ":" + pad2(simdi.getMinutes())) return "gecikti";
  return "bugun";
}
/** Gelen Talepler ve menü için özet sayılar. */
function aksiyonOzeti(pid, simdi = new Date()) {
  const talepler = Store.db.talepler.filter((t) => t.profilId === pid);
  const acik = profilGorevleri(pid).filter(gorevAcik);
  const zd = acik.map((g) => gorevZamanDurumu(g, simdi));
  return {
    yanitBekleyen: talepler.filter((t) => t.durum === "yeni").length,
    aktarimBekleyen: talepler.filter(aktarimBekliyor).length,
    bilgiBekleyen: talepler.filter(bilgiBekliyor).length,
    acikIs: acik.length,
    bekliyor: acik.filter((g) => g.durum === "bekliyor").length,
    yapiliyor: acik.filter((g) => g.durum === "yapiliyor").length,
    bugun: zd.filter((z) => z === "bugun").length,
    geciken: zd.filter((z) => z === "gecikti").length,
  };
}
/** Talep satırında gösterilecek görev durumu: açık görevlerin sonuncusu (yoksa son görev). */
function talepGorevOzeti(t) {
  const gs = talepGorevleri(t.id).filter((g) => g.durum !== "iptal");
  if (!gs.length) return null;
  const g = gs.filter(gorevAcik).at(-1) || gs.at(-1);
  return { gorev: g, birim: birimAdi(profilById(t.profilId), g.birim), durum: GOREV_DURUM_AD[g.durum], ton: GOREV_DURUM_TON[g.durum], zaman: gorevZamanDurumu(g) };
}

/* ---------- Görev önerisi (yapay zekasız) ---------- */
const ozetKisalt = (s, n = 90) => (String(s || "").length > n ? String(s).slice(0, n - 1).trimEnd() + "…" : String(s || ""));
/** Talepten görev önerisi: birim (türün varsayılanı), başlık, açıklama, son tarih/saat (bilgilerden), öncelik (aciliyetten). */
function gorevOneri(t, birim = null) {
  const p = profilById(t.profilId);
  const b = t.bilgiler || {};
  const dolu = (v) => v !== null && v !== undefined && String(v).trim() !== "";
  const urun = dolu(b.urun) ? String(b.urun) + (dolu(b.adet) ? " ×" + b.adet : "") : "";
  const ekler = [dolu(b.kisi_sayisi) ? b.kisi_sayisi + " kişilik" : "", dolu(b.beden) ? "beden " + b.beden : "", dolu(b.renk) ? String(b.renk) : "", dolu(b.hizmet) && !urun ? String(b.hizmet) : ""].filter(Boolean);
  const nesne = [urun, ...ekler].filter(Boolean).join(", ");
  const ozet = t.ozet || talepMesajlari(t).find((m) => m.yon === "gelen")?.metin || t.id;
  let baslik;
  if (t.tur === "siparis") baslik = nesne ? nesne + " hazırla" : "Siparişi hazırla: " + ozet;
  else if (t.tur === "iade") baslik = "İade / iptal işlemi: " + (nesne || ozet);
  else if (t.tur === "sikayet") baslik = "Şikayeti incele: " + ozet;
  else baslik = turAdi(p, t.tur) + ": " + (nesne || ozet);
  // Açıklama: başlıkta olmayan dolu bilgiler ("Pasta yazısı: İyi ki doğdun Ece. Teslimat şekli: gel-al.")
  const baslikta = new Set(["urun", "adet", "tarih", "saat", "kisi_sayisi", "beden", "renk", ...(urun ? [] : ["hizmet"])]);
  const satirlar = p ? profilAlanlari(p).filter((a) => !baslikta.has(a.alan) && dolu(b[a.alan])).map((a) => `${a.etiket}: ${b[a.alan]}`) : [];
  if ((t.eksikBilgiler || []).length && p) satirlar.push("Eksik bilgi: " + t.eksikBilgiler.map((a) => alanEtiketi(p, a)).join(", "));
  return {
    birim: birim || turBirimi(p, t.tur) || profilBirimleri(p)[0].kod,
    baslik: ozetKisalt(baslik),
    aciklama: satirlar.map((x) => x.replace(/\.$/, "") + ".").join(" "),
    sonTarih: GECERLI_TARIH.test(b.tarih || "") ? b.tarih : null,
    sonSaat: /^\d{2}:\d{2}$/.test(b.saat || "") ? b.saat : null,
    oncelik: ONCELIK_AD[t.aciliyet] ? t.aciliyet : "orta",
  };
}

/* ---------- Durum kuralları (sözleşme §3) ---------- */
/** Görev değişikliğinden sonra talep durumu (sözleşme §3). "yeni" önceliklidir: talep yeniyken (cevaplanmamış ya da
    müşteri yeniden yazmış) görev işlemleri durumu değiştirmez; durum cevap gönderilince belirlenir (talepOnayla).
    Aksi halde: açık görev varsa "işlemde"; son açık görev kapandıysa ve en az biri tamamlandıysa "tamamlandı" (true
    döner); hepsi iptalse cevap gittiyse "yanıtlandı", gitmediyse "yeni". */
function talepDurumunuGorevlereGoreAyarla(t) {
  if (!t || t.durum === "yeni") return false;
  const gs = talepGorevleri(t.id);
  if (!gs.length) return false;
  if (gs.some(gorevAcik)) {
    t.durum = "islemde";
    return false;
  }
  if (gs.some((g) => g.durum === "tamamlandi")) {
    if (t.durum === "tamamlandi") return false;
    t.durum = "tamamlandi";
    return true;
  }
  t.durum = t.gonderilenCevap ? "yanitlandi" : "yeni"; // tüm görevler iptal
  return false;
}
function gecmisEkle(g, islem, detay = "", zaman = nowIso()) {
  (g.gecmis ||= []).push({ zaman, islem, detay });
  g.guncelleme = zaman;
}
/** Görevi kapatır (iç yardımcı; günlük ve talep durumu çağırana aittir). */
function gorevKapat(g, durum, detay = "", z = nowIso()) {
  g.durum = durum;
  g.tamamlanma = durum === "tamamlandi" ? z : null;
  gecmisEkle(g, durum === "tamamlandi" ? "tamamlandi" : "iptal", detay, z);
}

/* ---------- İşlemler ---------- */
/** Talepten yeni görev açar (birime aktarım). alanlar: { birim, baslik, aciklama, sonTarih, sonSaat, oncelik }. */
function gorevOlustur(talepId, alanlar = {}, { oncekiGorevId = null, detay = null } = {}) {
  const db = Store.db;
  const t = talepById(talepId);
  if (!t || (!oncekiGorevId && aktarimEngeli(t))) return null;
  const p = profilById(t.profilId);
  const o = { ...gorevOneri(t), ...Object.fromEntries(Object.entries(alanlar).filter(([, v]) => v !== undefined)) };
  const z = nowIso();
  const g = {
    id: yeniId(db, "gorevler", "g", 6), profilId: t.profilId, talepId: t.id, musteriId: t.musteriId,
    birim: o.birim, baslik: String(o.baslik || "").trim() || gorevOneri(t).baslik, aciklama: String(o.aciklama || "").trim(),
    sonTarih: GECERLI_TARIH.test(o.sonTarih || "") ? o.sonTarih : null, sonSaat: /^\d{2}:\d{2}$/.test(o.sonSaat || "") ? o.sonSaat : null,
    oncelik: ONCELIK_AD[o.oncelik] ? o.oncelik : "orta", durum: "bekliyor", oncekiGorevId,
    olusturma: z, guncelleme: z, tamamlanma: null,
    gecmis: [{ zaman: z, islem: "olusturuldu", detay: detay || "Birime aktarıldı: " + birimAdi(p, o.birim) }],
  };
  db.gorevler.push(g);
  (t.gorevIdleri ||= []).push(g.id);
  talepDurumunuGorevlereGoreAyarla(t);
  t.guncelleme = z;
  Store.touch("gorev-olusturuldu", `${g.id} ${t.id} → ${birimAdi(p, g.birim)}`);
  talepDegisti(t.id);
  return g;
}
/** Görev durum geçişi: "basla" | "beklet" (yapılıyor → bekliyor) | "tamamla" | "iptal" | "geriAl". { gorev, talepTamamlandi, yanitBekliyor } döndürür;
    yanitBekliyor: talep "yeni" iken son açık görevi kapandı (müşterinin yanıt bekleyen mesajı var). */
function gorevDurum(gorevId, islem, not = "") {
  const g = gorevById(gorevId);
  if (!g) return null;
  const t = talepById(g.talepId);
  const z = nowIso();
  if (islem === "basla" && g.durum === "bekliyor") {
    g.durum = "yapiliyor";
    gecmisEkle(g, "basladi", not, z);
    Store.touch("gorev-basladi", g.id);
  } else if (islem === "beklet" && g.durum === "yapiliyor") {
    g.durum = "bekliyor";
    gecmisEkle(g, "geri_alindi", not || "Beklemeye alındı", z);
    Store.touch("gorev-geri-alindi", g.id + " beklemeye alındı");
  } else if (islem === "tamamla" && gorevAcik(g)) {
    gorevKapat(g, "tamamlandi", not);
    Store.touch("gorev-tamamlandi", g.id);
  } else if (islem === "iptal" && gorevAcik(g)) {
    gorevKapat(g, "iptal", not);
    Store.touch("gorev-iptal", g.id);
  } else if (islem === "geriAl" && !gorevAcik(g)) {
    g.durum = "bekliyor";
    g.tamamlanma = null;
    gecmisEkle(g, "geri_alindi", not, z);
    // Elle tamamlanan ya da görevleri biten talep yeniden işe döner
    if (t && t.durum === "tamamlandi") t.durum = "islemde";
    Store.touch("gorev-geri-alindi", g.id);
  } else return { gorev: g, talepTamamlandi: false, yanitBekliyor: false };
  // Başlamak açık görev kümesini değiştirmez: müşteri yazdıysa talep "yeni" kalır
  const tamam = islem === "basla" || islem === "beklet" ? false : talepDurumunuGorevlereGoreAyarla(t);
  if (t) t.guncelleme = z;
  if (tamam) addLog("talep-tamamlandi", `${t.id} (son görev ${g.id})`);
  if (t) talepDegisti(t.id);
  const yanitBekliyor = !!t && t.durum === "yeni" && (islem === "tamamla" || islem === "iptal") && !talepGorevleri(t.id).some(gorevAcik);
  return { gorev: g, talepTamamlandi: tamam, yanitBekliyor };
}
/** Görevi başka birime aktarır: eski görev tamamlanır (mod "tamamla") ya da yanlış birimse iptal edilir (mod "iptal");
    hedef birimde oncekiGorevId dolu yeni görev açılır (sözleşme §3). Yeni görevi döndürür. */
function gorevAktar(gorevId, { birim, not = "", mod = "tamamla", baslik, sonTarih, sonSaat, oncelik } = {}) {
  const g = gorevById(gorevId);
  const t = g && talepById(g.talepId);
  if (!g || !t || !birim) return null;
  const p = profilById(t.profilId);
  const hedef = birimAdi(p, birim), kaynak = birimAdi(p, g.birim);
  // Eski görevin geçmişine aynı zamanla tamamlandi (ya da iptal) ve aktarildi yazılır (sözleşme §3)
  const z = nowIso();
  if (gorevAcik(g)) gorevKapat(g, mod === "iptal" ? "iptal" : "tamamlandi", mod === "iptal" ? `Yanlış birim${not ? ": " + not : ""}` : "", z);
  const yeni = gorevOlustur(
    t.id,
    { birim, baslik: baslik ?? g.baslik, aciklama: [g.aciklama, not ? "Not (" + kaynak + "): " + not : ""].filter(Boolean).join("\n"), sonTarih: sonTarih !== undefined ? sonTarih : g.sonTarih, sonSaat: sonSaat !== undefined ? sonSaat : g.sonSaat, oncelik: oncelik || g.oncelik },
    { oncekiGorevId: g.id, detay: `${g.id} görevinden aktarıldı (${kaynak} → ${hedef})${not ? ": " + not : ""}` },
  );
  gecmisEkle(g, "aktarildi", `${hedef} birimine, ${yeni.id}${not ? ": " + not : ""}`, z);
  addLog("gorev-aktarildi", `${g.id} → ${yeni.id} (${kaynak} → ${hedef}${mod === "iptal" ? ", yanlış birim" : ""})`);
  return yeni;
}
function gorevNotEkle(gorevId, metin) {
  const g = gorevById(gorevId);
  if (!g || !String(metin || "").trim()) return null;
  gecmisEkle(g, "not", String(metin).trim());
  Store.touch("gorev-not", g.id);
  talepDegisti(g.talepId);
  return g;
}
/** Görevi düzenler (başlık, açıklama, son tarih, saat, öncelik). */
function gorevGuncelle(gorevId, alanlar) {
  const g = gorevById(gorevId);
  if (!g) return null;
  for (const k of ["baslik", "aciklama", "sonTarih", "sonSaat", "oncelik"]) if (alanlar[k] !== undefined) g[k] = alanlar[k] === "" ? null : alanlar[k];
  g.guncelleme = nowIso();
  Store.touch("gorev-guncellendi", g.id);
  talepDegisti(g.talepId);
  return g;
}

/* ---------- Müşteri durum bildirimleri (sözleşme §2 talepTurleri[].bildirim, §3 mesajlar[].asama) ---------- */
/* İş birimde başlayınca ("basladi": ör. "siparişiniz hazırlanmaya başladı") ve talebin son işi bitince ("tamamlandi":
   ör. "siparişiniz hazır") müşteriye bildirim önerilir. Metin işletme profilindeki tür şablonundan, yapay zeka
   çağırmadan doldurulur (kota harcamaz, anında); her bildirim esnaf onayıyla gider. */
const BILDIRIM_ASAMA_AD = { basladi: "İş başlayınca", tamamlandi: "İş bitince" };
/** Tür koduna göre varsayılan şablon. Boş metin: bu aşamada bildirim önerilmez. [ ] içindeki bölüm, içindeki bilgi
    yoksa çıkarılır. Yer tutucular: {ad} (müşteriye hitap: "Ayşe Hanım"; yoksa "Değerli müşterimiz") {urun} {zaman} {isletme}.
    Metinler nazik ve "siz" dilindedir (sözleşme §3 "Hitap ve nezaket"). */
const GENEL_BILDIRIM = ["Merhaba {ad}, talebiniz işleme alındı. İlginiz için teşekkür ederiz.", "Merhaba {ad}, talebinizle ilgili işlem tamamlandı.[ Tarih: {zaman}.] Teşekkür ederiz."];
/** Hitap yokken kullanılan seslenme (sözleşme §3). */
const HITAPSIZ = "Değerli müşterimiz";
function varsayilanBildirim(kod, asama) {
  const k = String(kod || "");
  const S = {
    siparis: ["Merhaba {ad}, [{urun} ]siparişiniz hazırlanmaya başladı.[ Teslim zamanı: {zaman}.] Hazır olduğunda size haber vereceğiz. İlginiz için teşekkür ederiz.", "Merhaba {ad}, [{urun} ]siparişiniz hazır.[ Teslim zamanı: {zaman}.] Bizi tercih ettiğiniz için teşekkür ederiz."],
    iade: ["Merhaba {ad}, iade / iptal talebiniz işleme alındı. Sonuçlandığında size bilgi vereceğiz.", "Merhaba {ad}, iade / iptal işleminiz tamamlandı. Anlayışınız için teşekkür ederiz."],
    sikayet: ["Merhaba {ad}, yaşadığınız sorun için özür dileriz. Bildirdiğiniz konuyu inceliyoruz, en kısa sürede size dönüş yapacağız.", "Merhaba {ad}, bildirdiğiniz konuyla ilgili gerekli düzenlemeyi yaptık. Anlayışınız ve geri bildiriminiz için teşekkür ederiz."],
    soru: ["", ""],
    diger: ["", ""],
  };
  let v = S[k];
  // Kuaför ve tadım gibi randevular: işin başlaması müşteriye duyurulmaz, randevu oluşturulunca haber verilir
  if (!v && /randevu/.test(k)) v = ["", "Merhaba {ad}, [{zaman} ]randevunuz oluşturuldu. Sizi bekliyor olacağız."];
  if (!v && /degisim|degistir/.test(k)) v = ["Merhaba {ad}, değişim talebiniz işleme alındı; yeni ürününüz hazırlanıyor. Hazır olduğunda size haber vereceğiz.", "Merhaba {ad}, değişim işleminiz tamamlandı.[ {urun}] Anlayışınız için teşekkür ederiz."];
  if (!v) v = GENEL_BILDIRIM;
  return asama === "basladi" ? v[0] : v[1];
}
/** Profildeki şablon (tanımlıysa, boş dahil), yoksa varsayılan. */
function bildirimSablonu(p, tur, asama) {
  const tt = (p?.talepTurleri || []).find((t) => t.kod === tur);
  if (tt?.bildirim && typeof tt.bildirim[asama] === "string") return tt.bildirim[asama];
  return varsayilanBildirim(tur, asama);
}
/** Şablonu talep bilgileriyle doldurur ve imzayı ekler. Şablon boşsa "" döner (bildirim önerilmez). {ad} müşteriye hitapla
    dolar ("Merhaba Ayşe Hanım,"); hitap yoksa "Merhaba {ad}," → "Değerli müşterimiz," olur. sablonOzel: profil yerine bu şablon. */
function bildirimMetni(t, asama, sablonOzel = null) {
  const p = profilById(t.profilId);
  let sablon = String(sablonOzel ?? bildirimSablonu(p, t.tur, asama) ?? "").trim();
  if (!sablon) return "";
  const hitap = musteriHitabi(t);
  if (!hitap) sablon = sablon.replace(/Merhaba\s+\{ad\}/g, "{ad}");
  const b = t.bilgiler || {};
  // Teslim zamanı talepten; talepte yoksa son görevin son tarih/saatinden (esnaf aktarırken girmiş olabilir)
  const sonG = talepGorevleri(t.id).filter((g) => g.durum !== "iptal").at(-1);
  const tarih = GECERLI_TARIH.test(b.tarih || "") ? b.tarih : sonG?.sonTarih;
  const saat = /^\d{2}:\d{2}$/.test(b.saat || "") ? b.saat : sonG?.sonSaat;
  const adet = Number.isFinite(+b.adet) && +b.adet > 1 ? +b.adet : null;
  const d = {
    ad: hitap || HITAPSIZ,
    urun: b.urun ? (adet ? adet + " adet " : "") + String(b.urun) : "",
    zaman: [tarih ? fmtTarih(tarih) : "", saat ? "saat " + saat : ""].filter(Boolean).join(" "),
    isletme: p?.ad || "",
  };
  const doldur = (x) => x.replace(/\{(\w+)\}/g, (_, k) => d[k] ?? "");
  let metin = sablon.replace(/\[([^\[\]]*)\]/g, (_, ic) => ([...ic.matchAll(/\{(\w+)\}/g)].some(([, k]) => !d[k]) ? "" : ic));
  metin = doldur(metin).replace(/Merhaba ,/g, "Merhaba,").replace(/[ \t]{2,}/g, " ").replace(/ +([.,!?])/g, "$1").trim();
  if (p?.imza && !metin.includes(p.imza)) metin += "\n" + p.imza;
  return metin;
}
/** Bu talebe bu aşamada bildirim gönderildi mi? */
function bildirimGonderildi(t, asama) {
  return talepMesajlari(t).some((m) => m.tur === "bildirim" && (m.asama || "tamamlandi") === asama);
}
/** Tamamlanan talep için bildirim taslağı (Talep detayındaki "Müşteriye Haber Ver"). */
function haberVerMetni(t) {
  return bildirimMetni(t, "tamamlandi") || bildirimMetni(t, "tamamlandi", GENEL_BILDIRIM[1]);
}
/** Talep yeniyken görevlerin hepsi kapandı mı (en az biri tamamlanmış)? "Görevler bitti; yanıt bekleyen mesaj var". */
function gorevlerBittiYanitBekliyor(t) {
  if (!t || t.durum !== "yeni") return false;
  const gs = talepGorevleri(t.id);
  return gs.some((g) => g.durum === "tamamlandi") && !gs.some(gorevAcik);
}
/** Tamamlanan talepte müşteriye henüz haber verilmedi mi (son görev bittikten sonra giden mesaj yok)? */
function haberBekliyor(t) {
  if (!t || t.durum !== "tamamlandi") return false;
  const bitis = talepGorevleri(t.id).map((g) => g.tamamlanma).filter(Boolean).sort().at(-1);
  if (!bitis) return false;
  return !talepMesajlari(t).some((m) => m.yon === "giden" && ((m.tur === "bildirim" && m.asama !== "basladi") || Date.parse(m.zaman) >= Date.parse(bitis)));
}
