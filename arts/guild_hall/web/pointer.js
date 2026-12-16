const SLOP = 5;
const PAUSE = 60;
const LINE = 16;

const span = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const between = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });

export function listen(canvas, on) {
  const held = new Map();
  let start = null;
  let dragged = false;
  let moved = 0;
  let speed = { x: 0, y: 0 };

  const spot = e => ({ x: e.offsetX, y: e.offsetY });

  canvas.addEventListener('pointerdown', e => {
    if (e.button > 1) return;
    e.preventDefault();
    canvas.setPointerCapture(e.pointerId);
    if (!held.size) {
      start = { ...spot(e), button: e.button };
      dragged = false;
      speed = { x: 0, y: 0 };
      on.hold();
    } else {
      dragged = true;
    }
    held.set(e.pointerId, spot(e));
  });

  canvas.addEventListener('pointermove', e => {
    const p = spot(e);
    if (e.pointerType === 'mouse') on.hover(p);
    if (!held.has(e.pointerId)) return;
    const before = [...held.values()];
    if (held.size === 1 && !dragged) {
      if (span(p, start) < SLOP) return;
      dragged = true;
      moved = e.timeStamp;
    }
    const last = held.get(e.pointerId);
    held.set(e.pointerId, p);
    if (held.size === 1) {
      const ms = Math.max(1, e.timeStamp - moved);
      for (const axis of ['x', 'y']) speed[axis] = speed[axis] * 0.6 + (p[axis] - last[axis]) / ms * 0.4;
      moved = e.timeStamp;
      on.drag(p.x - last.x, p.y - last.y);
    } else if (held.size === 2) {
      const after = [...held.values()];
      on.pinch(span(...after) / Math.max(1, span(...before)), between(...after), between(...before));
    }
  });

  const end = e => {
    if (!held.delete(e.pointerId) || held.size) return;
    if (dragged) {
      on.drop(e.timeStamp - moved < PAUSE ? speed : { x: 0, y: 0 });
    } else {
      on.drop({ x: 0, y: 0 });
      if (e.type === 'pointerup' && start.button === 0) on.tap(start);
    }
  };
  canvas.addEventListener('pointerup', end);
  canvas.addEventListener('pointercancel', end);
  canvas.addEventListener('pointerleave', () => on.hover(null));

  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    const unit = [1, LINE, canvas.clientHeight][e.deltaMode];
    const x = e.deltaX * unit;
    const y = e.deltaY * unit;
    if (e.ctrlKey) on.wheel(Math.exp(-y * 0.01), spot(e));
    else if (e.shiftKey || Math.abs(x) > Math.abs(y)) on.drag(-(x || y), 0);
    else on.wheel(Math.exp(-y * 0.0022), spot(e));
  }, { passive: false });
}
