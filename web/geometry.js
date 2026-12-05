// Rendering projection only; all physics arrives from Python.
// World units (x/c, y/c, y upward) <-> SVG units (viewBox 1000x620, y downward).
export const SCALE = 500;
export const ORIGIN = [240, 310];
export const project = ([x, y]) => [ORIGIN[0] + x * SCALE, ORIGIN[1] - y * SCALE];
export const unproject = ([u, v]) => [(u - ORIGIN[0]) / SCALE, (ORIGIN[1] - v) / SCALE];

export function nearestPanel(point, panels) {
  let best = null;
  for (const panel of panels) {
    const a = project(panel.start), b = project(panel.end), dx = b[0] - a[0], dy = b[1] - a[1];
    const t = Math.max(0, Math.min(1, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / (dx * dx + dy * dy)));
    const q = [a[0] + t * dx, a[1] + t * dy], distance = Math.hypot(point[0] - q[0], point[1] - q[1]);
    if (!best || distance < best.distance) best = {panel, distance, q, position: panel.start.map((v, i) => v + t * (panel.end[i] - v))};
  }
  return best?.distance < 24 ? best : null;
}
