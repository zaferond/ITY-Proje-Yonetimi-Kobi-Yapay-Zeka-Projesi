"use strict";
/* Başlangıç: açılış akışı (klasör → veritabanı → kabuk). */
boot().catch((e) => {
  console.error(e);
  const r = document.getElementById("root");
  if (r) r.innerHTML = `<div class="loading"><div class="boot-hint" style="display:block" role="alert"><b>Uygulama başlatılamadı:</b> ${esc(e.message || e)}</div></div>`;
});
