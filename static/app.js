document.addEventListener("click", (event) => {
  const toggle = event.target.closest("[data-graph-toggle]");
  if (!toggle) return;
  const target = document.querySelector(toggle.dataset.graphToggle);
  if (!target) return;
  const showing = target.hidden === false;
  if (!showing && !target.dataset.loaded) {
    fetch(target.dataset.src).then((r) => r.text()).then((html) => {
      target.innerHTML = html;
      target.dataset.loaded = "1";
      target.hidden = false;
    });
  } else {
    target.hidden = showing;
  }
});
