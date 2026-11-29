/* Grafik bergaya Astryx: Vega/Vega-Lite + konfigurasi tema Astryx (salinan buildVegaLiteConfig). */
(function () {
  var probe;
  function color(name) {
    if (!probe) { probe = document.createElement("span"); probe.style.display = "none"; document.body.appendChild(probe); }
    probe.style.color = "var(" + name + ")";
    return getComputedStyle(probe).color;
  }
  function raw(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }

  function resolve(node) {
    if (typeof node === "string") {
      if (node.indexOf("token:") === 0) return color(node.slice(6));
      if (node.indexOf("font:") === 0) return raw(node.slice(5));
      return node;
    }
    if (Array.isArray(node)) return node.map(resolve);
    if (node && typeof node === "object") { var out = {}; Object.keys(node).forEach(function (k) { out[k] = resolve(node[k]); }); return out; }
    return node;
  }

  function astryxConfig() {
    var cat = ["blue", "orange", "purple", "green", "pink", "cyan", "red", "teal", "brown", "indigo"];
    return {
      axis: { domainColor: color("--color-icon-primary"), domainWidth: 0.5, gridColor: color("--color-background-muted"),
              labelColor: color("--color-text-secondary"), labelFont: raw("--font-family-body"), labelFontSize: 12, labelLineHeight: 16,
              labelPadding: 8, tickCount: 5, ticks: false, title: null },
      axisX: { grid: false }, axisXQuantitative: { domain: true }, axisY: { domain: false },
      axisYQuantitative: { grid: true, gridWidth: 0.5 },
      background: color("--color-background-card"),
      legend: { labelColor: color("--color-text-secondary"), labelFont: raw("--font-family-body"), labelFontSize: 12, labelPadding: 8,
                offset: 16, orient: "bottom", rowPadding: 12, title: null },
      line: { strokeCap: "round", strokeJoin: "round", strokeWidth: 2 },
      padding: 16,
      point: { shape: "circle", size: 64, filled: true, fill: color("--color-background-card") },
      range: {
        category: cat.map(function (h) { return color("--color-data-categorical-" + h); }),
        ordinal: [5, 4, 3, 2, 1].map(function (i) { return color("--color-data-blue-" + i); }),
        ramp: [1, 2, 3, 4, 5].map(function (i) { return color("--color-data-blue-" + i); })
      },
      scale: { bandPaddingInner: 0.1 },
      text: { color: color("--color-text-primary"), font: raw("--font-family-body") },
      title: { anchor: "start", color: color("--color-text-primary"), font: raw("--font-family-heading"), offset: 16 },
      view: { stroke: null }
    };
  }

  var locale = { decimal: ",", thousands: ".", grouping: [3], currency: ["Rp", ""] };

  function renderAll() {
    if (!window.vegaEmbed) return;
    document.querySelectorAll("[data-chart]").forEach(function (el) {
      var spec;
      try { spec = resolve(JSON.parse(el.getAttribute("data-chart"))); } catch (e) { return; }
      var isVega = (spec.$schema || "").indexOf("/vega/") > -1;
      var opts = { actions: false, renderer: "svg", formatLocale: locale, tooltip: { theme: "custom" } };
      if (!isVega) opts.config = astryxConfig(); else { el.style.display = "flex"; el.style.justifyContent = "center"; }
      window.vegaEmbed(el, spec, opts)
        .then(function () { var f = el.closest("figure"); if (f) f.classList.add("is-ready"); })
        .catch(function (e) { console.error("grafik gagal", e); });
    });
  }

  document.addEventListener("DOMContentLoaded", renderAll);
  document.addEventListener("kk:theme", renderAll);
  if (window.matchMedia) matchMedia("(prefers-color-scheme: dark)").addEventListener("change", renderAll);
})();
