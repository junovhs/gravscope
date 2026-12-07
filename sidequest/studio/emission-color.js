// Oklab transforms by Björn Ottosson (https://bottosson.github.io/posts/oklab/).
const linear = c => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
const srgb = c => c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055;

function toOklab(rgb, peak, lab) {
  const r = linear(rgb[0] / peak);
  const g = linear(rgb[1] / peak);
  const b = linear(rgb[2] / peak);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  lab[0] = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
  lab[1] = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
  lab[2] = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
}

export function mixEmission(out, index, alpha, { radio, xray, transmittance, lab, xrayLab }) {
  const radioPeak = Math.max(radio[0], radio[1], radio[2]);
  const xrayPeak = Math.max(xray[0], xray[1], xray[2]);
  if (!(radioPeak > 0 && xrayPeak > 0)) return;

  // Weight the palette colors by their displayed signal, including opacity and masks.
  toOklab(radio, radioPeak, lab);
  toOklab(xray, xrayPeak, xrayLab);
  const weight = xrayPeak / (radioPeak + xrayPeak);
  const L = lab[0] + (xrayLab[0] - lab[0]) * weight;
  let a = lab[1] + (xrayLab[1] - lab[1]) * weight;
  let b = lab[2] + (xrayLab[2] - lab[2]) * weight;
  // Recover some chroma lost between hues while letting opposing hues soften.
  const chroma = Math.hypot(a, b);
  const averageChroma = Math.hypot(lab[1], lab[2]) * (1 - weight) + Math.hypot(xrayLab[1], xrayLab[2]) * weight;
  const chromaScale = Math.min(1.35, averageChroma / Math.max(chroma, 1e-8));
  a *= chromaScale;
  b *= chromaScale;
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3;
  lab[0] = srgb(Math.max(0, 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s));
  lab[1] = srgb(Math.max(0, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s));
  lab[2] = srgb(Math.max(0, -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s));

  // Keep the peak of the screened emission and let optical highlights show through.
  for (let c = 0; c < 3; c++) xray[c] += radio[c] * (1 - xray[c]);
  const scale = Math.max(xray[0], xray[1], xray[2]) / Math.max(lab[0], lab[1], lab[2]);
  for (let c = 0; c < 3; c++) {
    out[index + c] += 255 * transmittance[c] * (lab[c] * scale - xray[c]) / alpha;
  }
}
