"use strict";

// Normal POST formları JavaScript kapalıyken de çalışır.
(() => {
  const timers = new WeakMap();
  const back = document.querySelector("#back");
  if (back && document.referrer) {
    const source = new URL(document.referrer);
    if (source.origin === location.origin && source.pathname === "/profil/") {
      back.href = source.searchParams.get("bolum") === "favoriler" ? "/profil/?bolum=favoriler" : "/profil/";
    }
  }
  function notice(panel, message, error = false) {
    const area = panel.querySelector(".social-notice");
    clearTimeout(timers.get(panel));
    area.classList.toggle("social-error", error);
    area.textContent = message;
    if (!error) timers.set(panel, setTimeout(() => area.textContent = "", 3200));
  }

  function enhance(root) {
    root.querySelectorAll(".cancel-removal").forEach(button => button.hidden = false);
  }
  function count(textbox) {
    textbox.form.querySelector("output").value = textbox.value.length;
    textbox.setCustomValidity("");
  }
  document.querySelectorAll(".composer textarea").forEach(box => {
    box.addEventListener("input", () => count(box));
    count(box);
  });
  enhance(document);
  document.addEventListener("click", event => {
    const close = event.target.closest(".cancel-removal");
    if (close) {
      const detail = close.closest("details");
      detail.open = false;
      detail.querySelector("summary").focus();
    }
  });

  if (!window.fetch || !window.FormData) return;
  document.addEventListener("submit", async event => {
    const form = event.target.closest("form[data-social-form]");
    if (!form) return;
    const panel = form.closest("[data-social-panel]");
    const target = panel.querySelector("[data-social-content]");
    const text = form.querySelector("textarea");
    event.preventDefault();
    if (panel.hasAttribute("aria-busy")) return;
    if (text && !text.value.trim()) {
      text.setCustomValidity("Paylaşmadan önce bir metin yaz.");
      text.reportValidity();
      return;
    }
    const data = new FormData(form);
    const tipId = form.closest(".talk-entry")?.id;
    const rating = form.querySelector(".vote");
    const button = form.querySelector('[type="submit"]');
    panel.setAttribute("aria-busy", "true");
    button.disabled = true;
    if (text) text.readOnly = true;
    try {
      const response = await fetch(form.action, {
        method:"POST", credentials:"same-origin", headers:{Accept:"application/json"}, body:data,
      });
      if (response.status === 403) {
        notice(panel, "İşlem yapılamadı. Oturumunu kontrol edip sayfayı yenile.", true);
        return;
      }
      if (response.status === 404) {
        notice(panel, "Bu kayıt artık bulunamıyor. Sayfayı yenile.", true);
        return;
      }
      const result = await response.json();
      if (response.status === 401 && result.login) {
        window.location.assign(result.login);
        return;
      }
      if (!response.ok) {
        notice(panel, result.error || "İşlem tamamlanamadı.", true);
        return;
      }
      // HTML, Django'nun otomatik kaçış uygulanan liste şablonlarından gelir.
      target.innerHTML = result.html;
      enhance(target);
      document.querySelectorAll('[data-count="' + panel.id + '"]').forEach(node => {
        node.textContent = result.count;
      });
      if (text) {
        form.reset();
        count(text);
      }
      if (panel.id === "favori") {
        target.querySelector("button").focus({preventScroll:true});
      } else if (rating) {
        const voted = document.getElementById(tipId)?.querySelector(".vote");
        if (voted) {
          voted.focus({preventScroll:true});
          const bounds = voted.getBoundingClientRect();
          if (bounds.top < 0 || bounds.bottom > innerHeight) voted.scrollIntoView({block:"center"});
        }
      } else if (tipId) {
        panel.querySelector("textarea")?.focus({preventScroll:true});
      }
      notice(panel, result.message);
    } catch {
      notice(panel, "Sunucudan yanıt alınamadı. Tekrar göndermeden önce sayfayı yenile.", true);
    } finally {
      panel.removeAttribute("aria-busy");
      button.disabled = false;
      if (text) text.readOnly = false;
    }
  });
})();
