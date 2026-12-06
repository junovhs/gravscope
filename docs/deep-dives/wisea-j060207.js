const field = document.querySelector("#crescent-field");
const view = document.querySelector("#crescent-view");
const legacy = document.querySelector("#crescent-legacy");
const euclid = document.querySelector("#crescent-euclid");
const title = document.querySelector("#crescent-view-title");
const credit = document.querySelector("#crescent-credit");
const caption = document.querySelector("#crescent-caption");
const assets = "assets/wisea-j060207/";
const views = {
  vis: {
    title: "Native Euclid VIS",
    alt: "Euclid visible-light image showing two distinct bright peaks in the crescent",
    note: "The native VIS view uses a display stretch.",
    credit: "ESA/Euclid",
  },
  anatomy: {
    title: "Contrast-enhanced Euclid VIS",
    alt: "Enhanced Euclid visible-light image showing a curved western ridge and a fan north of the peaks",
    note: "Contrast enhancement emphasizes the northern fan and the ridge wrapped around the southern peak.",
    credit: "ESA/Euclid",
  },
  portrait: {
    title: "Optical + infrared portrait",
    alt: "Blue crescent-shaped galaxy with two bright cores in a color view from Euclid and DECam",
    note: "The color portrait combines Euclid visible and near-infrared data with DECam.",
    credit: "ESA/Euclid and NOIRLab/DECam",
  },
};

function selectComparison() {
  const wide = field.value === "90";
  const selected = views[view.value];
  legacy.src = assets + "legacy-" + field.value + ".jpg";
  legacy.width = legacy.height = wide ? 344 : 114;
  euclid.src = assets + view.value + "-" + field.value + ".webp";
  euclid.width = euclid.height = wide ? 900 : 300;
  euclid.alt = selected.alt;
  title.textContent = selected.title;
  credit.textContent = selected.credit + " · Processing: Spencer Nunamaker / Gravscope";
  caption.textContent = "Both panels cover about " + field.value + "″. North is up and east is left. " +
    selected.note + (wide ? " The speckled ring at left is consistent with a VIS reflection ghost." : "");
}

field.addEventListener("change", selectComparison);
view.addEventListener("change", selectComparison);
selectComparison();
document.querySelector(".crescent-controls").hidden = false;
