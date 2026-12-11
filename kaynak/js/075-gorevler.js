"use strict";
/* Görevler: kanban panosu. Üstte tek satırda birim çipleri (süzgeç + bırakma hedefi = birime aktarım), özet sayaçlar
   ve arama; altında Bekliyor / Yapılıyor / Tamamlandı sütunları ekranın kalanını kaplar, kart çoğalınca her sütun
   kendi içinde kayar. Kartlar sürükle-bırakla taşınır (HTML5 drag and drop; Chrome/Edge masaüstü):
     sütunlar arası → durum (başla, beklemeye al, tamamla, geri al); birim çipine → aktarım (onay diyaloğu).
   Her sürükle-bırak işleminden sonra 6 sn "Geri al" toast'ı çıkar. Klavye ve erişilebilirlik için tüm eylemler kartın
   "⋯" menüsündedir. Son görev bitince talep tamamlanır ve "Müşteriye haber ver" önerilir (talep "yeni" değilse). */

const GERI_AL_MS = 6000;
const SUTUNLAR = [
  { id: "bekliyor", ad: "Bekliyor" },
  { id: "yapiliyor", ad: "Yapılıyor" },
  { id: "tamamlandi", ad: "Tamamlandı", alt: `son ${TAMAMLANAN_GUN} gün` },
];
let SURUKLENEN = null; // sürüklenen görevin kimliği (dragover sırasında dataTransfer okunamaz)

function gorevFiltre() {
  return (UI.pageState.gorevFiltre ||= { birim: "hepsi", zaman: "hepsi", ara: "", vurgu: null });
}
/** Açık görev sırası: geciken, bugün, sonra son tarihe göre (tarihsiz en sonda), öncelik, oluşturma. */
function gorevSirasi(a, b) {
  const zs = (g) => ({ gecikti: 0, bugun: 1 })[gorevZamanDurumu(g)] ?? 2;
  const ts = (g) => (g.sonTarih ? g.sonTarih + " " + (g.sonSaat || "99:99") : "9999");
  return zs(a) - zs(b) || ts(a).localeCompare(ts(b)) || (ONCELIK_SIRA[a.oncelik] ?? 1) - (ONCELIK_SIRA[b.oncelik] ?? 1) || String(a.olusturma).localeCompare(String(b.olusturma));
}
/** "Tamamlandı" sütunu: son 7 gün içinde kapanan en çok 20 görev (yanlış birim nedeniyle taşınan iptaller hariç). */
function tamamlananGorevler(liste, simdi = new Date()) {
  const sinir = simdi.getTime() - TAMAMLANAN_GUN * 86400000;
  const ardili = new Set(Store.db.gorevler.map((g) => g.oncekiGorevId).filter(Boolean));
  return liste
    .filter((g) => (g.durum === "tamamlandi" || (g.durum === "iptal" && !ardili.has(g.id))) && Date.parse(g.tamamlanma || g.guncelleme) >= sinir)
    .sort((a, b) => String(b.tamamlanma || b.guncelleme).localeCompare(String(a.tamamlanma || a.guncelleme)))
    .slice(0, TAMAMLANAN_EN_COK);
}
/** Kartın bulunduğu sütun (iptal edilenler Tamamlandı sütununda görünür). */
const sutunDurumu = (g) => (gorevAcik(g) ? g.durum : "tamamlandi");

Pages.gorevler = function (el) {
  const p = aktifProfil();
  if (!p) return (el.innerHTML = `<div class="empty">${icon("store", 28)}<p>Önce bir işletme profili oluşturun.</p></div>`);
  const f = gorevFiltre();
  const tum = profilGorevleri(p.id);
  // Birim çipleri: profilin birimleri + birimi sonradan silinmiş açık görevlerin birimleri
  const birimler = [...profilBirimleri(p)];
  for (const g of tum) if (gorevAcik(g) && !birimler.some((b) => b.kod === g.birim)) birimler.push({ kod: g.birim, ad: birimAdi(p, g.birim) });
  if (f.birim !== "hepsi" && !birimler.some((b) => b.kod === f.birim)) f.birim = "hepsi";
  const q = fold(f.ara);
  const kapsam = tum.filter((g) => f.birim === "hepsi" || g.birim === f.birim);
  const acik = kapsam.filter(gorevAcik);
  const zd = acik.map((g) => gorevZamanDurumu(g));
  const oz = { bekliyor: acik.filter((g) => g.durum === "bekliyor").length, yapiliyor: acik.filter((g) => g.durum === "yapiliyor").length, bugun: zd.filter((z) => z === "bugun").length, gecikti: zd.filter((z) => z === "gecikti").length };
  const gorunen = kapsam.filter((g) => (!q || fold([musteriById(g.musteriId)?.ad, g.baslik, g.aciklama, g.talepId, g.id, birimAdi(p, g.birim)].join(" ")).includes(q)) && (f.zaman === "hepsi" || gorevZamanDurumu(g) === f.zaman));
  const liste = {
    bekliyor: gorunen.filter((g) => g.durum === "bekliyor").sort(gorevSirasi),
    yapiliyor: gorunen.filter((g) => g.durum === "yapiliyor").sort(gorevSirasi),
    tamamlandi: f.zaman === "hepsi" ? tamamlananGorevler(gorunen) : [],
  };
  const cip = (kod, ad) => {
    const a = tum.filter((g) => (kod === "hepsi" || g.birim === kod) && gorevAcik(g));
    const gec = a.some((g) => gorevZamanDurumu(g) === "gecikti");
    const hedef = kod === "hepsi" ? "" : `data-drop data-drop-birim="${esc(kod)}"`;
    return `<button type="button" class="bcip ${f.birim === kod ? "on" : ""}" data-birim="${esc(kod)}" ${hedef} aria-pressed="${f.birim === kod}" title="${kod === "hepsi" ? "Tüm birimler" : "Süz; kart bırakılırsa bu birime aktarılır"}">${kod === "hepsi" ? icon("list", 14) : ""}<span>${esc(ad)}</span><span class="bcip-say ${gec ? "gec" : ""}" title="${a.length} açık iş${gec ? ", geciken var" : ""}">${a.length}</span></button>`;
  };
  const ozKart = (id, sayi, ad, ic, ton, tik) =>
    `<${tik ? 'button type="button"' : "div"} class="gz-kart ${sayi ? "ton-" + ton : "bos"} ${f.zaman === id ? "on" : ""}" ${tik ? `data-zaman="${id}" aria-pressed="${f.zaman === id}"` : ""} title="${ad}">${icon(ic, 14)}<b>${sayi}</b><span>${ad}</span></${tik ? "button" : "div"}>`;
  el.innerHTML = `
    <div class="gorev-sayfa">
      <div class="gorev-ust">
        <div class="birim-cipler" role="toolbar" aria-label="Birimler (süzgeç ve aktarım hedefi)">${cip("hepsi", "Tümü")}${birimler.map((b) => cip(b.kod, b.ad || b.kod)).join("")}</div>
        <div class="gorev-ozet">
          ${ozKart("bekliyor", oz.bekliyor, "Bekliyor", "clock", "warning", false)}
          ${ozKart("yapiliyor", oz.yapiliyor, "Yapılıyor", "play", "info", false)}
          ${ozKart("bugun", oz.bugun, "Bugün", "calendar", "warning", true)}
          ${ozKart("gecikti", oz.gecikti, "Gecikti", "alert", "danger", true)}
          <label class="search">${icon("search", 14)}<input type="search" id="gorev-ara" placeholder="Müşteri, iş veya talep ara" value="${esc(f.ara)}"></label>
        </div>
      </div>
      ${f.zaman !== "hepsi" ? `<div class="filtre-not">${icon("info", 14)}<span>Yalnız <b>${f.zaman === "gecikti" ? "geciken" : "bugün teslim edilecek"}</b> işler gösteriliyor.</span><button class="btn btn-sm btn-quiet" data-zaman-temizle>${icon("x", 13)}Filtreyi kaldır</button></div>` : ""}
      ${!tum.length ? `<div class="filtre-not">${icon("info", 14)}<span>Henüz görev yok. <b>Gelen Talepler</b>'de bir talebi yanıtlayıp <b>Birime Aktar</b> deyince iş burada görünür.</span></div>` : ""}
      <div class="pano" aria-label="Görev panosu">${SUTUNLAR.map(
        (s) => `<section class="pano-sutun ps-${s.id}" data-drop data-drop-durum="${s.id}" aria-label="${s.ad}">
          <div class="ps-head"><span class="ps-nokta"></span><h3>${s.ad}</h3>${badge(String(liste[s.id].length), "neutral", "count")}${s.alt ? `<small>${esc(s.alt)}</small>` : ""}</div>
          <div class="ps-kartlar">${liste[s.id].map((g) => gorevKarti(g, p, f)).join("")}<div class="ps-bos">Kartı buraya bırakın</div></div>
        </section>`,
      ).join("")}</div>
      <p class="pano-ipucu">${icon("grip", 13)} Kartı sütunlar arasında sürükleyerek durumunu, üstteki bir birim çipine bırakarak birimini değiştirin. Tüm işlemler kartın ${icon("more", 13)} menüsünde de var.</p>
    </div>`;
  $$("[data-birim]", el).forEach((b) => b.addEventListener("click", () => ((f.birim = b.dataset.birim), renderPage())));
  $$("[data-zaman]", el).forEach((b) => b.addEventListener("click", () => ((f.zaman = f.zaman === b.dataset.zaman ? "hepsi" : b.dataset.zaman), renderPage())));
  $("[data-zaman-temizle]", el)?.addEventListener("click", () => ((f.zaman = "hepsi"), renderPage()));
  $("#gorev-ara").addEventListener("input", debounce((e) => ((f.ara = e.target.value), Pages.gorevler.guncelle()), 200));
  $$("[data-talep-ac]", el).forEach((b) => b.addEventListener("click", () => goTab("talepler", b.dataset.talepAc)));
  $$("[data-gk]", el).forEach((b) =>
    b.addEventListener("click", (e) => {
      e.stopPropagation();
      b.closest("details")?.removeAttribute("open");
      gorevIslem(b.dataset.gk, b.closest("[data-gorev]").dataset.gorev);
    }),
  );
  suruklemeBagla(el);
  // "⋯" menüsü sütunun altına taşacaksa yukarı açılır (sütun kendi içinde kaydığı için kırpılmasın)
  $$("details.gk-daha", el).forEach((d) =>
    d.addEventListener("toggle", () => {
      if (!d.open) return;
      const m = $(".gk-menu", d);
      m.classList.toggle("yukari", false);
      if (m.getBoundingClientRect().bottom > d.closest(".ps-kartlar").getBoundingClientRect().bottom) m.classList.toggle("yukari", true);
    }),
  );
  if (f.vurgu) {
    $(`.gk[data-gorev="${CSS.escape(f.vurgu)}"]`, el)?.scrollIntoView({ block: "center" });
    f.vurgu = null;
  }
};
Pages.gorevler.guncelle = function () {
  if (SURUKLENEN) return; // sürükleme sürerken pano yeniden çizilmez (bırakınca çizilir)
  const ara = $("#gorev-ara");
  const odak = document.activeElement === ara;
  const konum = ara ? ara.selectionStart : null;
  // Sütun içi kaydırma konumları korunur
  const kay = Object.fromEntries($$(".pano-sutun").map((s) => [s.dataset.dropDurum, $(".ps-kartlar", s).scrollTop]));
  renderPage();
  $$(".pano-sutun").forEach((s) => ($(".ps-kartlar", s).scrollTop = kay[s.dataset.dropDurum] || 0));
  if (odak) {
    const y = $("#gorev-ara");
    y?.focus();
    if (y && konum !== null) y.setSelectionRange(konum, konum);
  }
};

/** Sade kanban kartı: tutamaç, öncelik, birim, başlık, müşteri, son tarih, talep bağlantısı; eylemler "⋯" menüsünde. */
function gorevKarti(g, p, f) {
  const m = musteriById(g.musteriId);
  const onceki = g.oncekiGorevId ? gorevById(g.oncekiGorevId) : null;
  const zd = gorevZamanDurumu(g);
  const notlar = (g.gecmis || []).filter((h) => h.islem === "not");
  const acik = gorevAcik(g);
  const mi = (islem, etiket, ic, cls = "") => `<button type="button" class="${cls}" data-gk="${islem}">${icon(ic, 14)}${etiket}</button>`;
  let menu;
  if (g.durum === "bekliyor") menu = mi("basla", "Başla", "play") + mi("tamamla", "Tamamla", "check") + mi("aktar", "Birime aktar…", "forward") + mi("not", "Not ekle…", "note") + mi("iptal", "İptal et", "ban", "tehlike");
  else if (g.durum === "yapiliyor") menu = mi("tamamla", "Tamamla", "check") + mi("beklet", "Beklemeye al", "pause") + mi("aktar", "Birime aktar…", "forward") + mi("not", "Not ekle…", "note") + mi("iptal", "İptal et", "ban", "tehlike");
  else menu = mi("geriAl", "Geri al (yeniden aç)", "undo") + mi("not", "Not ekle…", "note");
  return `<article class="gk gd-${esc(g.durum)} ${zd ? "gk-" + zd : ""} ${f.vurgu === g.id ? "vurgu" : ""}" data-gorev="${esc(g.id)}" draggable="true" aria-roledescription="sürüklenebilir kart" aria-label="${esc(g.baslik)}">
    <div class="gk-ust"><span class="gk-tutamac" title="Sürükleyerek taşıyın" aria-hidden="true">${icon("grip", 14)}</span><span class="onc-dot onc-${esc(g.oncelik)}" title="Öncelik: ${esc(ONCELIK_AD[g.oncelik] || "—")}"></span><span class="gk-birim">${esc(birimAdi(p, g.birim))}</span>
      <details class="gk-daha"><summary class="iconbtn" aria-label="Diğer işlemler" title="İşlemler">${icon("more", 16)}</summary><div class="gk-menu" role="menu">${menu}</div></details></div>
    <h4 class="gk-baslik">${esc(g.baslik)}</h4>
    <div class="gk-meta">${avatar(m, 20)}<span class="gk-mus">${esc(m?.ad || "?")}</span><button type="button" class="gk-talep" data-talep-ac="${esc(g.talepId)}" title="Talep detayını aç" draggable="false">${icon("inbox", 12)}${esc(g.talepId)}</button></div>
    <div class="gk-alt">${acik ? sonTarihRozeti(g) : badge(GOREV_DURUM_AD[g.durum], GOREV_DURUM_TON[g.durum], "status")}${!acik ? `<span class="gk-bitti">${esc(fmtZaman(g.tamamlanma || g.guncelleme))}</span>` : ""}${notlar.length ? `<span class="gk-not" title="${esc(notlar.map((n) => fmtZaman(n.zaman) + " " + n.detay).join("\n"))}">${icon("note", 12)}${notlar.length}</span>` : ""}</div>
    ${onceki ? `<div class="gk-aktarim">${icon("forward", 12)}<span><b>${esc(birimAdi(p, onceki.birim))}</b> biriminden aktarıldı</span></div>` : ""}
  </article>`;
}

/* ---------- Sürükle-bırak ---------- */
/** Bırakma geçerli mi? Birim değişirken Tamamlandı sütunu ve kapanmış görev olmaz. */
function birakmaGecerli(g, birim, durum) {
  if (!g) return false;
  const birimDegisir = !!birim && birim !== g.birim;
  if (birimDegisir) return gorevAcik(g);
  return !!durum && durum !== sutunDurumu(g);
}
function suruklemeBagla(el) {
  const sayfa = $(".gorev-sayfa", el);
  const temizle = () => {
    $$(".drop-on, .drop-red", el).forEach((z) => z.classList.remove("drop-on", "drop-red"));
    $$(".gk-yer", el).forEach((x) => x.remove());
  };
  $$(".gk[draggable=true]", el).forEach((k) => {
    k.addEventListener("dragstart", (e) => {
      if (e.target.closest("details[open]")) return e.preventDefault();
      SURUKLENEN = k.dataset.gorev;
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", SURUKLENEN);
      const g = gorevById(SURUKLENEN);
      // Hedef çipler vurgulanır; kartın kendi birimi pasif
      $$("[data-drop-birim]", el).forEach((c) => c.classList.toggle("pasif", c.dataset.dropBirim === g?.birim || !gorevAcik(g)));
      requestAnimationFrame(() => {
        k.classList.add("suruklenen");
        sayfa.classList.add("surukleniyor");
      });
    });
    k.addEventListener("dragend", () => {
      SURUKLENEN = null;
      k.classList.remove("suruklenen");
      sayfa.classList.remove("surukleniyor");
      $$(".pasif", el).forEach((c) => c.classList.remove("pasif"));
      temizle();
    });
  });
  $$("[data-drop]", el).forEach((z) => {
    z.addEventListener("dragover", (e) => {
      if (!SURUKLENEN) return;
      e.preventDefault();
      const g = gorevById(SURUKLENEN);
      const ok = birakmaGecerli(g, z.dataset.dropBirim, z.dataset.dropDurum);
      // Kapanmış kart başka birim çipine bırakılırsa drop yine tetiklensin ki neden reddedildiği açıklansın
      const aciklanacak = !ok && g && z.dataset.dropBirim && z.dataset.dropBirim !== g.birim;
      e.dataTransfer.dropEffect = ok || aciklanacak ? "move" : "none";
      // Kartın kendi sütunu/birimi nötr kalır; yalnız açıklanacak ret kırmızı görünür
      const sinif = ok ? "drop-on" : aciklanacak ? "drop-red" : null;
      if (sinif ? z.classList.contains(sinif) : !z.matches(".drop-on, .drop-red")) return;
      temizle();
      if (!sinif) return;
      z.classList.add(sinif);
      // Sütunda bırakılacak yerin yer tutucusu
      // Yer tutucu kartın bırakınca düşeceği konumda: Tamamlandı'da en üstte (en yeni kapanan), diğer sütunlarda
      // gorevSirasi'na göre; sütun tam yükseklikte olduğundan yer tutucu panoyu uzatmaz
      const kartlar = $(".ps-kartlar", z);
      if (ok && kartlar) {
        const hedefDurum = z.dataset.dropDurum;
        let once = null;
        if (hedefDurum === "tamamlandi") once = kartlar.firstElementChild;
        else {
          const sahte = { ...g, durum: hedefDurum };
          once = $$(".gk", kartlar).find((k) => {
            const o = gorevById(k.dataset.gorev);
            return o && o.id !== g.id && gorevSirasi(sahte, o) < 0;
          }) || $(".ps-bos", kartlar);
        }
        kartlar.insertBefore(Object.assign(document.createElement("div"), { className: "gk-yer" }), once);
      }
    });
    z.addEventListener("dragleave", (e) => {
      if (!z.contains(e.relatedTarget)) {
        z.classList.remove("drop-on", "drop-red");
        $$(".gk-yer", z).forEach((x) => x.remove());
      }
    });
    z.addEventListener("drop", (e) => {
      e.preventDefault();
      const id = SURUKLENEN || e.dataTransfer.getData("text/plain");
      SURUKLENEN = null;
      temizle();
      gorevBirak(id, z.dataset.dropBirim || null, z.dataset.dropDurum || null);
    });
  });
}
/** Bırakılan kartı işler: birim çipi → aktarım (onaylı); sütun → durum geçişi. */
async function gorevBirak(gorevId, hedefBirim, hedefDurum) {
  const g = gorevById(gorevId);
  if (!g) return;
  const p = profilById(g.profilId);
  if (hedefBirim && hedefBirim !== g.birim) {
    if (!gorevAcik(g)) return toast("Tamamlanmış görev başka birime aktarılamaz; önce Bekliyor sütununa geri alın.", "warn", 5000);
    const r = await aktarOnayDialog(g, hedefBirim);
    if (!r) return Pages.gorevler.guncelle();
    const yol = `${birimAdi(p, g.birim)} → ${birimAdi(p, hedefBirim)}`;
    geriAlinabilir(g.talepId, `${yol}: ${r.mod === "iptal" ? "taşındı" : "aktarıldı"}.`, () => gorevAktar(g.id, { birim: hedefBirim, not: r.not, mod: r.mod }));
    return;
  }
  const kaynak = sutunDurumu(g);
  if (!hedefDurum || hedefDurum === kaynak) return;
  const adimlar = {
    "bekliyor>yapiliyor": ["basla"],
    "bekliyor>tamamlandi": ["tamamla"],
    "yapiliyor>tamamlandi": ["tamamla"],
    "yapiliyor>bekliyor": ["beklet"],
    "tamamlandi>bekliyor": ["geriAl"],
    "tamamlandi>yapiliyor": ["geriAl", "basla"],
  }[kaynak + ">" + hedefDurum];
  if (!adimlar) return;
  const mesaj = { yapiliyor: "Yapılıyor", bekliyor: "Bekliyor", tamamlandi: "Tamamlandı" }[hedefDurum];
  let son = null;
  geriAlinabilir(g.talepId, `"${ozetKisalt(g.baslik, 40)}" → ${mesaj}.`, () => {
    for (const a of adimlar) son = gorevDurum(g.id, a);
    return son;
  });
  if (hedefDurum === "yapiliyor" && gorevById(g.id)?.durum === "yapiliyor") durumBildirimiOner(g.talepId, "basladi");
  durumSonrasiBildir(son, g.talepId);
}
/** Son görev bitince: talep tamamlandıysa "Haber ver"; talep "yeni" ise (yeni önceliklidir) yanıt uyarısı. */
function durumSonrasiBildir(r, talepId) {
  if (r?.talepTamamlandi) durumBildirimiOner(talepId, "tamamlandi");
  else if (r?.yanitBekliyor) toast("Görevler bitti; müşterinin yanıt bekleyen mesajı var.", "warn", 8000, { eylem: { etiket: "Talebi aç", fn: () => goTab("talepler", talepId) } });
}
/** İşlemi yapar ve 6 sn "Geri al" toast'ı gösterir. Geri alma, görevleri ve talebi işlem öncesi haline döndürür
    (aktarımda açılan görev silinir, eski görev eski durumuna döner). Bu arada görevler başka yoldan değiştiyse geri
    alınmaz (başka değişikliği ezmemek için). Günlükte hem işlem hem geri alma kaydı kalır. */
function geriAlinabilir(talepId, aciklama, fn) {
  const once = { gorevler: kopya(Store.db.gorevler), talep: kopya(talepById(talepId)) };
  const sonuc = fn();
  if (!sonuc) return null;
  const imza = () => JSON.stringify(Store.db.gorevler) + JSON.stringify(talepById(talepId));
  const sonra = imza();
  toast(aciklama, "ok", GERI_AL_MS, {
    eylem: {
      etiket: "Geri al",
      fn: () => {
        if (imza() !== sonra) return toast("Geri alınamadı: görevler bu arada değişti.", "warn");
        Store.db.gorevler = once.gorevler;
        const i = Store.db.talepler.findIndex((t) => t.id === talepId);
        if (i >= 0 && once.talep) Store.db.talepler[i] = once.talep;
        Store.touch("gorev-geri-alindi", "Sürükle-bırak geri alındı: " + aciklama);
        talepDegisti(talepId);
        toast("Geri alındı.", "info", 2500);
      },
    },
  });
  return sonuc;
}

/** İş başladı / talep tamamlandı: müşteriye durum bildirimi önerilir (sözleşme §3). Metin profildeki tür şablonundan
    dolar; esnaf düzenleyip "Gönder"e basarsa gider ("Gönderme": gitmez). "İş başladı" bir talep için bir kez önerilir
    (mutfaktan paketlemeye geçen işte ikinci kez sorulmaz); şablonu boş olan aşamada sorulmaz. */
async function durumBildirimiOner(talepId, asama) {
  const t = talepById(talepId);
  if (!t) return;
  if (asama === "basladi" && (bildirimGonderildi(t, "basladi") || bildirimGonderildi(t, "tamamlandi") || t.basladiSoruldu)) return;
  const metin = bildirimMetni(t, asama);
  if (!metin) {
    if (asama === "tamamlandi") toast("Talep tamamlandı.", "ok", 5000, { eylem: { etiket: "Talebi aç", fn: () => goTab("talepler", talepId) } });
    return;
  }
  // "Gönderme" denirse aynı talepte "iş başladı" yeniden sorulmaz (iş geri alınıp yeniden başlasa da)
  if (asama === "basladi") t.basladiSoruldu = true;
  const p = profilById(t.profilId);
  const r = await openModal({
    title: asama === "basladi" ? "Müşteriye haber ver: iş başladı" : "Talep tamamlandı: müşteriye haber ver",
    subtitle: `${musteriById(t.musteriId)?.ad || "?"} · ${t.id} · ${turAdi(p, t.tur)}`,
    size: "md",
    body: `<label class="field"><span>Gönderilecek mesaj</span><textarea id="bd-metin" rows="5" data-bildirim-metin>${esc(metin)}</textarea></label>
      <p class="hint">${icon("info", 13)} Mesaj yalnız onayınızla gider. Metinleri İşletme Profili › Müşteri bildirimleri bölümünden değiştirebilirsiniz.</p>`,
    actions: [
      { label: "Gönderme", value: null },
      {
        label: "Gönder",
        cls: "btn-primary",
        icon: "send",
        handler: (m, close) => {
          const v = $("#bd-metin", m).value.trim();
          if (!v) {
            $("#bd-metin", m).focus();
            return false;
          }
          close(v);
          return false;
        },
      },
    ],
  });
  if (!r) return;
  bildirimGonder(talepId, asama, r);
  toast("Bildirim müşteriye gönderildi.", "ok", 4000);
}
/** "⋯" menüsündeki eylemler (klavye ve erişilebilirlik yolu). */
async function gorevIslem(islem, gorevId) {
  const g = gorevById(gorevId);
  if (!g) return;
  let r = null;
  if (["basla", "beklet", "tamamla", "geriAl"].includes(islem)) r = gorevDurum(g.id, islem);
  else if (islem === "iptal") {
    if (!(await confirmDialog("Görevi iptal et", `<b>${esc(g.baslik)}</b> görevi iptal edilecek. Gerekirse "Geri al" ile yeniden açabilirsiniz.`, { okLabel: "İptal Et", danger: true }))) return;
    r = gorevDurum(g.id, "iptal");
  } else if (islem === "not") {
    const metin = await notDialog(g);
    if (metin) gorevNotEkle(g.id, metin);
  } else if (islem === "aktar") {
    const sec = await aktarOnayDialog(g, null);
    if (sec) {
      const yeni = gorevAktar(g.id, { birim: sec.birim, not: sec.not, mod: sec.mod });
      if (yeni) toast(`${birimAdi(profilById(yeni.profilId), yeni.birim)} birimine ${sec.mod === "iptal" ? "taşındı" : "aktarıldı"}.`, "ok");
    }
  }
  if (islem === "basla" && r?.gorev?.durum === "yapiliyor") durumBildirimiOner(g.talepId, "basladi");
  durumSonrasiBildir(r, g.talepId);
}
function notDialog(g) {
  return openModal({
    title: "Not ekle",
    subtitle: g.baslik,
    size: "sm",
    body: `<label class="field"><span>Not</span><textarea id="gn-not" rows="3" placeholder="Örn. Kutusu hazır, mum eklendi."></textarea></label>`,
    actions: [
      { label: "Vazgeç", value: null },
      { label: "Ekle", cls: "btn-primary", handler: (m, close) => (close($("#gn-not", m).value.trim() || null), false) },
    ],
  });
}
/** Aktarım onayı. hedef verilirse (karta çip üzerine bırakıldı) yol gösterilir; verilmezse (menü) hedef birim seçilir.
    Seçenekler: "Bu birimdeki iş bitti, aktar" (varsayılan; eski görev tamamlanır) ya da "Yanlış birim, taşı" (eski
    görev iptal). İsteğe bağlı not. Enter varsayılanı onaylar (Shift+Enter nottta yeni satır), Esc vazgeçer.
    { birim, mod, not } ya da null döndürür. */
async function aktarOnayDialog(g, hedef) {
  const p = profilById(g.profilId);
  const hedefler = profilBirimleri(p).filter((b) => b.kod !== g.birim);
  if (!hedef && !hedefler.length) {
    await alertDialog("Başka birim yok", "Aktarılacak başka birim tanımlı değil. <b>İşletme Profili › Birimler</b> bölümünden birim ekleyin.");
    return null;
  }
  const oku = (m) => ({ birim: hedef || $("#ga-birim", m).value, mod: $("input[name=ga-mod]:checked", m).value, not: $("#ga-not", m).value.trim() });
  return openModal({
    title: "Birime aktar",
    subtitle: g.baslik,
    size: "sm",
    body: `${hedef ? `<div class="aktar-yol"><span>${esc(birimAdi(p, g.birim))}</span>${icon("arrowRight", 16)}<b>${esc(birimAdi(p, hedef))}</b></div>` : `<label class="field"><span>Hedef birim</span><select id="ga-birim">${hedefler.map((b) => `<option value="${esc(b.kod)}">${esc(b.ad)}</option>`).join("")}</select></label>`}
      <div class="choice-list">
        <label class="choice"><input type="radio" name="ga-mod" value="tamamla" checked><span><b>Bu birimdeki iş bitti, aktar</b><small>Bu görev tamamlanır; hedef birimde yeni görev açılır.</small></span></label>
        <label class="choice"><input type="radio" name="ga-mod" value="iptal"><span><b>Yanlış birim, taşı</b><small>Bu görev iptal edilir; doğru birimde yeniden açılır.</small></span></label>
      </div>
      <label class="field"><span>Not (isteğe bağlı)</span><textarea id="ga-not" rows="2" placeholder="Örn. Pasta hazır, kutulandı; 14:00'te teslim edilecek."></textarea></label>
      <p class="hint">${icon("info", 13)} Enter: onayla · Esc: vazgeç</p>`,
    actions: [
      { label: "Vazgeç", value: null },
      { label: "Aktar", cls: "btn-primary", icon: "forward", handler: (m, close) => (close(oku(m)), false) },
    ],
    onMount: (m, close) =>
      m.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey && !e.isComposing && e.target.tagName !== "BUTTON") {
          e.preventDefault();
          close(oku(m));
        }
      }),
  });
}
/* Açık "⋯" menüsü dışarı tıklanınca kapanır. */
document.addEventListener("click", (e) => {
  for (const d of document.querySelectorAll("details.gk-daha[open]")) if (!d.contains(e.target)) d.removeAttribute("open");
});
