"use strict";
/* Gelen Talepler (aksiyon özeti, türe göre gruplanmış liste) ve Talep Detayı (sohbet geçmişi, düzenlenebilir
   bilgiler, eksik bilgi uyarısı, cevap önerisi, Onayla ve Gönder, iş takibi / birime aktarım, müşteriye haber ver).
   Demo Görünümü aynı parçaları kompakt kullanır. */

function talepFiltre() {
  return (UI.pageState.talepFiltre ||= { tur: "hepsi", durum: "acik", ara: "" });
}
/** Durum filtresi: "acik" (yeni, yanıtlandı, işlemde), "aktarim" (aktarım bekleyen), "hepsi" ya da tek durum. */
function durumFiltresi(t, d) {
  if (d === "hepsi") return true;
  if (d === "acik") return t.durum !== "tamamlandi";
  if (d === "aktarim") return aktarimBekliyor(t);
  return t.durum === d;
}
function filtreliTalepler(profil, f) {
  const q = fold(f.ara);
  return profilTalepleri(profil.id).filter((t) => {
    if (f.tur !== "hepsi" && (t.tur || "_yok") !== f.tur) return false;
    if (!durumFiltresi(t, f.durum)) return false;
    if (q) {
      const m = musteriById(t.musteriId);
      const hay = fold([m?.ad, t.ozet, t.id, ...talepMesajlari(t).map((x) => x.metin)].join(" "));
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}
function talepSatiri(t, profil, { kompakt = false, secili = null } = {}) {
  const m = musteriById(t.musteriId);
  const ilk = talepMesajlari(t).filter((x) => x.yon === "gelen").at(-1);
  const eksik = (t.eksikBilgiler || []).map((a) => alanEtiketi(profil, a));
  const ozet = t.ozet || ilk?.metin || "";
  const go = talepGorevOzeti(t);
  const bilgiBek = bilgiBekliyor(t);
  const notlar = [
    eksik.length && !bilgiBek ? `<span class="eksik-uyari">${icon("alert", 13)}Eksik: ${esc(eksik.join(", "))}</span>` : "",
    go ? `<span class="gorev-durum ton-${go.zaman || go.gorev.durum}" title="Görev durumu">${icon("clipboard", 13)}${esc(go.birim)} · ${esc(go.durum)}${go.zaman === "gecikti" ? " · Gecikti" : go.zaman === "bugun" ? " · Bugün" : ""}</span>` : "",
    bilgiBek
      ? `<span class="eksik-uyari" title="Bu bilgiler alınmadan iş birime aktarılamaz">${icon("alert", 13)}Bilgi bekleniyor · ${esc(aktarimEksikleri(t).map((a) => alanEtiketi(profil, a)).join(", "))}</span>`
      : aktarimBekliyor(t) ? `<span class="aktarim-uyari">${icon("forward", 13)}Aktarım bekliyor · ${esc(birimAdi(profil, turBirimi(profil, t.tur)))}</span>` : "",
  ].filter(Boolean);
  return `<tr class="talep-row aci-${esc(t.aciliyet || "orta")} ${secili === t.id ? "selected" : ""}" data-talep="${esc(t.id)}" tabindex="0">
    <td class="c-aci"><span class="aci-dot" title="Aciliyet: ${esc(ACILIYET_AD[t.aciliyet] || "—")}"></span></td>
    <td class="c-mus"><div class="mus-cell">${avatar(m, 28)}<span><b>${esc(m?.ad || "?")}</b>${kompakt ? "" : `<small>${esc(t.id)}</small>`}</span></div></td>
    <td class="c-tur">${t.tur ? badge(turAdi(profil, t.tur), "neutral") : `<span class="muted">—</span>`}</td>
    <td class="c-ozet"><span class="ozet">${esc(ozet)}</span>${notlar.length ? `<span class="satir-notlar">${notlar.join("")}</span>` : ""}</td>
    <td class="c-durum">${durumRozeti(t)}</td>
    <td class="c-zaman">${esc(fmtZaman(t.guncelleme))}</td>
  </tr>`;
}
/** Talep tablosu (gövde); onAc(talepId) satır tıklanınca. */
function talepTablosu(liste, profil, opts = {}) {
  if (!liste.length) return `<div class="empty small">${icon("inbox", 24)}<p>Bu filtrede talep yok.</p></div>`;
  return `<table class="tbl talep-tbl ${opts.kompakt ? "kompakt" : ""}">
    <thead><tr><th class="c-aci" aria-label="Aciliyet"></th><th>Müşteri</th><th>Tür</th><th>Özet</th><th>Durum</th><th>Zaman</th></tr></thead>
    <tbody>${liste.map((t) => talepSatiri(t, profil, opts)).join("")}</tbody></table>`;
}
function talepSatirOlaylari(host, onAc) {
  $$("tr[data-talep]", host).forEach((tr) => {
    tr.addEventListener("click", () => onAc(tr.dataset.talep));
    tr.addEventListener("keydown", (e) => e.key === "Enter" && onAc(tr.dataset.talep));
  });
}

Pages.talepler = function (el) {
  const profil = aktifProfil();
  if (!profil) return (el.innerHTML = `<div class="empty">${icon("store", 28)}<p>Önce bir işletme profili oluşturun.</p></div>`);
  if (UI.param) return talepDetayCiz(el, UI.param, { onGeri: () => goTab("talepler") });
  const f = talepFiltre();
  const tum = profilTalepleri(profil.id).filter((t) => durumFiltresi(t, f.durum));
  const oz = aksiyonOzeti(profil.id);
  const turler = [...(profil.talepTurleri || [])];
  const sayac = (kod) => tum.filter((t) => (t.tur || "_yok") === kod).length;
  const yok = sayac("_yok");
  const islenmemis = islenmemisMesajlar(profil.id);
  el.innerHTML = `
    ${aksiyonSeridi(oz, f)}
    <div class="talep-layout">
      <aside class="panel tur-groups">
        <div class="panel-head"><h2>Talep türleri</h2></div>
        <button class="grp ${f.tur === "hepsi" ? "on" : ""}" data-tur="hepsi">${icon("list", 15)}<span>Tümü</span>${badge(String(tum.length), "neutral", "count")}</button>
        ${turler.map((t) => `<button class="grp ${f.tur === t.kod ? "on" : ""}" data-tur="${esc(t.kod)}"><span class="grp-dot"></span><span>${esc(t.ad)}</span>${badge(String(sayac(t.kod)), sayac(t.kod) ? "info" : "neutral", "count")}</button>`).join("")}
        ${yok ? `<button class="grp ${f.tur === "_yok" ? "on" : ""}" data-tur="_yok"><span class="grp-dot warn"></span><span>Sınıflandırılmamış</span>${badge(String(yok), "warning", "count")}</button>` : ""}
        <div class="legend"><h3>Aciliyet</h3><span><i class="aci-dot l-yuksek"></i>Yüksek</span><span><i class="aci-dot l-orta"></i>Orta</span><span><i class="aci-dot l-dusuk"></i>Düşük</span></div>
      </aside>
      <section class="panel talep-main">
        ${islenmemis.length ? `<div class="callout tone-warning">${icon("chat", 16)}<span><b>${islenmemis.length} gelen mesaj henüz işlenmedi</b> (${esc([...new Set(islenmemis.map((m) => musteriById(m.musteriId)?.ad || "?"))].join(", "))}). İşlenince talebe dönüşür.</span><button class="btn btn-sm btn-primary" id="islenmemis-isle">${icon("sparkles", 14)}Şimdi İşle</button></div>` : ""}
        <div class="toolbar">
          <div class="seg" role="group" aria-label="Durum">${[["acik", "Açık"], ["yeni", "Yeni"], ["yanitlandi", "Yanıtlandı"], ["islemde", "İşlemde"], ["tamamlandi", "Tamamlandı"], ["hepsi", "Tümü"]].map(([k, a]) => `<button data-durum="${k}" class="${f.durum === k ? "on" : ""}">${a}</button>`).join("")}</div>
          <label class="search">${icon("search", 14)}<input type="search" id="talep-ara" placeholder="Müşteri, özet veya mesajda ara" value="${esc(f.ara)}"></label>
        </div>
        <div id="talep-tablo"></div>
      </section>
    </div>`;
  const tabloCiz = () => {
    const host = $("#talep-tablo");
    host.innerHTML = talepTablosu(filtreliTalepler(profil, f), profil);
    talepSatirOlaylari(host, (id) => goTab("talepler", id));
  };
  tabloCiz();
  $$("[data-tur]", el).forEach((b) => b.addEventListener("click", () => ((f.tur = b.dataset.tur), renderPage())));
  $$("[data-durum]", el).forEach((b) => b.addEventListener("click", () => ((f.durum = b.dataset.durum), renderPage())));
  $$("[data-aksiyon]", el).forEach((b) =>
    b.addEventListener("click", () => {
      const a = b.dataset.aksiyon;
      if (a === "yanit" || a === "aktarim") {
        const d = a === "yanit" ? "yeni" : "aktarim";
        f.durum = f.durum === d ? "acik" : d;
        f.tur = "hepsi";
        return renderPage();
      }
      // Birimlerde açık iş → Görevler (tümü); Geciken → Görevler (yalnız gecikenler)
      Object.assign(gorevFiltre(), { birim: "hepsi", zaman: a === "geciken" ? "gecikti" : "hepsi", ara: "" });
      goTab("gorevler");
    }),
  );
  $("#islenmemis-isle")?.addEventListener("click", () => {
    if (!AI.anahtar) toast("API anahtarı girilmedi: talepler oluşur ama analiz edilemez (Admin > Yapay zeka sağlayıcısı).", "warn", 6000);
    islenmemisleriIsle(profil.id);
    renderPage();
  });
  $("#talep-ara").addEventListener("input", debounce((e) => ((f.ara = e.target.value), tabloCiz()), 200));
};
Pages.talepler.guncelle = function (id) {
  if (UI.param) {
    if (!id || id === UI.param) talepDetayCiz($("#page"), UI.param, { onGeri: () => goTab("talepler") });
    return;
  }
  const ara = $("#talep-ara");
  const odak = document.activeElement === ara;
  renderPage();
  if (odak) $("#talep-ara")?.focus();
};

/* ---------- Talep Detayı ---------- */
function bilgiAlaniHTML(profil, t, a) {
  const v = t.bilgiler?.[a.alan];
  const eksik = (t.eksikBilgiler || []).includes(a.alan);
  const tip = a.alan === "tarih" ? "date" : a.alan === "saat" ? "time" : sayisalAlan(a.alan) ? "number" : "text";
  const ilgili = !a.turler.length || a.turler.includes(t.tur);
  return `<label class="kv ${eksik ? "eksik" : ""} ${ilgili ? "" : "ilgisiz"}">
    <span>${esc(a.etiket)}${a.zorunlu && ilgili ? `<i class="req" title="Bu tür için zorunlu: alınmadan birime aktarılamaz">*</i>` : ""}</span>
    <input type="${tip}" data-alan="${esc(a.alan)}" value="${esc(v ?? "")}" placeholder="${eksik ? "Eksik" : "—"}" ${tip === "number" ? `min="${a.alan === "adet" ? 1 : 0}" step="1"` : ""}>
  </label>`;
}
/** Talep detayını host içine çizer. kompakt: Demo Görünümü'nün sağ paneli. */
function talepDetayCiz(host, talepId, { onGeri, kompakt = false } = {}) {
  const t = talepById(talepId);
  if (!t) {
    host.innerHTML = `<div class="empty">${icon("inbox", 28)}<p>Talep bulunamadı: ${esc(talepId)}</p><button class="btn" data-geri>${icon("chevronLeft", 15)}Listeye dön</button></div>`;
    $("[data-geri]", host)?.addEventListener("click", onGeri);
    return;
  }
  const profil = profilById(t.profilId);
  const m = musteriById(t.musteriId);
  const calisiyor = AI.calisan.has(t.id);
  const taslaklar = (UI.pageState.cevapTaslak ||= {});
  const taslak = taslaklar[t.id] ?? t.cevapOnerisi ?? "";
  const tumMesajlar = musteriMesajlari(t.musteriId);
  const buTalep = new Set(t.mesajIdleri || []);
  const eksik = (t.eksikBilgiler || []).map((a) => alanEtiketi(profil, a));
  const ai = t.ai || {};
  host.innerHTML = `
    <div class="detay ${kompakt ? "kompakt" : ""}">
      <div class="detay-head">
        <button class="btn btn-sm" data-geri>${icon("chevronLeft", 15)}${kompakt ? "Liste" : "Gelen Talepler"}</button>
        <div class="dh-title">${avatar(m, 34)}<div><b>${esc(m?.ad || "?")}</b><small>${esc(t.id)} · ${esc(fmtZaman(t.olusturma, { tarihli: true }))}</small></div></div>
        <div class="dh-badges">${t.tur ? badge(turAdi(profil, t.tur), "info") : ""}${badge("Aciliyet: " + (ACILIYET_AD[t.aciliyet] || "—"), ACILIYET_TON[t.aciliyet])}${durumRozeti(t)}</div>
      </div>
      ${ai.hata && !calisiyor ? `<div class="callout tone-danger">${icon("alert", 16)}<span><b>İşlenemedi:</b> ${esc(ai.hata)}</span><button class="btn btn-sm" data-yeniden>${icon("refresh", 14)}Yeniden Dene</button></div>` : ""}
      <div class="detay-grid">
        ${kompakt ? "" : `<section class="panel detay-sohbet">
          <div class="panel-head"><h2>Sohbet geçmişi</h2><span class="muted">${tumMesajlar.length} mesaj</span></div>
          <div class="thread">${tumMesajlar.map((x) => `<div class="tmsg ${x.yon} ${buTalep.has(x.id) ? "bu" : "diger"}"><div class="tm-text">${esc(x.metin)}</div><div class="tm-meta">${x.tur === "bildirim" ? `${icon("bell", 11)} Bildirim · ` : ""}${x.yon === "giden" ? "İşletme" : esc(m?.ad || "Müşteri")} · ${esc(fmtZaman(x.zaman, { tarihli: true }))}${buTalep.has(x.id) ? "" : ` · ${esc(x.talepId || "")}`}</div></div>`).join("")}</div>
        </section>`}
        <section class="panel detay-sag">
          ${calisiyor ? `<div class="analiz-bant"><span class="mini-spin"></span>Asistan mesajı analiz ediyor…</div>` : ""}
          <div class="panel-head"><h2>Çıkarılan bilgiler</h2>${ai.sureMs ? `<span class="muted ai-meta" title="Model · süre · girdi/çıktı token">${icon("sparkles", 13)}${esc(ai.model)} · ${fmtNum(ai.sureMs / 1000, 1)} sn · ${fmtNum(ai.girdiToken)}/${fmtNum(ai.ciktiToken)} token</span>` : ai.model === "ornek-veri" ? `<span class="muted ai-meta">Örnek veri</span>` : ""}</div>
          ${ai.yedekModel && ai.sureMs ? `<div class="yedek-not muted" title="${esc(ai.yedekNedeni || "")}">${icon("info", 13)}<span>Yedek model kullanıldı: <b>${esc(ai.model)}</b> (${esc(ai.istenenModel || "seçili model")} yoğundu)</span></div>` : ""}
          <label class="kv kv-hitap" title="Asistanın cevapta kullandığı hitap. Düzeltirseniz müşteriye kaydedilir ve sonraki cevaplarda kullanılır."><span>Hitap${m?.hitapElle ? ` <small class="muted">· sizin düzeltmeniz</small>` : ""}</span><input data-hitap value="${esc(musteriHitabi(t) || "")}" placeholder="Örn. Ayşe Hanım"></label>
          <div class="kv-grid">
            <label class="kv"><span>Talep türü</span><select data-alan="tur">${(profil.talepTurleri || []).map((x) => `<option value="${esc(x.kod)}" ${x.kod === t.tur ? "selected" : ""}>${esc(x.ad)}</option>`).join("")}${t.tur ? "" : `<option selected value="">—</option>`}</select></label>
            <label class="kv"><span>Aciliyet</span><select data-alan="aciliyet">${ACILIYETLER.map((x) => `<option value="${x}" ${x === t.aciliyet ? "selected" : ""}>${ACILIYET_AD[x]}</option>`).join("")}</select></label>
            ${profilAlanlari(profil).map((a) => bilgiAlaniHTML(profil, t, a)).join("")}
          </div>
          ${eksik.length ? `<div class="callout tone-warning">${icon("alert", 16)}<span><b>Eksik bilgi:</b> ${esc(eksik.join(", "))}. Cevap önerisinde müşteriden istenir.</span></div>` : t.tur ? `<div class="callout tone-success">${icon("checkCircle", 16)}<span>Bu tür için gerekli bilgiler tamam.</span></div>` : ""}
          <div class="panel-head"><h2>Cevap önerisi</h2>${t.gonderilenCevap ? `<span class="muted">Son gönderilen cevap kayıtlı</span>` : ""}</div>
          ${!calisiyor && ogrenmeBekliyor(t) ? `<div class="callout ogrenme-not" data-ogrenme-not>${icon("sparkles", 16)}<label><input type="checkbox" data-ogren-onay> <b>Profilde yok:</b> ${esc(t.ai.bilinmeyen_konu)}. Yanıtı SSS’ye kaydet<span data-fiyat-onay></span></label></div>` : ""}
          <textarea class="cevap" data-cevap rows="${kompakt ? 5 : 6}" placeholder="${calisiyor ? "Öneri hazırlanıyor…" : "Cevap yazın"}">${esc(taslak)}</textarea>
          <div class="detay-actions">
            <button class="btn btn-primary" data-onayla ${calisiyor ? "disabled" : ""}>${icon("send", 15)}Onayla ve Gönder</button>
            <button class="btn" data-tamam ${t.durum === "tamamlandi" ? "disabled" : ""}>${icon("check", 15)}Tamamlandı</button>
            <button class="btn btn-quiet" data-analiz ${calisiyor ? "disabled" : ""}>${icon("refresh", 15)}Yeniden Analiz Et</button>
          </div>
          <p class="hint">${icon("info", 13)} Asistan müşteriye kendi başına cevap göndermez; cevap yalnız onayınızla gider.</p>
          ${isTakibiHTML(t, profil)}
        </section>
      </div>
    </div>`;
  // Demo Görünümü'nde sohbet geçmişi soldaki telefonda görünür; kompakt detayda tekrarlanmaz
  const th = $(".thread", host);
  if (th) th.scrollTop = th.scrollHeight;
  $("[data-geri]", host).addEventListener("click", onGeri);
  const ta = $("[data-cevap]", host);
  const onay = $("[data-ogren-onay]", host);
  function fiyatGoster() {
    if (!onay) return;
    onay.checked = false;
    const urun = t.bilgiler?.urun;
    const fiyat = fiyatBul(ta.value);
    const yazilabilir = urun && (!katalogdaVar(profil, urun) || profil.katalog.some((k) => k.kaynak === t.id && fold(k.ad) === fold(urun)));
    $("[data-fiyat-onay]", host).textContent = fiyat && yazilabilir ? " ve " + urun + " fiyatını " + fiyat + " olarak kataloğa işle." : ". Katalog değişmez.";
  }
  fiyatGoster();
  ta.addEventListener("input", () => {
    taslaklar[t.id] = ta.value;
    fiyatGoster();
  });
  $("[data-hitap]", host).addEventListener("change", (e) => {
    const r = talepHitapGuncelle(t.id, e.target.value);
    // Esnafın taslağındaki eski hitap da düzelir
    if (r && taslaklar[t.id] !== undefined) taslaklar[t.id] = hitapliCevap(hitapDegistir(taslaklar[t.id], r.eski, r.yeni), r.yeni);
    talepDetayCiz(host, talepId, { onGeri, kompakt });
    if (r?.yeni) toast(`Hitap "${r.yeni}" olarak kaydedildi; sonraki cevaplarda kullanılacak.`, "ok", 4000);
  });
  $$("[data-alan]", host).forEach((inp) =>
    inp.addEventListener("change", () => {
      if (talepBilgiGuncelle(t.id, inp.dataset.alan, inp.value) === false)
        toast("Adet pozitif bir tam sayı olmalı. Önceki değer korundu.", "warn");
      talepDetayCiz(host, talepId, { onGeri, kompakt });
    }),
  );
  $("[data-onayla]", host).addEventListener("click", () => {
    const metin = ta.value.trim();
    if (!metin) return toast("Gönderilecek cevap boş.", "warn");
    if (!talepOnayla(t.id, metin, !!onay?.checked)) return;
    delete taslaklar[t.id];
    toast("Cevap müşteriye gönderildi.", "ok");
    // Türün varsayılan birimi varsa ve iş henüz aktarılmadıysa aktarım diyaloğu kendiliğinden açılır;
    // zorunlu bilgi eksikse (ör. saat) açılmaz: talep "Bilgi bekleniyor" olarak izlenir
    const g = talepById(t.id);
    if (bilgiBekliyor(g)) toast(`${aktarimEksikleri(g).map((a) => alanEtiketi(profil, a)).join(", ")} alınmadan iş ${birimAdi(profil, turBirimi(profil, g.tur))} birimine aktarılamaz. Talep "Bilgi bekleniyor" olarak izleniyor.`, "info", 7000);
    else if (aktarimBekliyor(g)) aktarimDialog(g.id, { otomatik: true });
  });
  $("[data-tamam]", host).addEventListener("click", async () => {
    const acik = talepGorevleri(t.id).filter(gorevAcik).length;
    if (acik && !(await confirmDialog("Talebi tamamla", `Bu talebin ${acik} açık görevi var. Talep tamamlanınca bu görevler de tamamlandı sayılır.`, { okLabel: "Tamamla" }))) return;
    talepDurum(t.id, "tamamlandi");
  });
  $("[data-aktar]", host)?.addEventListener("click", () => aktarimDialog(t.id));
  $("[data-haber]", host)?.addEventListener("click", () => {
    ta.value = haberVerMetni(talepById(t.id));
    taslaklar[t.id] = ta.value;
    ta.focus();
    ta.scrollIntoView({ block: "center", behavior: "smooth" });
    toast("Bildirim metni cevaba yazıldı; düzenleyip Onayla ve Gönder'e basın.", "info");
  });
  $$("[data-gorev-git]", host).forEach((b) =>
    b.addEventListener("click", () => {
      const g = gorevById(b.dataset.gorevGit);
      Object.assign(gorevFiltre(), { birim: "hepsi", zaman: "hepsi", ara: "", vurgu: g?.id || null });
      goTab("gorevler");
    }),
  );
  const analiz = async () => {
    if (taslaklar[t.id] !== undefined && taslaklar[t.id] !== t.cevapOnerisi && !(await confirmDialog("Yeniden analiz", "Cevapta yaptığınız değişiklikler yeni öneriyle değişecek. Devam edilsin mi?", { okLabel: "Analiz Et" }))) return;
    delete taslaklar[t.id];
    talepAnalizEt(t.id);
  };
  $("[data-analiz]", host).addEventListener("click", analiz);
  $("[data-yeniden]", host)?.addEventListener("click", analiz);
}

/* ---------- Aksiyon özeti ve iş takibi ---------- */
function aksiyonSeridi(oz, f) {
  const kart = (id, sayi, etiket, alt, ic, ton, on) =>
    `<button type="button" class="aks-kart ${sayi ? "ton-" + ton : "bos"} ${on ? "on" : ""}" data-aksiyon="${id}" aria-pressed="${on}"><span class="aks-ic">${icon(ic, 18)}</span><span class="aks-metin"><span class="aks-ust"><b>${sayi}</b><span>${esc(etiket)}</span></span><small>${esc(alt)}</small></span></button>`;
  return `<div class="aksiyon-serit" role="group" aria-label="Aksiyon özeti">
    ${kart("yanit", oz.yanitBekleyen, "Yanıt bekleyen", "Yeni talepler, esnafın yanıtı gerekiyor", "inbox", "info", f.durum === "yeni")}
    ${kart("aktarim", oz.aktarimBekleyen, "Aktarım bekleyen", oz.bilgiBekleyen ? `${oz.bilgiBekleyen} tanesi müşteriden bilgi bekliyor` : "Yanıtlandı, birime iletilmedi", "forward", "warning", f.durum === "aktarim")}
    ${kart("acik", oz.acikIs, "Birimlerde açık iş", `${oz.bekliyor} bekliyor · ${oz.yapiliyor} yapılıyor`, "clipboard", "accent", false)}
    ${kart("geciken", oz.geciken, "Geciken", oz.bugun ? `${oz.bugun} iş bugün teslim` : "Son tarihi geçmiş iş", "clock", "danger", false)}
  </div>`;
}
/** Görevin son tarih rozeti: "Gecikti" kırmızı, "Bugün" turuncu, ileri tarih nötr. */
function sonTarihRozeti(g) {
  if (!g.sonTarih) return "";
  const zd = gorevZamanDurumu(g);
  const ne = (zd === "bugun" ? "Bugün" : fmtTarih(g.sonTarih)) + (g.sonSaat ? " " + g.sonSaat : "");
  if (zd === "gecikti") return `<span class="ui-badge" data-tone="danger" title="Son tarih geçti">${icon("clock", 12)}Gecikti · ${esc(ne)}</span>`;
  if (zd === "bugun") return `<span class="ui-badge" data-tone="warning" title="Son tarih bugün">${icon("clock", 12)}${esc(ne)}</span>`;
  return `<span class="ui-badge" data-tone="neutral" title="Son tarih">${icon("calendar", 12)}${esc(ne)}</span>`;
}
function isTakibiHTML(t, profil) {
  const gs = talepGorevleri(t.id);
  const varsayilan = turBirimi(profil, t.tur);
  const onceki = (g) => (g.oncekiGorevId ? gorevById(g.oncekiGorevId) : null);
  const satir = (g) => `<div class="gorev-satir gd-${esc(g.durum)}" data-gorev="${esc(g.id)}">
      <span class="onc-dot onc-${esc(g.oncelik)}" title="Öncelik: ${esc(ONCELIK_AD[g.oncelik] || "—")}"></span>
      <div class="gs-ana"><b>${esc(g.baslik)}</b>
        <small>${icon("users", 12)}${esc(birimAdi(profil, g.birim))}${onceki(g) ? ` · ${icon("forward", 12)}${esc(birimAdi(profil, onceki(g).birim))} → ${esc(birimAdi(profil, g.birim))}` : ""}${g.gecmis?.filter((h) => h.islem === "not").length ? ` · ${icon("note", 12)}${g.gecmis.filter((h) => h.islem === "not").length} not` : ""}</small></div>
      <span class="gs-rozet">${gorevAcik(g) ? sonTarihRozeti(g) : ""}${badge(GOREV_DURUM_AD[g.durum], GOREV_DURUM_TON[g.durum], "status")}</span>
      <button class="btn btn-sm btn-quiet" data-gorev-git="${esc(g.id)}" title="Görevler ekranında aç">${icon("arrowRight", 14)}</button>
    </div>`;
  const tamam = t.durum === "tamamlandi";
  const aktif = gs.filter((g) => g.durum !== "iptal").length > 0;
  const eksikAd = aktarimEksikleri(t).map((a) => alanEtiketi(profil, a)).join(", ");
  // Birime aktarım yalnız cevap gönderildikten sonra (sözleşme §3): ayrı bir "Birime Aktar" butonu yok; aktarım
  // Onayla ve Gönder'den sonra kendiliğinden önerilir, "Şimdi değil" denirse aşağıdaki uyarıdan yapılır.
  let uyari = "";
  if (!aktif && aktarimEngeli(t) === "cevap" && !gorevlerBittiYanitBekliyor(t))
    uyari = varsayilan ? `<div class="callout tone-info" data-once-cevap>${icon("info", 16)}<span>Önce müşteriye cevap verin. Cevap gönderilince iş <b>${esc(birimAdi(profil, varsayilan))}</b> birimine aktarılır.${eksikAd ? ` Aktarım için gerekli: <b>${esc(eksikAd)}</b>.` : ""}</span></div>` : "";
  else if (bilgiBekliyor(t))
    uyari = `<div class="callout tone-warning" data-bilgi-bekliyor>${icon("alert", 16)}<span><b>Bilgi bekleniyor: ${esc(eksikAd)}.</b> Bu bilgiler alınmadan iş <b>${esc(birimAdi(profil, varsayilan))}</b> birimine aktarılamaz. Müşteri yanıtlayınca ya da bilgiyi Bilgiler bölümüne girince aktarabilirsiniz.</span></div>`;
  else if (aktarimBekliyor(t))
    uyari = `<div class="callout tone-warning" data-aktarim-bekliyor>${icon("forward", 16)}<span><b>Aktarım bekliyor.</b> Cevap gönderildi ama iş henüz <b>${esc(birimAdi(profil, varsayilan))}</b> birimine aktarılmadı.</span><button class="btn btn-sm btn-primary" data-aktar>${icon("forward", 14)}Birime Aktar</button></div>`;
  // Varsayılan birimi olmayan tür (ör. soru): cevaptan sonra gerekirse yine de aktarılabilir
  const istegeBagli = !aktif && !varsayilan && !aktarimEngeli(t) ? ` <button class="btn btn-sm btn-quiet" data-aktar>${icon("forward", 14)}Yine de birime aktar</button>` : "";
  return `<div class="is-takibi" data-is-takibi>
    <div class="panel-head"><h2>${icon("clipboard", 16)}İş takibi</h2></div>
    ${uyari}
    ${gorevlerBittiYanitBekliyor(t) ? `<div class="callout tone-warning" data-yanit-bekliyor>${icon("alert", 16)}<span><b>Görevler bitti; müşterinin yanıt bekleyen mesajı var.</b> Cevap gönderilince talep tamamlanır.</span></div>` : ""}
    ${tamam ? `<div class="callout tone-success" data-haber-oneri>${icon("bell", 16)}<span>${haberBekliyor(t) ? "<b>Talep tamamlandı.</b> Müşteriye haber vermek ister misiniz?" : "<b>Talep tamamlandı.</b>"}</span><button class="btn btn-sm" data-haber>${icon("send", 14)}Müşteriye Haber Ver</button></div>` : ""}
    ${gs.length ? `<div class="gorev-liste">${gs.map(satir).join("")}</div>` : `<p class="muted is-bos">Bu talepten açılmış görev yok. ${varsayilan ? `Bu türün varsayılan birimi: <b>${esc(birimAdi(profil, varsayilan))}</b>.` : "Bu tür için varsayılan birim tanımlı değil (aktarım gerekmez)."}${istegeBagli}</p>`}
  </div>`;
}
/** Birime aktarım diyaloğu: birim (varsayılan seçili), başlık, açıklama, son tarih, saat, öncelik önceden dolu.
    otomatik: "Onayla ve Gönder" sonrası açıldı; "Şimdi değil" denirse talep "Aktarım bekliyor" kalır. */
async function aktarimDialog(talepId, { otomatik = false } = {}) {
  const t = talepById(talepId);
  if (!t) return null;
  const p = profilById(t.profilId);
  // Cevap gönderilmeden ve zorunlu bilgiler (ör. tarih, saat) alınmadan talepten birime aktarılamaz
  const engel = aktarimEngeli(t);
  if (engel === "cevap") {
    toast("Önce müşteriye cevap verin; iş, cevap gönderildikten sonra birime aktarılır.", "warn", 6000);
    return null;
  }
  if (engel === "bilgi") {
    toast(`${aktarimEksikleri(t).map((a) => alanEtiketi(p, a)).join(", ")} alınmadan iş birime aktarılamaz.`, "warn", 6000);
    return null;
  }
  const o = gorevOneri(t);
  const varsayilan = turBirimi(p, t.tur);
  const r = await openModal({
    title: "Birime aktar",
    subtitle: otomatik ? "Cevap gönderildi. İşi ilgili birime aktarın; görev Görevler ekranında izlenir." : `${musteriById(t.musteriId)?.ad || "?"} · ${t.id} · ${turAdi(p, t.tur)}`,
    size: "md",
    body: `<div class="aktarim-form">
      <label class="field"><span>Birim</span><select id="ak-birim">${profilBirimleri(p).map((b) => `<option value="${esc(b.kod)}" ${b.kod === o.birim ? "selected" : ""}>${esc(b.ad)}${b.kod === varsayilan ? " (varsayılan)" : ""}</option>`).join("")}</select></label>
      <label class="field"><span>Görev başlığı</span><input type="text" id="ak-baslik" value="${esc(o.baslik)}"></label>
      <label class="field"><span>Açıklama</span><textarea id="ak-aciklama" rows="3" placeholder="Birimin bilmesi gerekenler">${esc(o.aciklama)}</textarea></label>
      <div class="ak-satir">
        <label class="field"><span>Son tarih</span><input type="date" id="ak-tarih" value="${esc(o.sonTarih || "")}"></label>
        <label class="field"><span>Saat</span><input type="time" id="ak-saat" value="${esc(o.sonSaat || "")}"></label>
        <label class="field"><span>Öncelik</span><select id="ak-oncelik">${Object.entries(ONCELIK_AD).map(([k, a]) => `<option value="${k}" ${k === o.oncelik ? "selected" : ""}>${a}</option>`).join("")}</select></label>
      </div>
    </div>`,
    actions: [
      { label: otomatik ? "Şimdi değil" : "Vazgeç", value: null },
      {
        label: "Aktar",
        cls: "btn-primary",
        icon: "forward",
        handler: (m, close) => {
          const baslik = $("#ak-baslik", m).value.trim();
          if (!baslik) {
            $("#ak-baslik", m).focus();
            return false;
          }
          close({ birim: $("#ak-birim", m).value, baslik, aciklama: $("#ak-aciklama", m).value.trim(), sonTarih: $("#ak-tarih", m).value || null, sonSaat: $("#ak-saat", m).value || null, oncelik: $("#ak-oncelik", m).value });
          return false;
        },
      },
    ],
  });
  if (!r) {
    if (otomatik && aktarimBekliyor(talepById(talepId))) toast("Talep \"Aktarım bekliyor\" olarak işaretli kaldı; Gelen Talepler'de görünür.", "info", 5000);
    return null;
  }
  const g = gorevOlustur(talepId, r);
  if (!g) return toast("Aktarım koşulları değişti. Talebi yeniden kontrol edin.", "warn");
  if (g) toast(`${birimAdi(p, g.birim)} birimine aktarıldı.`, "ok", 6000, { eylem: { etiket: "Görevlere git", fn: () => goTab("gorevler") } });
  return g;
}
