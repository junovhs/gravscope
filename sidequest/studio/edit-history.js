const HISTORY_LIMIT = 64;

function equal(a, b) {
  if (!a || !b) return false;
  const withoutMasks = (_key, value) => value instanceof Uint8Array ? null : value;
  return JSON.stringify(a,withoutMasks) === JSON.stringify(b,withoutMasks)
    && a.layers.every((layer,i) => layer.pixels === b.layers[i]?.pixels);
}

export function recordEdit(history, state) {
  if (equal(history.states[history.index],state)) return false;
  history.states.splice(history.index + 1);
  history.states.push(state);
  if (history.states.length > HISTORY_LIMIT) history.states.shift();
  history.index = history.states.length - 1;
  return true;
}
