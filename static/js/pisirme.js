"use strict";

(() => {
  const dialog = document.getElementById("cooking");
  if (!dialog || !dialog.showModal) return;
  const q = (s) => document.querySelector(s);
  const steps = Array.from(document.querySelectorAll(".steps ol li p"), p => p.textContent);
  if (!steps.length) return;
  const open = q("#cook-open");
  const prev = q("#cook-prev");
  const next = q("#cook-next");
  const timer = dialog.querySelector(".timer");
  const minutes = q("#timer-minutes");
  const seconds = q("#timer-seconds");
  const hints = q(".timer-hints");
  const toggle = q("#timer-toggle");
  const mini = q("#timer-mini");
  const info = q(".timer-info");
  const originalTitle = document.title;
  let index = 0;
  let state = "idle";
  let deadline = 0;
  let remaining = 0;
  let interval = null;
  let timerStep = 0;
  let audio;

  // Yalnızca açık süre ifadeleri önerilir. Süreyi başlatma kararı kullanıcıdadır.
  function suggestedMinutes(text) {
    const found = new Set();
    const pattern = /(?:^|[^\d.,/])(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?\s*(?:dakika|dk)\b(?!\s*(?:kısa|az|eksik|önce))/giu;
    for (const match of text.matchAll(pattern)) {
      if (Number(match[1])) found.add(Number(match[1]));
      if (Number(match[2])) found.add(Number(match[2]));
    }
    return Array.from(found);
  }
  function renderStep() {
    const finished = index === steps.length;
    q("#cook-index").textContent = finished ? "Tamamlandı" : "Adım " + (index + 1) + " / " + steps.length;
    q("#cook-progress").value = Math.min(index + 1, steps.length);
    q(".cook-instruction").textContent = finished ? "Afiyet olsun!" : steps[index];
    prev.disabled = index === 0;
    next.querySelector("span").textContent = finished ? "Baştan başla" :
      index === steps.length - 1 ? "Bitir" : "Sonraki adım";
    hints.replaceChildren();
    for (const duration of suggestedMinutes(steps[index] || "")) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = duration + " dk seç";
      button.addEventListener("click", () => {
        minutes.value = duration;
        seconds.value = 0;
        info.textContent = "";
        toggle.focus();
      });
      hints.append(button);
    }
    dialog.scrollTop = 0;
  }
  function timeLabel(ms) {
    const total = Math.max(0, Math.ceil(ms / 1000));
    return String(Math.floor(total/60)).padStart(2,"0") + ":" + String(total%60).padStart(2,"0");
  }
  function drawClock() {
    const label = timeLabel(remaining);
    q(".timer-clock").textContent = label;
    mini.hidden = dialog.open || state === "idle";
    const miniLabel = state === "done" ? "Süre doldu" : (state === "paused" ? "Duraklatıldı · " : "") + label;
    mini.querySelector("span").textContent = miniLabel;
    document.title = state === "idle" ? originalTitle : miniLabel + " · " + originalTitle;
  }
  function setState(value) {
    state = value;
    timer.dataset.state = state;
    q(".timer-edit").hidden = state !== "idle";
    q(".timer-clock").hidden = state === "idle";
    hints.hidden = state !== "idle";
    toggle.textContent = {idle:"Başlat", running:"Duraklat", paused:"Sürdür", done:"Yeni sayaç"}[state];
    info.textContent = {
      idle: "", running: timerStep + ". adım için süre işliyor.",
      paused:"Sayaç duraklatıldı.", done: "Süre doldu. " + timerStep + ". adımı kontrol et.",
    }[state];
    drawClock();
  }
  function unlockSound() {
    try {
      if (!audio && window.AudioContext) audio = new AudioContext();
      if (audio && audio.state === "suspended") audio.resume().catch(() => {});
    } catch { /* Görsel uyarı her zaman çalışır. */ }
  }
  function signal() {
    if (!audio || audio.state !== "running") return;
    for (const offset of [0, 0.32, 0.64]) {
      const at = audio.currentTime + offset;
      const tone = audio.createOscillator();
      const gain = audio.createGain();
      tone.frequency.value = offset === 0.32 ? 880 : 660;
      gain.gain.setValueAtTime(0.001,at);
      gain.gain.exponentialRampToValueAtTime(0.13,at+0.02);
      gain.gain.exponentialRampToValueAtTime(0.001,at+0.26);
      tone.connect(gain).connect(audio.destination);
      tone.start(at);
      tone.stop(at+0.28);
    }
  }
  // Arka planda tarayıcı aralıkları seyrek çalıştırabilir. Kalan süreyi bitiş anından bul.
  function tick() {
    if (state !== "running") return;
    remaining = Math.max(0, deadline - Date.now());
    if (remaining === 0) {
      clearInterval(interval);
      setState("done");
      signal();
    } else drawClock();
  }
  function resetTimer() {
    clearInterval(interval);
    remaining = 0;
    minutes.value = 5;
    seconds.value = 0;
    setState("idle");
  }
  toggle.addEventListener("click", () => {
    if (state === "done") {
      resetTimer();
      minutes.focus();
      return;
    }
    if (state === "running") {
      tick();
      clearInterval(interval);
      if (remaining > 0) setState("paused");
      return;
    }
    if (state === "idle") {
      if (!minutes.checkValidity() || !seconds.checkValidity() ||
          !(Number(minutes.value) * 60 + Number(seconds.value) > 0)) {
        info.textContent = "Geçerli bir süre gir. Dakika 0–999, saniye 0–59 aralığında olmalı.";
        return;
      }
      remaining = (Number(minutes.value) * 60 + Number(seconds.value)) * 1000;
      timerStep = Math.min(index + 1, steps.length);
    }
    unlockSound();
    deadline = Date.now() + remaining;
    setState("running");
    interval = setInterval(tick, 250);
  });
  q("#timer-clear").addEventListener("click", resetTimer);
  document.addEventListener("visibilitychange",tick);
  window.addEventListener("pageshow",tick);
  function show() {
    dialog.showModal();
    renderStep();
    drawClock();
  }
  for (const item of dialog.querySelectorAll("[data-sync]")) {
    const main = q('.ingredient[data-ingredient="' + item.dataset.sync + '"] input');
    item.checked = main.checked;
    main.addEventListener("change", () => item.checked = main.checked);
    item.addEventListener("change", () => main.checked = item.checked);
  }
  open.hidden = false;
  open.addEventListener("click",show);
  mini.addEventListener("click",show);
  q("#cook-close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("close", () => {
    open.lastChild.textContent = index && index < steps.length ? "Pişirmeye devam et" : "Pişirmeye başla";
    if (index === steps.length) index = 0;
    drawClock();
  });
  prev.addEventListener("click", () => { index = Math.max(0,index-1); renderStep(); });
  next.addEventListener("click", () => { index = (index+1) % (steps.length+1); renderStep(); });
  setState("idle");
})();
