(() => {
  "use strict";

  const byId = (id) => document.getElementById(id);
  const element = byId("sky-viewer");
  const fallback = byId("sky-fallback");
  const controls = byId("sky-controls");
  const optical = byId("optical-only");
  const radio = byId("radio-toggle");
  const xray = byId("xray-toggle");
  const caption = byId("view-caption");
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const captions = {
    optical: "Optical and infrared light shows the warm elliptical host just right of center.",
    radio: "Blue traces the two MeerKAT jets as they turn toward the left of the frame.",
    xray: "Crimson shows the Chandra X-ray glow of the hot cluster gas trailing toward the right.",
    complete: caption.textContent,
  };

  async function setupExplorer() {
    if (!window.OpenSeadragon) return;
    element.hidden = false;
    const viewer = window.OpenSeadragon({
      element,
      drawer: "canvas",
      showNavigationControl: false,
      blendTime: 0,
      animationTime: motion.matches ? 0 : .65,
      visibilityRatio: 1,
      constrainDuringPan: true,
      maxZoomPixelRatio: 2,
      imageLoaderLimit: 8,
      maxImageCacheCount: 128,
      gestureSettingsMouse: { clickToZoom: false },
    });
    const views = ["optical", "radio", "xray", "complete"];

    function addView(name, index) {
      return new Promise((resolve, reject) => viewer.addTiledImage({
        tileSource: "assets/mrc-0600-399/" + name + ".dzi",
        index,
        opacity: name === "optical" ? 1 : 0,
        success: ({ item }) => resolve([name, item]),
        error: reject,
      }));
    }

    let layers;
    try {
      layers = Object.fromEntries(await Promise.all(views.map(addView)));
    } catch {
      viewer.destroy();
      element.hidden = true;
      return;
    }

    let selected = layers.optical;
    let visible = selected;

    function finishSelection(layer) {
      if (layer !== selected || layer === visible || !layer.getFullyLoaded()) return;
      visible.setOpacity(0);
      visible = layer;
    }

    function showInitialView() {
      if (!layers.optical.getFullyLoaded()) return;
      layers.optical.removeHandler("fully-loaded-change", showInitialView);
      element.setAttribute("aria-busy", "false");
      fallback.hidden = true;
      caption.textContent = captions.optical;
      controls.hidden = false;
      byId("view-instructions").hidden = false;
    }

    function selectView(showRadio, showXray) {
      const name = showRadio && showXray ? "complete" : showRadio ? "radio" : showXray ? "xray" : "optical";
      optical.setAttribute("aria-pressed", String(name === "optical"));
      radio.setAttribute("aria-pressed", String(showRadio));
      xray.setAttribute("aria-pressed", String(showXray));
      caption.textContent = captions[name];
      selected = layers[name];

      // Keep the last loaded image under the new one while its tiles arrive.
      for (const layer of Object.values(layers)) {
        if (layer !== selected && layer !== visible) layer.setOpacity(0);
      }
      viewer.world.setItemIndex(selected, viewer.world.getItemCount() - 1);
      selected.setOpacity(1);
      finishSelection(selected);
    }

    for (const layer of Object.values(layers)) {
      layer.addHandler("fully-loaded-change", () => finishSelection(layer));
    }

    const isPressed = (button) => button.getAttribute("aria-pressed") === "true";
    optical.addEventListener("click", () => selectView(false, false));
    radio.addEventListener("click", () => selectView(!isPressed(radio), isPressed(xray)));
    xray.addEventListener("click", () => selectView(isPressed(radio), !isPressed(xray)));
    byId("zoom-in").addEventListener("click", () => viewer.viewport.zoomBy(1.5, undefined, motion.matches).applyConstraints(motion.matches));
    byId("zoom-out").addEventListener("click", () => viewer.viewport.zoomBy(1 / 1.5, undefined, motion.matches).applyConstraints(motion.matches));
    byId("zoom-reset").addEventListener("click", () => viewer.viewport.goHome(motion.matches));
    viewer.viewport.goHome(true);
    layers.optical.addHandler("fully-loaded-change", showInitialView);
    showInitialView();
  }

  setupExplorer();
})();
