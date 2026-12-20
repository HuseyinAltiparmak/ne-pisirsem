"use strict";

(() => {
  const form = document.querySelector("#kitchen-form");
  if (!form) return;
  const select = (q) => document.querySelector(q);
  const foods = Array.from(form.querySelectorAll('[name="malzeme"]'));
  const tools = Array.from(form.querySelectorAll('[name="arac"]'));
  const search = select("#food-search");
  const note = select("#search-note");
  const box = select("#food-options");
  const show = select("#show-foods");
  const clear = select("#clear-foods");
  const all = select("#all-tools");
  const counter = select("#food-counter");
  const noFood = select("#pick-food");
  const results = select(".pantry-results");
  const tabs = select(".k-tabs");
  const limit = 14;
  let expanded = false;
  const normalize = (s) => s.toLocaleLowerCase("tr-TR").replaceAll("ı", "i")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
  const names = foods.map(node => normalize(node.parentElement.textContent));
  const fingerprint = () => new URLSearchParams(new FormData(form)).toString();
  const initial = fingerprint();

  function refreshFoods() {
    const words = normalize(search.value).split(/\s+/);
    const filtering = Boolean(words[0]);
    const count = foods.filter(node => node.checked).length;
    let visible = 0;
    foods.forEach((node, index) => {
      const match = filtering ? words.every(word => names[index].includes(word)) :
        expanded || index < limit || node.checked;
      node.parentElement.hidden = !match;
      if (match) visible++;
    });
    note.hidden = !filtering || visible !== 0;
    note.textContent = note.hidden ? "" : "Eşleşen malzeme yok. Daha kısa bir adla ara.";
    counter.textContent = count + " seçili";
    counter.hidden = false;
    clear.hidden = !count;
    show.hidden = filtering || foods.length <= limit;
    show.setAttribute("aria-expanded", String(expanded));
    show.textContent = expanded ? "Daha az göster" : "Tümünü göster (" + foods.length + ")";
    if (count) noFood.hidden = true;
  }
  function refreshTools() {
    all.hidden = !tools.length;
    all.textContent = tools.every(node => node.checked) ? "Tümünü kaldır" : "Tümünü seç";
  }
  function refresh() {
    refreshFoods();
    refreshTools();
    if (results) {
      results.hidden = fingerprint() !== initial;
      select(".k-stale").hidden = !results.hidden;
    }
  }
  function clearSearch() {
    search.value = "";
    box.scrollTop = 0;
  }
  select(".food-search").hidden = false;
  search.addEventListener("input", () => {
    box.scrollTop = 0;
    refreshFoods();
  });
  search.addEventListener("keydown", event => {
    if (event.isComposing || event.key !== "Enter") return;
    event.preventDefault();
    const term = normalize(search.value);
    const exact = foods.find((node, i) => term && names[i] === term);
    const first = foods.find(node => !node.parentElement.hidden && !node.checked);
    const chosen = exact || first;
    if (term && chosen) {
      chosen.checked = true;
      clearSearch();
      refresh();
    }
  });
  show.addEventListener("click", () => {
    expanded = !expanded;
    box.scrollTop = 0;
    refreshFoods();
  });
  clear.addEventListener("click", () => {
    foods.forEach(node => node.checked = false);
    clearSearch();
    refresh();
  });
  all.addEventListener("click", () => {
    const state = !tools.every(node => node.checked);
    tools.forEach(node => node.checked = state);
    refresh();
  });
  form.addEventListener("change", event => {
    if (event.target.name === "malzeme" && event.target.checked && search.value) clearSearch();
    refresh();
  });
  form.elements.sure.addEventListener("input", refresh);
  form.addEventListener("submit", event => {
    if (!foods.some(node => node.checked)) {
      event.preventDefault();
      noFood.hidden = false;
      search.focus({preventScroll:true});
      noFood.scrollIntoView({block:"center"});
    }
  });
  if (tabs) {
    tabs.hidden = false;
    tabs.addEventListener("click", event => {
      const picked = event.target.closest("[data-gap]");
      if (!picked || picked.disabled) return;
      tabs.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", String(b === picked)));
      results.querySelectorAll("[data-missing]").forEach(card => {
        card.hidden = picked.dataset.gap !== "all" && card.dataset.missing !== picked.dataset.gap;
      });
    });
  }
  const info = select(".kitchen-help");
  document.addEventListener("click", e => { if (!info.contains(e.target)) info.open = false; });
  document.addEventListener("keydown", e => { if (e.key === "Escape") info.open = false; });
  window.addEventListener("pageshow", refresh);
  refresh();
})();
