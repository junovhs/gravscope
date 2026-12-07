(() => {
  "use strict";

  const byId = (id) => document.getElementById(id);
  const assets = new URL("assets/abell-3376/", document.baseURI);
  const asset = (file) => new URL(file, assets).href;
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const notes = {
    east: "Eastern relic. Follow the broad arc down to its long southern tail.",
    west: "Western relic. This arc marks the side where Suzaku measured the stronger shock.",
    jet: "MRC 0600−399. Look around the central galaxy for the radio jets that turn sharply along a boundary in the cluster gas.",
    jw108: "JW108. Euclid shows the thin stellar disk. Spectroscopy from MUSE traces a tail of glowing hydrogen.",
    pair: "Perpendicular spirals. The two brightest spirals have cataloged redshifts of about 0.0496 and 0.0486.",
  };

  async function setupExplorer() {
    if (!window.OpenSeadragon) return;

    const element = byId("sky-viewer");
    const fallback = byId("sky-fallback");
    const controls = byId("sky-controls");
    const toggle = byId("radio-toggle");
    const slider = byId("radio-amount");
    const bookmarks = byId("bookmarks");
    const caption = byId("tour-caption");
    const buttons = [...bookmarks.querySelectorAll("[data-bookmark]")];
    element.hidden = false;
    const viewer = window.OpenSeadragon({
      element,
      drawer: "canvas",
      showNavigationControl: false,
      blendTime: .10,
      animationTime: .65,
      visibilityRatio: 1,
      constrainDuringPan: true,
      maxZoomPixelRatio: 2,
      imageLoaderLimit: 8,
      maxImageCacheCount: 64,
      gestureSettingsMouse: { clickToZoom: false, scrollToZoom: false },
    });
    let overlay;
    let animation;
    let lastRadioAmount = 100;

    function setReveal(value) {
      slider.value = value;
      toggle.setAttribute("aria-pressed", String(value > 0));
      slider.setAttribute("aria-valuetext", value > 0 ? value + "% radio reveal" : "Optical and infrared only");
      overlay.setOpacity(value / 100);
    }

    function animateReveal(value) {
      cancelAnimationFrame(animation);
      const initial = Number(slider.value);
      if (motion.matches || initial === value) {
        setReveal(value);
        return;
      }
      const start = performance.now();
      function frame(now) {
        const fraction = Math.min(1, (now - start) / 200);
        setReveal(Math.round(initial + (value - initial) * fraction));
        if (fraction < 1) animation = requestAnimationFrame(frame);
      }
      animation = requestAnimationFrame(frame);
    }

    const addLayer = (name) => new Promise((resolve, reject) => viewer.addTiledImage({
      tileSource: asset(name + ".dzi"),
      opacity: 1,
      success: ({ item }) => resolve(item),
      error: reject,
    }));

    try {
      const optical = await addLayer("optical-native");
      overlay = await addLayer("radio-native");
      viewer.viewport.goHome(true);
      setReveal(100);
      fallback.hidden = true;
      controls.hidden = false;
      slider.addEventListener("input", () => {
        cancelAnimationFrame(animation);
        setReveal(Number(slider.value));
        if (Number(slider.value) > 0) lastRadioAmount = Number(slider.value);
      });
      toggle.addEventListener("click", () => animateReveal(Number(slider.value) ? 0 : lastRadioAmount));
      byId("zoom-in").addEventListener("click", () => viewer.viewport.zoomBy(1.5).applyConstraints());
      byId("zoom-out").addEventListener("click", () => viewer.viewport.zoomBy(1 / 1.5).applyConstraints());
      byId("zoom-reset").addEventListener("click", () => {
        viewer.viewport.goHome(motion.matches);
        buttons.forEach((button) => button.setAttribute("aria-pressed", "false"));
        caption.hidden = true;
      });

      const response = await fetch(asset("bookmarks.json"));
      if (!response.ok) return;
      const positions = await response.json();
      const bookmarkScale = optical.getContentSize().x / (positions.referenceWidth ?? 7680);
      for (const button of buttons) {
        button.addEventListener("click", () => {
          const key = button.dataset.bookmark;
          const [x, y, w, h] = positions[key];
          viewer.viewport.fitBoundsWithConstraints(
            optical.imageToViewportRectangle(
              (x - w / 2) * bookmarkScale, (y - h / 2) * bookmarkScale,
              w * bookmarkScale, h * bookmarkScale,
            ),
            motion.matches,
          );
          animateReveal(Number(button.dataset.reveal));
          buttons.forEach((entry) => entry.setAttribute("aria-pressed", String(entry === button)));
          caption.textContent = notes[key];
          caption.hidden = false;
          const bounds = element.getBoundingClientRect();
          if (bounds.top < 0 || bounds.bottom > window.innerHeight) {
            element.scrollIntoView({ block: "center", behavior: motion.matches ? "instant" : "smooth" });
          }
        });
      }
      bookmarks.hidden = false;
    } catch {
      if (overlay) return;
      viewer.destroy();
      element.hidden = true;
    }
  }

  function setupComparison() {
    const controls = byId("comparison-controls");
    const sliderLabel = byId("comparison-slider");
    const slider = byId("stamp-amount");
    const stage = byId("stamp-stage");
    const euclid = byId("stamp-euclid");
    const decam = byId("stamp-decam");
    const buttons = [...controls.querySelectorAll("[data-target]")];
    let selected = "jw108";

    function wipe() {
      stage.style.setProperty("--reveal", slider.value + "%");
      slider.setAttribute("aria-valuetext", slider.value + "% Euclid VIS");
    }

    slider.addEventListener("input", wipe);
    for (const button of buttons) {
      button.addEventListener("click", () => {
        const key = button.dataset.target;
        if (key === selected) return;
        selected = key;
        const title = button.textContent;
        decam.src = asset(key + "-decam.webp");
        decam.alt = title + " observed in the DECam r band";
        euclid.src = asset(key + "-vis.webp");
        euclid.alt = title + " observed with Euclid VIS";
        byId("stamp-caption").textContent = title + " · Matched 100″ × 100″ fields. Euclid VIS uses its native 1,000 × 1,000 samples. The DECam r-band image was registered onto the same display grid from 382 × 382 samples.";
        byId("download-vis").href = asset(key + "-vis.webp");
        byId("download-decam").href = asset(key + "-decam-native.webp");
        byId("stamp-receipt").href = asset(key + "-receipt.json");
        buttons.forEach((entry) => entry.setAttribute("aria-pressed", String(entry === button)));
      });
    }
    wipe();
    stage.querySelector(".abell-divider").hidden = false;
    controls.hidden = false;
    sliderLabel.hidden = false;
  }

  setupComparison();
  setupExplorer();
})();
