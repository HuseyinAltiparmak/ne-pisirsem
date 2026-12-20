"use strict";

for (const panel of document.querySelectorAll(".shopping")) {
  const rows = Array.from(panel.querySelectorAll(".shop-row"));
  const clear = panel.querySelector(".shop-clear");
  const copy = panel.querySelector(".shop-copy");
  const status = panel.querySelector(".shop-status");
  const fallback = panel.querySelector("textarea");
  const extras = panel.querySelector(".shop-optional input");
  const optional = rows.filter(row => row.hasAttribute("data-optional"));
  extras.parentElement.hidden = !optional.length;
  const left = () => rows.filter(row => !row.hidden && !row.querySelector("input").checked);
  panel.querySelector(".shop-actions").hidden = false;
  function refresh() {
    optional.forEach(row => row.hidden = !extras.checked);
    const remaining = left().length;
    panel.querySelector(".shop-count").textContent = remaining ? remaining + " kaldı" : "Tamamlandı";
    copy.disabled = remaining === 0;
    clear.disabled = !rows.some(row => row.querySelector("input").checked) && !extras.checked;
    status.textContent = "";
    fallback.hidden = true;
  }
  panel.addEventListener("change",refresh);
  clear.addEventListener("click", () => {
    extras.checked = false;
    for (const row of rows) row.querySelector("input").checked = false;
    refresh();
  });
  copy.addEventListener("click", async () => {
    const menu = panel.closest(".plan").querySelector("h2").textContent;
    const lines = left().map(row => "• " + row.querySelector(".shop-label").textContent.trim() +
      " — " + row.querySelector("b").textContent.trim());
    const content = [menu, ...lines].join("\n");
    try {
      await navigator.clipboard.writeText(content);
      fallback.hidden = true;
      status.textContent = "Kalan liste kopyalandı.";
    } catch {
      fallback.value = content;
      fallback.hidden = false;
      fallback.focus();
      fallback.select();
      status.textContent = "Otomatik kopyalama kapalı. Seçili listeyi elle kopyalayabilirsin.";
    }
  });
  refresh();
}
