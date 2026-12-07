export function rgbToHsv(rgb) {
  const high = Math.max(...rgb);
  const low = Math.min(...rgb);
  const chroma = high - low;
  const [r, g, b] = rgb;
  const sector = !chroma ? 0 : high === r ? (g-b)/chroma
    : high === g ? 2 + (b-r)/chroma : 4 + (r-g)/chroma;
  return [((sector * 60) + 360) % 360, high ? chroma / high * 100 : 0, high * 100];
}

export function hsvToRgb([h, s, v]) {
  const angle = ((h % 360) + 360) % 360 / 60;
  const chroma = v * s / 10000;
  const x = chroma * (1 - Math.abs(angle % 2 - 1));
  const offset = v / 100 - chroma;
  const colors = [[chroma,x,0],[x,chroma,0],[0,chroma,x],[0,x,chroma],[x,0,chroma],[chroma,0,x]];
  return colors[Math.floor(angle)].map(channel => channel + offset);
}

export function editableStops(stops) {
  return stops.map(([position, color]) => [
    position,
    Array.isArray(color) ? [...color] : rgbToHsv(
      [0,2,4].map(offset => parseInt(color.slice(offset,offset+2),16)/255)),
  ]);
}

const clamp = (value,min,max) => Math.min(max,Math.max(min,value));
const stopColor = (hsv) => "#" + hsvToRgb(hsv)
  .map(value=>Math.round(value*255).toString(16).padStart(2,"0")).join("");

function interpolate(stops, position) {
  const sorted = [...stops].sort((a,b)=>a[0]-b[0]);
  const upper = sorted.findIndex(([t])=>t>position);
  if (upper <= 0) return [...(upper === 0 ? sorted[0][1] : sorted.at(-1)[1])];
  const [left, right] = [sorted[upper-1], sorted[upper]];
  const amount = (position-left[0])/(right[0]-left[0]);
  const a = hsvToRgb(left[1]);
  const b = hsvToRgb(right[1]);
  return rgbToHsv(a.map((value,i)=>value+(b[i]-value)*amount));
}

// One set of HSV controls follows the selected stop. Pointer moves update the
// image immediately; releasing the handle records the whole drag as one edit.
export function mountGradientEditor(container, getStops, saveStops, commit) {
  container.replaceChildren();
  let selected = 0;
  let drag = null;
  const rail = document.createElement("div");
  rail.className = "gradient-rail";
  const ramp = document.createElement("div");
  ramp.className = "gradient-ramp";
  ramp.title = "Click to add a stop";
  rail.append(ramp);
  const toolbar = document.createElement("div");
  toolbar.className = "gradient-toolbar";
  const picker = document.createElement("input");
  picker.type = "color";
  picker.setAttribute("aria-label", "Selected stop color");
  const positionLabel = document.createElement("label");
  positionLabel.textContent = "Position %";
  const positionInput = document.createElement("input");
  Object.assign(positionInput,{type:"number",min:0,max:100,step:.1});
  positionLabel.append(positionInput);
  const add = document.createElement("button");
  const remove = document.createElement("button");
  add.type = remove.type = "button";
  add.textContent = "Add";
  remove.textContent = "Remove";
  add.setAttribute("aria-label","Add gradient stop");
  remove.setAttribute("aria-label","Remove selected gradient stop");
  toolbar.append(picker,positionLabel,add,remove);
  const hsvFields = document.createElement("div");
  hsvFields.className = "gradient-hsv";
  const hsv = [["Hue",360],["Saturation",100],["Value",100]].map(([name,max],index)=>{
    const label = document.createElement("label");
    const header = document.createElement("span");
    const value = document.createElement("output");
    const input = document.createElement("input");
    Object.assign(input,{type:"range",min:0,max,step:.1});
    input.setAttribute("aria-label",name);
    header.append(name,value);
    label.append(header,input);
    hsvFields.append(label);
    input.addEventListener("input", () => {
      const stops = editableStops(getStops());
      stops[selected][1][index] = Number(input.value);
      update(stops);
    });
    return {input,value};
  });
  container.append(rail,toolbar,hsvFields);

  function refresh() {
    const stops = getStops();
    const sorted = [...stops].sort((a,b)=>a[0]-b[0]);
    ramp.style.background = "linear-gradient(90deg, " + sorted
      .map(([t,color])=>stopColor(color)+" "+t*100+"%").join(",") + ")";
    for (const handle of rail.querySelectorAll(".gradient-handle")) {
      const i = Number(handle.dataset.stop);
      const [position,color] = stops[i];
      handle.style.left = 100*position + "%";
      handle.style.setProperty("--stop-color", stopColor(color));
      handle.classList.toggle("selected",i===selected);
      handle.setAttribute("aria-valuenow",String(Number((100*position).toFixed(2))));
      handle.title = "Stop " + (i+1) + " · " + (100*position).toFixed(1) + "%";
    }
    const [position,color] = stops[selected];
    if (document.activeElement !== positionInput) positionInput.value = Number((position*100).toFixed(2));
    picker.value = stopColor(color);
    hsv.forEach(({input,value},i)=>{
      input.value = color[i];
      value.value = Number(color[i].toFixed(1)) + (i===0 ? "°" : "%");
    });
    remove.disabled = stops.length <= 2;
    add.disabled = stops.length >= 24;
  }

  function rebuildHandles() {
    rail.querySelectorAll(".gradient-handle").forEach(handle=>handle.remove());
    getStops().forEach((_,i)=>{
      const handle = document.createElement("button");
      handle.type = "button";
      handle.className = "gradient-handle";
      handle.dataset.stop = i;
      handle.setAttribute("role","slider");
      handle.setAttribute("aria-label","Gradient stop "+(i+1)+" position");
      handle.setAttribute("aria-valuemin","0");
      handle.setAttribute("aria-valuemax","100");
      rail.append(handle);
    });
    refresh();
  }

  function update(stops) {
    saveStops(stops);
    refresh();
  }
  function move(position) {
    const stops = editableStops(getStops());
    stops[selected][0] = clamp(position,0,1);
    update(stops);
  }
  function insert(position) {
    const stops = editableStops(getStops());
    if (stops.length >= 24) return;
    selected = stops.length;
    saveStops([...stops,[position,interpolate(stops,position)]]);
    rebuildHandles();
    rail.querySelector('[data-stop="'+selected+'"]')?.focus();
    commit();
  }
  function drop() {
    if (getStops().length <= 2) return;
    const stops = getStops().filter((_,i)=>i!==selected);
    selected = Math.min(selected,stops.length-1);
    saveStops(stops);
    rebuildHandles();
    rail.querySelector('[data-stop="'+selected+'"]')?.focus();
    commit();
  }
  function pointerPosition(event) {
    const box = ramp.getBoundingClientRect();
    return clamp((event.clientX-box.left)/box.width,0,1);
  }
  rail.addEventListener("pointerdown",event=>{
    const handle = event.target.closest(".gradient-handle");
    if (!handle || event.button !== 0) return;
    selected = Number(handle.dataset.stop);
    handle.focus();
    drag = { pointer:event.pointerId, initial: pointerPosition(event), stop:getStops()[selected][0] };
    rail.setPointerCapture(event.pointerId);
    refresh();
    event.preventDefault();
  });
  rail.addEventListener("pointermove",event=>{
    if (drag?.pointer === event.pointerId) move(drag.stop + pointerPosition(event) - drag.initial);
  });
  rail.addEventListener("lostpointercapture",event=>{
    if (drag?.pointer !== event.pointerId) return;
    drag = null;
    commit();
  });
  rail.addEventListener("focusin",event=>{
    if (event.target.matches(".gradient-handle")) {
      selected = Number(event.target.dataset.stop);
      refresh();
    }
  });
  rail.addEventListener("keydown",event=>{
    if (!event.target.matches(".gradient-handle")) return;
    if (["Delete","Backspace"].includes(event.key)) {
      event.preventDefault();
      drop();
      return;
    }
    const amount = event.shiftKey ? .05 : .01;
    const movement = { ArrowLeft:-amount, ArrowDown:-amount, ArrowRight:amount, ArrowUp:amount };
    if (!(event.key in movement) && !["Home","End"].includes(event.key)) return;
    event.preventDefault();
    move(event.key==="Home" ? 0 : event.key==="End" ? 1 : getStops()[selected][0]+movement[event.key]);
    commit();
  });
  ramp.addEventListener("click",event=>insert(pointerPosition(event)));
  positionInput.addEventListener("input",()=>{
    if (Number.isFinite(positionInput.valueAsNumber)) move(positionInput.valueAsNumber/100);
  });
  positionInput.addEventListener("change",()=>{positionInput.value = Number((100*getStops()[selected][0]).toFixed(2));});
  picker.addEventListener("input",()=>{
    const stops = editableStops(getStops());
    stops[selected][1] = editableStops([[0,picker.value.slice(1)]])[0][1];
    update(stops);
  });
  add.addEventListener("click",()=>{
    const positions = [0,...getStops().map(([position])=>position).sort((a,b)=>a-b),1];
    let widest = 0;
    let middle = .5;
    for (let i=1;i<positions.length;i++) {
      const gap = positions[i]-positions[i-1];
      if (gap> widest) {
        widest = gap;
        middle = positions[i-1]+gap/2;
      }
    }
    insert(middle);
  });
  remove.addEventListener("click",drop);
  rebuildHandles();
}
