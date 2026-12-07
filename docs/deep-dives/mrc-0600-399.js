(() => {
  "use strict";

  const byId = (id) => document.getElementById(id);
  const element = byId("sky-viewer");
  const fallback = byId("sky-fallback");
  const controls = byId("sky-controls");
  const optical = byId("optical-only");
  const radio = byId("radio-toggle");
  const xray = byId("xray-toggle");
  const slider = byId("layer-reveal");
  const caption = byId("view-caption");
  const bookmarks = byId("mrc-bookmarks");
  const feature = byId("mrc-feature");
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const assets = "assets/mrc-0600-399/";
  const names = ["optical", "radio", "xray", "complete"];
  const captions = {
    optical: "Optical and infrared light shows the warm elliptical host just right of center.",
    radio: "Blue shows the MeerKAT radio emission, including the two jets that turn toward the left of the frame.",
    xray: "Crimson shows the Chandra X-ray glow of the hot cluster gas trailing toward the right.",
    complete: caption.textContent,
  };
  const overlayLabels = { radio: "radio", xray: "X-ray", complete: "radio and X-ray" };

  async function setupExplorer() {
    if (!window.OpenSeadragon) return;
    element.hidden = false;
    const viewer = window.OpenSeadragon({
      element,
      drawer: "canvas",
      showNavigationControl: false,
      blendTime: .1,
      animationTime: .65,
      visibilityRatio: 1,
      constrainDuringPan: true,
      maxZoomPixelRatio: 2,
      imageLoaderLimit: 8,
      maxImageCacheCount: 128,
      gestureSettingsMouse: { clickToZoom: false, scrollToZoom: false },
    });

    let weights = [0, 0, 0, 1];
    let transition;
    let pending;
    let selection = "complete";
    let lastOverlay = selection;

    function addView(name, index) {
      return new Promise((resolve, reject) => viewer.addTiledImage({
        tileSource: assets + name + ".dzi",
        index,
        opacity: name === "optical" || name === "complete" ? 1 : 0,
        success: ({ item }) => resolve(item),
        error: reject,
      }));
    }

    let layers;
    try {
      layers = await Promise.all(names.map(addView));
    } catch {
      viewer.destroy();
      element.hidden = true;
      return;
    }

    function applyBlend() {
      // The exports are aligned, opaque composites. Convert their desired
      // proportions to canvas opacities for the fixed back-to-front stack.
      let remaining = 1;
      for (let i = layers.length - 1; i > 0; i--) {
        const opacity = remaining > 0 ? Math.min(1, weights[i] / remaining) : 0;
        // A nonzero opacity lets OpenSeadragon load the incoming tiles
        // while the previous view holds the frame.
        layers[i].setOpacity(pending?.index === i && opacity === 0 ? .001 : opacity);
        remaining = Math.max(0, remaining - weights[i]);
      }
    }

    function blendTo(next, animate) {
      if (!animate || motion.matches) {
        weights = next;
        applyBlend();
        return;
      }
      const start = performance.now();
      const previous = weights;
      function frame(now) {
        const progress = Math.min(1, (now - start) / 320);
        const eased = progress * progress * (3 - 2 * progress);
        weights = previous.map((weight, index) => weight + (next[index] - weight) * eased);
        applyBlend();
        if (progress < 1) transition = requestAnimationFrame(frame);
      }
      transition = requestAnimationFrame(frame);
    }

    function selectView(name, amount, animate) {
      selection = name;
      if (name !== "optical") lastOverlay = name;
      slider.value = amount;
      optical.setAttribute("aria-pressed", String(amount === 0));
      radio.setAttribute("aria-pressed", String(name === "radio" || name === "complete"));
      xray.setAttribute("aria-pressed", String(name === "xray" || name === "complete"));
      slider.setAttribute("aria-valuetext", amount === 0 ? "Optical and infrared only" : amount + "% " + overlayLabels[name] + " reveal");
      caption.textContent = captions[amount === 0 ? "optical" : name];

      cancelAnimationFrame(transition);
      const index = names.indexOf(name);
      const next = [1 - amount / 100, 0, 0, 0];
      if (index > 0) next[index] = amount / 100;
      pending = null;
      if (index > 0 && amount > 0 && weights[index] === 0 && !layers[index].getFullyLoaded()) {
        pending = { index, next, animate };
        applyBlend();
        return;
      }
      blendTo(next, animate);
    }

    for (const [index, layer] of layers.entries()) {
      layer.addHandler("fully-loaded-change", ({ fullyLoaded }) => {
        if (!fullyLoaded || pending?.index !== index) return;
        const { next, animate } = pending;
        pending = null;
        blendTo(next, animate);
      });
    }

    function toggleLayers(showRadio, showXray) {
      const name = showRadio && showXray ? "complete" : showRadio ? "radio" : showXray ? "xray" : "optical";
      selectView(name, name === "optical" ? 0 : Number(slider.value) || 100, true);
    }

    const isPressed = (button) => button.getAttribute("aria-pressed") === "true";
    optical.addEventListener("click", () => selectView("optical", 0, true));
    radio.addEventListener("click", () => toggleLayers(!isPressed(radio), isPressed(xray)));
    xray.addEventListener("click", () => toggleLayers(isPressed(radio), !isPressed(xray)));
    slider.addEventListener("input", () => {
      const amount = Number(slider.value);
      selectView(selection === "optical" && amount > 0 ? lastOverlay : selection, amount, false);
    });
    byId("zoom-in").addEventListener("click", () => viewer.viewport.zoomBy(1.5, undefined, motion.matches).applyConstraints(motion.matches));
    byId("zoom-out").addEventListener("click", () => viewer.viewport.zoomBy(1 / 1.5, undefined, motion.matches).applyConstraints(motion.matches));
    byId("zoom-reset").addEventListener("click", () => {
      viewer.viewport.goHome(motion.matches);
      selectView("complete", 100, true);
      bookmarks.querySelector("[aria-pressed=true]")?.setAttribute("aria-pressed", "false");
      feature.hidden = true;
    });

    const complete = layers[names.indexOf("complete")];
    function showInitialView() {
      if (!complete.getFullyLoaded()) return;
      complete.removeHandler("fully-loaded-change", showInitialView);
      element.setAttribute("aria-busy", "false");
      fallback.hidden = true;
      controls.hidden = false;
      byId("view-instructions").hidden = false;
    }

    viewer.viewport.goHome(true);
    complete.addHandler("fully-loaded-change", showInitialView);
    showInitialView();

    try {
      const response = await fetch(assets + "mrc-0600-399-crossmatch-receipt.json");
      if (!response.ok) return;
      const { targets } = await response.json();
      const buttons = [...bookmarks.querySelectorAll("[data-target]")];
      for (const button of buttons) {
        const position = targets[button.dataset.target]?.centroid;
        if (!position) {
          button.hidden = true;
          continue;
        }
        button.addEventListener("click", () => {
          const width = Number(button.dataset.width);
          const height = width * 9 / 16;
          const area = layers[0].imageToViewportRectangle(
            position.x - width / 2, position.y - height / 2, width, height,
          );
          viewer.viewport.fitBoundsWithConstraints(area, motion.matches);
          selectView(button.dataset.view, 100, true);
          for (const entry of buttons) entry.setAttribute("aria-pressed", String(entry === button));
          showFeature(button);
          const sky = element.parentElement;
          const bounds = sky.getBoundingClientRect();
          if (bounds.top < 0 || bounds.bottom > window.innerHeight) {
            sky.scrollIntoView({ block: "start", behavior: motion.matches ? "instant" : "smooth" });
          }
        });
      }
      bookmarks.hidden = false;
    } catch {
      // Layer, zoom and download controls still work without the receipt.
    }
  }

  function showFeature(button) {
    const entry = byId(button.dataset.guide);
    const title = document.createElement("strong");
    title.textContent = entry?.querySelector("h3").textContent ?? button.textContent;
    const link = document.createElement("a");
    link.href = entry ? "#" + entry.id : "#field-guide";
    link.textContent = entry ? "Open this field-guide entry" : "Open the field guide";
    feature.replaceChildren(title);
    if (entry) {
      feature.append(entry.querySelector(".mrc-neighbor-redshift").cloneNode(true));
      feature.append(entry.querySelector(".mrc-neighbor-note").cloneNode(true));
    } else {
      const description = document.createElement("p");
      description.textContent = "The gold elliptical anchors both jets. Follow them up and down from the nucleus to see where each turns east.";
      feature.append(description);
    }
    feature.append(link);
    feature.hidden = false;
  }

  setupExplorer();
})();
