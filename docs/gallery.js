/* Images page: open any plate full screen, step through them, download a size. */
(() => {
  "use strict";
  const box = document.getElementById("lightbox");
  if (!box || !box.showModal) return;
  const plates = [...document.querySelectorAll(".plate")];
  const image = box.querySelector(".lb-stage img");
  const title = box.querySelector("h2");
  const desc = box.querySelector(".lb-desc");
  const credit = box.querySelector(".credit");
  const sizes = box.querySelector(".lb-sizes");
  let index = 0;

  function show(i) {
    index = (i + plates.length) % plates.length;
    const plate = plates[index];
    const thumb = plate.querySelector("img");
    image.src = thumb.currentSrc || thumb.src;
    image.alt = thumb.alt;
    const full = new Image();
    full.onload = () => { if (plates[index] === plate) image.src = full.src; };
    full.src = plate.dataset.view;
    title.textContent = plate.dataset.title;
    desc.textContent = plate.dataset.desc;
    credit.textContent = plate.dataset.credit;
    sizes.replaceChildren(...[...plate.querySelector(".plate-sizes").children].map((link) => link.cloneNode(true)));
    history.replaceState(null, "", "#" + plate.id);
  }

  function open(i) {
    show(i);
    if (!box.open) box.showModal();
  }

  plates.forEach((plate, i) => plate.querySelector("button").addEventListener("click", () => open(i)));
  box.querySelector(".lb-close").addEventListener("click", () => box.close());
  box.querySelector(".prev").addEventListener("click", () => show(index - 1));
  box.querySelector(".next").addEventListener("click", () => show(index + 1));
  box.addEventListener("close", () => history.replaceState(null, "", location.pathname + location.search));
  box.addEventListener("click", (event) => { if (event.target === box || event.target.classList.contains("lb-stage")) box.close(); });
  box.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft") show(index - 1);
    if (event.key === "ArrowRight") show(index + 1);
  });

  const start = plates.findIndex((plate) => "#" + plate.id === location.hash);
  if (start >= 0) open(start);
})();
