"use strict";
/* Admin: yapay zeka sağlayıcısı (Gemini / Claude) ve anahtarları (anahtar.json), model ve efor ayarı,
   yedek al / geri yükle, örnek veriler, işlem günlüğü ve Test Ölçümü (gömülü etiketli test seti, sözleşme §5). */

const OLCUM = { calisiyor: false, iptal: false, satirlar: [], ilerleme: [0, 0], son: null, anlik: null, durum: "" };
const GEMINI_VERI_NOTU = "Ücretsiz katmanda gönderilen mesajlar Google tarafından ürün geliştirmede kullanılabilir; yalnız uydurma/anonim veri kullanın.";
/** Sağlayıcı değişince her sağlayıcının son seçilen modeli bu tarayıcıda hatırlanır. */
const modelHafiza = {
  al: (s) => {
    try {
      return localStorage.getItem(APP.kimlik + "-model-" + s) || "";
    } catch {
      return "";
    }
  },
  yaz: (s, m) => {
    try {
      localStorage.setItem(APP.kimlik + "-model-" + s, m || "");
    } catch {}
  },
};
/** Test Ölçümü'nde Gemini için dakikadaki istek sınırı (tarayıcıda hatırlanır). */
function geminiDakikaIstek() {
  try {
    const n = parseInt(localStorage.getItem(APP.kimlik + "-gemini-rpm"), 10);
    return n > 0 ? n : GEMINI.dakikaIstek;
  } catch {
    return GEMINI.dakikaIstek;
  }
}
const anahtarMaske = (k) => (k ? k.slice(0, 6) + "…" + k.slice(-4) : "");

Pages.admin = function (el) {
  const a = AI.ayarlar();
  const sag = a.saglayici;
  const testProfilleri = Store.db.profiller.filter((p) => GOMULU.testSeti?.[p.id]);
  const st = (UI.pageState.admin ||= { olcumProfil: aktifProfil()?.id, olcumLimit: 0 });
  if (!testProfilleri.some((p) => p.id === st.olcumProfil)) st.olcumProfil = testProfilleri[0]?.id || null;
  const anahtarBlok = (s) => {
    const k = AI.anahtarlar[s];
    const d = SAGLAYICILAR[s];
    return `<div class="key-blok ${s === sag ? "aktif" : ""}" data-sag="${s}">
      <div class="key-head"><b>${esc(d.ad)} API anahtarı</b>${k ? badge("Girildi", "success", "status") : badge("Girilmedi", s === sag ? "warning" : "neutral", "status")}${s === sag ? `<span class="muted">· kullanımda</span>` : ""}</div>
      <div class="key-row">
        <input type="password" id="key-${s}" autocomplete="off" spellcheck="false" placeholder="${k ? esc(anahtarMaske(k)) : d.anahtarYer}" aria-label="${esc(d.ad)} API anahtarı">
        <button class="iconbtn" data-goster="${s}" title="Göster / gizle" aria-label="Göster / gizle">${icon("eye", 16)}</button>
        <button class="btn ${s === sag ? "btn-primary" : ""}" data-kaydet="${s}">Kaydet</button>
        ${k ? `<button class="iconbtn" data-sil="${s}" title="Anahtarı sil" aria-label="Anahtarı sil">${icon("trash", 15)}</button>` : ""}
      </div>
      <small class="muted">Nereden alınır: ${esc(d.anahtarNereden)}</small>
    </div>`;
  };
  const modeller = AI.geminiModeller || [];
  const oneri = modeller.length ? geminiModelOner(modeller) : "";
  const modelAlani =
    sag === "gemini"
      ? `<label class="field span2"><span>Gemini modeli</span><select id="ai-model">
          <option value="" ${a.model ? "" : "selected"}>Otomatik: en yeni flash-lite (yoksa flash) model${oneri ? ` (${esc(oneri)})` : ""}</option>
          ${[...new Set([...(a.model && !modeller.some((m) => m.id === a.model) ? [a.model] : []), ...modeller.map((m) => m.id)])].map((id) => {
            const m = modeller.find((x) => x.id === id);
            return `<option value="${esc(id)}" ${id === a.model ? "selected" : ""}>${esc(id)}${m?.ad ? " — " + esc(m.ad) : ""}${id === oneri ? " (önerilen)" : ""}</option>`;
          }).join("")}
        </select></label>`
      : `<label class="field"><span>Claude modeli</span><input id="ai-model" list="model-list" value="${esc(a.model)}"><datalist id="model-list">${MODEL_SECENEKLERI.map((m) => `<option value="${m}">`).join("")}</datalist></label>
         <label class="field"><span>Efor (output_config.effort)</span><select id="ai-efor">${EFOR_SECENEKLERI.map((e) => `<option value="${e}" ${e === a.efor ? "selected" : ""}>${e}</option>`).join("")}</select></label>`;
  const aiNotu =
    sag === "gemini"
      ? `${modeller.length ? `${modeller.length} model listelendi.` : `Model listesi için <b>Bağlantıyı Test Et</b>'e basın; seçilmezse otomatik öneri kullanılır.`} Doğrudan REST (<code>generateContent</code>), yapılandırılmış JSON (<code>responseJsonSchema</code>). Seçili model yoğunsa (503), yanıt vermezse ya da bulunamazsa istek sıradaki modelle otomatik tekrarlanır (en çok ${GEMINI.enCokModel} model; önce flash-lite, sonra flash). Ücretsiz katmanda dakikalık ve günlük istek sınırı vardır; maliyet 0 $. Efor ayarı yalnız Claude'da.`
      : `Varsayılan <code>${AI_VARSAYILAN.model}</code>, efor <code>${AI_VARSAYILAN.efor}</code>. Yapılandırılmış JSON çıktı; ret durumunda sunucu tarafı yedek model (<code>${AI_VARSAYILAN.yedekBeta}</code>). Tahmini maliyet varsayımı: ${esc(fiyatMetni(a.model))}.`;
  el.innerHTML = `
    <div class="admin-grid">
      <section class="panel" id="adm-anahtar">
        <div class="panel-head"><h2>${icon("key", 16)} Yapay zeka sağlayıcısı</h2></div>
        <div class="sag-sec"><div class="seg" role="group" aria-label="Yapay zeka sağlayıcısı" id="sag-sec">${Object.entries(SAGLAYICILAR).map(([k, d]) => `<button data-sag-sec="${k}" class="${k === sag ? "on" : ""}">${esc(d.etiket)}</button>`).join("")}</div></div>
        ${sag === "gemini" ? `<div class="callout tone-warning" id="gemini-not">${icon("info", 16)}<span>${esc(GEMINI_VERI_NOTU)}</span></div>` : ""}
        ${anahtarBlok(sag)}${anahtarBlok(sag === "gemini" ? "anthropic" : "gemini")}
        <div class="key-row">
          <button class="btn" id="key-test">${icon("sparkles", 15)}Bağlantıyı Test Et</button>
          <span class="muted">${esc(SAGLAYICILAR[sag].ad)}</span>
        </div>
        <div id="key-sonuc"></div>
        <p class="hint">${icon("info", 13)} Anahtarlar HTML dosyasına gömülmez; bu klasördeki <code>${esc(CONFIG.anahtarDosya)}</code> dosyasında durur ve yedeklere girmez. Klasörü kimseyle paylaşmayın.</p>
      </section>
      <section class="panel" id="adm-ai">
        <div class="panel-head"><h2>${icon("sparkles", 16)} Yapay zeka ayarları</h2>${badge(SAGLAYICILAR[sag].etiket, sag === "gemini" ? "success" : "info")}</div>
        <div class="form-grid">${modelAlani}</div>
        <p class="hint">${icon("info", 13)} ${aiNotu}</p>
      </section>
      <section class="panel" id="adm-yedek">
        <div class="panel-head"><h2>${icon("database", 16)} Veritabanı ve yedek</h2></div>
        <dl class="facts">
          <dt>Klasör</dt><dd>${esc(Store.locationLabel())} <span class="muted">(${esc(CONFIG.varsayilanKlasor)})</span></dd>
          <dt>Oluşturma</dt><dd>${esc(fmtZaman(Store.db.olusturma, { tarihli: true }))}</dd>
          <dt>İçerik</dt><dd>${Store.db.profiller.length} profil · ${Store.db.musteriler.length} müşteri · ${Store.db.mesajlar.length} mesaj · ${Store.db.talepler.length} talep · ${Store.db.gorevler.length} görev · ${Store.db.olcumler.length} ölçüm</dd>
        </dl>
        <div class="btn-row">
          <button class="btn btn-primary" id="yedek-al">${icon("download", 15)}Şimdi Yedek Al</button>
          <button class="btn" id="db-indir">${icon("download", 15)}JSON İndir</button>
          <label class="btn" tabindex="0">${icon("upload", 15)}Dosyadan Geri Yükle<input type="file" id="dosya-yukle" accept=".json,application/json" hidden></label>
          <button class="btn btn-quiet" id="klasor-degis">${icon("folder", 15)}Klasörü Değiştir</button>
        </div>
        <div id="yedek-liste" class="yedek-liste"><span class="muted">Yedekler okunuyor…</span></div>
      </section>
      <section class="panel" id="adm-ornek">
        <div class="panel-head"><h2>${icon("refresh", 16)} Örnek veriler</h2></div>
        <p class="hint">Gömülü veri: ${(GOMULU.profiller || []).length} profil, ${(GOMULU.ornekKonusmalar?.talepler || []).length} örnek talep, ${(GOMULU.ornekKonusmalar?.gorevler || []).length} örnek görev, ${Object.values(GOMULU.testSeti || {}).reduce((t, x) => t + (x.ornekler || []).length, 0)} test örneği (kaynak: ${esc(Object.entries(GOMULU.kaynak || {}).map(([k, v]) => k + "=" + v).join(", "))}).</p>
        <div class="btn-row">
          <button class="btn" id="ornek-yukle">${icon("plus", 15)}Örnek Verileri Yükle</button>
          <button class="btn btn-danger" id="sifirla">${icon("trash", 15)}Sıfırla</button>
        </div>
      </section>
      <section class="panel span2" id="adm-olcum">
        <div class="panel-head"><h2>${icon("gauge", 16)} Test ölçümü</h2><span class="muted">Sınıflandırma ve bilgi çıkarma doğruluğu (VERI_SOZLESMESI §5)</span></div>
        ${testProfilleri.length ? `
        <div class="olcum-bar">
          <label class="field inline"><span>Profil</span><select id="olc-profil">${testProfilleri.map((p) => `<option value="${esc(p.id)}" ${p.id === st.olcumProfil ? "selected" : ""}>${esc(p.ad)} (${GOMULU.testSeti[p.id].ornekler.length} örnek)</option>`).join("")}</select></label>
          <label class="field inline"><span>Örnek sayısı</span><input type="number" id="olc-limit" min="0" value="${st.olcumLimit || ""}" placeholder="Tümü"></label>
          ${sag === "gemini" ? `<label class="field inline" title="Ücretsiz katman sınırına takılmamak için istekler arası bekleme"><span>Dakikada istek</span><input type="number" id="olc-rpm" min="1" max="120" value="${geminiDakikaIstek()}"></label>` : ""}
          <span class="muted olc-model">${esc(SAGLAYICILAR[sag].etiket)} · ${esc(a.model || "otomatik model")}${sag === "anthropic" ? " · efor " + esc(a.efor) : ""}</span>
          <button class="btn btn-primary" id="olc-basla" ${OLCUM.calisiyor ? "disabled" : ""}>${icon("play", 14)}Ölçümü Başlat</button>
          <button class="btn" id="olc-dur" ${OLCUM.calisiyor ? "" : "disabled"}>${icon("x", 14)}Durdur</button>
        </div>
        <div id="olc-durum" class="olc-durum muted"></div>
        <div id="olc-sonuc"></div>` : `<p class="muted">Gömülü test seti yok (veri/test-seti/*.json derlemede bulunamadı).</p>`}
        <h3 class="sub">Önceki ölçümler</h3>
        <div id="olc-gecmis"></div>
      </section>
      <section class="panel span2" id="adm-gunluk">
        <div class="panel-head"><h2>${icon("history", 16)} İşlem günlüğü</h2><span class="muted">son 100 kayıt</span></div>
        <div class="gunluk-wrap"><table class="tbl"><thead><tr><th>Zaman</th><th>İşlem</th><th>Ayrıntı</th></tr></thead><tbody>
        ${Store.db.gunluk.slice(-100).reverse().map((g) => `<tr><td class="nowrap">${esc(fmtZaman(g.zaman, { tarihli: true }))}</td><td><code>${esc(g.islem)}</code></td><td>${esc(g.detay)}</td></tr>`).join("")}
        </tbody></table></div>
      </section>
    </div>`;

  /* Sağlayıcı ve anahtarlar */
  $$("[data-sag-sec]", el).forEach((b) =>
    b.addEventListener("click", () => {
      const yeni = b.dataset.sagSec;
      const ay = Store.db.ayarlar;
      if (yeni === ay.saglayici) return;
      modelHafiza.yaz(ay.saglayici, ay.model);
      ay.saglayici = yeni;
      ay.model = modelHafiza.al(yeni) || (yeni === "anthropic" ? AI_VARSAYILAN.model : "");
      Store.touch("ayar-saglayici", `${yeni}${ay.model ? " · " + ay.model : ""}`);
      renderTopbar();
      renderPage();
    }),
  );
  $$("[data-goster]", el).forEach((b) =>
    b.addEventListener("click", () => {
      const i = $("#key-" + b.dataset.goster);
      i.type = i.type === "password" ? "text" : "password";
      if (!i.value && AI.anahtarlar[b.dataset.goster]) i.value = AI.anahtarlar[b.dataset.goster];
    }),
  );
  $$("[data-kaydet]", el).forEach((b) =>
    b.addEventListener("click", async () => {
      const s = b.dataset.kaydet;
      const d = SAGLAYICILAR[s];
      const k = $("#key-" + s).value.trim();
      if (!k) return toast("Anahtar boş.", "warn");
      if (!k.startsWith(d.anahtarOnek) && !(await confirmDialog("Anahtar biçimi", `${esc(d.ad)} API anahtarları genellikle <code>${esc(d.anahtarOnek)}</code> ile başlar. Yine de kaydedilsin mi?`, { okLabel: "Kaydet" }))) return;
      try {
        AI.anahtarlar = await Store.anahtarYaz(s, k);
        addLog("api-anahtari-kaydedildi", `${s} → anahtar.json`);
        Store.touch();
        toast(`${d.ad} API anahtarı kaydedildi.`, "ok");
        renderTopbar();
        renderPage();
      } catch (e) {
        toast("Anahtar yazılamadı: " + e.message, "err");
      }
    }),
  );
  $$("[data-sil]", el).forEach((b) =>
    b.addEventListener("click", async () => {
      const s = b.dataset.sil;
      if (!(await confirmDialog("Anahtarı sil", `${esc(SAGLAYICILAR[s].ad)} API anahtarı bu klasörden silinecek.`, { okLabel: "Sil", danger: true }))) return;
      AI.anahtarlar = await Store.anahtarYaz(s, "");
      addLog("api-anahtari-silindi", s);
      Store.touch();
      renderTopbar();
      renderPage();
    }),
  );
  $("#key-test").addEventListener("click", async () => {
    const out = $("#key-sonuc");
    const k = $("#key-" + sag).value.trim() || AI.anahtar;
    out.innerHTML = `<div class="callout">${icon("clock", 16)}<span>Bağlanılıyor…</span></div>`;
    const t0 = Date.now();
    try {
      const r = await istemciOlustur(sag, k).baglantiTest(AI.ayarlar());
      if (r.modeller) AI.geminiModeller = r.modeller;
      // Gemini: bağlantı (liste) ile modelin o an yanıt verip vermediği ayrı gösterilir
      const durum = r.modelDurumu || "ok";
      const oneriMetni = r.oneri && r.oneri !== r.model ? ` Önerilen model: <b>${esc(r.oneri)}</b>.` : "";
      out.innerHTML =
        durum === "ok"
          ? `<div class="callout tone-success">${icon("checkCircle", 16)}<span>Bağlantı başarılı (${Date.now() - t0} ms): ${esc(r.mesaj)}${oneriMetni}</span></div>`
          : `<div class="callout tone-warning">${icon("alert", 16)}<span><b>Bağlantı tamam, model şu an ${durum === "yogun" ? "yoğun (503)" : durum === "zaman" ? "yanıt vermiyor (zaman aşımı)" : durum === "yok" ? "bulunamadı (404)" : durum === "kota" ? "kota sınırında (429)" : "hata veriyor"}.</b> ${esc(r.mesaj)}</span></div>`;
      // Günlüğe test edilen (seçili) model yazılır; önerilen değil
      addLog("baglanti-testi", `${sag} ${durum === "ok" ? "başarılı" : "bağlantı tamam, model " + durum} ${r.model || ""}`.trim());
      if (r.modeller) {
        // Model listesi Yapay zeka ayarları'nda seçilebilir hale gelir; sonuç iletisi korunur
        const ileti = out.innerHTML;
        renderPage();
        $("#key-sonuc").innerHTML = ileti;
      }
    } catch (e) {
      const h = hataAcikla(e);
      out.innerHTML = `<div class="callout tone-danger">${icon("alert", 16)}<span>${esc(h.mesaj)}</span></div>`;
      addLog("baglanti-testi", `${sag} hata: ${h.kod}`);
    }
    Store.touch();
  });

  /* AI ayarları */
  $("#ai-model").addEventListener("change", (e) => {
    const v = e.target.value.trim();
    Store.db.ayarlar.model = v || (sag === "anthropic" ? AI_VARSAYILAN.model : "");
    modelHafiza.yaz(sag, Store.db.ayarlar.model);
    Store.touch("ayar-model", `${sag}: ${Store.db.ayarlar.model || "otomatik"}`);
    renderTopbar();
    renderPage();
  });
  $("#ai-efor")?.addEventListener("change", (e) => {
    Store.db.ayarlar.efor = e.target.value;
    Store.touch("ayar-efor", e.target.value);
    renderPage();
  });

  /* Yedek */
  yedekListesiCiz();
  $("#yedek-al").addEventListener("click", async () => {
    await Store.saveNow();
    try {
      const ad = await Store.backup("elle");
      addLog("yedek-alindi", ad);
      Store.touch();
      toast("Yedek alındı: " + ad, "ok");
      yedekListesiCiz();
    } catch (e) {
      toast("Yedek alınamadı: " + e.message, "err");
    }
  });
  $("#db-indir").addEventListener("click", () => indir(`veritabani-${ymd(new Date())}.json`, serializeDB(Store.db)));
  $("#dosya-yukle").addEventListener("change", async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    if (!(await confirmDialog("Geri yükle", `<b>${esc(f.name)}</b> dosyası mevcut verilerin yerine geçecek. Önce mevcut durumun yedeği alınır.`, { okLabel: "Geri Yükle", danger: true }))) return;
    try {
      await Store.geriYukle(await f.text(), f.name);
      toast("Geri yüklendi.", "ok");
      renderShell();
    } catch (err) {
      alertDialog("Geri yüklenemedi", esc(err.message));
    }
  });
  $("#klasor-degis").addEventListener("click", async () => {
    await Store.saveNow();
    await Store.forgetFolder();
    showFolderScreen();
  });

  /* Örnek veriler */
  $("#ornek-yukle").addEventListener("click", async () => {
    const db = Store.db;
    if (!(await confirmDialog("Örnek verileri yükle", "Önce yedek alınır. Kayıt kimlikleri çakışırsa mevcut veriler korunur ve yükleme durur.", { okLabel: "Yükle" }))) return;
    try {
      if (db !== Store.db || !(await Store.saveNow())) throw new Error("Kayıt yapılamadı");
      await Store.backup("ornek-yukleme-oncesi");
    } catch {
      return alertDialog("Yükleme durdu", "Güncel kayıt yedeklenemedi. Klasör iznini ve boş alanı kontrol edin.");
    }
    if (db !== Store.db || !ornekVeriEkle(db))
      return alertDialog("Örnekler yüklenmedi", "Mevcut kayıtlarla çakışma var veya klasör değişti. Kayıtlarınız korundu. Örnekler için boş bir klasör seçebilirsiniz.");
    Store.touch("ornek-veriler-yuklendi");
    if (await Store.saveNow()) toast("Örnek veriler yüklendi.", "ok");
    renderShell();
  });
  $("#sifirla").addEventListener("click", async () => {
    const db = Store.db;
    const secim = await openModal({
      title: "Veritabanını sıfırla",
      subtitle: "Önce otomatik yedek alınır. Ölçüm sonuçları ve işlem günlüğü korunur.",
      size: "sm",
      body: `<div class="choice-list">
        <label class="choice"><input type="radio" name="sf" value="ornek" checked><span><b>Örnek verilerle</b><small>Profiller gömülü haline döner, örnek konuşmalar yüklenir.</small></span></label>
        <label class="choice"><input type="radio" name="sf" value="bos"><span><b>Boş</b><small>Profiller gömülü haline döner; müşteri, mesaj ve talep silinir.</small></span></label></div>`,
      actions: [
        { label: "Vazgeç", value: null },
        { label: "Sıfırla", cls: "btn-danger", handler: (m, close) => (close($("input[name=sf]:checked", m).value), false) },
      ],
    });
    if (!secim) return;
    try {
      if (db !== Store.db || !(await Store.saveNow())) throw new Error("Kayıt yapılamadı");
      await Store.backup("sifirlama-oncesi");
    } catch {
      return alertDialog("Sıfırlama durdu", "Güncel kayıt yedeklenemedi. Klasör iznini ve boş alanı kontrol edin.");
    }
    if (db !== Store.db || Store.hasPending() || AI.calisan.size || OLCUM.calisiyor)
      return alertDialog("Sıfırlama durdu", "Devam eden işlem veya değişen kayıt var. İşlemler bittikten sonra yeniden deneyin.");
    const yeni = yeniDB(secim);
    yeni.olcumler = Store.db.olcumler;
    yeni.gunluk = Store.db.gunluk;
    yeni.ayarlar.saglayici = Store.db.ayarlar.saglayici;
    yeni.ayarlar.model = Store.db.ayarlar.model;
    yeni.ayarlar.efor = Store.db.ayarlar.efor;
    Store.db = yeni;
    UI.pageState = {};
    Store.touch("veritabani-sifirlandi", secim);
    if (await Store.saveNow()) toast("Veritabanı sıfırlandı.", "ok");
    renderShell();
  });

  /* Test ölçümü */
  if (testProfilleri.length) {
    $("#olc-profil").addEventListener("change", (e) => (st.olcumProfil = e.target.value));
    $("#olc-limit").addEventListener("change", (e) => (st.olcumLimit = Math.max(0, parseInt(e.target.value, 10) || 0)));
    $("#olc-rpm")?.addEventListener("change", (e) => {
      const n = Math.min(120, Math.max(1, parseInt(e.target.value, 10) || GEMINI.dakikaIstek));
      e.target.value = n;
      try {
        localStorage.setItem(APP.kimlik + "-gemini-rpm", String(n));
      } catch {}
    });
    $("#olc-basla").addEventListener("click", () => olcumBaslat(st));
    $("#olc-dur").addEventListener("click", () => {
      OLCUM.iptal = true;
      $("#olc-dur").disabled = true;
    });
    olcumSonucCiz();
    olcumDurumCiz();
  }
  olcumGecmisCiz();
};
function fiyatMetni(model) {
  const f = FIYAT_USD_MTOK[model];
  return f ? `girdi ${f.girdi} $, çıktı ${f.cikti} $, önbellek okuma ${f.onbellekOku} $ / 1M token` : "bu model için fiyat tanımlı değil";
}
async function yedekListesiCiz() {
  const host = $("#yedek-liste");
  if (!host) return;
  let liste = [];
  try {
    liste = await Store.yedekler();
  } catch (e) {
    host.innerHTML = `<span class="muted">Yedek klasörü okunamadı: ${esc(e.message)}</span>`;
    return;
  }
  host.innerHTML = liste.length
    ? `<table class="tbl"><thead><tr><th>Yedek</th><th>Boyut</th><th></th></tr></thead><tbody>${liste.slice(0, 12).map((y) => `<tr><td><code>${esc(y.ad)}</code></td><td class="nowrap">${fmtNum(y.boyut / 1024, 0)} KB</td><td><button class="btn btn-sm" data-geri="${esc(y.ad)}">${icon("upload", 13)}Geri Yükle</button></td></tr>`).join("")}</tbody></table>${liste.length > 12 ? `<p class="muted">+${liste.length - 12} eski yedek</p>` : ""}`
    : `<span class="muted">Henüz yedek yok (<code>${esc(CONFIG.yedekKlasor)}/</code>).</span>`;
  $$("[data-geri]", host).forEach((b) =>
    b.addEventListener("click", async () => {
      if (!(await confirmDialog("Yedekten geri yükle", `<b>${esc(b.dataset.geri)}</b> mevcut verilerin yerine geçecek. Önce mevcut durumun yedeği alınır.`, { okLabel: "Geri Yükle", danger: true }))) return;
      try {
        await Store.geriYukle(await Store.yedekOku(b.dataset.geri), b.dataset.geri);
        toast("Yedek geri yüklendi.", "ok");
        renderShell();
      } catch (e) {
        alertDialog("Geri yüklenemedi", esc(e.message));
      }
    }),
  );
}
/** Ölçümü başlatır; onceki verilirse yarıda kalmış ölçüme devam eder ("Devam Et"). Kayıt her örnekten sonra
    veritabanına yazılır: sayfa kapansa ya da ölçüm kesilse bile o ana kadarki sonuçlar kaybolmaz. */
async function olcumBaslat(st, onceki = null) {
  if (OLCUM.calisiyor) return;
  const profilId = onceki ? onceki.profilId : st.olcumProfil;
  const profil = profilById(profilId);
  const set = GOMULU.testSeti?.[profilId];
  if (!profil || !set) return alertDialog("Ölçüm başlatılamadı", "Bu profilin test seti ya da profili bulunamadı.");
  const ayar = AI.ayarlar();
  if (onceki && onceki.surum !== APP.surum)
    return alertDialog("Ölçüm sürümü farklı", "Önceki sonuçlar korundu. Yeni kurallarla karşılaştırma için yeni ölçüm başlatın.");
  const oncekiSag = onceki ? onceki.saglayici || "anthropic" : null;
  if (onceki && oncekiSag !== ayar.saglayici) return alertDialog("Sağlayıcı farklı", `Bu ölçüm <b>${esc(SAGLAYICILAR[oncekiSag]?.ad || oncekiSag)}</b> ile yapıldı. Devam etmek için yukarıdan o sağlayıcıyı seçin.`);
  if (!AI.anahtar) return alertDialog("API anahtarı yok", `Test ölçümü yapay zeka çağrısı yapar. Önce ${esc(SAGLAYICILAR[ayar.saglayici].ad)} API anahtarını girin.`);
  const ornekler = onceki ? set.ornekler.slice(0, onceki.toplamOrnek || set.ornekler.length) : st.olcumLimit ? set.ornekler.slice(0, st.olcumLimit) : set.ornekler;
  const metinOf = new Map(ornekler.map((o) => [o.id, o]));
  const eskiSatirlar = (onceki?.sonuclar || []).filter((s) => !s.hata).map((s) => ({ ...s, metin: metinOf.get(s.id)?.metin || "" }));
  Object.assign(OLCUM, { calisiyor: true, iptal: false, satirlar: eskiSatirlar, ilerleme: [eskiSatirlar.length, ornekler.length], son: null, anlik: null, durum: "" });
  renderPage();
  const kaydet = (k) => {
    if (!k.ornekSayisi && !k.hataSayisi) return;
    const i = Store.db.olcumler.findIndex((x) => x.id === k.id);
    if (i >= 0) Store.db.olcumler[i] = k;
    else Store.db.olcumler.push(k);
    Store.touch();
  };
  let kayit;
  try {
    kayit = await olcumCalistir({
      client: AI.client(),
      profil,
      testSeti: { ...set, ornekler },
      ayarlar: ayar,
      onceki,
      dakikaIstek: ayar.saglayici === "gemini" ? geminiDakikaIstek() : 0,
      iptal: () => OLCUM.iptal,
      durum: (m) => {
        OLCUM.durum = m;
        olcumDurumCiz();
      },
      ilerleme: (i, n, satir, k) => {
        OLCUM.ilerleme = [i, n];
        const j = OLCUM.satirlar.findIndex((x) => x.id === satir.id);
        if (j >= 0) OLCUM.satirlar[j] = satir;
        else OLCUM.satirlar.push(satir);
        OLCUM.anlik = k;
        kaydet(k);
        olcumSonucCiz();
      },
    });
  } catch (e) {
    toast("Ölçüm durdu: " + hataAcikla(e).mesaj, "err", 7000);
    kayit = OLCUM.anlik;
  }
  OLCUM.calisiyor = false;
  OLCUM.durum = "";
  if (kayit && (kayit.ornekSayisi || kayit.hataSayisi)) {
    kaydet(kayit);
    OLCUM.son = kayit;
    addLog("test-olcumu", `${kayit.profilId} (${kayit.saglayici}): sınıflandırma ${fmtPct(kayit.siniflandirmaDogrulugu)}, bilgi ${fmtPct(kayit.bilgiDogrulugu)} (${kayit.ornekSayisi}/${kayit.toplamOrnek} örnek${kayit.kismi ? ", kısmi" : ""})`);
    Store.touch();
    if (kayit.durdurmaNedeni) toast("Ölçüm durdu: " + kayit.durdurmaNedeni + " Sonuçlar kısmi olarak kaydedildi; Devam Et ile sürdürebilirsiniz.", "err", 9000);
    else if (kayit.kismi) toast("Ölçüm yarıda kesildi; sonuçlar kısmi olarak kaydedildi. Önceki ölçümler'den Devam Et.", "warn", 7000);
    else if (kayit.nihai) toast("Tam test seti tamamlandı.", "ok");
    else toast("Deneme bitti. Nihai sonuç için örnek sayısını boş bırakarak tüm seti çalıştırın.", "info", 7000);
  }
  if (UI.tab === "admin") renderPage();
}
function olcumDurumCiz() {
  const host = $("#olc-durum");
  if (host) host.innerHTML = OLCUM.calisiyor && OLCUM.durum ? `${icon("clock", 14)} ${esc(OLCUM.durum)}` : "";
}
const maliyetMetni = (k) => (k.ucretsizKatman || k.saglayici === "gemini" ? "0 $ (ücretsiz katman)" : k.tahminiMaliyetUsd == null ? "—" : "$" + fmtNum(k.tahminiMaliyetUsd, 3));
function olcumEtiketi(k) {
  if (!k.surum || k.surum !== APP.surum) return "Önceki sürüm";
  if (k.kismi) return k.deneme ? "Kısmi deneme" : "Kısmi";
  return k.nihai ? "Tam set" : "Deneme";
}
function ozetKutulari(k) {
  const kutu = (ad, deger, alt = "", ton = "") => `<div class="stat ${ton}"><span>${esc(ad)}</span><b>${deger}</b>${alt ? `<small>${alt}</small>` : ""}</div>`;
  const hedefTon = (v, h) => (!k.nihai || v === null || v === undefined ? "" : v >= h ? "ok" : "bad");
  const ucretsiz = k.ucretsizKatman || k.saglayici === "gemini";
  return `<div class="stats">
    ${kutu("Sınıflandırma doğruluğu", fmtPct(k.siniflandirmaDogrulugu, 1), "hedef ≥ %85", hedefTon(k.siniflandirmaDogrulugu, 0.85))}
    ${kutu("Bilgi çıkarma doğruluğu", fmtPct(k.bilgiDogrulugu, 1), "hedef ≥ %80", hedefTon(k.bilgiDogrulugu, 0.8))}
    ${kutu("Ortalama süre", k.ortSureMs ? fmtNum(k.ortSureMs / 1000, 1) + " sn" : "—", "örnek başına")}
    ${kutu("Token (girdi / çıktı)", fmtNum(k.toplamGirdiToken) + " / " + fmtNum(k.toplamCiktiToken), k.onbellekOkunanToken ? fmtNum(k.onbellekOkunanToken) + " önbellekten" : "")}
    ${kutu("Tahmini maliyet", ucretsiz ? "0 $" : maliyetMetni(k), ucretsiz ? "ücretsiz katman" : "varsayımsal birim fiyat")}
  </div>`;
}
function olcumSonucCiz() {
  const host = $("#olc-sonuc");
  if (!host) return;
  const [i, n] = OLCUM.ilerleme;
  const satirlar = OLCUM.satirlar;
  if (!satirlar.length && !OLCUM.calisiyor) {
    const ucretsiz = AI.saglayici() === "gemini";
    host.innerHTML = `<p class="muted">Ölçüm, seçili profilin test setindeki her mesajı yapay zekaya gönderir ve sonucu etiketle karşılaştırır. Her örnek bir API çağrısıdır (${ucretsiz ? "ücretsiz katman sınırına sayılır; istekler hız sınırıyla gönderilir" : "ücretli"}). Yarıda kalan ölçüm kaybolmaz, <b>Devam Et</b> ile sürdürülür.</p>`;
    return;
  }
  const ozet = OLCUM.son || OLCUM.anlik || olcumKaydi({ id: "-", zaman: "", profilId: "", saglayici: AI.saglayici(), model: "", toplamOrnek: n, satirlar });
  host.innerHTML = `
    ${OLCUM.calisiyor ? `<div class="progress"><div style="width:${n ? (i / n) * 100 : 0}%"></div><span>${i} / ${n} örnek</span></div>` : ""}
    ${OLCUM.son ? `<p class="hint"><b>${olcumEtiketi(ozet)}</b> · ${ozet.ornekSayisi}/${ozet.setBoyutu} örnek. ${ozet.nihai ? "Tüm örnekler işlendi." : "Bu sonuç nihai değerlendirmeye alınmaz."}</p>` : ""}
    ${ozetKutulari(ozet)}
    ${OLCUM.son ? `<div class="btn-row"><button class="btn btn-sm" id="olc-indir">${icon("download", 14)}JSON İndir</button>${OLCUM.son.kismi ? `<button class="btn btn-sm btn-primary" id="olc-devam">${icon("play", 14)}Devam Et (${OLCUM.son.ornekSayisi}/${OLCUM.son.toplamOrnek})</button>` : ""}</div>` : ""}
    <div class="olc-tablo"><table class="tbl"><thead><tr><th>Örnek</th><th>Mesaj</th><th>Beklenen</th><th>Bulunan</th><th>Alan</th><th>Süre</th></tr></thead><tbody>
    ${satirlar.map((s) => `<tr class="${s.hata ? "row-err" : s.bulunanTur === s.beklenenTur ? "" : "row-warn"}"><td class="nowrap"><code>${esc(s.id)}</code>${s.zorluk ? `<small class="muted"> ${esc(s.zorluk)}</small>` : ""}</td><td class="msg-cell">${esc(s.metin || "")}${s.hata ? `<div class="err-text">${esc(s.hata)}</div>` : ""}${(s.alanlar || []).filter((x) => !x.dogru).map((x) => `<div class="alan-fark">${esc(x.alan)}: beklenen <b>${esc(x.beklenen)}</b>, bulunan <b>${esc(x.bulunan ?? "null")}</b></div>`).join("")}</td><td>${esc(s.beklenenTur)}</td><td>${s.hata ? badge("hata", "danger") : s.bulunanTur === s.beklenenTur ? badge(s.bulunanTur, "success") : badge(s.bulunanTur || "—", "danger")}</td><td class="nowrap">${s.dogruAlan}/${s.beklenenAlan}</td><td class="nowrap">${s.sureMs ? fmtNum(s.sureMs / 1000, 1) + " sn" : "—"}${s.model && ozet.model && s.model !== ozet.model ? `<div class="muted yedek-hucre" title="Seçili model yoğundu; bu örneği yedek model yanıtladı">yedek: ${esc(s.model)}</div>` : ""}</td></tr>`).join("")}
    </tbody></table></div>`;
  $("#olc-indir")?.addEventListener("click", () => indir(`olcum-${OLCUM.son.profilId}-${OLCUM.son.id}.json`, JSON.stringify(OLCUM.son, null, 2)));
  $("#olc-devam")?.addEventListener("click", () => olcumBaslat(UI.pageState.admin || {}, Store.db.olcumler.find((x) => x.id === OLCUM.son.id) || OLCUM.son));
}
function olcumGecmisCiz() {
  const host = $("#olc-gecmis");
  if (!host) return;
  const liste = [...Store.db.olcumler].reverse();
  host.innerHTML = liste.length
    ? `<table class="tbl"><thead><tr><th>Zaman</th><th>Profil</th><th>Sağlayıcı / model</th><th>Örnek</th><th>Sınıflandırma</th><th>Bilgi</th><th>Ort. süre</th><th>Token (g/ç)</th><th>Maliyet</th><th></th></tr></thead><tbody>
      ${liste.map((k) => `<tr><td class="nowrap">${esc(fmtZaman(k.zaman, { tarihli: true }))}</td><td>${esc(profilById(k.profilId)?.ad || k.profilId)}${k.profilOzeti ? `<small class="muted olc-profil-ozet" title="Ölçüm anındaki profil">${k.profilOzeti.katalog} ürün · ${k.profilOzeti.sss} SSS</small>` : ""}</td><td>${esc(SAGLAYICILAR[k.saglayici || "anthropic"]?.etiket || k.saglayici)} · ${esc(k.model)}${k.efor ? " / " + esc(k.efor) : ""}</td><td class="nowrap">${k.ornekSayisi}${k.toplamOrnek ? "/" + k.toplamOrnek : ""}${k.hataSayisi ? ` <span class="muted">(${k.hataSayisi} hata)</span>` : ""} ${badge(olcumEtiketi(k), k.nihai && k.surum === APP.surum ? "success" : "warning")}</td><td><b>${fmtPct(k.siniflandirmaDogrulugu, 1)}</b></td><td><b>${fmtPct(k.bilgiDogrulugu, 1)}</b></td><td>${k.ortSureMs ? fmtNum(k.ortSureMs / 1000, 1) + " sn" : "—"}</td><td class="nowrap">${fmtNum(k.toplamGirdiToken)} / ${fmtNum(k.toplamCiktiToken)}</td><td class="nowrap">${esc(maliyetMetni(k))}</td><td class="nowrap">${k.kismi && k.surum === APP.surum ? `<button class="btn btn-sm" data-olc-devam="${esc(k.id)}" ${OLCUM.calisiyor ? "disabled" : ""}>${icon("play", 13)}Devam Et</button>` : ""}<button class="iconbtn" data-olc-indir="${esc(k.id)}" title="JSON indir" aria-label="JSON indir">${icon("download", 15)}</button></td></tr>`).join("")}
      </tbody></table>`
    : `<p class="muted">Henüz ölçüm yok.</p>`;
  $$("[data-olc-indir]", host).forEach((b) =>
    b.addEventListener("click", () => {
      const k = Store.db.olcumler.find((x) => x.id === b.dataset.olcIndir);
      if (k) indir(`olcum-${k.profilId}-${k.id}.json`, JSON.stringify(k, null, 2));
    }),
  );
  $$("[data-olc-devam]", host).forEach((b) =>
    b.addEventListener("click", () => {
      const k = Store.db.olcumler.find((x) => x.id === b.dataset.olcDevam);
      if (k) olcumBaslat(UI.pageState.admin || {}, k);
    }),
  );
}
