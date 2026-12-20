"use strict";

const one = (selector) => document.querySelector(selector);
const many = (selector) => Array.from(document.querySelectorAll(selector));

function navigation() {
  const burger = one(".burger");
  const nav = one("#nav");
  function openMenu(visible) {
    nav.classList.toggle("open", visible);
    burger.setAttribute("aria-expanded", visible);
    burger.setAttribute("aria-label", visible ? "Menüyü kapat" : "Menüyü aç");
    burger.querySelector("use").setAttribute("href", visible ? "#ic-cross" : "#ic-burger");
  }
  burger.addEventListener("click", () => openMenu(!nav.classList.contains("open")));
  document.addEventListener("click", e => { if (!burger.contains(e.target)) openMenu(false); });
  document.addEventListener("keydown", e => { if (e.key === "Escape") openMenu(false); });
  one("#print")?.addEventListener("click", () => window.print());
  one("#back")?.addEventListener("click", event => {
    if (!document.referrer || history.length < 2) return;
    const from = new URL(document.referrer);
    if (from.origin === location.origin && ["/", "/ogrenci-isi/", "/menuler/", "/ne-piser/"].includes(from.pathname)) {
      event.preventDefault();
      history.back();
    }
  });
}

function fold(value) {
  return value.toLocaleLowerCase("tr-TR").replaceAll("ı", "i")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
}

function catalog() {
  const grid = one("#results");
  const query = one("#query");
  const categoryButtons = many(".categories button");
  const sort = one("#sort");
  const dialog = one("#filters");
  const form = one("#filter-form");
  const budget = one("#budget");
  // Aynı sınır için 20,50 ve 20.50 yazılabilir. Kuruş cinsinden karşılaştır.
  function kurus(value) {
    const parts = /^(\d{1,6})(?:[.,](\d{1,2}))?$/.exec((value || "").trim());
    return parts ? Number(parts[1]) * 100 + Number((parts[2] || "").padEnd(2, "0")) : null;
  }
  function syncBudget() {
    const raw = budget.value.trim();
    const value = kurus(raw);
    budget.setCustomValidity(raw && value === null ? "0 ile 999999,99 arasında bir tutar yaz. Örn. 20,50" : "");
    many("[data-budget]").forEach(button => {
      const chosen = button.dataset.budget === "" ? !raw : value === kurus(button.dataset.budget);
      button.setAttribute("aria-pressed", String(chosen));
    });
  }
  budget.addEventListener("input", syncBudget);
  many("[data-budget]").forEach(button => button.addEventListener("click", () => {
    budget.value = button.dataset.budget;
    syncBudget();
  }));
  const tags = one("#tags");
  const more = one("#more");
  const all = many("#results .card").map(node => {
    const d = node.dataset;
    return {node, ...d, text: fold(d.name + " " + d.food), minutes: Number(d.minutes),
      cost: kurus(d.cost) ?? Infinity};
  });
  const index = one("#catalog-index");
  if (index) {
    for (const [name, category, minutes, cost, burners, level, student,
                food, servings, difficulty, cover, href] of JSON.parse(index.textContent)) {
      all.push({name, category, minutes, level, food, servings, difficulty, cover, href,
        burners: String(burners), student: String(student), cost: kurus(cost) ?? Infinity,
        text: fold(name + " " + food)});
    }
    index.remove();
  }
  // Veritabanından gelen metinleri HTML olarak yorumlama. İlk kart yalnızca iskelettir.
  const pattern = all[0]?.node?.cloneNode(true);
  // Önerilen sıralamada art arda aynı temsili fotoğrafı göstermemeye çalış.
  function varied(items) {
    const result = [];
    const last = new Map();
    const later = [];
    for (const item of items) {
      const cover = item.cover || item.node.querySelector("img").getAttribute("src");
      if (cover.includes("/arsiv/") && result.length - (last.get(cover) ?? -12) < 12) {
        later.push(item);
      } else {
        last.set(cover,result.length);
        result.push(item);
      }
    }
    return result.concat(later);
  }
  const priceFormat = new Intl.NumberFormat("tr-TR", {maximumFractionDigits: 2});
  function card(row) {
    if (row.node) return row.node;
    const node = pattern.cloneNode(true);
    node.href = row.href;
    Object.assign(node.dataset, {
      name:row.name, category:row.category, minutes:row.minutes, level:row.level,
      cost:Number.isFinite(row.cost) ? row.cost/100 : "", burners:row.burners, student:row.student,
      food:row.food + "|",
    });
    const image = node.querySelector("img");
    image.loading = "lazy";
    image.src = row.cover;
    image.alt = "";
    node.querySelector("h3").textContent = row.name;
    const change = (el, text) => el.replaceChildren(el.querySelector("svg"),document.createTextNode(text));
    change(node.querySelector(".duration"), row.minutes + " dk");
    const info = node.querySelectorAll(".card-meta span");
    change(info[0],row.difficulty);
    change(info[1],row.servings + " kişilik");
    node.querySelector(".portion-price")?.remove();
    if (Number.isFinite(row.cost)) {
      const price = document.createElement("b");
      price.className = "portion-price";
      price.title = "Tahmini porsiyon maliyeti";
      price.textContent = "~" + priceFormat.format(row.cost/100) + " ₺";
      node.querySelector(".card-meta").append(price);
    }
    row.node = node;
    return node;
  }
  const url = new URL(location.href);
  const params = url.searchParams;
  let limit = Math.max(12, Math.min(all.length, Number(params.get("adet")) || 12));
  let category = categoryButtons.some(btn => btn.dataset.category === params.get("kategori"))
      ? params.get("kategori") : "";
  let filters = {};
  query.value = (params.get("q") || "").slice(0, 90);
  const validOption = (field, value) => Array.from(field.options).some(opt => opt.value === value);
  sort.value = validOption(sort, params.get("sira")) ? params.get("sira") : "";
  for (const field of form.elements) {
    if (!field.name) continue;
    const v = params.get(field.name);
    if (field === budget) {
      if (kurus(v) !== null) filters.butce = v.trim();
      continue;
    }
    if (v && (field.type === "checkbox" ? v === "1" : validOption(field, v))) filters[field.name] = v;
  }
  function updateUrl() {
    const values = {q: query.value.trim(), kategori: category, sira: sort.value,
      adet: limit > 12 ? limit : "", ...filters};
    url.search = "";
    for (const [key, val] of Object.entries(values)) if (val) params.set(key, val);
    url.hash = location.hash;
    history.replaceState(null, "", url);
  }
  function chip(text, clear) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text + " ×";
    button.setAttribute("aria-label", text + " filtresini kaldır");
    button.addEventListener("click", () => { clear(); render(); });
    tags.append(button);
  }
  function renderTags() {
    tags.replaceChildren();
    if (query.value.trim()) chip("“" + query.value.trim() + "”", () => { query.value = ""; });
    const names = {sure: "En fazla " + filters.sure + " dk", ocaksiz: "Ocaksız", ogrenci: "Öğrenci işi",
      zorluk: {easy: "Kolay", medium: "Orta", hard: "Zor"}[filters.zorluk]};
    if (filters.butce) names.butce = "En fazla " + (kurus(filters.butce) / 100).toLocaleString("tr-TR") + " ₺ / porsiyon";
    for (const key of Object.keys(filters)) chip(names[key], () => { delete filters[key]; });
    tags.hidden = !tags.childElementCount;
    const count = Object.keys(filters).length;
    one(".filter-count").textContent = count;
    one(".filter-count").hidden = count === 0;
  }
  function render(keepLimit = false) {
    if (!keepLimit) limit = 12;
    const terms = fold(query.value).split(/[\s,]+/).filter(Boolean);
    const maxCost = kurus(filters.butce);
    const showCost = document.body.dataset.page === "students" || maxCost !== null || sort.value === "ucuz";
    const matches = all.filter(r =>
      (maxCost === null || r.cost <= maxCost) &&
      (!category || r.category === category) &&
      (!filters.sure || r.minutes <= Number(filters.sure)) &&
      (!filters.zorluk || r.level === filters.zorluk) &&
      (!filters.ocaksiz || r.burners === "0") &&
      (!filters.ogrenci || r.student === "1") &&
      terms.every(term => r.text.includes(term))
    );
    if (!sort.value && terms.length) {
      const wanted = terms.join(" ");
      const relevance = r => {
        const title = fold(r.name);
        if (title === wanted) return 0;
        if (title.startsWith(wanted)) return 1;
        return terms.every(term => title.includes(term)) ? 2 : 3;
      };
      matches.sort((a,b) => relevance(a) - relevance(b));
    }
    if (sort.value === "hizli") matches.sort((a,b) => a.minutes - b.minutes);
    if (sort.value === "ucuz") matches.sort((a,b) => a.cost - b.cost);
    if (sort.value === "isim") matches.sort((a,b) => a.name.localeCompare(b.name,"tr"));
    categoryButtons.forEach(btn => btn.setAttribute("aria-pressed", btn.dataset.category === category));
    one("#counter").textContent = matches.length + " tarif";
    const ordered = !sort.value && !terms.length && matches.length > 12 ? varied(matches) : matches;
    grid.replaceChildren(...ordered.slice(0, limit).map(card));
    grid.querySelectorAll(".portion-price").forEach(node => node.hidden = !showCost);
    more.hidden = matches.length <= limit;
    one("#empty").hidden = matches.length > 0;
    renderTags();
    updateUrl();
  }
  categoryButtons.forEach(button => button.addEventListener("click", () => {
    category = button.dataset.category;
    render();
  }));
  query.addEventListener("input", () => render());
  one("#arama").addEventListener("submit", e => {
    e.preventDefault();
    render();
    query.blur();
    one("#tarifler").scrollIntoView({block:"start"});
  });
  sort.addEventListener("change", () => render());
  more.addEventListener("click", () => {
    const old = limit;
    limit += 12;
    render(true);
    grid.children[old]?.focus({preventScroll:true});
  });
  one("#show-filters").addEventListener("click", () => {
    for (const field of form.elements) {
      if (!field.name) continue;
      if (field.type === "checkbox") field.checked = !!filters[field.name];
      else field.value = filters[field.name] || "";
    }
    syncBudget();
    dialog.showModal();
  });
  one("#close-filter").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });
  one("#clear-filter").addEventListener("click", () => { form.reset(); syncBudget(); });
  form.addEventListener("submit", event => {
    event.preventDefault();
    budget.value = budget.value.trim();
    filters = Object.fromEntries([...new FormData(form)].filter(([,v]) => v));
    render();
    dialog.close();
  });
  one("#reset").addEventListener("click", () => {
    category = ""; query.value = ""; filters = {}; sort.value = "";
    one(".categories").scrollLeft = 0;
    render();
  });
  render(true);
  const selected = one('.categories [aria-pressed="true"]');
  if (category) one(".categories").scrollLeft = selected.offsetLeft - 24;
}

navigation();
if (one("#results")) catalog();
