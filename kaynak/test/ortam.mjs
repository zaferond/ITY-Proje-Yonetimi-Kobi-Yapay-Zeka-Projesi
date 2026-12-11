// Test betiklerinin ortak ortamı. Testler DERLENMİŞ esnafasistani.html üzerinde çalışır: önce python3 kaynak/build.py.
//   CHROME_YOLU  Chrome çalıştırılabilir dosyası (varsayılan: macOS kurulum yolu)
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

export const HERE = path.dirname(fileURLToPath(import.meta.url));
export const PROJ = path.resolve(HERE, "..", "..");
export const CHROME = process.env.CHROME_YOLU || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
/** Derlenmiş dosyanın adı (tek kaynak: kaynak/build.py OUT_NAME). */
export const HTML = fs.readFileSync(path.join(HERE, "..", "build.py"), "utf8").match(/^OUT_NAME = "([^"]+)"/m)[1];

/** Koşul doğru olana dek yoklar. page.waitForFunction eval kullandığı için CSP'ye takılır; evaluate takılmaz. */
export async function bekle(page, fn, arg, { timeout = 20000, aralik = 100 } = {}) {
  const son = Date.now() + timeout;
  for (;;) {
    if (await page.evaluate(fn, arg)) return;
    if (Date.now() > son) throw new Error("bekle: zaman aşımı — " + String(fn).slice(0, 140));
    await new Promise((r) => setTimeout(r, aralik));
  }
}
/** kaynak/test/cikti-<ad> klasörünü boş hazırlar. */
export function ciktiKlasoru(ad) {
  const dir = path.join(HERE, "cikti-" + ad);
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  return dir;
}
/** Proje kökünü yerel HTTP ile sunar (OPFS güvenli bağlam ister; localhost güvenli sayılır). */
export async function sunucu(port) {
  const s = spawn("python3", ["-I", "-m", "http.server", String(port), "--bind", "127.0.0.1"], { cwd: PROJ, stdio: "ignore" });
  await new Promise((r) => setTimeout(r, 700));
  return { url: `http://127.0.0.1:${port}/${HTML}`, kapat: () => s.kill() };
}
/** Chrome + bağlam; showDirectoryPicker OPFS içindeki KobiYapayZekaProjesi klasörüyle taklit edilir. */
export async function tarayici({ viewport = { width: 1440, height: 900 } } = {}) {
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const ctx = await browser.newContext({ viewport, locale: "tr-TR", timezoneId: "Europe/Istanbul", acceptDownloads: true });
  await ctx.addInitScript(() => {
    window.showDirectoryPicker = async () => (await navigator.storage.getDirectory()).getDirectoryHandle("KobiYapayZekaProjesi", { create: true });
  });
  return { browser, ctx };
}
/** Sayfadaki JS hatalarını toplar (CSP ihlalleri dahil). */
export function hataTopla(page, liste) {
  page.on("pageerror", (e) => liste.push("pageerror: " + e.message));
  page.on("console", (m) => {
    if (m.type() !== "error") return;
    const t = m.text();
    // Beklenen ağ hataları (401 testi vb.) ayrıca denetlenir; burada yalnız JS/CSP hataları sayılır
    if (/Failed to load resource/.test(t)) return;
    liste.push("console: " + t);
  });
}
/** Açılış: Klasörü Seç → (veritabanı yoksa) Örnek verilerle oluştur → kabuk. */
export async function acVeKur(page, url, tur = "ornek") {
  await page.goto(url);
  await page.locator("#btn-klasor").click();
  // Veritabanı yoksa oluşturma penceresi, varsa doğrudan kabuk açılır
  const ilk = await Promise.race([
    page.locator(".modal").waitFor().then(() => "modal"),
    page.locator("#side-nav").waitFor().then(() => "kabuk"),
  ]);
  if (ilk === "modal") {
    await page.locator(`input[name=db-tur][value=${tur}]`).check();
    await page.getByRole("button", { name: "Oluştur" }).click();
  }
  await page.locator("#side-nav").waitFor();
}
let _ok = true;
export function check(c, m) {
  console.log(c ? "  ✓" : "  ✗", m);
  if (!c) _ok = false;
}
export const sonuc = () => _ok;
