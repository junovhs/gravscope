// @ts-check
import schema from "./credit.schema.json" with { type: "json" };

/** @typedef {import("./credit-types").Credit} Credit */
/** @typedef {import("./credit-types").CreditLayout} CreditLayout */
/** @typedef {{
 *  const?: string, type?: string, pattern?: string, minimum?: number, maximum?: number,
 *  enum?: string[], properties?: Record<string, Rule>, required?: string[],
 *  additionalProperties?: boolean, minItems?: number, items?: Rule
 * }} Rule */

/** @type {Required<CreditLayout>} */
export const creditLayoutDefaults = { mode: "corner-bl", showFieldInfo: false, opacity: .72, scale: 1 };

/** @param {unknown} value @param {Rule} rule @param {string} path @param {string[]} errors */
function validate(value, rule, path, errors) {
  if (rule.const !== undefined && value !== rule.const) {
    errors.push(path + " must be " + JSON.stringify(rule.const) + ".");
  } else if (rule.enum && (typeof value !== "string" || !rule.enum.includes(value))) {
    errors.push(path + " must be " + rule.enum.join(", ") + ".");
  } else if (rule.type === "object") {
    if (value === null || typeof value !== "object" || Array.isArray(value)) {
      errors.push(path + " must be an object.");
      return;
    }
    for (const key of rule.required ?? []) {
      if (!Object.hasOwn(value, key)) errors.push(path + "." + key + " is required.");
    }
    for (const [key, child] of Object.entries(value)) {
      const field = path + "." + key;
      if (rule.properties && Object.hasOwn(rule.properties, key)) validate(child, rule.properties[key], field, errors);
      else if (rule.additionalProperties === false) errors.push(field + " is not a supported field.");
    }
  } else if (rule.type === "array") {
    if (!Array.isArray(value) || value.length < (rule.minItems ?? 0)) errors.push(path + " must be a non-empty array of strings.");
    else if (rule.items) {
      const itemRule = rule.items;
      value.forEach((item, index) => validate(item, itemRule, path + "[" + index + "]", errors));
    }
  } else if (rule.type === "integer") {
    if (!Number.isSafeInteger(value)) errors.push(path + " must be a whole number.");
  } else if (rule.type === "number") {
    if (typeof value !== "number" || !Number.isFinite(value) ||
        value < (rule.minimum ?? -Infinity) || value > (rule.maximum ?? Infinity)) {
      errors.push(path + " must be a number from " + rule.minimum + " to " + rule.maximum + ".");
    }
  } else if (rule.type === "string") {
    if (typeof value !== "string" || (rule.pattern && !new RegExp(rule.pattern).test(value))) {
      errors.push(path + (rule.pattern ? " must be a non-empty string." : " must be a string."));
    }
  } else if (rule.type === "boolean" && typeof value !== "boolean") {
    errors.push(path + " must be true or false.");
  }
}

/** @param {string} source @returns {Credit} */
export function parseCredit(source) {
  /** @type {unknown} */
  const value = JSON.parse(source);
  /** @type {string[]} */
  const errors = [];
  validate(value, schema, "Credit", errors);
  if (errors.length) throw new Error(errors.join("\n"));
  return /** @type {Credit} */ (value);
}

/** @param {Credit} credit @param {boolean} [allFields] */
export function creditLines(credit, allFields = false) {
  const fields = allFields || credit.layout?.showFieldInfo ? [credit.fieldOfView, credit.orientation] : [];
  const primary = [credit.target, credit.context, ...fields].filter(Boolean).join(" · ");
  const secondary = [
    "Data: " + credit.dataCredits.join(", "), "Processing: " + credit.processing,
    credit.year, credit.url,
  ].filter(value => value !== "" && value !== undefined).join(" · ");
  return [primary, secondary];
}

const fontFamily = "Inter, Avenir Next, Century Gothic, DejaVu Sans, sans-serif";
const escapeXML = (/** @type {string} */ text) => text.replace(/[\u0000-\u001f\u007f&<>"']/g,
  char => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&apos;" })[char] ?? " ");

/** @param {Credit} credit @param {number} width @param {number} height */
export function signatureGeometry(credit, width, height) {
  const layout = { ...creditLayoutDefaults, ...credit.layout };
  const [primary, secondary] = creditLines(credit);
  const bar = layout.mode === "bottom-bar";
  const right = layout.mode === "corner-br";
  const margin = Math.max(1, Math.round(Math.min(width, height) * .025));
  const measure = document.createElement("canvas").getContext("2d");
  if (!measure) throw new Error("Could not measure signature text.");
  const textWidth = (/** @type {string} */ text, /** @type {number} */ size, /** @type {number} */ weight) => {
    measure.font = weight + " " + size + "px " + fontFamily;
    measure.letterSpacing = size * .035 + "px";
    return measure.measureText(text).width;
  };
  const size = Math.min(width, height * 1.85) * .009 * layout.scale;
  const primaryWidth = textWidth(primary, size, 600);
  const secondaryWidth = textWidth(secondary, size * .70, 400);
  const naturalWidth = bar ? primaryWidth + size * .65 + secondaryWidth : Math.max(primaryWidth, secondaryWidth);
  const ratio = Math.min(1, Math.max(1, width - margin * 2 - size * .35) / Math.max(1, naturalWidth));
  const em = size * ratio;
  const lineHeight = bar ? em * 1.55 : em * 2.42;
  const barHeight = bar ? Math.max(1, Math.ceil(em * 2.2)) : 0;
  const baseline = bar ? height + barHeight / 2 + em * .32 : height - margin - em * 1.03;
  const x = right ? width - margin : margin;
  const text = [
    { value:primary, size:em, weight:600, x, y:baseline, opacity:1 },
    { value:secondary, size:em * .70, weight:400,
      x:bar ? x + (primaryWidth + size * .65) * ratio : x,
      y:bar ? baseline : baseline + em * 1.11, opacity:.83 },
  ];
  const left = right ? x - naturalWidth * ratio : x;
  const safe = Math.max(1, em * .35);
  const tightX = Math.max(0, Math.floor(left - safe));
  const tightY = Math.max(0, Math.floor(baseline - em - safe));
  const tightWidth = Math.min(width - tightX, Math.ceil(left + naturalWidth * ratio + safe - tightX));
  const tightHeight = Math.min(height + barHeight - tightY, Math.ceil(lineHeight + safe * 2 + 1));
  return { width, height:height + barHeight, imageHeight:height, barHeight, text, layout, right,
    tight: [tightX, tightY, tightWidth, tightHeight] };
}

/** @param {ReturnType<typeof signatureGeometry>} frame @param {{ tight?:boolean, strip?:boolean }} [options] */
export function signatureSVG(frame, { tight = false, strip = false } = {}) {
  const view = tight ? frame.tight : [0, 0, frame.width, frame.height];
  const backing = strip && frame.barHeight
    ? `<rect x="0" y="${frame.imageHeight}" width="${frame.width}" height="${frame.barHeight}" fill="#141519"/>` : "";
  const text = frame.text.map(({ value, x, y, size, weight, opacity }) => {
    const attributes = `x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" letter-spacing="${size * .035}"`;
    return `<text ${attributes} fill-opacity="${opacity}">${escapeXML(value)}</text>`;
  }).join("");
  const shadow = frame.barHeight ? "" : ` style="text-shadow:0 ${frame.text[0].size * .035}px ${frame.text[0].size * .14}px #0009"`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${view[2]}" height="${view[3]}" viewBox="${view.join(" ")}" xml:space="preserve">${backing}<g fill="#f5f3ee" opacity="${frame.layout.opacity}" font-family="${fontFamily}" text-anchor="${frame.right ? "end" : "start"}"${shadow}>${text}</g></svg>`;
}
