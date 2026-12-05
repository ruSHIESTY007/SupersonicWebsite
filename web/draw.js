import {project, unproject, SCALE, ORIGIN} from './geometry.js';
import {findConvexityProblem} from './geometryValidation.js';
import {node} from './visualization.js';

const SNAP = 0.025;              // grid spacing in chord units
const PIVOT = [0.5, 0];          // pitch rotates the shape about mid-chord
const HIT = 14;                  // grab radius for corners, SVG units

const h6 = .5 * Math.tan(6 * Math.PI / 180);
export const PRESETS = {
  diamond: [[0, 0], [.5, -h6], [1, 0], [.5, h6]],
  wedge: [[0, 0], [1, -2 * h6], [1, 2 * h6]],
  hexagon: [[0, 0], [.3, -.06], [.7, -.06], [1, 0], [.7, .06], [.3, .06]],
};

function rotate([x, y], degrees) {
  const r = degrees * Math.PI / 180, dx = x - PIVOT[0], dy = y - PIVOT[1];
  return [PIVOT[0] + dx * Math.cos(r) - dy * Math.sin(r), PIVOT[1] + dx * Math.sin(r) + dy * Math.cos(r)];
}

/**
 * Click-to-draw polygon editor layered on top of a FlowView's SVG.
 * `base` holds the corners as drawn; the flow sees them rotated by -pitch.
 */
export class ShapeEditor {
  constructor(svg, onChange) {
    this.svg = svg;
    this.onChange = onChange;
    this.base = [];
    this.closed = false;
    this.pitch = 0;
    this.snap = true;
    this.history = [];
    this.drag = null;
    this.cursor = null;
    this.grid = this.makeGrid();
    this.layer = node('g', {class: 'edit-layer'}, svg);
    svg.addEventListener('pointerdown', e => this.pointerDown(e));
    svg.addEventListener('pointermove', e => this.pointerMove(e));
    svg.addEventListener('pointerup', e => this.pointerUp(e));
    svg.addEventListener('pointerleave', () => { this.cursor = null; this.draw(); });
    svg.addEventListener('dblclick', e => this.doubleClick(e));
  }

  // ── state ────────────────────────────────────────────────
  points() { return this.base.map(p => rotate(p, -this.pitch)); }
  problem() { return findConvexityProblem(this.points(), this.closed); }
  busy() { return this.drag !== null || !this.closed; }
  remember() { this.history.push({base: this.base.map(p => [...p]), closed: this.closed}); if (this.history.length > 100) this.history.shift(); }
  changed() { this.draw(); this.onChange(); }
  load(points) { this.remember(); this.base = points.map(p => [...p]); this.closed = true; this.changed(); }
  clear() { this.remember(); this.base = []; this.closed = false; this.changed(); }
  close() { if (!this.closed && this.base.length >= 3) { this.remember(); this.closed = true; this.changed(); } }
  undo() {
    const previous = this.history.pop();
    if (previous) { this.base = previous.base; this.closed = previous.closed; this.changed(); }
  }
  setPitch(degrees) { this.pitch = degrees; this.grid.setAttribute('patternTransform', `rotate(${degrees} ${project(PIVOT).join(' ')})`); this.draw(); }
  setSnap(on) { this.snap = on; this.draw(); }

  // ── pointer handling ─────────────────────────────────────
  svgPoint(event) { return new DOMPoint(event.clientX, event.clientY).matrixTransform(this.svg.getScreenCTM().inverse()); }
  toBase(event) {
    const pt = this.svgPoint(event);
    let p = rotate(unproject([pt.x, pt.y]), this.pitch);
    if (this.snap) p = p.map(v => Math.round(v / SNAP) * SNAP);
    return p;
  }
  cornerAt(event) {
    const pt = this.svgPoint(event);
    return this.points().findIndex(p => { const q = project(p); return Math.hypot(q[0] - pt.x, q[1] - pt.y) <= HIT; });
  }
  edgeAt(event) {
    const pt = this.svgPoint(event), pts = this.points().map(project);
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length], dx = b[0] - a[0], dy = b[1] - a[1];
      const t = Math.max(0, Math.min(1, ((pt.x - a[0]) * dx + (pt.y - a[1]) * dy) / (dx * dx + dy * dy)));
      if (Math.hypot(pt.x - a[0] - t * dx, pt.y - a[1] - t * dy) <= HIT / 2) return i;
    }
    return -1;
  }
  pointerDown(event) {
    if (event.button !== 0 || event.detail > 1) return;
    const corner = this.cornerAt(event);
    if (this.closed) {
      if (corner < 0) return;
      this.remember();
      this.drag = corner;
      this.svg.setPointerCapture(event.pointerId);
      this.draw();
      return;
    }
    if (corner === 0 && this.base.length >= 3) return this.close();
    const p = this.toBase(event), last = this.base.at(-1);
    if (last && Math.hypot(p[0] - last[0], p[1] - last[1]) < 1e-9) return;
    this.remember();
    this.base.push(p);
    this.changed();
  }
  pointerMove(event) {
    this.cursor = this.toBase(event);
    if (this.drag !== null) {
      this.base[this.drag] = this.cursor;
      return this.changed();
    }
    this.svg.style.cursor = this.closed ? (this.cornerAt(event) >= 0 ? 'grab' : 'default') : 'crosshair';
    if (!this.closed) this.draw();
  }
  pointerUp(event) {
    if (this.drag === null) return;
    this.drag = null;
    this.svg.releasePointerCapture(event.pointerId);
    this.changed();
  }
  doubleClick(event) {
    if (!this.closed) return this.close();
    const corner = this.cornerAt(event);
    if (corner >= 0) {
      if (this.base.length > 3) { this.remember(); this.base.splice(corner, 1); this.changed(); }
      return;
    }
    const edge = this.edgeAt(event);
    if (edge >= 0) { this.remember(); this.base.splice(edge + 1, 0, this.toBase(event)); this.changed(); }
  }

  // ── drawing ──────────────────────────────────────────────
  makeGrid() {
    const defs = node('defs', {}, this.svg), step = SNAP * SCALE;
    const pattern = node('pattern', {id: 'snap-grid', width: step, height: step, patternUnits: 'userSpaceOnUse',
      x: ORIGIN[0] - step / 2, y: ORIGIN[1] - step / 2}, defs);
    node('circle', {cx: step / 2, cy: step / 2, r: 1.2, fill: '#9fb6cc', opacity: .35}, pattern);
    this.gridRect = node('rect', {x: -1000, y: -1000, width: 3000, height: 3000, fill: 'url(#snap-grid)', 'pointer-events': 'none'}, this.svg);
    this.svg.prepend(defs, this.gridRect);  // beneath the flow layer
    return pattern;
  }
  draw() {
    this.gridRect.style.display = this.snap ? '' : 'none';
    const g = this.layer, pts = this.points().map(project), problem = this.problem();
    g.replaceChildren();
    if (!pts.length) return;
    const bad = problem !== null && (this.closed || problem.vertex !== null);
    const stroke = bad ? '#ff6b6b' : '#e8eef6';
    if (this.closed) {
      node('polygon', {points: pts.map(p => p.join(',')).join(' '), fill: bad ? '#ff6b6b14' : 'none', stroke, 'stroke-width': 2, 'stroke-linejoin': 'round'}, g);
    } else {
      node('polyline', {points: pts.map(p => p.join(',')).join(' '), fill: 'none', stroke, 'stroke-width': 2}, g);
      if (this.cursor) {
        const c = project(rotate(this.cursor, -this.pitch));
        node('line', {x1: pts.at(-1)[0], y1: pts.at(-1)[1], x2: c[0], y2: c[1], stroke: '#e8eef6', 'stroke-dasharray': '4 5', opacity: .6}, g);
      }
    }
    pts.forEach((p, i) => {
      const flagged = problem?.vertex === i, first = i === 0 && !this.closed && pts.length >= 3;
      node('circle', {cx: p[0], cy: p[1], r: this.drag === i ? 8 : 6, class: 'handle',
        fill: flagged ? '#ff6b6b' : first ? '#62dece' : '#0b1018', stroke: flagged ? '#ff6b6b' : '#62dece', 'stroke-width': 2}, g);
    });
  }
}
