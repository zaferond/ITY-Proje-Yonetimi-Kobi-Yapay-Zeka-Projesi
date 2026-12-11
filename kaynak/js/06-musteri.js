"use strict";
/* Müşteri Ekranı: telefon çerçevesinde sohbet (uydurma "Çarşı Mesaj" uygulaması; WhatsApp adı ve logosu
   kullanılmaz). Müşteri seçilir, onun adına mesaj gönderilir; esnafın onayladığı cevap burada görünür.
   Telefon bileşeni Demo Görünümü'nde de kullanılır. */

function seciliMusteri(profil) {
  const st = (UI.pageState.musteri ||= {});
  const liste = profilMusterileri(profil.id);
  let m = liste.find((x) => x.id === st[profil.id]);
  if (!m) {
    // Son mesajı olan müşteri, yoksa ilki
    const son = Store.db.mesajlar.filter((x) => x.profilId === profil.id).sort(zamanSirasi).at(-1);
    m = (son && musteriById(son.musteriId)) || liste[0] || null;
    if (m) st[profil.id] = m.id;
  }
  return m;
}
function musteriSec(profil, id) {
  (UI.pageState.musteri ||= {})[profil.id] = id;
}
async function yeniMusteriDialog(profil) {
  const ad = await promptDialog("Yeni müşteri", "Müşteri adı (uydurma, kısaltılmış soyad)", { placeholder: "Örn. Zeynep D.", okLabel: "Ekle" });
  if (!ad) return null;
  const m = musteriEkle(profil.id, ad);
  musteriSec(profil, m.id);
  return m;
}

function sohbetBalonlari(musteri) {
  if (!musteri) return `<div class="chat-empty">Müşteri seçin ya da yeni müşteri ekleyin.</div>`;
  const msgs = musteriMesajlari(musteri.id);
  if (!msgs.length) return `<div class="chat-empty">Henüz mesaj yok. Aşağıdan müşteri adına ilk mesajı yazın.</div>`;
  let gun = "";
  return msgs
    .map((m, i) => {
      const p = isoParcala(m.zaman);
      let ayrac = "";
      if (p && p.tarih !== gun) {
        gun = p.tarih;
        ayrac = `<div class="chat-day"><span>${p.tarih === ymd(new Date()) ? "Bugün" : esc(fmtTarih(p.tarih))}</span></div>`;
      }
      // Müşterinin telefonu: müşterinin mesajları sağda, işletmenin cevapları solda
      const ben = m.yon === "gelen";
      const okundu = ben && msgs.slice(i + 1).some((x) => x.yon === "giden");
      return `${ayrac}<div class="bubble ${ben ? "out" : "in"}" data-mesaj="${esc(m.id)}"><div class="b-text">${esc(m.metin)}</div><div class="b-meta">${esc(p?.saat || "")}${ben ? `<span class="ticks ${okundu ? "read" : ""}" aria-label="${okundu ? "Yanıtlandı" : "İletildi"}">✓✓</span>` : ""}</div></div>`;
    })
    .join("");
}
/** Telefon çerçevesini host içine çizer. secici: üstte müşteri seçici (Demo Görünümü). */
function renderTelefon(host, profil, { secici = false, onDegis = () => {} } = {}) {
  const mus = seciliMusteri(profil);
  const musteriler = profilMusterileri(profil.id);
  host.innerHTML = `
    ${secici ? `<div class="phone-picker">
      <label>${icon("user", 14)}<select data-mus-sec aria-label="Müşteri">${musteriler.map((m) => `<option value="${esc(m.id)}" ${mus && m.id === mus.id ? "selected" : ""}>${esc(m.ad)}</option>`).join("") || "<option>—</option>"}</select></label>
      <button class="btn btn-sm" data-yeni-mus>${icon("userPlus", 14)}Yeni Müşteri</button>
    </div>` : ""}
    <div class="phone" role="region" aria-label="Müşteri telefonu">
      <div class="phone-notch"></div>
      <div class="phone-status"><span>${pad2(new Date().getHours())}:${pad2(new Date().getMinutes())}</span><span class="ps-right">5G ▮▮▮</span></div>
      <div class="chat-head">
        <span class="ch-back">${icon("chevronLeft", 18)}</span>
        <span class="avatar biz">${esc(initials(profil.ad))}</span>
        <div class="ch-name"><b>${esc(profil.ad)}</b><small>İşletme hesabı · Çarşı Mesaj</small></div>
      </div>
      <div class="chat-body" data-chat-body>${sohbetBalonlari(mus)}</div>
      <form class="chat-compose" data-compose>
        <textarea rows="1" placeholder="${mus ? esc(mus.ad) + " olarak mesaj yazın" : "Önce müşteri seçin"}" aria-label="Mesaj" ${mus ? "" : "disabled"}></textarea>
        <button type="submit" class="send" aria-label="Gönder" ${mus ? "" : "disabled"}>${icon("send", 18)}</button>
      </form>
      <div class="phone-home"></div>
    </div>`;
  const body = $("[data-chat-body]", host);
  enAltaKaydir(body);
  const ta = $("[data-compose] textarea", host);
  const taslakKey = profil.id + ":" + (mus?.id || "");
  const taslaklar = (UI.pageState.telTaslak ||= {});
  ta.value = taslaklar[taslakKey] || "";
  const boyutla = () => {
    ta.style.height = "auto";
    ta.style.height = Math.min(ta.scrollHeight, 110) + "px";
  };
  boyutla();
  ta.addEventListener("input", () => {
    taslaklar[taslakKey] = ta.value;
    boyutla();
  });
  ta.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      $("[data-compose]", host).requestSubmit();
    }
  });
  $("[data-compose]", host).addEventListener("submit", (e) => {
    e.preventDefault();
    const metin = ta.value.trim();
    if (!metin || !mus) return;
    taslaklar[taslakKey] = "";
    ta.value = "";
    const r = mesajGonder(mus.id, metin);
    body.innerHTML = sohbetBalonlari(mus);
    enAltaKaydir(body);
    onDegis(r);
    if (!AI.anahtar) toast("API anahtarı girilmediği için talep analiz edilemedi. Admin > Yapay zeka sağlayıcısı.", "warn", 6000);
  });
  $("[data-mus-sec]", host)?.addEventListener("change", (e) => {
    musteriSec(profil, e.target.value);
    renderTelefon(host, profil, { secici, onDegis });
  });
  $("[data-yeni-mus]", host)?.addEventListener("click", async () => {
    if (await yeniMusteriDialog(profil)) renderTelefon(host, profil, { secici, onDegis });
  });
}
/** Sohbeti en yeni mesaja (alta) kaydırır; yazı tipi/yerleşim sonradan değişirse bir kare sonra yeniden. */
function enAltaKaydir(el) {
  if (!el) return;
  el.scrollTop = el.scrollHeight;
  requestAnimationFrame(() => (el.scrollTop = el.scrollHeight));
}
/** Yalnız sohbet balonlarını yeniler (yazılan taslak korunur). */
function telefonGuncelle(host, profil) {
  const body = host && $("[data-chat-body]", host);
  if (!body) return;
  const alttaydi = body.scrollHeight - body.scrollTop - body.clientHeight < 40;
  body.innerHTML = sohbetBalonlari(seciliMusteri(profil));
  if (alttaydi) enAltaKaydir(body);
}

Pages.musteri = function (el) {
  const profil = aktifProfil();
  if (!profil) return (el.innerHTML = `<div class="empty">${icon("store", 28)}<p>Önce bir işletme profili oluşturun.</p></div>`);
  const mus = seciliMusteri(profil);
  const liste = profilMusterileri(profil.id);
  el.innerHTML = `
    <div class="musteri-layout">
      <section class="panel mus-list">
        <div class="panel-head"><h2>Müşteriler</h2><button class="btn btn-sm btn-primary" id="yeni-mus">${icon("userPlus", 14)}Yeni Müşteri</button></div>
        <div class="mus-items">${liste.map((m) => {
          const son = musteriMesajlari(m.id).at(-1);
          return `<button class="mus-item ${mus && m.id === mus.id ? "on" : ""}" data-mus="${esc(m.id)}">${avatar(m, 34)}<span class="mi-text"><b>${esc(m.ad)}</b><small>${son ? esc((son.yon === "giden" ? "İşletme: " : "") + son.metin) : "Mesaj yok"}</small></span><span class="mi-time">${son ? esc(fmtZaman(son.zaman)) : ""}</span></button>`;
        }).join("") || `<p class="muted pad">Bu profilde müşteri yok.</p>`}</div>
      </section>
      <section class="phone-stage" id="tel"></section>
      <section class="panel mus-info" id="mus-info"></section>
    </div>`;
  renderTelefon($("#tel"), profil, { onDegis: () => Pages.musteri.guncelle() });
  $("#yeni-mus").addEventListener("click", async () => {
    if (await yeniMusteriDialog(profil)) renderPage();
  });
  $$("[data-mus]", el).forEach((b) =>
    b.addEventListener("click", () => {
      musteriSec(profil, b.dataset.mus);
      renderPage();
    }),
  );
  musteriBilgiCiz();
};
function musteriBilgiCiz() {
  const host = $("#mus-info");
  if (!host) return;
  const profil = aktifProfil();
  const mus = seciliMusteri(profil);
  const talepler = mus ? Store.db.talepler.filter((t) => t.musteriId === mus.id).sort((a, b) => String(b.guncelleme).localeCompare(String(a.guncelleme))) : [];
  host.innerHTML = `
    <div class="panel-head"><h2>Bu müşterinin talepleri</h2></div>
    <div class="info-talepler">${talepler.map((t) => `
      <button class="mini-talep" data-talep="${esc(t.id)}">
        <span class="mt-top">${badge(t.tur ? turAdi(profil, t.tur) : "Sınıflandırılmadı", "neutral")}${durumRozeti(t)}</span>
        <span class="mt-ozet">${esc(t.ozet || talepMesajlari(t).find((m) => m.yon === "gelen")?.metin || "")}</span>
        ${(() => { const go = talepGorevOzeti(t); return go ? `<span class="mt-gorev">${icon("clipboard", 12)}${esc(go.birim)} · ${esc(go.durum)}</span>` : bilgiBekliyor(t) ? `<span class="mt-gorev uyari">${icon("info", 12)}Bilgi bekleniyor · ${esc(aktarimEksikleri(t).map((a) => alanEtiketi(profil, a)).join(", "))}</span>` : aktarimBekliyor(t) ? `<span class="mt-gorev uyari">${icon("forward", 12)}Aktarım bekliyor</span>` : ""; })()}
        <span class="mt-meta">${esc(t.id)} · ${esc(fmtZaman(t.guncelleme))}</span>
      </button>`).join("") || `<p class="muted">Henüz talep yok.</p>`}</div>
    <div class="how">
      <h3>${icon("info", 15)} Nasıl çalışır?</h3>
      <ol><li>Müşteri adına mesaj yazın ve gönderin.</li><li>Asistan mesajı sınıflandırır, bilgileri çıkarır, eksikleri bulur ve cevap önerir.</li><li>Esnaf <b>Gelen Talepler</b>'de öneriyi düzenleyip onaylar.</li><li>Onaylanan cevap bu telefona düşer; iş (ör. sipariş hazırlığı) ilgili birime aktarılır ve <b>Görevler</b>'de izlenir.</li></ol>
    </div>`;
  $$("[data-talep]", host).forEach((b) => b.addEventListener("click", () => goTab("talepler", b.dataset.talep)));
}
Pages.musteri.guncelle = function () {
  const profil = aktifProfil();
  if (!profil) return;
  telefonGuncelle($("#tel"), profil);
  musteriBilgiCiz();
  // Müşteri listesindeki son mesaj satırları
  $$("[data-mus]").forEach((b) => {
    const son = musteriMesajlari(b.dataset.mus).at(-1);
    const sm = $("small", b), tm = $(".mi-time", b);
    if (son && sm) sm.textContent = (son.yon === "giden" ? "İşletme: " : "") + son.metin;
    if (son && tm) tm.textContent = fmtZaman(son.zaman);
  });
};
