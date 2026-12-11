"use strict";
/* Demo Görünümü: ekran ikiye bölünür; solda müşteri telefonu, sağda esnaf paneli (talep listesi ↔ detay).
   Seyirci mesaj → talep → onay → cevap döngüsünü tek bakışta görür. */

function demoDurum() {
  return (UI.pageState.demo ||= { talepId: null });
}
Pages.demo = function (el) {
  const profil = aktifProfil();
  if (!profil) return (el.innerHTML = `<div class="empty">${icon("store", 28)}<p>Önce bir işletme profili oluşturun.</p></div>`);
  el.innerHTML = `
    <div class="demo-layout">
      <section class="demo-left">
        <div class="demo-label">${icon("phone", 15)}Müşteri telefonu</div>
        <div id="demo-tel" class="phone-stage"></div>
      </section>
      <section class="demo-right panel">
        <div class="demo-label">${icon("inbox", 15)}Esnaf paneli · ${esc(profil.ad)}</div>
        <div id="demo-panel"></div>
      </section>
    </div>`;
  // Açık talep varsa telefon o talebin müşterisini gösterir
  const acik = talepById(demoDurum().talepId);
  if (acik?.profilId === profil.id) musteriSec(profil, acik.musteriId);
  renderTelefon($("#demo-tel"), profil, {
    secici: true,
    onDegis: (r) => {
      // Gönderilen mesajın talebi sağda hemen açılır
      if (r?.talep) demoDurum().talepId = r.talep.id;
      demoPanelCiz();
    },
  });
  demoPanelCiz();
};
function demoPanelCiz() {
  const host = $("#demo-panel");
  if (!host) return;
  const profil = aktifProfil();
  const st = demoDurum();
  if (st.talepId && talepById(st.talepId)?.profilId === profil.id) {
    talepDetayCiz(host, st.talepId, { kompakt: true, onGeri: () => ((st.talepId = null), demoPanelCiz()) });
    return;
  }
  st.talepId = null;
  const liste = profilTalepleri(profil.id).filter((t) => t.durum !== "tamamlandi");
  const turSay = {};
  for (const t of liste) turSay[t.tur || "_yok"] = (turSay[t.tur || "_yok"] || 0) + 1;
  host.innerHTML = `
    <div class="demo-sayac">${Object.entries(turSay).map(([k, n]) => `<span class="ds">${esc(k === "_yok" ? "Sınıflandırılmamış" : turAdi(profil, k))} <b>${n}</b></span>`).join("") || `<span class="muted">Açık talep yok</span>`}</div>
    <div id="demo-tablo">${talepTablosu(liste, profil, { kompakt: true })}</div>`;
  // Listeden talep açılınca telefon da o müşteriye geçer
  talepSatirOlaylari(host, (id) => ((st.talepId = id), renderPage()));
}
Pages.demo.guncelle = function (id) {
  const profil = aktifProfil();
  if (!profil) return;
  telefonGuncelle($("#demo-tel"), profil);
  const st = demoDurum();
  if (!st.talepId || !id || id === st.talepId) demoPanelCiz();
};
