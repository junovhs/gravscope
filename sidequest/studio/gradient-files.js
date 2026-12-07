import { editableStops, rgbToHsv } from "./gradient-editor.js";

const keys = ["radio", "xray"];
export const gradientLibraryKey = "lightfield.saved-gradients.v1";

function validStops(stops) {
  const limits = [360,100,100];
  if (!Array.isArray(stops) || stops.length < 2 || stops.length > 24 ||
      !stops.every(stop => Array.isArray(stop) && stop.length === 2 &&
        Number.isFinite(stop[0]) && stop[0] >= 0 && stop[0] <= 1 &&
        Array.isArray(stop[1]) && stop[1].length === 3 &&
        stop[1].every((value,i) => Number.isFinite(value) && value >= 0 && value <= limits[i]))) {
    throw new Error("A gradient needs 2–24 valid HSV stops with positions from 0% to 100%.");
  }
  return stops.map(([position,color]) => [position,[...color]]);
}

export function gradientRecord(name, source) {
  const radio = validStops(source.radio);
  const xray = validStops(source.xray);
  const saturation = Object.fromEntries(keys.map(layer => {
    const value = source.saturation?.[layer];
    return [layer, Number.isFinite(value) ? Math.max(0,Math.min(130,value)) : 100];
  }));
  return { name: String(name).trim().slice(0,80) || "Imported gradient", radio, xray, saturation };
}

export function readGradientLibrary() {
  const data = JSON.parse(localStorage.getItem(gradientLibraryKey) ?? "[]");
  return data.map(entry => gradientRecord(entry.name, entry));
}

function importedColor(token) {
  if (!CSS.supports("color", token) || /^(currentcolor|inherit|initial|unset|revert)/i.test(token) ||
      /\b(var|env|light-dark)\(/i.test(token)) throw new Error("Gradient colors must be explicit CSS colors.");
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1;
  const paint = canvas.getContext("2d");
  paint.fillStyle = token;
  paint.fillRect(0,0,1,1);
  const rgba = paint.getImageData(0,0,1,1).data;
  if (rgba[3] !== 255) throw new Error("Transparent stops are unsupported. Use layer opacity for transparency.");
  return rgbToHsv([...rgba.slice(0,3)].map(value => value / 255));
}

function cssStops(source) {
  source = source.replace(/\/\*[\s\S]*?\*\//g,"");
  const match = /(?<![-\w])linear-gradient\s*\(/i.exec(source);
  if (!match) throw new Error("The CSS file needs a linear-gradient() declaration.");
  const parts = [];
  let depth=1, start=match.index+match[0].length;
  for (let i=start;i<source.length;i++) {
    const char=source[i];
    if (char==="(") depth++;
    if (char===")") depth--;
    if (!depth || (char==="," && depth===1)) {
      parts.push(source.slice(start,i).trim());
      start=i+1;
    }
    if (!depth) break;
  }
  if (depth) throw new Error("The CSS gradient is missing its closing parenthesis.");
  if (/^(to\s+|[-+.\d]+(?:deg|rad|grad|turn)\b)/i.test(parts[0] ?? "")) parts.shift();
  const stops = parts.flatMap(part => {
    const tail = /(?:\s+[+-]?(?:\d+(?:\.\d*)?|\.\d+)%){1,2}$/.exec(part);
    const color = importedColor(tail ? part.slice(0,tail.index) : part);
    return tail ? tail[0].trim().split(/\s+/).map(t => [parseFloat(t)/100,color]) : [[null,color]];
  });
  if (stops.length < 2) throw new Error("The CSS gradient needs at least two color stops.");
  stops[0][0] ??= 0;
  stops.at(-1)[0] ??= 1;
  let last = 0;
  for (let i=1;i<stops.length;i++) {
    if (stops[i][0] === null) continue;
    stops[i][0] = Math.max(stops[last][0],stops[i][0]);
    for (let j=last+1;j<i;j++) {
      stops[j][0] = stops[last][0] + (stops[i][0]-stops[last][0])*(j-last)/(i-last);
    }
    last=i;
  }
  return validStops(stops);
}

function svgStops(source) {
  const xml = new DOMParser().parseFromString(source, "image/svg+xml");
  const gradients = [...xml.getElementsByTagNameNS("*","linearGradient")];
  const stops = gradients.map(node=>[...node.children].filter(child=>child.localName==="stop"))
    .find(children=>children.length >= 2);
  if (!stops) throw new Error("The SVG needs a linearGradient with inline stop definitions.");
  let previous = 0;
  return validStops(stops.map(stop => {
    const style = stop.getAttribute("style") ?? "";
    const prop = (name, fallback) => new RegExp("(?:^|;)\\s*"+name+"\\s*:\\s*([^;]+)","i")
      .exec(style)?.[1].trim() ?? stop.getAttribute(name) ?? fallback;
    const opacity = prop("stop-opacity","1");
    if (opacity !== "100%" && Number(opacity) !== 1) throw new Error("Transparent SVG stops are unsupported.");
    const offset = (stop.getAttribute("offset") ?? "0").trim();
    if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)%?$/.test(offset)) throw new Error("Invalid SVG stop offset.");
    previous = Math.min(1,Math.max(previous,parseFloat(offset)/(offset.endsWith("%") ? 100 : 1)));
    const color = prop("stop-color",null);
    if (!color && stop.hasAttribute("class")) throw new Error("SVG stop colors must be inline, without class rules.");
    return [previous,importedColor(color ?? "black")];
  }));
}

export function importGradient(source, name, layer, current, presets) {
  const text = source.replace(/^\ufeff/,"").trim();
  if (text.startsWith("{")) {
    const data = JSON.parse(text);
    if (data.format === "lightfield-gradient" && data.version === 1) return gradientRecord(data.name,data);
    if (data.version === 1 && data.settings) {
      const settings = data.settings;
      const id = settings.wavelengthPalette ?? 1;
      const stops = settings.paletteStops ?? data.paletteEdits?.[id];
      const base = presets[id-1];
      if (!stops && !base) throw new Error("This grade does not contain recoverable gradient stops.");
      const gradient = Object.fromEntries(keys.map(kind => {
        const value = stops?.[kind] ?? (base && editableStops(base[kind]));
        if (!value) throw new Error("The grade is missing the "+kind+" gradient.");
        return [kind, validStops(value)];
      }));
      const hue = settings.xrayHue ?? 0;
      gradient.xray = gradient.xray.map(([t,[h,s,v]])=>[t,[((h+hue)%360+360)%360,s,v]]);
      return gradientRecord(name,{...gradient,saturation:{radio:settings.radioSaturation,xray:settings.xraySaturation}});
    }
    throw new Error("This JSON is not a Lightfield gradient or Tile Grade backup.");
  }
  const stops = text.startsWith("<") ? svgStops(text) : cssStops(text);
  return gradientRecord(name,{ ...current, [layer]:stops, saturation:{...current.saturation,[layer]:100} });
}
