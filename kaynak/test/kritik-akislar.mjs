// Dağıtılan HTML'in gerçek iş kurallarıyla çevrimdışı regresyon kontrolleri.
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";

const html = fs.readFileSync(new URL("../../esnafasistani.html", import.meta.url), "utf8");
const kod = html.slice(html.indexOf("const GOMULU ="), html.indexOf("/* ===== 05-app.js"));
const ortam = vm.createContext({ console, setTimeout, clearTimeout, DOMException, AbortController });
const app = vm.runInContext(kod + `
  Store.touch = Store.emit = () => {};
  ({ APP, GOMULU, Store, AI, yeniDB, ornekVeriEkle, ornekVeriKopyasi, musteriEkle, mesajGonder, talepOnayla,
     aktarimEngeli, talepBilgiGuncelle, gorevOlustur, profileOgren, sonucDogrula, olcumKarsilastir, olcumCalistir })
`, ortam);
const { Store, AI } = app;
console.log("Sürüm", app.APP.surum, "SHA-256", createHash("sha256").update(html).digest("hex"));
let n = 0;
function kontrol(sonuc, ad) {
  assert.ok(sonuc, ad);
  n++;
  console.log("  ✓", ad);
}
const db = Store.db = app.yeniDB("bos");
const p = db.profiller.find(x => x.id === "pastane");
const mus = app.musteriEkle(p.id, "Deneme");
const once = JSON.stringify(db);
kontrol(!app.ornekVeriEkle(db) && JSON.stringify(db) === once, "Kimlik çakışmasında hiçbir dizi değişmedi");
const demo = app.yeniDB("ornek");
const ilk = JSON.stringify(demo);
kontrol(!app.ornekVeriEkle(demo) && JSON.stringify(demo) === ilk, "Yinelenen yükleme kayıtları değiştirmedi");
for (const [gun, tarih, metin] of [[12,"2026-12-15","15 Aralık Salı"], [21,"2026-12-24","24 Aralık Perşembe"]]) {
  const o = app.ornekVeriKopyasi(new Date(2026,11,gun)).veri;
  const t = o.talepler.find(x => x.id === "t-000001");
  kontrol(t.bilgiler.tarih === tarih && t.ozet.includes(metin.split(" ").slice(0,2).join(" ")) &&
    t.gonderilenCevap.includes(metin) && o.gorevler.find(g => g.talepId === t.id).sonTarih === tarih, "Örnek konuşma ve görev aynı tarihte " + tarih);
}
const analizler = [];
const client = { saglayici: "gemini", async uret(profil, girdi) {
  analizler.push(girdi);
  await Promise.resolve();
  const bilgiler = {urun: "Çikolatalı Yaş Pasta", tarih: "2026-12-18", adet: 1, saat: girdi.metin.includes("14:00") ? "14:00" : null};
  return {metin: JSON.stringify({ tur:"siparis", bilgiler, cevap_onerisi:"Peki", ozet:girdi.metin }),meta:{model:"kontrol"}};
}};
AI.client = () => client;
const t = app.mesajGonder(mus.id, "Yaş pasta").talep;
app.mesajGonder(mus.id, "Saat 14:00 olsun");
kontrol(!app.talepOnayla(t.id, "Eski yanıt"), "Analiz sürerken eski yanıt gönderilemedi");
await new Promise(resolve => setImmediate(resolve));
kontrol(analizler.length === 2 && analizler[1].gecmis[0].metin === "Yaş pasta" && t.bilgiler.saat === "14:00" &&
  !t.eksikBilgiler.length && !AI.calisan.size, "İkinci mesaj geçmişle işlendi ve saat tamamlandı");
kontrol(!app.gorevOlustur(t.id), "Yanıtsız talep birime gidemedi");
app.talepOnayla(t.id, "Onaylandı");
for (const v of [0,-1,1.5]) {
  kontrol(app.talepBilgiGuncelle(t.id,"adet",v) === false && t.bilgiler.adet === 1 &&
    app.sonucDogrula({tur:"siparis",bilgiler:{adet:v}},p).bilgiler.adet === null, "Elle ve modelden geçersiz adet reddedildi " + v);
}
t.bilgiler.adet = 0;
kontrol(app.aktarimEngeli(t) === "bilgi" && !app.gorevOlustur(t.id), "Eski kayıtta sıfır adetle aktarım engellendi");
app.talepBilgiGuncelle(t.id,"adet",2);
kontrol(!!app.gorevOlustur(t.id), "Düzeltilmiş sipariş aktarılabildi");
const profil = {id:"deneme",katalog:[],sss:[]};
app.profileOgren(profil,{talepId:"t1",konu:"Fıstıklı pasta fiyatı",urun:"Fıstıklı pasta",cevap:"Teslimat 80 TL, pasta 950 TL."});
kontrol(!profil.katalog.length, "Teslimat ücreti ürün fiyatı olarak kaydedilmedi");
profil.imza = "Kargo 80 TL";
app.profileOgren(profil,{talepId:"t2",konu:"Pasta",urun:"Pasta",cevap:"Pasta 950 TL.\nKargo 80 TL"});
kontrol(!profil.katalog.length, "İmza temizliği çoklu tutarı tek fiyata çevirmedi");
kontrol(!app.olcumKarsilastir({bilgiler:{urun:"Çikolatalı Yaş Pasta"}},{bilgiler:{urun:"pasta"}}).dogruAlan, "Genel ad tam ürün puanı almadı");
for (const profil of db.profiller) {
  const set = app.GOMULU.testSeti[profil.id];
  const olc = ornekler => app.olcumCalistir({client,profil,testSeti:{ornekler}});
  const deneme = await olc(set.ornekler.slice(0,1));
  kontrol(deneme.deneme && !deneme.nihai && !deneme.kismi, profil.id + " tek örnek yalnız deneme");
  const tam = await olc(set.ornekler);
  kontrol(tam.nihai && tam.sonuclar.every(x => Array.isArray(x.alanlar)), profil.id + " tam set ve alan ayrıntıları");
  const tekrar = await olc([...set.ornekler.slice(1), set.ornekler[1]]);
  kontrol(!tekrar.nihai, profil.id + " yinelenen kimlik tam set sayılmadı");
}
console.log(n, "kontrol geçti. Taklit yanıtlar model performansı ölçmez.");
