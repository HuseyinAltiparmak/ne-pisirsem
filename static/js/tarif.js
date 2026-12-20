"use strict";

(() => {
  const editor = document.getElementById("recipe-editor");
  if (!editor) return;
  // Django formset alanlarının indisleri ekranda görünen sırayı takip eder.
  for (const section of editor.querySelectorAll("[data-list]")) {
    const prefix = section.dataset.list;
    const list = section.querySelector(".line-list");
    const add = section.querySelector("[data-add]");
    const model = section.querySelector("template");
    const total = editor.elements[prefix + "-TOTAL_FORMS"];
    const maximum = Number(editor.elements[prefix + "-MAX_NUM_FORMS"].value);
    function refresh() {
      const rows = Array.from(list.children);
      total.value = rows.length;
      add.disabled = rows.length >= maximum;
      rows.forEach((row, index) => {
        for (const node of row.querySelectorAll("[id],[name],[for],[aria-describedby]")) {
          for (const attr of ["name", "id", "for", "aria-describedby"]) {
            const value = node.getAttribute(attr);
            if (value) node.setAttribute(attr, value.replace(/(foods|steps)-(__prefix__|\d+)-/g, "$1-" + index + "-"));
          }
          if (node.matches("textarea,input:not([type=checkbox])")) node.required = true;
        }
        const remove = row.querySelector("[data-remove]");
        remove.disabled = rows.length === 1;
        if (prefix === "steps") {
          row.querySelector(".step-number").textContent = index + 1;
          row.querySelector("textarea").setAttribute("aria-label", (index+1) + ". adım");
          row.querySelector("[data-up]").disabled = index === 0;
          row.querySelector("[data-down]").disabled = index === rows.length - 1;
        }
      });
    }
    add.addEventListener("click", () => {
      if (list.children.length >= maximum) return;
      list.append(model.content.cloneNode(true));
      refresh();
      list.lastElementChild.querySelector("input,textarea").focus();
    });
    list.addEventListener("click", event => {
      const button = event.target.closest("button");
      if (!button || button.disabled) return;
      const row = button.closest(".input-line");
      if (button.hasAttribute("data-remove")) {
        if (list.children.length > 1) row.remove();
      } else if (button.hasAttribute("data-up")) {
        list.insertBefore(row, row.previousElementSibling);
      } else if (button.hasAttribute("data-down")) {
        list.insertBefore(row.nextElementSibling, row);
      }
      refresh();
    });
    refresh();
  }

  const output = document.getElementById("total");
  const prep = editor.elements.prep_minutes;
  const cook = editor.elements.cook_minutes;
  function updateTime() {
    const minutes = Number(prep.value) + Number(cook.value);
    output.value = minutes > 0 ? minutes + " dk" : "—";
  }
  prep.addEventListener("input", updateTime);
  cook.addEventListener("input", updateTime);
  updateTime();

  const file = editor.elements.upload;
  const clear = editor.elements.clear_photo;
  const reset = document.getElementById("photo-reset");
  const image = document.getElementById("photo-preview");
  const original = image.getAttribute("src");
  let previewURL;
  function showPhoto() {
    if (previewURL) URL.revokeObjectURL(previewURL);
    const photo = file.files[0];
    const tooBig = photo && photo.size > 10 * 1024 * 1024;
    file.setCustomValidity(tooBig ? "En fazla 10 MB boyutunda bir fotoğraf seç." : "");
    previewURL = photo && !tooBig ? URL.createObjectURL(photo) : null;
    const source = previewURL || (!clear?.checked && original);
    if (source) image.src = source;
    else image.removeAttribute("src");
    image.hidden = !source;
    reset.hidden = !photo;
    if (tooBig) file.reportValidity();
  }
  file.addEventListener("change", () => {
    if (file.files.length && clear) clear.checked = false;
    showPhoto();
  });
  clear?.addEventListener("change", () => {
    if (clear.checked) file.value = "";
    showPhoto();
  });
  reset.addEventListener("click", () => { file.value = ""; showPhoto(); });
  showPhoto();
})();
