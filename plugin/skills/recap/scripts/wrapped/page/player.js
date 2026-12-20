(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const slides = Array.from(document.querySelectorAll("main section"));
  const play = byId("play");
  const previous = byId("prev");
  const next = byId("next");
  const progress = byId("progress");
  let index = -1;
  let playing = false;
  let timer;
  let resizeFrame;

  function setPlay(active) {
    clearTimeout(timer);
    playing = active;
    play.setAttribute("aria-pressed", String(active));
    play.setAttribute("aria-label", active ? "Pause slideshow" : "Play slideshow");
    play.querySelector("span").textContent = active ? "Pause" : "Play";
    if (active) timer = setTimeout(() => show(index + 1), 8500);
  }

  function show(requested, initial = false) {
    const target = Math.min(slides.length - 1, Math.max(0, requested));
    if (target === index) return;
    const old = slides[index];
    const moveFocus = old && old.contains(document.activeElement);
    if (old) old.classList.remove("entered");
    index = target;
    const slide = slides[index];
    // A direct link starts with the cover visible in the static document.
    slides.forEach(page => { page.hidden = page !== slide; });
    if (!initial) slide.classList.add("entered");
    document.body.dataset.theme = slide.dataset.theme;
    if (location.hash !== "#" + (index + 1)) history.replaceState(null, "", "#" + (index + 1));
    const label = (index + 1) + " of " + slides.length;
    byId("position").textContent = String(index + 1).padStart(2, "0") + " / " + slides.length;
    progress.style.setProperty("--position", 100 * (index + 1) / slides.length + "%");
    progress.setAttribute("aria-valuenow", String(index + 1));
    progress.setAttribute("aria-valuemax", String(slides.length));
    progress.setAttribute("aria-valuetext", label);
    previous.disabled = index === 0;
    next.disabled = index === slides.length - 1;
    const title = slide.querySelector("h1, h2");
    if (moveFocus) {
      title.tabIndex = -1;
      title.focus({ preventScroll: true });
    }
    byId("announcement").textContent = "Slide " + label + ". " + title.textContent;
    fit(slides[index]);
    setPlay(playing && !next.disabled);
  }

  function fromHash(initial) {
    const n = Number(location.hash.slice(1));
    show(Number.isSafeInteger(n) && n > 0 ? n - 1 : 0, initial);
  }
  previous.addEventListener("click", () => show(index - 1));
  next.addEventListener("click", () => show(index + 1));
  play.addEventListener("click", () => {
    if (!playing && next.disabled) show(0);
    setPlay(!playing);
  });
  window.addEventListener("hashchange", () => fromHash(false));
  window.addEventListener("resize", () => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(() => fit(slides[index]));
  });
  document.addEventListener("keydown", event => {
    if (event.altKey || event.metaKey || event.ctrlKey || event.defaultPrevented) return;
    if (event.key === " " && event.target.closest("button")) return;
    const keys = {
      ArrowRight: 1, ArrowDown: 1, PageDown: 1, " ": event.shiftKey ? -1 : 1,
      ArrowLeft: -1, ArrowUp: -1, PageUp: -1
    };
    if (!Object.prototype.hasOwnProperty.call(keys, event.key)) return;
    event.preventDefault();
    if (!event.repeat) show(index + keys[event.key]);
  });

  let wheelTime = 0;
  let wheelDelta = 0;
  let usedWheel = false;
  window.addEventListener("wheel", event => {
    if (event.ctrlKey) return;
    event.preventDefault();
    const now = performance.now();
    if (now - wheelTime > 160) { usedWheel = false; wheelDelta = 0; }
    wheelTime = now;
    const delta = Math.abs(event.deltaY) > Math.abs(event.deltaX) ? event.deltaY : event.deltaX;
    wheelDelta += delta * (event.deltaMode ? 16 : 1);
    if (!usedWheel && Math.abs(wheelDelta) >= 28) {
      usedWheel = true;
      show(index + Math.sign(wheelDelta));
    }
  }, { passive: false });

  let start = null;
  window.addEventListener("touchstart", event => {
    start = event.touches.length === 1 ? event.touches[0] : null;
  }, { passive: true });
  window.addEventListener("touchcancel", () => { start = null; });
  window.addEventListener("touchend", event => {
    if (!start || event.touches.length) return;
    const end = event.changedTouches[0];
    const x = start.clientX - end.clientX, y = start.clientY - end.clientY;
    const distance = Math.abs(x) > Math.abs(y) ? x : y;
    if (Math.abs(distance) > 40) show(index + Math.sign(distance));
    start = null;
  }, { passive: true });

  document.querySelectorAll(".choice").forEach(button => button.addEventListener("click", () => {
    const choices = button.parentElement;
    choices.querySelectorAll("button").forEach(other => other.setAttribute("aria-pressed", String(other === button)));
    choices.nextElementSibling.textContent = button.dataset.feedback + " You typed " + choices.dataset.total + " prompts.";
    fit(slides[index]);
  }));

  const download = byId("download");
  if (download) download.addEventListener("click", async () => {
    const svg = byId("share-art").firstElementChild;
    const source = new XMLSerializer().serializeToString(svg);
    const url = URL.createObjectURL(new Blob([source], { type: "image/svg+xml;charset=utf-8" }));
    download.disabled = true;
    try {
      const img = new Image();
      img.src = url;
      await img.decode();
      const canvas = document.createElement("canvas");
      canvas.width = 1200;
      canvas.height = 630;
      canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
      const png = await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
      if (!png) throw new Error("PNG unavailable");
      save(png, "png");
      byId("download-status").textContent = "Card saved as a PNG.";
    } catch {
      const status = byId("download-status");
      status.classList.remove("sr");
      status.textContent = "Could not save the card. Please try again.";
    } finally {
      URL.revokeObjectURL(url);
      download.disabled = false;
    }
  });
  fromHash(true);
})();

