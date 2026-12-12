"use strict";
/* İşletme Profili (WBS 3.2): katalog, SSS, kurallar, talep türleri (ve varsayılan birimleri), birimler, toplanacak
   bilgiler, ton.
   Yeni işletme kod değiştirmeden buradan tanımlanır (demoda kuaför < 15 dk). Değişiklikler otomatik kaydedilir. */

const TON_SECENEKLERI = ["samimi", "kurumsal", "resmi"];
/** Yeni profilde hazır gelen birimler ve tür → birim eşlemesi (esnaf değiştirebilir; kuaför kurulumunda dokunmak gerekmez). */
const VARSAYILAN_BIRIMLER = [
  { kod: "hazirlik", ad: "Hazırlık", aciklama: "Sipariş ve hizmetin hazırlanması" },
  { kod: "teslimat", ad: "Teslimat / Kasa", aciklama: "Teslim, ödeme ve kargo" },
  { kod: "yonetim", ad: "Yönetim", aciklama: "Şikayet, iade ve özel durumlar" },
];
const VARSAYILAN_TUR_BIRIMI = { siparis: "hazirlik", sikayet: "yonetim", iade: "yonetim" };
/** Yeni profil: çekirdek 5 talep türü ve standart alanlarla hazır gelir; esnaf yalnız kendine özgü kısmı girer. */
function yeniProfil(ad, sektor) {
  const ids = new Set(Store.db.profiller.map((p) => p.id));
  let id = slug(ad, "-").replace(/_/g, "-") || "profil";
  for (let i = 2; ids.has(id); i++) id = slug(ad, "-") + "-" + i;
  return {
    id,
    ad,
    sektor: sektor || "",
    tanitim: "",
    ton: "samimi",
    imza: ad,
    calismaSaatleri: "",
    katalog: [],
    talepTurleri: kopya(CEKIRDEK_TURLER).map((t) => ({ ...t, birim: VARSAYILAN_TUR_BIRIMI[t.kod] || null })),
    birimler: kopya(VARSAYILAN_BIRIMLER),
    sss: [],
    kurallar: [],
    toplanacakBilgiler: [
      { alan: "urun", etiket: "Ürün / hizmet", turler: ["siparis"], zorunlu: true },
      { alan: "adet", etiket: "Adet", turler: ["siparis"], zorunlu: false },
      { alan: "tarih", etiket: "Tarih", turler: ["siparis"], zorunlu: true },
      { alan: "saat", etiket: "Saat", turler: ["siparis"], zorunlu: false },
    ],
  };
}
/** Cevaplardan öğrenilmiş kaydın etiketi (sözleşme §3): "Öğrenildi · T-000123"; tıklanınca talep açılır. */
function ogrenildiHTML(x) {
  if (!x || !x.kaynak) return "";
  const t = talepById(x.kaynak);
  const ipucu = `Cevaplardan öğrenildi${x.ogrenildi ? ", " + fmtZaman(x.ogrenildi, { tarihli: true }) : ""}${t ? ". Talebi açmak için tıklayın." : ""}`;
  return t
    ? `<button type="button" class="ogr-etiket" data-ogr-talep="${esc(x.kaynak)}" title="${esc(ipucu)}">${icon("sparkles", 11)}${esc(ogrenildiEtiketi(x.kaynak))}</button>`
    : `<span class="ogr-etiket" title="${esc(ipucu)}">${icon("sparkles", 11)}${esc(ogrenildiEtiketi(x.kaynak))}</span>`;
}
const profilKaydet = debounce((p, ne) => Store.touch("profil-guncellendi", `${p.id}: ${ne}`), 900);

Pages.profil = function (el) {
  const p = aktifProfil();
  const turSecenek = (secili, kod) => `<label class="chip-check"><input type="checkbox" value="${esc(kod)}" ${secili.includes(kod) ? "checked" : ""}><span>${esc(turAdi(p, kod))}</span></label>`;
  if (!p) {
    el.innerHTML = `<div class="empty">${icon("store", 28)}<p>Henüz işletme profili yok.</p><button class="btn btn-primary" id="pr-yeni">${icon("plus", 15)}Yeni Profil</button></div>`;
    $("#pr-yeni").addEventListener("click", profilYeniDialog);
    return;
  }
  const cekirdek = new Set(CEKIRDEK_TURLER.map((t) => t.kod));
  el.innerHTML = `
    <div class="profil-head panel">
      <div class="ph-left">
        <span class="avatar biz lg">${esc(initials(p.ad))}</span>
        <div><h2>${esc(p.ad)}</h2><small>${esc(p.sektor || "Sektör girilmedi")} · kimlik: <code>${esc(p.id)}</code> · ${(p.katalog || []).length} ürün · ${(p.talepTurleri || []).length} talep türü · ${profilBirimleri(p).length} birim · ${(p.toplanacakBilgiler || []).length} bilgi alanı${ogrenilenSayisi(p) ? ` · ${ogrenilenSayisi(p)} öğrenilen kayıt` : ""}</small></div>
      </div>
      <div class="ph-actions">
        <button class="btn btn-primary" id="pr-yeni">${icon("plus", 15)}Yeni Profil</button>
        <button class="btn" id="pr-kopya">${icon("copy", 15)}Kopyala</button>
        <button class="btn" id="pr-disa" title="Profili JSON dosyası olarak indir">${icon("download", 15)}Dışa Aktar</button>
        <label class="btn" tabindex="0" title="JSON dosyasından profil yükle">${icon("upload", 15)}İçe Aktar<input type="file" id="pr-ice" accept=".json,application/json" hidden></label>
        <button class="btn btn-danger" id="pr-sil">${icon("trash", 15)}Sil</button>
      </div>
    </div>
    <div class="profil-grid">
      <section class="panel" data-bolum="temel">
        <div class="panel-head"><h2>1. Temel bilgiler</h2></div>
        <div class="form-grid">
          <label class="field"><span>İşletme adı</span><input data-p="ad" value="${esc(p.ad)}"></label>
          <label class="field"><span>Sektör</span><input data-p="sektor" value="${esc(p.sektor || "")}" placeholder="Örn. Kuaför"></label>
          <label class="field span2"><span>Tanıtım (asistan işletmeyi böyle tanır)</span><textarea data-p="tanitim" rows="2" placeholder="Kısa tanıtım, konum, uzmanlık">${esc(p.tanitim || "")}</textarea></label>
          <label class="field"><span>Konuşma tonu</span><input data-p="ton" list="ton-list" value="${esc(p.ton || "")}"><datalist id="ton-list">${TON_SECENEKLERI.map((t) => `<option value="${t}">`).join("")}</datalist></label>
          <label class="field"><span>İmza (cevabın sonu)</span><input data-p="imza" value="${esc(p.imza || "")}"></label>
          <label class="field span2"><span>Çalışma saatleri</span><input data-p="calismaSaatleri" value="${esc(p.calismaSaatleri || "")}" placeholder="Örn. Salı–Pazar 09:00–20:00"></label>
          <div class="span2 ogrenme-ayar"><label class="switch"><input type="checkbox" id="pr-ogrenme" ${p.ogrenme !== false ? "checked" : ""} aria-describedby="pr-ogrenme-acik"><span></span></label><div><label for="pr-ogrenme"><b>Cevaplardan öğren</b></label><small class="muted" id="pr-ogrenme-acik">Yanıtı ayrıca onaylayarak SSS’ye ekleyebilirsiniz. Tek bir fiyat varsa önerilen ürün ve fiyatı da onaydan önce görürsünüz.</small></div></div>
        </div>
      </section>
      <section class="panel" data-bolum="katalog">
        <div class="panel-head"><h2>4. Ürün ve hizmet kataloğu</h2><button class="btn btn-sm" data-ekle="katalog">${icon("plus", 14)}Ekle</button></div>
        <table class="tbl edit-tbl"><thead><tr><th>Ad</th><th>Fiyat</th><th>Seçenekler</th><th>Açıklama</th><th></th></tr></thead><tbody>
        ${(p.katalog || []).map((k, i) => `<tr data-i="${i}" class="${k.kaynak ? "ogrenilen" : ""}"><td><input data-k="ad" value="${esc(k.ad || "")}" placeholder="Ürün adı">${ogrenildiHTML(k)}</td><td><input data-k="fiyat" value="${esc(k.fiyat || "")}"></td><td><input data-k="secenekler" value="${esc(k.secenekler || "")}"></td><td><input data-k="aciklama" value="${esc(k.aciklama || "")}"></td><td><button class="iconbtn" data-sil="katalog" data-i="${i}" aria-label="Sil">${icon("trash", 15)}</button></td></tr>`).join("") || `<tr><td colspan="5" class="muted">Katalog boş. "Ekle" ile ürün veya hizmet girin.</td></tr>`}
        </tbody></table>
      </section>
      <section class="panel" data-bolum="birimler">
        <div class="panel-head"><h2>2. Birimler</h2><button class="btn btn-sm" data-ekle="birimler">${icon("plus", 14)}Birim Ekle</button></div>
        <p class="hint">${icon("info", 13)} Yanıtlanan talebin işi bu birimlere aktarılır ve <b>Görevler</b>'de izlenir (ör. mutfak, paketleme, kasa; küçük işletmede "Ben").</p>
        ${Array.isArray(p.birimler) && p.birimler.length ? "" : `<div class="callout">${icon("info", 16)}<span>Birim tanımlı değil; tüm işler <b>Genel</b> birimine aktarılır.</span></div>`}
        <table class="tbl edit-tbl birim-tbl"><thead><tr><th>Ad</th><th>Kod</th><th>Açıklama</th><th title="Açık görev">Açık iş</th><th></th></tr></thead><tbody>
        ${(p.birimler || []).map((b, i) => `<tr data-i="${i}"><td><input data-k="ad" value="${esc(b.ad || "")}" placeholder="Örn. Mutfak"></td><td><code>${esc(b.kod)}</code></td><td><input data-k="aciklama" value="${esc(b.aciklama || "")}" placeholder="Ne iş yapar?"></td><td class="num">${profilGorevleri(p.id).filter((g) => g.birim === b.kod && gorevAcik(g)).length}</td><td><button class="iconbtn" data-birim-sil="${i}" aria-label="Sil">${icon("trash", 15)}</button></td></tr>`).join("")}
        </tbody></table>
      </section>
      <section class="panel" data-bolum="turler">
        <div class="panel-head"><h2>3. Talep türleri</h2><button class="btn btn-sm" data-ekle="turler">${icon("plus", 14)}Tür Ekle</button></div>
        <p class="hint">${icon("info", 13)} İlk beş tür çekirdektir ve her profilde bulunur; işletmeye özgü türleri ekleyin (ör. randevu). <b>Varsayılan birim</b>: cevap gönderilince işin aktarılacağı birim (boş: aktarım gerekmez).</p>
        <table class="tbl edit-tbl"><thead><tr><th>Ad</th><th>Kod</th><th>Açıklama</th><th>Varsayılan birim</th><th></th></tr></thead><tbody>
        ${(p.talepTurleri || []).map((t, i) => `<tr data-i="${i}" class="${cekirdek.has(t.kod) ? "locked" : ""}"><td><input data-k="ad" value="${esc(t.ad)}" ${cekirdek.has(t.kod) ? "" : 'placeholder="Örn. Randevu"'}></td><td><code>${esc(t.kod)}</code></td><td><input data-k="aciklama" value="${esc(t.aciklama || "")}"></td><td><select data-k="birim" aria-label="Varsayılan birim"><option value="">— Aktarım gerekmez</option>${profilBirimleri(p).map((b) => `<option value="${esc(b.kod)}" ${t.birim === b.kod ? "selected" : ""}>${esc(b.ad || b.kod)}</option>`).join("")}</select></td><td>${cekirdek.has(t.kod) ? `<span class="muted" title="Çekirdek tür">${icon("shield", 15)}</span>` : `<button class="iconbtn" data-sil="turler" data-i="${i}" aria-label="Sil">${icon("trash", 15)}</button>`}</td></tr>`).join("")}
        </tbody></table>
      </section>
      <section class="panel" data-bolum="bilgiler">
        <div class="panel-head"><h2>5. Toplanacak bilgiler</h2><button class="btn btn-sm" data-ekle="bilgiler">${icon("plus", 14)}Alan Ekle</button></div>
        <p class="hint">${icon("info", 13)} Asistan bu alanları mesajdan çıkarır. <b>Zorunlu</b> işaretli bilgi alınmadan talep birime aktarılamaz (ör. siparişte teslim tarihi ve saat); eksikse asistan cevapta müşteriden ister. <code>urun</code>, <code>adet</code>, <code>tarih</code>, <code>saat</code> standart alanlardır; miktar, teslim tarihi gibi aynı bilgiler için ayrı alan açmayın, standart satırı kullanın (etiketini değiştirebilirsiniz). "Hangi türlerde" boşsa alan tüm türler içindir.</p>
        <table class="tbl edit-tbl bilgi-tbl"><thead><tr><th>Etiket</th><th>Alan</th><th>Hangi türlerde</th><th title="Alınmadan talep birime aktarılamaz">Zorunlu (aktarım için)</th><th></th></tr></thead><tbody>
        ${(p.toplanacakBilgiler || []).map((b, i) => `<tr data-i="${i}"><td><input data-k="etiket" value="${esc(b.etiket || "")}" placeholder="Örn. Hizmet"></td><td><code>${esc(b.alan)}</code>${STANDART_ALANLAR.some((a) => a.alan === b.alan) ? ` <span class="muted std-etiket" title="Standart alan: her profilde bulunur, silinemez">standart</span>` : ""}</td><td><div class="chips" data-turler>${(p.talepTurleri || []).map((t) => turSecenek(b.turler || [], t.kod)).join("")}</div></td><td><label class="switch"><input type="checkbox" data-k="zorunlu" ${b.zorunlu ? "checked" : ""}><span></span></label></td><td>${STANDART_ALANLAR.some((a) => a.alan === b.alan) ? "" : `<button class="iconbtn" data-sil="bilgiler" data-i="${i}" aria-label="Sil">${icon("trash", 15)}</button>`}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">Alan yok.</td></tr>`}
        </tbody></table>
      </section>
      <section class="panel" data-bolum="sss">
        <div class="panel-head"><h2>6. Sık sorulan sorular</h2><button class="btn btn-sm" data-ekle="sss">${icon("plus", 14)}Ekle</button></div>
        <div class="qa-list">${(p.sss || []).map((s, i) => `<div class="qa ${s.kaynak ? "ogrenilen" : ""}" data-i="${i}"><input data-k="soru" value="${esc(s.soru || "")}" placeholder="Soru"><textarea data-k="cevap" rows="2" placeholder="Cevap">${esc(s.cevap || "")}</textarea>${s.kaynak ? `<div class="qa-alt">${ogrenildiHTML(s)}</div>` : ""}<button class="iconbtn" data-sil="sss" data-i="${i}" aria-label="Sil">${icon("trash", 15)}</button></div>`).join("") || `<p class="muted">SSS yok.</p>`}</div>
      </section>
      <section class="panel" data-bolum="kurallar">
        <div class="panel-head"><h2>7. Kurallar</h2><button class="btn btn-sm" data-ekle="kurallar">${icon("plus", 14)}Ekle</button></div>
        <div class="rule-list">${(p.kurallar || []).map((k, i) => `<div class="rule" data-i="${i}"><span class="rule-no">${i + 1}</span><input data-k="kural" value="${esc(k)}" placeholder="Örn. Randevular en az 1 gün önceden alınır."><button class="iconbtn" data-sil="kurallar" data-i="${i}" aria-label="Sil">${icon("trash", 15)}</button></div>`).join("") || `<p class="muted">Kural yok.</p>`}</div>
      </section>
      <section class="panel" data-bolum="bildirimler">
        <div class="panel-head"><h2>8. Müşteri bildirimleri</h2><button class="btn btn-sm" data-bildirim-varsayilan>${icon("refresh", 14)}Varsayılan Metinler</button></div>
        <p class="hint">${icon("info", 13)} Görevler panosunda iş <b>Yapılıyor</b>'a geçince ve talebin son işi <b>bitince</b> müşteriye önerilecek mesaj. Boş bırakılan aşamada mesaj önerilmez. Mesaj yalnız onayınızla gider; imza otomatik eklenir. Yer tutucular: <code>{ad}</code> müşteriye hitap (ör. Ayşe Hanım; bilinmiyorsa "Değerli müşterimiz"), <code>{urun}</code> ürün (ve adet), <code>{zaman}</code> teslim / randevu tarihi ve saati, <code>{isletme}</code> işletme adı. Köşeli parantezdeki bölüm, içindeki bilgi yoksa çıkarılır: <code>[Teslim zamanı: {zaman}.]</code></p>
        <table class="tbl edit-tbl bildirim-tbl"><thead><tr><th>Tür</th><th>${BILDIRIM_ASAMA_AD.basladi} (Yapılıyor)</th><th>${BILDIRIM_ASAMA_AD.tamamlandi} (Tamamlandı)</th></tr></thead><tbody>
        ${(p.talepTurleri || []).map((t, i) => `<tr data-i="${i}"><td><b>${esc(t.ad || t.kod)}</b>${t.birim ? `<small class="muted">${esc(birimAdi(p, t.birim))}</small>` : `<small class="muted">Aktarım gerekmez</small>`}</td>${["basladi", "tamamlandi"].map((a) => `<td><textarea data-asama="${a}" rows="2" placeholder="Boş: mesaj önerilmez">${esc(bildirimSablonu(p, t.kod, a))}</textarea></td>`).join("")}</tr>`).join("")}
        </tbody></table>
      </section>
    </div>`;

  // Müşteri bildirimleri: tür başına şablon (sözleşme §2 talepTurleri[].bildirim)
  $$("[data-bolum=bildirimler] tbody tr[data-i]", el).forEach((tr) => {
    const t = p.talepTurleri[+tr.dataset.i];
    $$("textarea[data-asama]", tr).forEach((ta) =>
      ta.addEventListener("input", () => {
        t.bildirim = { basladi: bildirimSablonu(p, t.kod, "basladi"), tamamlandi: bildirimSablonu(p, t.kod, "tamamlandi"), [ta.dataset.asama]: ta.value };
        profilKaydet(p, "bildirimler");
      }),
    );
  });
  $("[data-bildirim-varsayilan]", el).addEventListener("click", async () => {
    if (!(await confirmDialog("Varsayılan metinler", "Tüm türlerin müşteri bildirim metinleri varsayılana dönecek.", { okLabel: "Varsayılana Dön" }))) return;
    for (const t of p.talepTurleri || []) t.bildirim = undefined;
    Store.touch("profil-guncellendi", `${p.id}: bildirimler varsayılana döndü`);
    const ps = $("#page").scrollTop;
    renderPage();
    $("#page").scrollTop = ps;
  });

  // Cevaplardan öğrenme (varsayılan açık; alan yoksa açık sayılır)
  $("#pr-ogrenme", el).addEventListener("change", (e) => {
    p.ogrenme = e.target.checked;
    Store.touch("profil-guncellendi", `${p.id}: cevaplardan öğrenme ${p.ogrenme ? "açık" : "kapalı"}`);
  });
  $$("[data-ogr-talep]", el).forEach((b) => b.addEventListener("click", () => goTab("talepler", b.dataset.ogrTalep)));
  // Temel alanlar
  $$("[data-p]", el).forEach((inp) =>
    inp.addEventListener("input", () => {
      p[inp.dataset.p] = inp.value;
      profilKaydet(p, inp.dataset.p);
      if (inp.dataset.p === "ad") {
        $(".profil-head h2", el).textContent = inp.value;
        const opt = $(`#tb-profil option[value="${CSS.escape(p.id)}"]`);
        if (opt) opt.textContent = inp.value;
      }
    }),
  );
  const bolum = (ad) => $(`[data-bolum="${ad}"]`, el);
  // Katalog
  $$("tbody tr[data-i] input", bolum("katalog")).forEach((inp) =>
    inp.addEventListener("input", () => {
      p.katalog[+inp.closest("tr").dataset.i][inp.dataset.k] = inp.value;
      profilKaydet(p, "katalog");
    }),
  );
  // Talep türleri: yeni türün kodu adından türetilir (ad değiştikçe, çekirdek dışı ve henüz kullanılmamışsa)
  $$("tbody tr[data-i] input", bolum("turler")).forEach((inp) =>
    inp.addEventListener("input", () => {
      const t = p.talepTurleri[+inp.closest("tr").dataset.i];
      t[inp.dataset.k] = inp.value;
      if (inp.dataset.k === "ad" && !cekirdek.has(t.kod) && t._yeni) {
        const eski = t.kod;
        t.kod = benzersizKod(p.talepTurleri.filter((x) => x !== t).map((x) => x.kod), slug(inp.value));
        for (const b of p.toplanacakBilgiler || []) b.turler = (b.turler || []).map((k) => (k === eski ? t.kod : k));
        $("code", inp.closest("tr")).textContent = t.kod;
      }
      // "Toplanacak bilgiler" tablosundaki tür seçimleri yeni ad/kodla güncellenir (sayfa yeniden çizilmeden)
      if (inp.dataset.k === "ad") {
        const i = +inp.closest("tr").dataset.i;
        $$(`[data-bolum="bilgiler"] [data-turler]`, el).forEach((kutu) => {
          const c = kutu.querySelectorAll("input")[i];
          if (!c) return;
          c.value = t.kod;
          c.nextElementSibling.textContent = t.ad || t.kod;
        });
      }
      profilKaydet(p, "talepTurleri");
    }),
  );
  $$("tbody tr[data-i] select[data-k=birim]", bolum("turler")).forEach((sel) =>
    sel.addEventListener("change", () => {
      p.talepTurleri[+sel.closest("tr").dataset.i].birim = sel.value || null;
      profilKaydet(p, "talepTurleri.birim");
    }),
  );
  // Birimler: yeni birimin kodu adından türetilir; ad değişince türlerin birim seçimindeki adı da güncellenir
  $$("tbody tr[data-i] input", bolum("birimler")).forEach((inp) => {
    inp.addEventListener("input", () => {
      const b = p.birimler[+inp.closest("tr").dataset.i];
      b[inp.dataset.k] = inp.value;
      if (inp.dataset.k === "ad") {
        if (b._yeni) {
          const eski = b.kod;
          b.kod = benzersizKod(p.birimler.filter((x) => x !== b).map((x) => x.kod), slug(inp.value));
          for (const t of p.talepTurleri || []) if (t.birim === eski) t.birim = b.kod;
          $("code", inp.closest("tr")).textContent = b.kod;
          $$(`[data-bolum="turler"] option[value="${CSS.escape(eski)}"]`, el).forEach((o) => (o.value = b.kod));
        }
        $$(`[data-bolum="turler"] option[value="${CSS.escape(b.kod)}"]`, el).forEach((o) => (o.textContent = inp.value || b.kod));
      }
      profilKaydet(p, "birimler");
    });
  });
  $$("[data-birim-sil]", el).forEach((btn) =>
    btn.addEventListener("click", async () => {
      const b = p.birimler[+btn.dataset.birimSil];
      if (!b) return;
      const gs = profilGorevleri(p.id).filter((g) => g.birim === b.kod);
      const acik = gs.filter(gorevAcik).length;
      if (acik) return alertDialog("Birim silinemez", `<b>${esc(b.ad || b.kod)}</b> biriminde ${acik} açık görev var. Önce görevleri tamamlayın ya da başka birime aktarın.`);
      if (gs.length && !(await confirmDialog("Birimi sil", `<b>${esc(b.ad || b.kod)}</b> biriminin ${gs.length} kapanmış görevi var. Görev kayıtları kalır; bu birimi varsayılan seçen türler "aktarım gerekmez" olur.`, { okLabel: "Sil", danger: true }))) return;
      p.birimler.splice(p.birimler.indexOf(b), 1);
      for (const t of p.talepTurleri || []) if (t.birim === b.kod) t.birim = null;
      Store.touch("profil-guncellendi", `${p.id}: birim silindi ${b.kod}`);
      const ps = $("#page").scrollTop;
      renderPage();
      $("#page").scrollTop = ps;
    }),
  );
  // Toplanacak bilgiler
  $$("tbody tr[data-i]", bolum("bilgiler")).forEach((tr) => {
    const b = p.toplanacakBilgiler[+tr.dataset.i];
    $("input[data-k=etiket]", tr).addEventListener("input", (e) => {
      b.etiket = e.target.value;
      if (b._yeni) {
        b.alan = benzersizKod(p.toplanacakBilgiler.filter((x) => x !== b).map((x) => x.alan), slug(e.target.value));
        $("code", tr).textContent = b.alan;
      }
      profilKaydet(p, "toplanacakBilgiler");
    });
    // Yeni alan standart bir bilgiyle aynıysa (ör. "Miktar" = Adet) ayrı alan açılmaz: standart satıra birleşir
    $("input[data-k=etiket]", tr).addEventListener("change", (e) => {
      const k = b._yeni ? standartKarsilik(slug(e.target.value)) : null;
      const hedef = k && p.toplanacakBilgiler.find((x) => x !== b && x.alan === k);
      if (!hedef || !p.toplanacakBilgiler.includes(b)) return; // satır zaten birleşmişse (ikinci change olayı) bir şey yapma
      hedef.turler = turlerBirlesimi(hedef.turler, b.turler);
      hedef.zorunlu = hedef.zorunlu || !!b.zorunlu;
      p.toplanacakBilgiler.splice(p.toplanacakBilgiler.indexOf(b), 1);
      Store.touch("profil-guncellendi", `${p.id}: "${e.target.value}" standart ${k} alanına birleşti`);
      toast(`"${e.target.value}" bilgisi standart "${hedef.etiket}" alanıyla aynı; ayrı alan açılmadı. Zorunlu ve tür seçimini "${hedef.etiket}" satırında yapın.`, "info", 8000);
      const ps = $("#page").scrollTop;
      renderPage();
      $("#page").scrollTop = ps;
    });
    $("input[data-k=zorunlu]", tr).addEventListener("change", (e) => {
      b.zorunlu = e.target.checked;
      profilKaydet(p, "toplanacakBilgiler");
    });
    $$("[data-turler] input", tr).forEach((c) =>
      c.addEventListener("change", () => {
        b.turler = $$("[data-turler] input:checked", tr).map((x) => x.value);
        profilKaydet(p, "toplanacakBilgiler");
      }),
    );
  });
  // SSS ve kurallar
  $$("[data-bolum=sss] .qa [data-k]", el).forEach((inp) =>
    inp.addEventListener("input", () => {
      p.sss[+inp.closest(".qa").dataset.i][inp.dataset.k] = inp.value;
      profilKaydet(p, "sss");
    }),
  );
  $$("[data-bolum=kurallar] .rule input", el).forEach((inp) =>
    inp.addEventListener("input", () => {
      p.kurallar[+inp.closest(".rule").dataset.i] = inp.value;
      profilKaydet(p, "kurallar");
    }),
  );
  // Ekle / sil
  const ekle = {
    katalog: () => (p.katalog ||= []).push({ ad: "", fiyat: "", aciklama: "", secenekler: "" }),
    turler: () => p.talepTurleri.push({ kod: benzersizKod(p.talepTurleri.map((t) => t.kod), "yeni_tur"), ad: "", aciklama: "", _yeni: true }),
    bilgiler: () => (p.toplanacakBilgiler ||= []).push({ alan: benzersizKod((p.toplanacakBilgiler || []).map((b) => b.alan), "yeni_alan"), etiket: "", turler: [], zorunlu: false, _yeni: true }),
    sss: () => (p.sss ||= []).push({ soru: "", cevap: "" }),
    kurallar: () => (p.kurallar ||= []).push(""),
    birimler: () => {
      // Birimi olmayan (eski) profilde örtük "Genel" birimi korunur ki eski görevler birimsiz kalmasın
      if (!Array.isArray(p.birimler) || !p.birimler.length) p.birimler = [kopya(GENEL_BIRIM)];
      p.birimler.push({ kod: benzersizKod(p.birimler.map((b) => b.kod), "yeni_birim"), ad: "", aciklama: "", _yeni: true });
    },
  };
  const dizi = { katalog: "katalog", turler: "talepTurleri", bilgiler: "toplanacakBilgiler", sss: "sss", kurallar: "kurallar", birimler: "birimler" };
  $$("[data-ekle]", el).forEach((b) =>
    b.addEventListener("click", () => {
      ekle[b.dataset.ekle]();
      Store.touch("profil-guncellendi", `${p.id}: ${dizi[b.dataset.ekle]} eklendi`);
      const y = window.scrollY, ps = $("#page").scrollTop;
      renderPage();
      $("#page").scrollTop = ps;
      window.scrollTo(0, y);
      const satirlar = $$(`[data-bolum="${b.dataset.ekle}"] [data-i]`);
      $("input, textarea", satirlar.at(-1))?.focus();
    }),
  );
  $$("[data-sil]", el).forEach((b) =>
    b.addEventListener("click", () => {
      const arr = p[dizi[b.dataset.sil]];
      const [silinen] = arr.splice(+b.dataset.i, 1);
      if (b.dataset.sil === "turler" && silinen) for (const x of p.toplanacakBilgiler || []) x.turler = (x.turler || []).filter((k) => k !== silinen.kod);
      Store.touch("profil-guncellendi", `${p.id}: ${dizi[b.dataset.sil]} silindi`);
      const ps = $("#page").scrollTop;
      renderPage();
      $("#page").scrollTop = ps;
    }),
  );
  $("#pr-yeni").addEventListener("click", profilYeniDialog);
  $("#pr-disa").addEventListener("click", () => {
    indir(`profil-${p.id}.json`, JSON.stringify(p, (k, v) => (k.startsWith("_") ? undefined : v), 2));
    addLog("profil-disa-aktarildi", p.id);
    Store.touch();
  });
  $("#pr-ice").addEventListener("change", async (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (f) await profilIceAktar(await f.text(), f.name);
  });
  $("#pr-kopya").addEventListener("click", async () => {
    const ad = await promptDialog("Profili kopyala", "Yeni profilin adı", { value: p.ad + " (kopya)", okLabel: "Kopyala" });
    if (!ad) return;
    const k = Object.assign(kopya(p), { ad, id: yeniProfil(ad).id, imza: ad });
    Store.db.profiller.push(k);
    Store.db.ayarlar.aktifProfil = k.id;
    Store.touch("profil-kopyalandi", `${p.id} → ${k.id}`);
    Store.emit("profil");
  });
  $("#pr-sil").addEventListener("click", async () => {
    const n = Store.db.talepler.filter((t) => t.profilId === p.id).length;
    if (!(await confirmDialog("Profili sil", `<b>${esc(p.ad)}</b> profili${n ? ` ve ona ait ${n} talep, görevleri, müşteri ve mesajlar` : ""} silinecek. Silmeden önce otomatik yedek alınır.`, { okLabel: "Sil", danger: true }))) return;
    await Store.backup("profil-silme-oncesi").catch(() => {});
    const db = Store.db;
    db.profiller = db.profiller.filter((x) => x.id !== p.id);
    for (const k of ["musteriler", "mesajlar", "talepler", "gorevler"]) db[k] = db[k].filter((x) => x.profilId !== p.id);
    db.ayarlar.aktifProfil = db.profiller[0]?.id || null;
    Store.touch("profil-silindi", p.id);
    Store.emit("profil");
  });
};
/** JSON metninden profil yükler (sözleşme §2). Aynı kimlikli profil varsa üzerine yazmak ya da kopya olarak eklemek sorulur. */
async function profilIceAktar(metin, kaynak) {
  let o;
  try {
    o = JSON.parse(metin);
  } catch {
    return alertDialog("İçe aktarılamadı", "Dosya okunamadı (bozuk JSON).");
  }
  if (!o || typeof o !== "object" || !o.ad || !Array.isArray(o.talepTurleri)) return alertDialog("İçe aktarılamadı", "Dosya bir işletme profili değil (ad ve talepTurleri gerekli).");
  const p = Object.assign(yeniProfil(o.ad, o.sektor), o);
  for (const k of ["katalog", "sss", "kurallar", "toplanacakBilgiler"]) if (!Array.isArray(p[k])) p[k] = [];
  // Birimler dosyadan gelir; dosyada yoksa (eski profil) "Genel" birimi kabul edilir (sözleşme §2)
  if (!Array.isArray(o.birimler)) delete p.birimler;
  // Çekirdek 5 tür her profilde bulunur
  for (const c of CEKIRDEK_TURLER) if (!p.talepTurleri.some((t) => t.kod === c.kod)) p.talepTurleri.push(kopya(c));
  p.id = slug(p.id || p.ad, "-").replace(/_/g, "-");
  profilAlanlariniDuzenle(p); // eş anlamlı alanlar (ör. miktar) standart alana birleşir
  const mevcut = profilById(p.id);
  if (mevcut) {
    const secim = await openModal({
      title: "Profil zaten var",
      subtitle: `${p.id} kimlikli profil mevcut: ${mevcut.ad}`,
      size: "sm",
      body: `<p class="confirm-text">Mevcut profilin üzerine yazılsın mı, yoksa kopya olarak mı eklensin? Üzerine yazmadan önce otomatik yedek alınır.</p>`,
      actions: [
        { label: "Vazgeç", value: null },
        { label: "Kopya Ekle", value: "kopya" },
        { label: "Üzerine Yaz", cls: "btn-danger", value: "yaz" },
      ],
    });
    if (!secim) return;
    if (secim === "yaz") {
      await Store.backup("profil-ice-aktarma-oncesi").catch(() => {});
      Store.db.profiller[Store.db.profiller.indexOf(mevcut)] = p;
    } else {
      p.id = yeniProfil(p.ad).id;
      Store.db.profiller.push(p);
    }
  } else Store.db.profiller.push(p);
  Store.db.ayarlar.aktifProfil = p.id;
  Store.touch("profil-ice-aktarildi", `${p.id} (${kaynak})`);
  Store.emit("profil");
  toast(`${p.ad} profili içe aktarıldı.`, "ok");
}
/** Profilde cevaplardan öğrenilmiş katalog ve SSS kaydı sayısı. */
const ogrenilenSayisi = (p) => [...(p.katalog || []), ...(p.sss || [])].filter((x) => x && x.kaynak).length;
function benzersizKod(mevcut, taban) {
  const s = new Set(mevcut);
  let k = taban || "alan";
  for (let i = 2; s.has(k); i++) k = taban + "_" + i;
  return k;
}
async function profilYeniDialog() {
  const r = await openModal({
    title: "Yeni işletme profili",
    subtitle: "Çekirdek talep türleri (sipariş, soru, şikayet, iade, diğer), birimler (hazırlık, teslimat, yönetim) ve temel alanlar hazır gelir.",
    size: "sm",
    body: `<label class="field"><span>İşletme adı</span><input id="np-ad" placeholder="Örn. Makas Kuaför"></label>
           <label class="field"><span>Sektör</span><input id="np-sektor" placeholder="Örn. Kuaför"></label>`,
    actions: [
      { label: "Vazgeç", value: null },
      {
        label: "Oluştur",
        cls: "btn-primary",
        handler: (m, close) => {
          const ad = $("#np-ad", m).value.trim();
          if (!ad) {
            $("#np-ad", m).focus();
            return false;
          }
          close({ ad, sektor: $("#np-sektor", m).value.trim() });
          return false;
        },
      },
    ],
  });
  if (!r) return;
  const p = yeniProfil(r.ad, r.sektor);
  Store.db.profiller.push(p);
  Store.db.ayarlar.aktifProfil = p.id;
  Store.touch("profil-olusturuldu", p.id);
  if (UI.tab !== "profil") goTab("profil");
  Store.emit("profil");
  toast(`${p.ad} profili oluşturuldu. Katalog, kurallar ve talep türlerini girin.`, "ok");
}
