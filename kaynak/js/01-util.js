"use strict";
/* Ortak yardımcılar: DOM, metin normalize, tarih, ikonlar, bildirim ve modal pencereler.
   Saf fonksiyonlar (fold, ymd, tarih yardımcıları) DOM'a dokunmaz; 03-asistan.js ve testler de kullanır. */

/* kimlik: uygulamanın kimliği. veritabani.json'a "uygulama" olarak yazılır (başka uygulamanın veritabanı açılmaz) ve
   tarayıcıdaki tüm kayıt adları (IndexedDB, localStorage) bundan türetilir. Rapor Sistemi'nin kodundan türetildiği
   için kimlik farklıdır; aynı tarayıcıda iki sistem klasör ve tercih paylaşmaz. */
const APP = { ad: "Esnaf Asistanı", surum: "__VERSION__", kimlik: "esnaf-asistani" }; // sürüm derlemede build.py VERSION'dan gelir

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const pad2 = (n) => String(n).padStart(2, "0");
const kopya = (o) => JSON.parse(JSON.stringify(o));

/** Söz ms içinde sonuçlanmazsa "TimeoutError" ile reddedilir. */
function withTimeout(promise, ms, what = "İşlem") {
  let t;
  return Promise.race([promise, new Promise((_, rej) => (t = setTimeout(() => rej(new DOMException(`${what} ${Math.round(ms / 1000)} sn içinde yanıt vermedi.`, "TimeoutError")), ms)))]).finally(() => clearTimeout(t));
}

/** Türkçe duyarsız karşılaştırma anahtarı: "Çikolatalı  YAŞ" → "cikolatali yas". */
function fold(s) {
  return String(s ?? "")
    .replace(/İ/g, "i")
    .replace(/I/g, "ı")
    .toLocaleLowerCase("tr-TR")
    .replace(/ı/g, "i")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}
/** Metinden ASCII kimlik: "Saç Kesimi" → "sac_kesimi". */
function slug(s, ayrac = "_") {
  return fold(s).replace(/\s+/g, ayrac).slice(0, 40) || "x";
}

/* ---------- Tarih ---------- */
function ymd(d) {
  return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate());
}
/** Yerel saatle ISO 8601 (saat dilimi ofsetli): 2026-12-05T14:32:00+03:00 (sözleşme §1). */
function yerelIso(d = new Date()) {
  const off = -d.getTimezoneOffset();
  const sign = off >= 0 ? "+" : "-";
  const a = Math.abs(off);
  return ymd(d) + "T" + pad2(d.getHours()) + ":" + pad2(d.getMinutes()) + ":" + pad2(d.getSeconds()) + sign + pad2(Math.floor(a / 60)) + ":" + pad2(a % 60);
}
const nowIso = () => yerelIso(new Date());
const GUNLER = ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"];
const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
/** ISO zaman damgasının yazıldığı yerel takvim günü ve saati (ofset ne olursa olsun metindeki değer). */
function isoParcala(iso) {
  const m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/);
  if (!m) return null;
  const tarih = `${m[1]}-${m[2]}-${m[3]}`;
  const gun = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).getUTCDay();
  return { tarih, saat: m[4] ? `${m[4]}:${m[5]}` : null, gun: GUNLER[gun], gunNo: gun };
}
function fmtTarih(s) {
  const m = String(s || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
  return m ? `${m[3]}.${m[2]}.${m[1]}` : String(s ?? "");
}
function fmtZaman(iso, { tarihli = "auto" } = {}) {
  const p = isoParcala(iso);
  if (!p) return "—";
  const bugun = ymd(new Date());
  if (tarihli === "auto" && p.tarih === bugun) return p.saat || "";
  return fmtTarih(p.tarih) + (p.saat ? " " + p.saat : "");
}
/** ISO tarih/zaman dizesini tam gün kaydırır; saat ve ofset korunur: ("2026-12-16T15:30:00+03:00", -14) → "2026-12-02T15:30:00+03:00". */
function tarihKaydir(s, gun) {
  if (!gun || typeof s !== "string") return s;
  const m = s.match(/^(\d{4})-(\d{2})-(\d{2})(.*)$/);
  if (!m) return s;
  const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3] + gun));
  return d.getUTCFullYear() + "-" + pad2(d.getUTCMonth() + 1) + "-" + pad2(d.getUTCDate()) + m[4];
}
/** İki YYYY-MM-DD arasındaki gün farkı (b − a). */
function gunFarki(a, b) {
  const p = (x) => {
    const m = String(x || "").match(/^(\d{4})-(\d{2})-(\d{2})/);
    return m ? Date.UTC(+m[1], +m[2] - 1, +m[3]) : NaN;
  };
  return Math.round((p(b) - p(a)) / 86400000);
}
/** Zaman damgasına göre artan sıralama karşılaştırıcısı; eşitlikte (Array.sort kararlı) dizideki sıra korunur. */
function zamanSirasi(a, b) {
  const x = Date.parse(a.zaman), y = Date.parse(b.zaman);
  if (isFinite(x) && isFinite(y)) return x - y;
  return String(a.zaman || "").localeCompare(String(b.zaman || ""));
}
const fmtNum = (n, d = 0) =>
  n === null || n === undefined || !isFinite(n) ? "—" : Number(n).toLocaleString("tr-TR", { maximumFractionDigits: d, minimumFractionDigits: d });
const fmtPct = (n, d = 0) => (n === null || n === undefined || !isFinite(n) ? "—" : "%" + fmtNum(n * 100, d));

function debounce(fn, ms) {
  let t;
  return (...a) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...a), ms);
  };
}
const TR_COLLATOR = new Intl.Collator("tr-TR");
function initials(name) {
  return String(name || "?").split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toLocaleUpperCase("tr-TR")).join("");
}
/** Dosya indirme (yedek, ölçüm JSON). */
function indir(ad, metin, tur = "application/json") {
  const url = URL.createObjectURL(new Blob([metin], { type: tur + ";charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = ad;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

/* ---------- İkonlar (Lucide, ISC lisansı) ---------- */
const ICON_PATHS = {
  phone: '<rect width="14" height="20" x="5" y="2" rx="2" ry="2"/><path d="M12 18h.01"/>',
  inbox: '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
  store: '<path d="m2 7 4.41-4.41A2 2 0 0 1 7.83 2h8.34a2 2 0 0 1 1.42.59L22 7"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="M15 22v-4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4"/><path d="M2 7h20"/><path d="M22 7v3a2 2 0 0 1-2 2a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 16 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 12 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 8 12a2.7 2.7 0 0 1-1.59-.63.7.7 0 0 0-.82 0A2.7 2.7 0 0 1 4 12a2 2 0 0 1-2-2V7"/>',
  split: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M12 3v18"/>',
  shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
  send: '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
  sparkles: '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/><path d="M20 3v4"/><path d="M22 5h-4"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  check: '<polyline points="20 6 9 17 4 12"/>',
  checkCircle: '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
  copy: '<rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  folder: '<path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.93a2 2 0 0 1-1.66-.9l-.82-1.2A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13c0 1.1.9 2 2 2Z"/>',
  database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
  key: '<circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>',
  clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
  user: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
  userPlus: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="19" x2="19" y1="8" y2="14"/><line x1="22" x2="16" y1="11" y2="11"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
  moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  chevronLeft: '<path d="m15 18-6-6 6-6"/>',
  chevronRight: '<path d="m9 18 6-6-6-6"/>',
  menu: '<line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="18" y2="18"/>',
  list: '<path d="M3 12h.01"/><path d="M3 18h.01"/><path d="M3 6h.01"/><path d="M8 12h13"/><path d="M8 18h13"/><path d="M8 6h13"/>',
  gauge: '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
  play: '<polygon points="6 3 20 12 6 21 6 3"/>',
  history: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" x2="9" y1="12" y2="12"/>',
  eye: '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
  eyeOff: '<path d="M9.9 4.24A9.1 9.1 0 0 1 12 4c7 0 10 8 10 8a13.2 13.2 0 0 1-1.67 2.68"/><path d="M6.61 6.61A13.5 13.5 0 0 0 2 12s3 8 10 8a9.7 9.7 0 0 0 5.39-1.61"/><path d="M14.12 14.12a3 3 0 1 1-4.24-4.24"/><path d="m2 2 20 20"/>',
  wifiOff: '<path d="M12 20h.01"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/><path d="M5 12.859a10 10 0 0 1 5.17-2.69"/><path d="M19 12.859a10 10 0 0 0-2.007-1.523"/><path d="M2 8.82a15 15 0 0 1 4.177-2.643"/><path d="M22 8.82a15 15 0 0 0-11.288-3.764"/><path d="m2 2 20 20"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  chat: '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
  clipboard: '<rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/><path d="M8 11h.01"/><path d="M8 16h.01"/>',
  forward: '<polyline points="15 14 20 9 15 4"/><path d="M4 20v-7a4 4 0 0 1 4-4h12"/>',
  arrowRight: '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  note: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M8 9h8"/><path d="M8 13h5"/>',
  undo: '<path d="M3 7v6h6"/><path d="M21 17a9 9 0 0 0-9-9 9 9 0 0 0-6 2.3L3 13"/>',
  ban: '<circle cx="12" cy="12" r="10"/><path d="m4.9 4.9 14.2 14.2"/>',
  calendar: '<rect width="18" height="18" x="3" y="4" rx="2" ry="2"/><line x1="16" x2="16" y1="2" y2="6"/><line x1="8" x2="8" y1="2" y2="6"/><line x1="3" x2="21" y1="10" y2="10"/>',
  more: '<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>',
  bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
  grip: '<circle cx="9" cy="12" r="1"/><circle cx="9" cy="5" r="1"/><circle cx="9" cy="19" r="1"/><circle cx="15" cy="12" r="1"/><circle cx="15" cy="5" r="1"/><circle cx="15" cy="19" r="1"/>',
  pause: '<rect x="14" y="4" width="4" height="16" rx="1"/><rect x="6" y="4" width="4" height="16" rx="1"/>',
  swap: '<path d="M8 3 4 7l4 4"/><path d="M4 7h16"/><path d="m16 21 4-4-4-4"/><path d="M20 17H4"/>',
};
function icon(name, size = 16, cls = "") {
  return `<svg class="ic ${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON_PATHS[name] || ""}</svg>`;
}
/** Uygulama logosu: konuşma balonu + onay işareti (uydurma marka; WhatsApp logosu kullanılmaz). */
function appLogo(size = 28) {
  return `<svg class="app-logo" width="${size}" height="${size}" viewBox="0 0 64 64" aria-hidden="true"><rect width="64" height="64" rx="14" fill="#234f7a"/><path d="M14 20a6 6 0 0 1 6-6h24a6 6 0 0 1 6 6v16a6 6 0 0 1-6 6H28l-10 8v-8h-2a6 6 0 0 1-2-2z" fill="#fff"/><path d="M24 28l5 5 11-11" fill="none" stroke="#234f7a" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
}

/* ---------- Bildirim (toast) ---------- */
/** Bildirim. eylem: { etiket, fn } verilirse bildirimde bir düğme olur (ör. "Talebi aç"). */
function toast(msg, type = "info", ms = 4200, { eylem = null } = {}) {
  let host = $("#toasts");
  if (!host) {
    host = document.createElement("div");
    host.id = "toasts";
    host.setAttribute("role", "status");
    host.setAttribute("aria-live", "polite");
    document.body.appendChild(host);
  }
  const el = document.createElement("div");
  el.className = "toast toast-" + type;
  const ic = { info: "info", ok: "check", warn: "alert", err: "alert" }[type] || "info";
  el.innerHTML = icon(ic, 16) + `<span>${esc(msg)}</span>` + (eylem ? `<button type="button" class="toast-btn">${esc(eylem.etiket)}</button>` : "");
  if (eylem)
    el.querySelector(".toast-btn").addEventListener("click", () => {
      el.remove();
      eylem.fn();
    });
  host.appendChild(el);
  while (host.children.length > 3) host.firstElementChild.remove();
  requestAnimationFrame(() => el.classList.add("show"));
  setTimeout(() => {
    el.classList.remove("show");
    setTimeout(() => el.remove(), 300);
  }, ms);
}

/* ---------- Modal ---------- */
/** openModal({title, body (html), size, actions:[{label, cls, value, handler}], onMount}) → Promise<value>. Escape ve "X" → null. */
function openModal({ title, subtitle = "", body = "", size = "md", actions = [], onMount, dismissable = true }) {
  return new Promise((resolve) => {
    const wrap = document.createElement("div");
    wrap.className = "modal-backdrop";
    wrap.innerHTML = `
      <div class="modal modal-${size}" role="dialog" aria-modal="true" aria-label="${esc(title)}">
        <div class="modal-head">
          <div><h3>${esc(title)}</h3>${subtitle ? `<p>${esc(subtitle)}</p>` : ""}</div>
          ${dismissable ? `<button class="iconbtn" data-close aria-label="Kapat">${icon("x", 18)}</button>` : ""}
        </div>
        <div class="modal-body">${body}</div>
        ${actions.length ? `<div class="modal-foot">${actions.map((a, i) => `<button class="btn ${a.cls || ""}" data-act="${i}">${a.icon ? icon(a.icon, 15) : ""}${esc(a.label)}</button>`).join("")}</div>` : ""}
      </div>`;
    const opener = document.activeElement;
    document.body.appendChild(wrap);
    const modal = $(".modal", wrap);
    modal.tabIndex = -1;
    let done = false;
    const close = (v) => {
      if (done) return;
      done = true;
      document.removeEventListener("keydown", onKey);
      wrap.classList.remove("show");
      setTimeout(() => wrap.remove(), 150);
      if (opener && opener.isConnected && opener !== document.body) opener.focus({ preventScroll: true });
      resolve(v);
    };
    const onKey = (e) => {
      if (wrap !== $$(".modal-backdrop").at(-1)) return;
      if (e.key === "Escape" && dismissable) close(null);
    };
    document.addEventListener("keydown", onKey);
    wrap.addEventListener("mousedown", (e) => {
      if (e.target === wrap && dismissable) close(null);
    });
    $$("[data-close]", wrap).forEach((b) => b.addEventListener("click", () => close(null)));
    $$("[data-act]", wrap).forEach((b) =>
      b.addEventListener("click", async () => {
        const a = actions[+b.dataset.act];
        if (a.handler) {
          const r = await a.handler(modal, close);
          if (r === false) return;
        }
        close(a.value !== undefined ? a.value : a.label);
      }),
    );
    requestAnimationFrame(() => wrap.classList.add("show"));
    if (onMount) onMount(modal, close);
    const first = $$("input:not([type=hidden]):not([disabled]), select, textarea", modal).find((x) => x.offsetParent !== null);
    setTimeout(() => !done && (first || modal).focus({ preventScroll: true }), 30);
  });
}
function confirmDialog(title, message, { okLabel = "Onayla", danger = false } = {}) {
  return openModal({
    title,
    size: "sm",
    body: `<p class="confirm-text">${message}</p>`,
    actions: [
      { label: "Vazgeç", value: false },
      { label: okLabel, cls: danger ? "btn-danger" : "btn-primary", value: true },
    ],
  }).then((v) => v === true);
}
function alertDialog(title, message, { tone = "warn" } = {}) {
  return openModal({
    title,
    size: "sm",
    body: `<div class="alert-body tone-${tone}">${icon(tone === "ok" ? "check" : "alert", 22)}<p>${message}</p></div>`,
    actions: [{ label: "Tamam", cls: "btn-primary", value: true }],
  });
}
/** Tek alanlı metin sorusu. */
function promptDialog(title, label, { value = "", placeholder = "", okLabel = "Tamam" } = {}) {
  return openModal({
    title,
    size: "sm",
    body: `<label class="field"><span>${esc(label)}</span><input type="text" id="prompt-in" value="${esc(value)}" placeholder="${esc(placeholder)}"></label>`,
    actions: [
      { label: "Vazgeç", value: null },
      { label: okLabel, cls: "btn-primary", handler: (m, close) => (close($("#prompt-in", m).value.trim() || null), false) },
    ],
    onMount: (m, close) => $("#prompt-in", m).addEventListener("keydown", (e) => e.key === "Enter" && close(e.target.value.trim() || null)),
  });
}
