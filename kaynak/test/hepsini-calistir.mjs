// Tüm testleri sırayla çalıştırır (önce paketler: python3 kaynak/build.py). Biri başarısızsa çıkış kodu 1.
//   node hepsini-calistir.mjs            hepsi
//   node hepsini-calistir.mjs --agsiz    internet gerektiren gercek-api.mjs atlanır
import { spawnSync } from "node:child_process";
import path from "node:path";
import { HERE, PROJ } from "./ortam.mjs";

const agsiz = process.argv.includes("--agsiz");
const paket = spawnSync("python3", [path.join(PROJ, "kaynak", "build.py"), "--yerel"], { stdio: "inherit" });
if (paket.status !== 0) process.exit(1);

// Uçtan uca test iki sağlayıcı için ayrı ayrı çalışır
const TESTLER = ["windows-denetim.py", "birim.mjs", "kritik-akislar.mjs", "ogrenme-akisi.mjs", "uctan-uca.mjs gemini", "uctan-uca.mjs anthropic", "profil-akisi.mjs", "gorev-akisi.mjs", "surum-guncelleme.mjs", "giris-ekrani.mjs", "ekranlar.mjs", ...(agsiz ? [] : ["gercek-api.mjs"])];
const sonuclar = [];
for (const t of TESTLER) {
  console.log(`\n=== ${t} ===`);
  const bas = Date.now();
  const [dosya, ...arg] = t.split(" ");
  const calistirici = dosya.endsWith(".py") ? "python3" : process.execPath;
  const r = spawnSync(calistirici, [path.join(HERE, dosya), ...arg], { stdio: "inherit", cwd: HERE });
  sonuclar.push([t, r.status === 0, ((Date.now() - bas) / 1000).toFixed(1)]);
}
console.log("\n=== Özet ===");
for (const [t, ok, sn] of sonuclar) console.log(`  ${ok ? "GEÇTİ " : "KALDI "} ${t} (${sn} sn)`);
process.exit(sonuclar.every((x) => x[1]) ? 0 : 1);
