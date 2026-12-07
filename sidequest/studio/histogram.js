// Count every nontransparent rendered pixel using rounded Rec.709 luma in RGB code values.
export function attachHistogram(canvas, stats, binInput, countOutput, logToggle) {
  const brush = canvas.getContext("2d");
  let bins = new Uint32Array(256);
  function inspect() {
    const bin = Math.min(255,Math.max(0,Math.round(Number(binInput.value) || 0)));
    binInput.value = bin;
    const all = bins.reduce((sum,count)=>sum+count,0);
    countOutput.value = bins[bin].toLocaleString() + " px · " +
      (all ? (100*bins[bin]/all).toFixed(3) : "0.000") + "%";
  }
  function draw() {
    const {width,height} = canvas;
    brush.clearRect(0,0,width,height);
    const maximum = Math.max(...bins);
    const axis = logToggle.checked ? Math.log1p : value=>value;
    const ceiling = axis(maximum || 1);
    brush.strokeStyle = "#3c3e46";
    brush.beginPath();
    for (const tick of [0,64,128,192,255]) {
      brush.moveTo(tick+.5,0);
      brush.lineTo(tick+.5,height);
    }
    for (const tick of [0.25,0.5,0.75]) {
      brush.moveTo(0,height*tick+.5);
      brush.lineTo(width,height*tick+.5);
    }
    brush.stroke();
    brush.fillStyle = "#d7ac81";
    for (let bin=0; bin<bins.length; bin++) {
      const bar = axis(bins[bin])/ceiling*(height-4);
      brush.fillRect(bin,height-bar,1,bar);
    }
    canvas.title = "Peak bin: " + maximum.toLocaleString() + " pixels · " +
      (logToggle.checked ? "log₁₊ count scale" : "linear count scale");
    inspect();
  }
  canvas.addEventListener("pointermove",event=>{
    const rect=canvas.getBoundingClientRect();
    binInput.value = Math.floor((event.clientX-rect.left)/rect.width*256);
    inspect();
  });
  binInput.addEventListener("input",inspect);
  logToggle.addEventListener("change",draw);
  return (rgba) => {
    bins = new Uint32Array(256);
    let count = 0;
    let sum = 0;
    for (let i=0;i<rgba.length;i+=4) {
      if (!rgba[i+3]) continue;
      const bin = Math.round(.2126*rgba[i]+.7152*rgba[i+1]+.0722*rgba[i+2]);
      bins[bin]++;
      sum += bin;
      count++;
    }
    if (!count) {
      stats.textContent = "0 visible pixels";
    } else {
      const min = bins.findIndex(value=>value>0);
      const max = bins.findLastIndex(value=>value>0);
      let cumulative = 0;
      let lowMiddle;
      let highMiddle;
      for (let bin=min;bin<=max;bin++) {
        cumulative += bins[bin];
        if (lowMiddle === undefined && cumulative > Math.floor((count-1)/2)) lowMiddle = bin;
        if (cumulative > Math.floor(count/2)) { highMiddle = bin; break; }
      }
      stats.textContent = count.toLocaleString() + " pixels · min " + min + " · max " + max +
        " · mean " + (sum/count).toFixed(2) + " · median " + (lowMiddle+highMiddle)/2;
    }
    draw();
  };
}
