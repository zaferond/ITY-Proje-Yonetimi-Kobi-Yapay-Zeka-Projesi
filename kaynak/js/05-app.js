"use strict";
/* Uygulama kabuğu: açılış akışı (klasör seçimi, veritabanı oluşturma), sol menü, üst çubuk, tema, yönlendirme. */

const UI = {
  tab: "musteri",
  param: null, // ör. talep detayında talep kimliği
  pageState: {}, // sayfa bazlı kalıcı durum (filtre, seçili müşteri, taslaklar)
  root: () => $("#root"),
};
const Pages = {};
const TABS = [
  { id: "musteri", ad: "Müşteri Ekranı", icon: "phone", aciklama: "Müşteri adına mesaj gönderin" },
  { id: "talepler", ad: "Gelen Talepler", icon: "inbox", aciklama: "Türe göre gruplanmış talepler" },
  { id: "gorevler", ad: "Görevler", icon: "clipboard", aciklama: "Birimlere aktarılan işlerin takibi" },
  { id: "profil", ad: "İşletme Profili", icon: "store", aciklama: "Asistanın davranışını belirleyen ayarlar" },
  { id: "demo", ad: "Demo Görünümü", icon: "split", aciklama: "Müşteri telefonu ve esnaf paneli yan yana" },
];
const ADMIN_TAB = { id: "admin", ad: "Admin", icon: "shield", aciklama: "API anahtarı, yedek, test ölçümü" };

/* ---------- Tema (yalnız bu tarayıcıda saklanır) ---------- */
const THEME_KEY = APP.kimlik + "-tema";
const Theme = {
  pref() {
    try {
      return localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";
    } catch {
      return "light";
    }
  },
  apply() {
    document.documentElement.setAttribute("data-theme", this.pref());
  },
  set(p) {
    try {
      localStorage.setItem(THEME_KEY, p);
    } catch {
      /* depolama yoksa yalnız bu oturumda */
    }
    this.apply();
    if ($("#topbar")) renderTopbar();
  },
};
Theme.apply();
function themeSwitch() {
  const p = Theme.pref();
  return `<div class="seg theme-seg" role="group" aria-label="Tema">${[
    ["light", "Açık Tema", "sun"],
    ["dark", "Koyu Tema", "moon"],
  ].map(([id, ad, ic]) => `<button type="button" data-theme-set="${id}" class="${p === id ? "on" : ""}" aria-pressed="${p === id}" title="${ad}" aria-label="${ad}">${icon(ic, 14)}</button>`).join("")}</div>`;
}

/* ---------- Açılış ekranları ---------- */
function authShell(inner) {
  UI.root().innerHTML = `
  <main class="auth-screen">
    <div class="auth-shell">
      <section class="auth-brand">
        <div class="auth-mark">${appLogo(30)}<span>${esc(APP.ad)}</span></div>
        <div class="auth-brand-content">
          <h1>Mesajlar dağınık,<br>siparişler kayıpsız.</h1>
          <p>KOBİ'ler için işletmeye göre uyarlanabilir, yapay zeka destekli müşteri talep yönetimi asistanı.</p>
          <ul class="auth-points">
            <li>${icon("sparkles", 15)} Talebi sınıflandırır, bilgileri çıkarır</li>
            <li>${icon("alert", 15)} Eksik bilgiyi bulur</li>
            <li>${icon("checkCircle", 15)} Cevap önerir, esnaf onaylar</li>
          </ul>
        </div>
        <div class="auth-foot">Sürüm ${esc(APP.surum)} · İTÜ ITY530 Grup 9 prototipi</div>
      </section>
      <section class="auth-panel"><div class="auth-inner">${inner}</div></section>
    </div>
  </main>`;
}
function showUnsupported() {
  authShell(`<h2>Tarayıcı desteklenmiyor</h2>
    <p class="muted">Esnaf Asistanı verilerini masaüstündeki klasörde tutar ve bunun için <b>Google Chrome</b> ya da <b>Microsoft Edge</b> gerekir (File System Access API).</p>
    <p class="muted">Dosyayı Chrome veya Edge ile açın.</p>`);
}
function showFolderScreen({ hata = "", yenidenIzin = false } = {}) {
  ACILIS.mesgul = false;
  authShell(`<h2>${yenidenIzin ? "Klasöre erişim izni" : "Veritabanı klasörünü seçin"}</h2>
    <p class="muted">${yenidenIzin
      ? `Tarayıcı, daha önce seçtiğiniz <b>${esc(Store.dir?.name || CONFIG.beklenenKlasorAdi)}</b> klasörüne erişmek için onayınızı istiyor.`
      : `Masaüstündeki <b>${esc(CONFIG.beklenenKlasorAdi)}</b> klasörünü seçin. Verileriniz bu klasördeki <code>veritabani.json</code> dosyasında tutulur. Klasörü bir kez seçmeniz yeterlidir; seçim bu tarayıcıda hatırlanır.`}</p>
    ${hata ? `<div class="callout tone-danger">${icon("alert", 16)}<span>${esc(hata)}</span></div>` : ""}
    <div class="auth-actions">
      ${yenidenIzin ? `<button class="btn btn-primary btn-lg" id="btn-izin">${icon("folder", 16)}İzin Ver ve Aç</button>` : ""}
      <button class="btn ${yenidenIzin ? "" : "btn-primary"} btn-lg" id="btn-klasor">${icon("folder", 16)}${yenidenIzin ? "Başka Klasör Seç" : "Klasörü Seç"}</button>
    </div>
    <p class="hint">${icon("info", 14)} Klasörde veritabanı yoksa onayınızla yeni bir <code>veritabani.json</code> oluşturulur. API anahtarı aynı klasörde ayrı <code>anahtar.json</code> dosyasında durur.</p>
    <p class="auth-durum" id="auth-durum" role="status" aria-live="polite" hidden></p>`);
  /* Tıklama sonrası meşgul durumu: klasör seçicisinin açılması ya da veritabanının okunması (iCloud'daki Masaüstü'nde
     dosya önce indirilir) saniyeler sürebilir. Geri bildirim yokken tıklama "çalışmadı" sanılıyor, ikinci tıklama da
     "seçici zaten açık" hatasıyla ekranı yeniden çizip ilk akışı bozuyordu. Meşgulken butonlar kilitlenir. */
  const butonlar = () => $$(".auth-actions button");
  let yavasTimer = null;
  const mesgul = (metin) => {
    ACILIS.mesgul = true;
    butonlar().forEach((b) => ((b.disabled = true), b.setAttribute("aria-busy", "true")));
    const d = $("#auth-durum");
    if (d) {
      d.hidden = false;
      d.innerHTML = `<span class="mini-spin"></span>${esc(metin)}`;
    }
    clearTimeout(yavasTimer);
    yavasTimer = setTimeout(() => {
      const d2 = $("#auth-durum");
      if (d2 && !d2.hidden) d2.innerHTML = `<span class="mini-spin"></span>${esc(metin)} <span class="muted">Masaüstü iCloud'daysa dosya önce indirilir; bu biraz sürebilir.</span>`;
    }, 3000);
  };
  const serbest = () => {
    ACILIS.mesgul = false;
    clearTimeout(yavasTimer);
    butonlar().forEach((b) => ((b.disabled = false), b.removeAttribute("aria-busy")));
    const d = $("#auth-durum");
    if (d) d.hidden = true;
  };
  $("#btn-klasor").addEventListener("click", async () => {
    if (ACILIS.suruyor || ACILIS.mesgul) return;
    mesgul("Klasör seçme penceresi açılıyor…");
    try {
      await Store.pickFolder();
    } catch (e) {
      serbest();
      if (e && e.name === "AbortError") return; // kullanıcı seçiciyi kapattı
      if (e && /already active|zaten/i.test(e.message || "")) return; // seçici zaten açık: açık olanı bekle
      return showFolderScreen({ hata: "Klasör seçilemedi: " + (e.message || e) });
    }
    if (Store.dir.name !== CONFIG.beklenenKlasorAdi) {
      const ok = await confirmDialog("Klasör adı farklı", `Seçilen klasör <b>${esc(Store.dir.name)}</b>. Önerilen klasör masaüstündeki <b>${esc(CONFIG.beklenenKlasorAdi)}</b>. Bu klasörle devam edilsin mi?`, { okLabel: "Devam Et" });
      if (!ok) return serbest();
    }
    mesgul("Veritabanı açılıyor…");
    openFolder();
  });
  $("#btn-izin")?.addEventListener("click", async () => {
    if (ACILIS.suruyor || ACILIS.mesgul) return;
    mesgul("Tarayıcının izin penceresi bekleniyor…");
    let p;
    try {
      // requestPermission tıklamanın hemen ardından çağrılır (öncesinde await yok): Chrome izin penceresini yalnız
      // taze kullanıcı etkileşimiyle açar; araya giren sorgu bu süreyi tüketirse istek reddedilir
      const h = Store.dir;
      p = h.requestPermission ? await h.requestPermission({ mode: "readwrite" }) : "granted";
    } catch (e) {
      serbest();
      if (e && e.name === "SecurityError") return showFolderScreen({ yenidenIzin: true, hata: "Tarayıcı izin penceresini açmadı. Butona yeniden tıklayın." });
      return showFolderScreen({ yenidenIzin: true, hata: "İzin alınamadı: " + (e.message || e) });
    }
    if (p === "granted") {
      mesgul("Veritabanı açılıyor…");
      openFolder();
    } else showFolderScreen({ yenidenIzin: true, hata: "İzin verilmedi. Tarayıcının sorduğu pencerede \"İzin ver\"i seçin." });
  });
}
/** Açılış akışı aynı anda bir kez çalışır (çift tıklama iki kez veritabanı açıp iki "Yeni veritabanı" penceresi göstermesin). */
const ACILIS = { suruyor: false, mesgul: false };
/** Klasördeki veritabanını açar; yoksa oluşturmayı önerir. Aynı anda yalnız bir kez çalışır. */
async function openFolder() {
  if (ACILIS.suruyor) return;
  ACILIS.suruyor = true;
  try {
    await klasoruAc();
  } finally {
    ACILIS.suruyor = false;
  }
}
async function klasoruAc() {
  let r;
  try {
    r = await Store.loadDB();
  } catch (e) {
    return showFolderScreen({ hata: e.message + (e.cause ? " (" + e.cause.message + ")" : "") });
  }
  if (r.missing) {
    const secim = await openModal({
      title: "Yeni veritabanı oluşturulsun mu?",
      subtitle: `${Store.dir.name} klasöründe veritabani.json yok.`,
      size: "md",
      body: `<div class="choice-list">
        <label class="choice"><input type="radio" name="db-tur" value="ornek" checked><span><b>Örnek verilerle</b><small>Hazır profiller (${esc((GOMULU.profiller || []).map((p) => p.sektor || p.id).join(", ") || "—")}), örnek müşteriler ve talepler. API anahtarı girilmeden de panel dolu görünür.</small></span></label>
        <label class="choice"><input type="radio" name="db-tur" value="bos"><span><b>Boş</b><small>Yalnız hazır işletme profilleri; müşteri, mesaj ve talep yok.</small></span></label>
      </div>`,
      actions: [
        { label: "Vazgeç", value: null },
        { label: "Oluştur", cls: "btn-primary", handler: (m, close) => (close($("input[name=db-tur]:checked", m).value), false) },
      ],
    });
    if (!secim) return showFolderScreen();
    try {
      await Store.createDB(yeniDB(secim));
    } catch (e) {
      return showFolderScreen({ hata: "Veritabanı oluşturulamadı: " + e.message });
    }
    toast(secim === "ornek" ? "Örnek verilerle veritabanı oluşturuldu." : "Boş veritabanı oluşturuldu.", "ok");
  }
  AI.anahtarlar = await Store.anahtarOku();
  addLog("oturum-acildi", APP.surum);
  Store.touch();
  renderShell();
  ekraniGeriYukle(); // "Yenile" ile açıldıysa aynı ekrana dön
  Store.markAppVersion(); // yeni sürüm açıldı: eski sürümü açık kalan pencere "Sistem güncellemesi" uyarısını görür
  Store.surumDenetimiBaslat(); // hemen bir kez (açılan dosya eski bir kopyaysa hemen uyarır), sonra dakikada bir
}
async function boot() {
  if (!Store.supported()) return showUnsupported();
  const h = await Store.rememberedFolder();
  if (!h) return showFolderScreen();
  Store.dir = h;
  let p;
  try {
    p = await Store.permission(h, false);
  } catch {
    return showFolderScreen({ hata: "Hatırlanan klasöre ulaşılamadı; klasörü yeniden seçin." });
  }
  if (p === "granted") return openFolder();
  showFolderScreen({ yenidenIzin: true });
}

/* ---------- Kabuk ---------- */
function hashOku() {
  const h = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
  const [tab, param] = h.split("/");
  if ([...TABS, ADMIN_TAB].some((t) => t.id === tab)) {
    UI.tab = tab;
    UI.param = param || null;
  }
}
function goTab(id, param = null) {
  UI.tab = id;
  UI.param = param;
  const h = "#/" + id + (param ? "/" + param : "");
  if (location.hash !== h) history.replaceState(null, "", h);
  renderMenu();
  renderTopbar();
  renderPage();
}
function renderShell() {
  hashOku();
  UI.root().innerHTML = `
  <div class="app">
    <aside class="sidebar" id="sidebar">
      <div class="side-brand">${appLogo(30)}<div><b>${esc(APP.ad)}</b><small>Talep yönetimi</small></div></div>
      <nav class="side-nav" id="side-nav" aria-label="Ana menü"></nav>
      <div class="side-foot" id="side-foot"></div>
    </aside>
    <header class="topbar" id="topbar"></header>
    <div class="banners" id="banners"></div>
    <main class="page" id="page" tabindex="-1"></main>
  </div>`;
  renderMenu();
  renderTopbar();
  renderPage();
  renderSaveState();
  renderBanners();
}
function renderMenu() {
  const nav = $("#side-nav");
  if (!nav) return;
  const p = aktifProfil();
  const bek = p ? bekleyenSayisi(p.id) : 0;
  const oz = p ? aksiyonOzeti(p.id) : { acikIs: 0, geciken: 0 };
  const sayac = (t) => {
    if (t.id === "talepler" && bek) return `<span class="nav-count" title="Yeni talep">${bek}</span>`;
    if (t.id === "gorevler" && oz.acikIs) return `<span class="nav-count ${oz.geciken ? "danger" : ""}" title="Açık görev${oz.geciken ? `; ${oz.geciken} geciken` : ""}">${oz.acikIs}</span>`;
    return "";
  };
  const item = (t) =>
    `<a href="#/${t.id}" data-tab="${t.id}" class="${UI.tab === t.id ? "on" : ""}" ${UI.tab === t.id ? 'aria-current="page"' : ""}>${icon(t.icon, 18)}<span>${esc(t.ad)}</span>${sayac(t)}</a>`;
  nav.innerHTML = `<div class="nav-group">${TABS.map(item).join("")}</div><div class="nav-sep"></div><div class="nav-group">${item(ADMIN_TAB)}</div>`;
  $$("a[data-tab]", nav).forEach((a) =>
    a.addEventListener("click", (e) => {
      e.preventDefault();
      goTab(a.dataset.tab);
    }),
  );
}
function renderSaveState() {
  const f = $("#side-foot");
  if (!f) return;
  const s = Store.saveState;
  const txt = { idle: "Kaydedildi", saved: "Kaydedildi", pending: "Kaydediliyor…", saving: "Kaydediliyor…", error: "Kayıt hatası" }[s];
  f.innerHTML = `<div class="save-state st-${s}">${icon(s === "error" ? "alert" : "database", 14)}<span>${txt}</span></div>
    <div class="folder-line" title="Veritabanı klasörü">${icon("folder", 14)}<span>${esc(Store.locationLabel())}</span></div>
    <div class="ver">Sürüm ${esc(APP.surum)}</div>`;
}
function renderTopbar() {
  const tb = $("#topbar");
  if (!tb || !Store.db) return;
  const t = [...TABS, ADMIN_TAB].find((x) => x.id === UI.tab) || TABS[0];
  const p = aktifProfil();
  const anahtarVar = !!AI.anahtar;
  tb.innerHTML = `
    <div class="tb-title"><h1>${esc(UI.tab === "talepler" && UI.param ? "Talep Detayı" : t.ad)}</h1><span>${esc(UI.tab === "talepler" && UI.param ? UI.param : t.aciklama)}</span></div>
    <div class="tb-right">
      <label class="profile-pick" title="Aktif işletme profili">${icon("store", 15)}
        <select id="tb-profil" aria-label="Aktif işletme profili">${Store.db.profiller.map((x) => `<option value="${esc(x.id)}" ${p && x.id === p.id ? "selected" : ""}>${esc(x.ad)}</option>`).join("")}</select>
      </label>
      <button class="ai-chip ${anahtarVar ? "ok" : "warn"}" id="tb-ai" title="${esc(SAGLAYICILAR[AI.saglayici()].ad)}: ${anahtarVar ? "API anahtarı girildi" : "API anahtarı girilmedi"}">${icon(anahtarVar ? "sparkles" : "key", 14)}<span>${anahtarVar ? esc(AI.ayarlar().model || SAGLAYICILAR[AI.saglayici()].etiket) : esc(SAGLAYICILAR[AI.saglayici()].etiket) + ": anahtar yok"}</span></button>
      ${themeSwitch()}
    </div>`;
  $("#tb-profil").addEventListener("change", (e) => {
    aktifProfilSec(e.target.value);
  });
  $("#tb-ai").addEventListener("click", () => goTab("admin"));
  $$("[data-theme-set]", tb).forEach((b) => b.addEventListener("click", () => Theme.set(b.dataset.themeSet)));
}
function renderPage() {
  const el = $("#page");
  if (!el || !Store.db) return;
  el.className = "page page-" + UI.tab;
  const fn = Pages[UI.tab] || Pages.musteri;
  try {
    fn(el);
  } catch (e) {
    console.error(e);
    el.innerHTML = `<div class="empty">${icon("alert", 28)}<p>Ekran çizilemedi: ${esc(e.message)}</p></div>`;
  }
}
/* Veri olayları: kayıt durumu, profil ve talep değişiklikleri ekranlara yansır. */
Store.on((type, detail) => {
  if (type === "save") renderSaveState();
  if (type === "profil") {
    renderMenu();
    renderTopbar();
    renderPage();
  }
  if (type === "talep") {
    renderMenu();
    const pg = Pages[UI.tab];
    if (pg && pg.guncelle) pg.guncelle(detail);
  }
  if (type === "update") {
    renderBanners();
    updatePopup(detail);
  }
});

/* ---------- Sistem güncellemesi bildirimi (Rapor Sistemi'ndeki gibi; kullanıcı kararı 03.12.2026) ---------- */
const YENILEME_KEY = APP.kimlik + "-yenileme";
/** Açık sayfa veritabanı klasöründeki dosya mı? Tarayıcı tam yolu bilmez; yolun sonuna bakılır. */
function klasordekiDosyaMi() {
  let yol = location.pathname;
  try {
    yol = decodeURIComponent(yol);
  } catch {
    /* çözülemezse olduğu gibi */
  }
  return yol.endsWith(`/${CONFIG.beklenenKlasorAdi}/${CONFIG.htmlDosya}`);
}
/** Yenile sayfayı aynı dosyadan yükler: açık sayfa başka bir kopyaysa ve klasörde yeni sürüm varsa ayrıca söylenir. */
function eskiKopyaMi() {
  return !klasordekiDosyaMi() && !!Store._htmlVersion && versionCmp(Store._htmlVersion, APP.surum) > 0;
}
function renderBanners() {
  const el = $("#banners");
  if (!el) return;
  const out = [];
  // Uyarı açılır pencereyle verilir (updatePopup); pencere kapatılırsa hatırlatma olarak üstte bant kalır
  if (Store.newerVersion && UI.updateDismissed === Store.newerVersion)
    out.push(`<div class="banner warn" id="update-banner" role="alert">${icon("refresh", 18)}<div class="txt"><strong>Sistem güncellemesi yapılmıştır.</strong> Lütfen Yenile butonuna basınız. <span class="faint">(Açık sürüm ${esc(APP.surum)}, yeni sürüm ${esc(Store.newerVersion)})</span></div><button type="button" class="btn btn-sm" id="update-reload">${icon("refresh", 13)} Yenile</button></div>`);
  el.innerHTML = out.join("");
  const up = $("#update-reload", el);
  if (up)
    up.onclick = async () => {
      up.disabled = true;
      if (!(await reloadForUpdate())) up.disabled = false;
    };
}
/** Bekleyen kaydı yazar, açık ekranı oturum belleğine koyar ve sayfayı yeniler (ekrandan çıkmadan yeni sürüm).
    Analiz sürüyorsa önce sorar; yenilenmezse false döner. */
async function reloadForUpdate() {
  if (AI.calisan.size) {
    const ok = await confirmDialog("Analiz sürüyor", "Analiz sürüyor, yenilemek analizi yarıda keser. Yine de yenilensin mi?", { okLabel: "Yenile" });
    if (!ok) return false;
    // Yarıda kalan analiz talepte "İşlenemedi" olarak kalır; esnaf Yeniden Dene ile tekrarlar
    for (const id of AI.calisan) {
      const t = talepById(id);
      if (t) t.ai = { ...(t.ai || {}), hata: "Analiz sayfa yenilenirken yarıda kaldı.", hataKodu: "yarida", hataZamani: nowIso() };
    }
    Store.touch("talep-ai-hatasi", "Sistem güncellemesi için yenilendi; süren analiz yarıda kaldı");
  }
  if (Store.hasPending()) await Store.saveNow(); // girilen son değişiklik yazılmadan sayfa yenilenmez
  try {
    sessionStorage.setItem(YENILEME_KEY, JSON.stringify({ tab: UI.tab, param: UI.param, gorevFiltre: UI.pageState.gorevFiltre || null }));
  } catch {
    /* oturum belleği yoksa adres çubuğundaki #/sekme yeter */
  }
  location.reload();
  return true;
}
/** "Yenile" sonrası açılışta aynı ekrana döner (kayıt bir kez kullanılır). */
function ekraniGeriYukle() {
  let k = null;
  try {
    k = JSON.parse(sessionStorage.getItem(YENILEME_KEY) || "null");
    sessionStorage.setItem(YENILEME_KEY, "null");
  } catch {
    return;
  }
  if (!k || ![...TABS, ADMIN_TAB].some((t) => t.id === k.tab)) return;
  if (k.gorevFiltre) UI.pageState.gorevFiltre = k.gorevFiltre;
  goTab(k.tab, k.param || null);
}
/** Sistem güncellemesi açılır penceresi: her yeni sürüm için bir kez; Yenile ile sayfa yeni sürümle açılır. */
async function updatePopup(v) {
  if (!v || UI.updateShown === v || !$("#page")) return;
  UI.updateShown = v;
  const kopya = eskiKopyaMi()
    ? `<div class="callout tone-warning guncelleme-kopya" id="update-kopya">${icon("info", 16)}<span>Güncel sürüm: ${esc(CONFIG.varsayilanKlasor)} › ${esc(CONFIG.htmlDosya)}. Bu pencere başka bir kopyadan açılmış; güncel sürümü kısayoldan açın.</span></div>`
    : "";
  const r = await openModal({
    title: "Sistem Güncellemesi",
    size: "sm",
    body: `<div class="alert-body tone-warn" id="update-popup">${icon("refresh", 22)}<p><b>Sistem güncellemesi yapılmıştır, lütfen Yenile butonuna basınız.</b><br><span class="faint">Açık sürüm ${esc(APP.surum)} · yeni sürüm ${esc(v)}</span></p></div>${kopya}`,
    actions: [
      {
        label: "Yenile",
        cls: "btn-primary",
        icon: "refresh",
        handler: async (m) => {
          $$("button", m).forEach((b) => (b.disabled = true));
          if (!(await reloadForUpdate())) $$("button", m).forEach((b) => (b.disabled = false));
          return false;
        },
      },
    ],
  });
  if (r === null && Store.newerVersion === v) {
    UI.updateDismissed = v;
    renderBanners();
  }
}
window.addEventListener("beforeunload", (e) => {
  if (Store.hasPending()) {
    Store.saveNow();
    e.preventDefault();
  }
});
window.addEventListener("hashchange", () => {
  if (!$("#page")) return;
  hashOku();
  renderMenu();
  renderTopbar();
  renderPage();
});

/* ---------- Ortak parçalar ---------- */
function badge(text, tone = "neutral", variant = "") {
  return `<span class="ui-badge" data-tone="${tone}"${variant ? ` data-variant="${variant}"` : ""}>${esc(text)}</span>`;
}
const DURUM_TON = { yeni: "info", yanitlandi: "warning", islemde: "accent", tamamlandi: "success" };
const ACILIYET_TON = { dusuk: "neutral", orta: "warning", yuksek: "danger" };
function durumRozeti(t) {
  if (AI.calisan.has(t.id)) return `<span class="ui-badge" data-tone="info" data-variant="busy"><span class="mini-spin"></span>Analiz ediliyor</span>`;
  if (t.ai?.hata) return badge("İşlenemedi", "danger", "status"); // durum "yeni" kalır (sözleşme §3)
  return badge(DURUM_AD[t.durum] || t.durum, DURUM_TON[t.durum], "status");
}
function avatar(m, size = 32) {
  return `<span class="avatar" style="--av:${esc(m?.renk || "#8899aa")};width:${size}px;height:${size}px">${esc(initials(m?.ad))}</span>`;
}
function alanEtiketi(profil, alan) {
  return profilAlanlari(profil).find((a) => a.alan === alan)?.etiket || alan;
}
