// Draw headless FIREPLACE streamlines over the registered canvas.
export function drawMagnetism(context, geometry, settings, width, height) {
  if (!settings.magneticVisible || settings.magneticOpacity <= 0) return;
  context.save();
  context.scale(width / geometry.width, height / geometry.height);
  context.globalCompositeOperation = "screen";
  context.globalAlpha = settings.magneticOpacity / 100;
  context.lineWidth = settings.magneticThickness;
  context.lineCap = "round";
  context.lineJoin = "round";
  for (const path of geometry.paths) {
    const first = path[0], last = path.at(-1);
    if (first[0] === last[0] && first[1] === last[1]) continue;
    const fade = context.createLinearGradient(...first, ...last);
    fade.addColorStop(0, "transparent");
    fade.addColorStop(0.16, settings.magneticColor);
    fade.addColorStop(0.84, settings.magneticColor);
    fade.addColorStop(1, "transparent");
    context.strokeStyle = fade;
    const dash = settings.magneticDashLength;
    context.setLineDash(settings.magneticDashed ? [dash, dash * 0.65] : []);
    context.beginPath();
    context.moveTo(...first);
    for (let i = 1; i < path.length; i++) context.lineTo(...path[i]);
    context.stroke();

    if (settings.magneticArrows && path.length >= 6) {
      context.setLineDash([]);
      for (const sign of [-1, 1]) {
        const index = Math.round((path.length - 1) * (0.5 + sign * 0.18));
        const tip = path[index], tail = path[index - sign];
        const angle = Math.atan2(tip[1] - tail[1], tip[0] - tail[0]);
        const size = Math.max(12, settings.magneticThickness * 3);
        context.beginPath();
        context.moveTo(tip[0] - size * Math.cos(angle - 0.5), tip[1] - size * Math.sin(angle - 0.5));
        context.lineTo(...tip);
        context.lineTo(tip[0] - size * Math.cos(angle + 0.5), tip[1] - size * Math.sin(angle + 0.5));
        context.stroke();
      }
    }
  }
  context.restore();
}
