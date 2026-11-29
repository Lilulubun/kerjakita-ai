/* Interaksi kecil: tampilan gelap, menu seluler, toast, penjelasan singkat, toggle graf, unggah seret-lepas. */
(function () {
  var root = document.documentElement;
  function systemDark() { return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches; }
  function isDark() { var t = root.getAttribute("data-theme"); return t ? t === "dark" : systemDark(); }
  function syncThemeIcons() {
    var dark = isDark();
    document.querySelectorAll("[data-icon-light]").forEach(function (e) { e.hidden = dark; });
    document.querySelectorAll("[data-icon-dark]").forEach(function (e) { e.hidden = !dark; });
  }
  syncThemeIcons();

  document.addEventListener("click", function (event) {
    var t = event.target;
    var themeBtn = t.closest("[data-theme-toggle]");
    if (themeBtn) {
      var next = isDark() ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("kk-theme", next); } catch (e) {}
      syncThemeIcons();
      document.dispatchEvent(new Event("kk:theme"));
      return;
    }
    if (t.closest("[data-menu-toggle]")) { document.body.classList.toggle("nav-open"); return; }
    if (document.body.classList.contains("nav-open") && !t.closest(".sidebar")) document.body.classList.remove("nav-open");
    var close = t.closest("[data-toast-close]");
    if (close) { close.closest(".toast").remove(); return; }
    var tip = t.closest(".infotip-btn");
    document.querySelectorAll(".infotip.open").forEach(function (e) { if (!tip || e !== tip.parentNode) e.classList.remove("open"); });
    if (tip) { var wrap = tip.parentNode; wrap.classList.toggle("open"); tip.setAttribute("aria-expanded", wrap.classList.contains("open")); return; }

    var toggle = t.closest("[data-graph-toggle]");
    if (toggle) {
      var target = document.querySelector(toggle.dataset.graphToggle);
      if (!target) return;
      var showing = target.hidden === false;
      if (!showing && !target.dataset.loaded) {
        fetch(toggle.dataset.src || target.dataset.src).then(function (r) { return r.text(); }).then(function (html) {
          target.innerHTML = html; target.dataset.loaded = "1"; target.hidden = false;
        });
      } else { target.hidden = showing; }
    }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      document.body.classList.remove("nav-open");
      document.querySelectorAll(".infotip.open").forEach(function (x) { x.classList.remove("open"); });
    }
  });

  // Toast otomatis hilang (kecuali pesan galat).
  function armToasts() {
    document.querySelectorAll(".toast:not([data-armed])").forEach(function (el) {
      el.setAttribute("data-armed", "1");
      if (!el.classList.contains("tone-error")) setTimeout(function () { el.remove(); }, 5000);
    });
  }
  armToasts();
  window.kkToast = function (message, kind) {
    var box = document.getElementById("toasts"); if (!box) return;
    var el = document.createElement("div"); el.className = "toast tone-" + (kind || "success");
    var span = document.createElement("span"); span.textContent = message; el.appendChild(span);
    box.appendChild(el); armToasts();
  };
  document.body.addEventListener("htmx:responseError", function () { window.kkToast("Terjadi kendala. Coba lagi sebentar.", "error"); });

  // Unggah seret-lepas.
  document.querySelectorAll(".dropzone").forEach(function (zone) {
    var input = zone.querySelector("input[type=file]");
    ["dragenter", "dragover"].forEach(function (n) { zone.addEventListener(n, function (e) { e.preventDefault(); zone.classList.add("is-over"); }); });
    ["dragleave", "drop"].forEach(function (n) { zone.addEventListener(n, function (e) { e.preventDefault(); zone.classList.remove("is-over"); }); });
    zone.addEventListener("drop", function (e) { if (input && e.dataTransfer.files.length) { input.files = e.dataTransfer.files; input.dispatchEvent(new Event("change")); } });
    if (input) input.addEventListener("change", function () {
      var name = zone.querySelector("[data-file-name]"); if (name && input.files[0]) name.textContent = input.files[0].name;
    });
  });
})();

// Filter daftar karyawan (pencarian + hanya yang perlu ditinjau).
(function () {
  var box = document.querySelector("[data-filter-rows]");
  if (!box) return;
  var rows = Array.prototype.slice.call(document.querySelectorAll(box.dataset.filterRows));
  var only = document.querySelector("[data-filter-review]");
  var none = document.getElementById("tak-ada");
  function apply() {
    var q = box.value.trim().toLowerCase(), n = 0;
    rows.forEach(function (r) {
      var ok = (!q || r.dataset.text.indexOf(q) > -1) && (!only || !only.checked || r.dataset.review === "1");
      r.hidden = !ok; if (ok) n++;
    });
    if (none) none.hidden = n > 0;
  }
  box.addEventListener("input", apply); if (only) only.addEventListener("change", apply);
  document.querySelectorAll("tr.row-link").forEach(function (r) {
    r.addEventListener("click", function (e) { if (!e.target.closest("a")) { var a = r.querySelector("a"); if (a) location.href = a.href; } });
  });
})();

// Dialog sederhana (tombol buka/tutup).
document.addEventListener("click", function (e) {
  var open = e.target.closest("[data-open-dialog]");
  if (open) { var d = document.querySelector(open.dataset.openDialog); if (d && d.showModal) d.showModal(); return; }
  if (e.target.closest("[data-close-dialog]")) { var dd = e.target.closest("dialog"); if (dd) dd.close(); }
});
