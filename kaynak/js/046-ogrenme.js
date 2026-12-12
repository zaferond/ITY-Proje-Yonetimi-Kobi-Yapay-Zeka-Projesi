"use strict";
/* Cevaplardan öğrenme (sözleşme §3 "Cevaplardan öğrenme", §4 bilinmeyen_konu): asistan profilde cevabı olmayan bir
   soru bulduğunda (ör. katalogda olmayan ürünün fiyatı), esnaf ayrıca kaydetmeyi seçerse gönderilen cevap profile eklenir:
   SSS'ye soru-cevap, cevapta fiyat geçiyorsa kataloğa ürün. Ek yapay zeka çağrısı yapılmaz; öğrenme yalnız esnafın
   onayladığı cevaptan yapılır. Bir sonraki benzer soruda bu bilgi sistem istemine girer.
   Üst bölüm DOM'suz ve Store'suz saf işlevlerdir (birim testi Node'da çalıştırır); alt bölüm talep akışına bağlanır. */

const OGRENME_GERI_AL_MS = 8000;

/* ---------- Saf işlevler ---------- */
/* Fiyat: "1.250 TL", "950 TL", "950₺", "950 lira", "₺950", "1250TL", "950,50 TL". Sayıdan önce başka rakam, nokta ya
   da virgül olmamalı (tarih veya ondalık parçası eşleşmesin). Birden fazla tutar varsa katalog fiyatı çıkarılmaz. */
const FIYAT_RE = /(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d+)(,\d{1,2})?\s*(?:TL|Tl|tl|₺|[lL]ira|LİRA|LIRA)|₺\s*(\d{1,3}(?:\.\d{3})+|\d+)(,\d{1,2})?/u;
/** Metindeki tek fiyatı "1.250 TL" biçiminde döndürür; yoksa null. */
function fiyatBul(metin) {
  const eslesmeler = [...String(metin ?? "").matchAll(new RegExp(FIYAT_RE.source, "gu"))];
  if (eslesmeler.length !== 1) return null;
  const [m] = eslesmeler;
  const tam = (m[1] || m[3]).replace(/\./g, "").replace(/^0+(?=\d)/, "");
  const kus = m[2] || m[4] || "";
  if (!Number(tam) && !/[1-9]/.test(kus)) return null;
  const grup = tam.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `${grup}${/^,0{1,2}$/.test(kus) ? "" : kus} TL`;
}

const regKacis = (s) => String(s).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const SELAMLAR = "(?:merhabalar|merhaba|selamlar|selam|[iİ]yi günler|[iİ]yi akşamlar|günaydın|sayın|değerli)";
const SELAM_YALIN = "(?:merhabalar|merhaba|selamlar|selam|[iİ]yi günler|[iİ]yi akşamlar|günaydın)";
const HITAP = "(?:\\s+(?:[hH]anım(?:efendi)?|[bB]ey(?:efendi)?|[hH]n\\.))?";
const KAPANIS_RE = /^(?:sevgiler(?:imizle)?|saygılar(?:ımızla)?|teşekkürler|teşekkür ederiz|iyi günler|[iİ]yi akşamlar|görüşmek üzere|afiyet olsun)[\s,.!]*$/iu;
/** Müşteri adının metinde aranacak biçimleri: tam ad ("Ayşe K.") ve en az iki harfli ad parçaları ("Ayşe"); "K." gibi
    baş harfler aranmaz. Uzun biçim önce denenir. */
function adBicimleri(ad, hitap = "") {
  const tam = String(ad || "").trim().replace(/\s+/g, " ");
  // Hitap ("Ayşe Hanım", "Sayın Deniz K.") ve "Sayın"sız biçimi de aranır (sözleşme §3: profile kişi adı yazılmaz)
  const h = String(hitap || "").trim().replace(/\s+/g, " ");
  const hitaplar = h ? [h, h.replace(/^sayın\s+/iu, "")] : [];
  if (!tam && !hitaplar.length) return [];
  const parcalar = [tam, h.replace(/^sayın\s+/iu, "")].join(" ").split(" ").filter((p) => p.replace(/\./g, "").length >= 2 && !/^\p{L}\.$/u.test(p) && !/^(sayın|hanım|bey)$/iu.test(p));
  return [...new Set([...hitaplar, tam, ...parcalar].filter(Boolean))].sort((a, b) => b.length - a.length);
}
/** Gönderilen cevabı profile yazılacak hale getirir (KVKK: profile müşteri adı yazılmaz):
    - ilk satırdaki selamlama ("Merhaba Ayşe Hanım," / "Merhaba," / "Selam"),
    - metnin kalanında müşterinin adı (hitapla birlikte: "Ayşe Hanım"),
    - sondaki imza (profil imzası ya da işletme adı) ve imzadan önceki kapanış satırı ("Sevgiler,") çıkarılır. */
function cevapTemizle(metin, { musteriAdi = "", hitap = "", imza = "", isletmeAdi = "" } = {}) {
  let satirlar = String(metin ?? "").replace(/\r\n?/g, "\n").split("\n");
  const adlar = adBicimleri(musteriAdi, hitap);
  const adDesen = adlar.length ? `(?:${adlar.map(regKacis).join("|")})${HITAP}` : null;
  const buyukBas = (s) => s.replace(/^(\s*)(\p{Ll})/u, (m, b, c) => b + c.toLocaleUpperCase("tr-TR"));
  // 1) Metnin tamamında müşterinin adı, hitap ve iyelik ekiyle ("Ayşe Hanım", "Ayşe K.", "Ayşe Hanım'ın"); kalan
  //    noktalama toparlanır: "Merhaba Ayşe Hanım," → "Merhaba,"; "950 TL. Ayşe Hanım, siparişinizi" → "950 TL. Siparişinizi"
  if (adDesen) {
    const re = new RegExp(`(?<!\\p{L})${adDesen}(?:['’]\\p{L}+)?(?!\\p{L})`, "gu");
    satirlar = satirlar.map((s) => {
      if (!re.test(s)) return s;
      re.lastIndex = 0;
      const y = s
        .replace(re, "")
        .replace(/[ \t]{2,}/g, " ")
        .replace(/[ \t]+([,.!?;:])/g, "$1")
        .replace(/([,;:])(?=[,.!?;:])/g, "")
        .replace(/([.!?])[ \t]*[,;:][ \t]*(\p{Ll})/gu, (m, n, c) => `${n} ${c.toLocaleUpperCase("tr-TR")}`)
        .replace(/^[ \t]*[,;:]+[ \t]*/, "");
      return buyukBas(y);
    });
  }
  // 2) İlk dolu satırdaki selamlama ("Merhaba," / "Selam!" / satırda yalnız "Merhaba")
  const ilk = satirlar.findIndex((s) => s.trim());
  if (ilk >= 0) {
    let s = satirlar[ilk];
    const noktalamali = s.match(new RegExp(`^\\s*${SELAMLAR}(?!\\p{L})([^\\n,!.:?]{0,40})[,!.:]+\\s*`, "iu"));
    // Selamlamadan sonra noktalamaya dek en çok dört sözcük (başka bir ad ve hitap) varsa hepsi selamlamadır
    if (noktalamali && noktalamali[1].trim().split(/\s+/).filter(Boolean).length <= 4) s = s.slice(noktalamali[0].length);
    // Noktalamasız: yalın selamlama sözcüğü atılır ("Merhaba fıstıklı pasta..." → "Fıstıklı pasta...")
    else s = s.replace(new RegExp(`^\\s*${SELAM_YALIN}(?!\\p{L})[\\s,!]*`, "iu"), "");
    satirlar[ilk] = s;
  }
  // 3) Sondaki imza ve kapanış
  const imzalar = [...new Set([imza, isletmeAdi].map((x) => String(x || "").trim()).filter(Boolean))].sort((a, b) => b.length - a.length);
  const sonDolu = () => {
    while (satirlar.length && !satirlar.at(-1).trim()) satirlar.pop();
    return satirlar.length - 1;
  };
  let i = sonDolu();
  if (i >= 0 && imzalar.length) {
    const re = new RegExp(`[\\s\\-–—~,]*(?:${imzalar.map(regKacis).join("|")})[\\s.!]*$`, "iu");
    const yeni = satirlar[i].replace(re, "");
    if (yeni !== satirlar[i]) {
      if (!yeni.trim() || KAPANIS_RE.test(yeni.trim())) satirlar.pop();
      else satirlar[i] = yeni;
      i = sonDolu();
      if (i > 0 && KAPANIS_RE.test(satirlar[i].trim())) satirlar.pop();
    }
  }
  let sonuc = satirlar.map((s) => s.replace(/\s+$/, "")).join("\n").replace(/\n{3,}/g, "\n\n").trim();
  // Selamlama atılınca küçük harfle başlayan cümlenin ilk harfi büyütülür
  if (sonuc) sonuc = sonuc[0].toLocaleUpperCase("tr-TR") + sonuc.slice(1);
  return sonuc;
}
/** Cevap bilgi vermeyip yalnız erteliyor mu ("kontrol edip size dönüş yapacağız"): rakam yok ve erteleme kalıbı var.
    Böyle cevap öğrenilmez; esnafın sonraki gerçek cevabı öğrenilir. */
const ERTELEME_RE = /kontrol ed|dönüş yap|size dön|geri dön|bilgi ver(?:eceğ|ece|iriz)|haber ver(?:eceğ|ece|iriz)|araştır(?:ıp|acağ)|öğrenip|sorup/iu;
const ertelemeMi = (metin) => !/\d/.test(metin) && ERTELEME_RE.test(metin);
/** Ürün katalogda var mı: aynı ad (Türkçe karakter ve büyük/küçük harf duyarsız), katalogEsle'nin eşlediği bir ad ya da
    bir katalog adının parçası (genel ad: "pasta"). Belirsizse var sayılır, katalog kirlenmesin. */
function katalogdaVar(profil, urun) {
  const f = fold(urun);
  if (!f) return true;
  const adlar = (profil?.katalog || []).map((k) => k && k.ad).filter(Boolean);
  if (adlar.some((a) => fold(a) === f)) return true;
  const e = katalogEsle(profil, String(urun).trim());
  if (e !== String(urun).trim() && adlar.includes(e)) return true;
  return adlar.some((a) => ` ${fold(a)} `.includes(` ${f} `));
}
/** Öğrenmeyi profile uygular (profili yerinde değiştirir). girdi: { talepId, konu, urun, cevap, musteriAdi, hitap, zaman }.
    Sonuç: { profilId, talepId, sss: { kayit, yeni, onceki }, katalog: { kayit, yeni, onceki } | null } ya da öğrenilecek
    bir şey yoksa (öğrenme kapalı, konu yok, cevap temizlenince boş) null.
    - SSS: aynı kaynaklı kayıt varsa güncellenir, yoksa eklenir.
    - Katalog: ürün dolu, katalogda yok ve cevapta fiyat varsa eklenir; aynı kaynaklı öğrenilmiş kayıt varsa fiyatı
      güncellenir; başka aynı adlı ürüne dokunulmaz. */
function profileOgren(profil, { talepId, konu, urun = null, cevap, musteriAdi = "", hitap = "", zaman = nowIso() } = {}) {
  if (!profil || profil.ogrenme === false) return null;
  const soru = String(konu || "").trim();
  if (!soru || !talepId) return null;
  const temiz = cevapTemizle(cevap, { musteriAdi, hitap, imza: profil.imza, isletmeAdi: profil.ad });
  if (!temiz || ertelemeMi(temiz)) return null;
  const sonuc = { profilId: profil.id, talepId, sss: null, katalog: null };
  if (!Array.isArray(profil.sss)) profil.sss = [];
  const varSss = profil.sss.find((s) => s && s.kaynak === talepId);
  if (varSss) {
    sonuc.sss = { kayit: varSss, yeni: false, onceki: { soru: varSss.soru, cevap: varSss.cevap, ogrenildi: varSss.ogrenildi } };
    Object.assign(varSss, { soru, cevap: temiz, ogrenildi: zaman });
  } else {
    const kayit = { soru, cevap: temiz, kaynak: talepId, ogrenildi: zaman };
    profil.sss.push(kayit);
    sonuc.sss = { kayit, yeni: true, onceki: null };
  }
  const ad = String(urun || "").trim();
  const fiyat = ad ? fiyatBul(cevap) : null;
  if (ad && fiyat && fiyat === fiyatBul(temiz)) {
    if (!Array.isArray(profil.katalog)) profil.katalog = [];
    const kendi = profil.katalog.find((k) => k && k.kaynak === talepId && fold(k.ad) === fold(ad));
    if (kendi) {
      if (kendi.fiyat !== fiyat) {
        sonuc.katalog = { kayit: kendi, yeni: false, onceki: { fiyat: kendi.fiyat, ogrenildi: kendi.ogrenildi } };
        Object.assign(kendi, { fiyat, ogrenildi: zaman });
      }
    } else if (!katalogdaVar(profil, ad)) {
      const kayit = { ad, fiyat, aciklama: "", secenekler: "", kaynak: talepId, ogrenildi: zaman };
      profil.katalog.push(kayit);
      sonuc.katalog = { kayit, yeni: true, onceki: null };
    }
  }
  return sonuc;
}
/** profileOgren'in yaptığını geri alır: eklenen kayıtlar silinir, güncellenenler eski haline döner. Kayıt bu arada
    silinmişse atlanır. Geri alınan kayıt sayısını döndürür. */
function ogrenmeyiGeriAl(profil, sonuc) {
  if (!profil || !sonuc) return 0;
  let n = 0;
  for (const [dizi, parca] of [["sss", sonuc.sss], ["katalog", sonuc.katalog]]) {
    if (!parca) continue;
    const arr = profil[dizi] || [];
    const i = arr.indexOf(parca.kayit);
    if (i < 0) continue;
    if (parca.yeni) arr.splice(i, 1);
    else Object.assign(parca.kayit, parca.onceki);
    n++;
  }
  return n;
}
/** Öğrenme özeti (toast ve günlük için). */
function ogrenmeOzeti(sonuc) {
  const k = sonuc?.katalog;
  const s = sonuc?.sss;
  if (k) return `Öğrenildi: '${k.kayit.ad}: ${k.kayit.fiyat}' kataloğa ${k.yeni ? "eklendi" : "güncellendi"}, cevap SSS'ye ${s?.yeni ? "eklendi" : "yazıldı"}.`;
  if (s) return `Öğrenildi: '${s.kayit.soru}' SSS'ye ${s.yeni ? "eklendi" : "güncellendi"}.`;
  return "";
}
/** Profil ekranındaki etiket metni: "Öğrenildi · T-000123". */
const ogrenildiEtiketi = (kaynak) => `Öğrenildi · ${String(kaynak || "").toLocaleUpperCase("tr-TR")}`;

/* ---------- Talep akışına bağlantı ---------- */
/** Talebe gönderilecek cevap profile eklenecek mi: öğrenme açık, son analiz hatasız ve bilinmeyen konu dolu, analiz
    sürmüyor ve analiz edilen (son) müşteri mesajından sonra bu talepten henüz öğrenilmemiş. Böylece öğrenmeden sonraki
    "teşekkürler" gibi cevaplar öğrenilen bilgiyi ezmez; "kontrol edip döneceğiz" (öğrenilmeyen) cevaptan sonraki gerçek
    cevap ise öğrenilir. */
function ogrenmeBekliyor(t) {
  if (!t || !t.ai || t.ai.hata || !t.ai.bilinmeyen_konu) return false;
  const p = profilById(t.profilId);
  if (!p || p.ogrenme === false) return false;
  if (typeof AI !== "undefined" && AI.calisan.has(t.id)) return false;
  const sonGelen = talepMesajlari(t).filter((m) => m.yon === "gelen").at(-1);
  if (!sonGelen) return false;
  return !(p.sss || []).some((s) => s && s.kaynak === t.id && String(s.ogrenildi || "") >= String(sonGelen.zaman || ""));
}
/** talepOnayla'dan çağrılır: gönderilen cevaptan profili günceller, günlüğe yazar, 8 sn "Geri al" sunar. Asistanın
    önerisi değiştirilmeden gönderilirse ("kontrol edip dönüş yapacağız") erteleme sayılır, öğrenilmez (profileOgren). */
function cevaptanOgren(t, m) {
  const p = profilById(t.profilId);
  const sonuc = profileOgren(p, { talepId: t.id, konu: t.ai?.bilinmeyen_konu, urun: t.bilgiler?.urun, cevap: m.metin, musteriAdi: musteriById(t.musteriId)?.ad || "", hitap: musteriHitabi(t) || "", zaman: m.zaman });
  if (!sonuc) return null;
  const ozet = ogrenmeOzeti(sonuc);
  const ek = [sonuc.sss && `sss ${sonuc.sss.yeni ? "eklendi" : "güncellendi"}: ${sonuc.sss.kayit.soru}`, sonuc.katalog && `katalog ${sonuc.katalog.yeni ? "eklendi" : "güncellendi"}: ${sonuc.katalog.kayit.ad} ${sonuc.katalog.kayit.fiyat}`].filter(Boolean).join("; ");
  Store.touch("profil-ogrendi", `${t.id} (${p.id}): ${ek}`);
  if (typeof toast === "function")
    toast(ozet, "info", OGRENME_GERI_AL_MS, {
      eylem: {
        etiket: "Geri al",
        fn: () => {
          const pp = profilById(sonuc.profilId);
          const n = ogrenmeyiGeriAl(pp, sonuc);
          if (!n) return toast("Geri alınamadı: kayıtlar profilden silinmiş.", "warn");
          Store.touch("profil-guncellendi", `${sonuc.profilId}: öğrenme geri alındı (${sonuc.talepId})`);
          Store.emit("profil");
          toast("Geri alındı; profile eklenenler kaldırıldı.", "info", 2500);
        },
      },
    });
  return sonuc;
}
