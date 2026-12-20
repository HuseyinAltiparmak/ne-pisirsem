"use strict";

(() => {
  const form = document.querySelector("#portion-form");
  if (!form || !window.fetch) return;
  const input = form.elements.kisi;
  const base = Number(form.dataset.base);
  const reset = form.querySelector("#portion-reset");
  const error = form.querySelector("#portion-error");
  const minus = form.querySelector('[data-delta="-1"]');
  const plus = form.querySelector('[data-delta="1"]');
  const currency = new Intl.NumberFormat("tr-TR", {maximumFractionDigits:2});
  let applied = Number(input.defaultValue);
  let requestId = 0;
  let delay;
  minus.hidden = plus.hidden = false;

  function controls() {
    minus.disabled = Number(input.value) <= 1;
    plus.disabled = Number(input.value) >= Number(input.max);
    reset.hidden = applied === base && Number(input.value) === base;
  }
  function fail(message) {
    error.textContent = message;
    error.hidden = false;
  }
  async function update(id) {
    if (id !== requestId) return;
    const count = Number(input.value);
    if (!input.validity.valid || !Number.isInteger(count)) {
      fail("1 ile 32767 arasında bir tam sayı gir. Son geçerli ölçüler gösteriliyor.");
      return;
    }
    if (count === applied) return;
    form.setAttribute("aria-busy","true");
    try {
      const response = await fetch(form.dataset.url + "?kisi=" + count);
      if (!response.ok) throw new Error();
      const result = await response.json();
      if (id !== requestId) return;
      const ids = result.amounts.map(row => String(row.pk));
      const rendered = Array.from(document.querySelectorAll(".ingredient[data-ingredient]"));
      if (rendered.length !== ids.length || rendered.some(el => !ids.includes(el.dataset.ingredient))) {
        throw new Error();
      }
      for (const row of result.amounts) {
        document.querySelectorAll('[data-measure="' + row.pk + '"]').forEach(el => el.textContent = row.text);
        document.querySelectorAll('[data-original="' + row.pk + '"]').forEach(el => el.hidden = !row.unchanged);
      }
      applied = result.count;
      document.querySelector("#servings-fact").textContent = applied + " kişilik";
      document.querySelector("#portion-info").hidden = !result.has_unscaled;
      document.querySelector("#portion-total").textContent = result.total === null ?
        "Maliyet belirtilmedi" : currency.format(Number(result.total)) + " ₺";
      document.querySelectorAll("[data-cook-count]").forEach(el => el.textContent = applied);
      const url = new URL(location.href);
      if (base === applied) url.searchParams.delete("kisi");
      else url.searchParams.set("kisi",applied);
      history.replaceState(history.state,"",url);
      controls();
    } catch {
      if (id === requestId) {
        input.value = applied;
        fail("Ölçüler güncellenemedi. Son değerler korundu. Sayfayı yenileyip tekrar dene.");
        controls();
      }
    } finally {
      if (id === requestId) form.removeAttribute("aria-busy");
    }
  }
  function schedule(ms) {
    clearTimeout(delay);
    requestId++;
    form.removeAttribute("aria-busy");
    error.hidden = true;
    controls();
    const id = requestId;
    delay = setTimeout(() => update(id), ms);
  }
  for (const button of [plus,minus]) {
    button.addEventListener("click", () => {
      const value = input.validity.valid ? Number(input.value) : applied;
      input.value = Math.min(Number(input.max),Math.max(1,value + Number(button.dataset.delta)));
      schedule(0);
    });
  }
  reset.addEventListener("click", () => { input.value = base; schedule(0); });
  input.addEventListener("input", () => schedule(260));
  form.addEventListener("submit", event => { event.preventDefault(); schedule(0); });
  controls();
})();
