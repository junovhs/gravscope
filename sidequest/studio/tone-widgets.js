import { normalizeTone, toneCurve, toneGroups } from "./tone-balance.js?v=tone-suite-1";

const sampleNames = ["Core", "Faint detail", "Sky"];
const colors = ["#f5bd80", "#91bbea", "#9fd4ae"];
const baseTone = normalizeTone();
const size = 5;
const luma = (r, g, b) => .2126*r + .7152*g + .0722*b;

function element(tag, text = "", attributes = {}) {
  const node = document.createElement(tag);
  node.textContent = text;
  Object.assign(node, attributes);
  return node;
}

function patch(rgba, width, height, point) {
  const sum = [0, 0, 0];
  let n = 0, light = 0, squares = 0;
  for (let y = Math.max(0, point.y-size); y <= Math.min(height-1, point.y+size); y++) {
    for (let x = Math.max(0, point.x-size); x <= Math.min(width-1, point.x+size); x++) {
      const i = 4 * (y * width + x);
      if (!rgba[i+3]) continue;
      n++;
      const value = luma(rgba[i],rgba[i+1],rgba[i+2]);
      light += value;
      squares += value * value;
      for (let c = 0; c < 3; c++) sum[c] += rgba[i+c];
    }
  }
  return n ? { rgb: sum.map(x => x / n), mean: light / n,
    sigma: Math.sqrt(Math.max(0, squares / n - (light / n) ** 2)) } : null;
}

export function mountToneWidgets(host, { changed, commit, inspect }) {
  let settings = normalizeTone(), samples = [null, null, null], picked = null, clipping = false, before = false;
  let preview, curveCanvas, levelCanvas;
  const sliders = new Map(), meters = [], pins = [];
  const root = element("div", "", { className: "tone-widgets" });
  const toolbar = element("div", "", { className: "tone-tools" });
  const hold = element("button", "Hold before", { type: "button" });
  const clip = element("button", "Clipping overlay", { type: "button" });
  const reset = element("button", "Reset tone", { type: "button" });
  const counts = element("p", "", { className: "tone-meter" });
  const clipLegend = element("p", "Blue · clipped shadows   Red · clipped highlights", { className: "tone-meter", hidden: true });
  toolbar.append(hold, clip, reset);
  root.append(toolbar, counts, clipLegend);
  hold.setAttribute("aria-pressed", false);
  clip.setAttribute("aria-pressed", false);

  const arm = (target, button) => {
    picked = picked?.target === target ? null : {target, button};
    for (const b of root.querySelectorAll("[data-tone-pick]")) b.setAttribute("aria-pressed", picked?.button === b);
    inspect();
  };
  function picker(label, target) {
    const button = element("button", label, {type: "button"});
    button.dataset.tonePick = "";
    button.setAttribute("aria-pressed", false);
    button.onclick = () => arm(target, button);
    return button;
  }

  for (const [name, fields] of toneGroups) {
    const group = element("details", "", { className: "tone-group", open: name === "Levels" });
    group.append(element("summary", name));
    if (name === "Levels") {
      levelCanvas = element("canvas", "", { width: 300, height: 72 });
      levelCanvas.setAttribute("aria-label", "Input luma histogram with black point and white point");
      group.append(levelCanvas);
    }
    if (name === "Tone Curve") {
      curveCanvas = element("canvas", "", { width: 300, height: 160 });
      curveCanvas.setAttribute("aria-label", "Draggable tone curve");
      group.append(curveCanvas);
    }
    for (const [key, label, min, max, step, value, unit] of fields) {
      const row = element("label", "", { className: "tone-slider" });
      const title = element("span", label);
      const number = element("input", "", { type: "number", min, max, step, value });
      number.setAttribute("aria-label", label + " value");
      const range = element("input", "", { type: "range", min, max, step, value });
      range.setAttribute("aria-label", label);
      row.append(title, number, range);
      sliders.set(key, { range, number, unit });
      range.oninput = () => update(key, Number(range.value));
      range.onchange = commit;
      number.onchange = () => { update(key, number.valueAsNumber); commit(); };
      number.onkeydown = event => { if (event.key === "Enter") number.blur(); };
      group.append(row);
    }
    if (name === "Levels") {
      const picks = element("div", "", {className:"tone-tools"});
      picks.append(picker("Pick black", "black"), picker("Pick white", "white"));
      group.append(picks);
    }
    if (name === "Sky & Faint Detail") {
      group.append(element("p", "Pin a sky patch to see how much variation the stretch brings out.", {className:"tone-meter"}));
    }
    if (name === "RGB Balance") {
      const link = element("label", "Keep brightness", {className:"tone-link"});
      const check = element("input", "", { type:"checkbox", checked:true, id:"tone-link" });
      check.onchange = () => { settings = {...settings, linked: check.checked}; changed(); commit(); };
      link.prepend(check);
      group.append(link, picker("Neutralize sky sample", "neutral"));
    }
    root.append(group);
  }
  const samplesPanel = element("details", "", { className: "tone-group" });
  samplesPanel.append(element("summary", "Pinned samples"));
  const pinLabel = element("label", "Show pins", { className: "tone-link" });
  const showPins = element("input", "", {type:"checkbox", checked:true});
  showPins.onchange = inspect;
  pinLabel.prepend(showPins);
  samplesPanel.append(pinLabel);
  for (const [i, name] of sampleNames.entries()) {
    const row = element("div", "", {className:"tone-sample"});
    const button = picker(name, i);
    button.style.borderColor = colors[i];
    const clear = element("button", "Clear", { type:"button" });
    clear.setAttribute("aria-label", "Clear " + name + " sample");
    clear.onclick = () => { samples[i] = null; feedback(); inspect(); commit(); };
    const meter = element("output", "Pick an image patch");
    row.append(button, clear, meter);
    samplesPanel.append(row);
    meters.push({meter,clear});
    pins.push(element("span", String(i+1), { className: "tone-pin", hidden: true }));
    pins[i].style.borderColor = colors[i];
  }
  root.append(samplesPanel);
  host.append(root);

  function update(key,value) {
    settings = normalizeTone({...settings,[key]:value});
    sync();
    changed();
  }

  function sync() {
    for (const [key, {range,number,unit}] of sliders) {
      range.value = number.value = settings[key];
      number.title = settings[key] + unit;
    }
    root.querySelector("#tone-link").checked = settings.linked;
    plots();
  }

  function path(ctx, coords) {
    ctx.beginPath();
    for (let i=0; i<coords.length; i++) {
      const [x,y] = coords[i];
      if (i) ctx.lineTo(x,y); else ctx.moveTo(x,y);
    }
  }

  function plots() {
    const lc = levelCanvas.getContext("2d");
    const w = levelCanvas.width, h = levelCanvas.height;
    lc.clearRect(0,0,w,h);
    const bins = preview?.bins;
    if (bins) {
      const max = Math.log1p(Math.max(...bins)) || 1;
      lc.fillStyle = "#b29d87";
      for (let i=0; i<bins.length; i++) {
        const bar = (h-6)*Math.log1p(bins[i])/max;
        lc.fillRect(i*w/bins.length,h-bar,w/bins.length+1,bar);
      }
    }
    for (const [value,color] of [[settings.black,"#8ab8ec"],[settings.white,"#f8b385"]]) {
      const x = 2 + value/100*(w-4);
      lc.strokeStyle = color; lc.lineWidth = 2;
      path(lc,[[x,0],[x,h]]); lc.stroke();
      lc.fillStyle = color;
      path(lc,[[x-5,h-1],[x,h-9],[x+5,h-1]]); lc.fill();
    }
    const cc = curveCanvas.getContext("2d");
    const cw = curveCanvas.width, ch = curveCanvas.height;
    cc.clearRect(0,0,cw,ch);
    const point = (x,y) => [8+x*(cw-16), ch-8-y*(ch-16)];
    cc.strokeStyle = "#484951";
    for (const p of [0,.25,.5,.75,1]) {
      path(cc,[point(0,p),point(1,p)]); cc.stroke();
      path(cc,[point(p,0),point(p,1)]); cc.stroke();
    }
    path(cc,[point(0,0),point(1,1)]); cc.stroke();
    const curve = toneCurve(settings);
    cc.strokeStyle = "#f0b988"; cc.lineWidth = 2;
    path(cc,curve.samples.map((y,x) => point(x/(curve.samples.length-1),y))); cc.stroke();
    for (const [x,y] of curve.points) {
      cc.beginPath(); cc.arc(...point(x,y),5,0,2*Math.PI);
      cc.fillStyle = "#f7c39b"; cc.fill();
    }
  }

  function drag(canvas, start, move) {
    let action = null;
    function position(event) {
      const rect = canvas.getBoundingClientRect();
      return [(event.clientX-rect.left)/rect.width, (event.clientY-rect.top)/rect.height];
    }
    canvas.onpointerdown = event => {
      if (event.button !== 0) return;
      const p = position(event);
      action = start(p);
      canvas.setPointerCapture(event.pointerId);
      move(action,p);
    };
    canvas.onpointermove = event => { if (action !== null) move(action,position(event)); };
    canvas.onlostpointercapture = () => { if (action !== null) commit(); action = null; };
  }
  drag(levelCanvas, ([x]) => Math.abs(x-settings.black/100)<Math.abs(x-settings.white/100) ? "black" : "white",
    (key,[x]) => update(key, x*100));
  const xs = [0,.16,.36,.63,.85,1];
  const keys = ["shadows","lowerMid","upperMid","highlights"];
  drag(curveCanvas, ([x]) => keys.map((_, i) => i+1).reduce((a,b) => Math.abs(xs[a]-x)<Math.abs(xs[b]-x) ? a : b),
    (i,[,y]) => {
      const offset = (1-y)*160/144 - 8/144 - xs[i];
      const distance = offset < 0 ? xs[i]-xs[i-1] : xs[i+1]-xs[i];
      update(keys[i-1], offset * 100 / (.47 * distance));
    });

  function setBefore(value) {
    if (before === value) return;
    before = value;
    hold.setAttribute("aria-pressed", before);
    changed();
  }
  hold.onpointerdown = event => { if (event.button === 0) { hold.setPointerCapture(event.pointerId); setBefore(true); } };
  hold.onlostpointercapture = () => setBefore(false);
  hold.onkeydown = event => { if (event.key === " " || event.key === "Enter") { event.preventDefault(); setBefore(true); } };
  hold.onkeyup = () => setBefore(false);
  hold.onblur = () => setBefore(false);
  clip.onclick = () => { clipping = !clipping; clipLegend.hidden = !clipping; clip.setAttribute("aria-pressed", clipping); inspect(); };
  reset.onclick = () => { settings = normalizeTone(); sync(); changed(); commit(); };

  function feedback() {
    if (!preview) return;
    const { source, result, width, height, low, high, total } = preview;
    const pct = n => (100 * n / (total || 1)).toFixed(2) + "%";
    counts.textContent = `Shadow clipping ${pct(low)} · Highlight clipping ${pct(high)}`;
    for (let i=0; i<meters.length; i++) {
      const point = samples[i], {meter,clear} = meters[i];
      clear.disabled = !point;
      const from = point && patch(source,width,height,point);
      const to = point && patch(result,width,height,point);
      if (!from || !to) { meter.value = point ? "No visible pixels" : "Pick an image patch"; continue; }
      const rgb = v => v.rgb.map(Math.round).join(" / ");
      meter.value = `Luma ${from.mean.toFixed(1)} → ${to.mean.toFixed(1)}\nRGB ${rgb(from)} → ${rgb(to)}` +
        (i === 2 ? `\nSky variation (σ) ${from.sigma.toFixed(1)} → ${to.sigma.toFixed(1)}` : "");
    }
  }

  sync();

  return {
    value: () => ({...settings}),
    before: () => before,
    showClipping: () => clipping,
    pendingPick: () => Boolean(picked),
    samplePoints: () => showPins.checked ? samples : [],
    pins,
    save: () => ({ settings: {...settings}, samples: samples.map(p => p && {...p}) }),
    restore(state) {
      settings = normalizeTone(state?.settings ?? baseTone);
      samples = sampleNames.map((_,i) => {
        const p = state?.samples?.[i];
        return p && Number.isInteger(p.x) && Number.isInteger(p.y) ? {x:p.x,y:p.y} : null;
      });
      if (picked) arm(picked.target, picked.button);
      before = false;
      hold.setAttribute("aria-pressed", false);
      sync();
    },
    pick(point) {
      if (!picked || !preview) return;
      const {target,button} = picked;
      const {source,width,height} = preview;
      point = { x:Math.round(point.x), y:Math.round(point.y) };
      const data = patch(source,width,height,point);
      if (!data) return;
      arm(target,button);
      if (typeof target === "number") samples[target] = point;
      else if (target === "neutral") {
        const [r,g,b] = data.rgb.map(v => Math.max(1,v));
        const mean = luma(r,g,b);
        settings = normalizeTone({...settings, red:100*Math.log2(mean/r),
          green:100*Math.log2(mean/g), blue:100*Math.log2(mean/b), linked:true});
      } else settings = normalizeTone({...settings, [target]:100*data.mean/255});
      sync(); feedback(); changed(); commit();
    },
    update(source, result, width, height) {
      const bins = new Uint32Array(128);
      let total=0, low=0, high=0;
      for (let i=0; i<result.length; i+=4) {
        if (!result[i+3]) continue;
        total++;
        const r=result[i], g=result[i+1], b=result[i+2];
        if (r<=1 && g<=1 && b<=1) low++;
        if (r>=254 || g>=254 || b>=254) high++;
        bins[Math.min(127, luma(source[i],source[i+1],source[i+2]) >> 1)]++;
      }
      preview = {source,result,width,height,bins,total,low,high};
      feedback(); plots();
    },
  };
}
