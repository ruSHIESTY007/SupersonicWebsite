import {project, unproject, SCALE, ORIGIN} from './geometry.js';
import {findConvexityProblem} from './geometryValidation.js';
import {node} from './visualization.js';

const SNAP = 0.025;              // grid spacing in chord units
const PIVOT = [0.5, 0];          // pitch rotates the shape about mid-chord
const CLOSE_HIT = 14;            // radius for closing on the first corner, SVG units
// Corners get a much larger target than edges and are always tested first, so
// moving a corner is easier than adding one by accident. Both are screen pixels.
const CORNER_HIT = 18;
const EDGE_HIT = 7;
const DRAG_START = 4;            // movement below this is a click, not a drag
export const MAX_CORNERS = 40;   // same limit as MAX_VERTICES in shape_solver.py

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
 * On a closed shape: drag a corner to move it, press the middle of an edge to add
 * one there (and keep dragging to place it), select a corner and Delete to remove.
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
    this.press = null;     // corner being held: {pointerId, index, start, grabbed, from, added, moved, saved}
    this.selected = null;  // corner that Delete removes
    this.hover = null;     // {corner} or {edge, point} under the pointer
    this.cursor = null;
    this.grid = this.makeGrid();
    this.layer = node('g', {class: 'edit-layer'}, svg);
    svg.addEventListener('pointerdown', e => this.pointerDown(e));
    svg.addEventListener('pointermove', e => this.pointerMove(e));
    svg.addEventListener('pointerup', e => this.pointerUp(e));
    svg.addEventListener('pointercancel', e => this.pointerUp(e));
    svg.addEventListener('pointerleave', () => { this.cursor = this.hover = null; this.draw(); });
    svg.addEventListener('dblclick', () => this.close());
    document.addEventListener('keydown', e => this.keyDown(e));
  }

  // ── state ────────────────────────────────────────────────
  points() { return this.base.map(p => rotate(p, -this.pitch)); }
  problem() { return findConvexityProblem(this.points(), this.closed); }
  busy() { return Boolean(this.press?.moved) || !this.closed; }
  remember() { this.history.push({base: this.base.map(p => [...p]), closed: this.closed}); if (this.history.length > 100) this.history.shift(); }
  changed() { this.draw(); this.onChange(); }
  release() { this.press = this.selected = this.hover = null; }  // corner indices are about to change
  load(points) { this.remember(); this.release(); this.base = points.map(p => [...p]); this.closed = true; this.changed(); }
  clear() { this.remember(); this.release(); this.base = []; this.closed = false; this.changed(); }
  close() { if (!this.closed && this.base.length >= 3) { this.remember(); this.closed = true; this.changed(); } }
  undo() {
    const previous = this.history.pop();
    if (previous) { this.release(); this.base = previous.base; this.closed = previous.closed; this.changed(); }
  }
  removeSelected() {
    if (!this.closed || this.selected === null || this.base.length <= 3) return;
    const index = this.selected;
    this.remember();
    this.release();
    this.base.splice(index, 1);
    this.changed();
  }
  setPitch(degrees) { this.pitch = degrees; this.grid.setAttribute('patternTransform', `rotate(${degrees} ${project(PIVOT).join(' ')})`); this.draw(); }
  setSnap(on) { this.snap = on; this.draw(); }

  // ── pointer handling ─────────────────────────────────────
  svgPoint(event) { return new DOMPoint(event.clientX, event.clientY).matrixTransform(this.svg.getScreenCTM().inverse()); }
  pixel() { return 1 / this.svg.getScreenCTM().a; }  // one screen pixel in SVG units
  pointerBase(event) { const pt = this.svgPoint(event); return rotate(unproject([pt.x, pt.y]), this.pitch); }
  snapped(p) { return this.snap ? p.map(v => Math.round(v / SNAP) * SNAP) : p; }
  toBase(event) { return this.snapped(this.pointerBase(event)); }
  /** What a press here would act on: the nearest corner in reach, else a clear stretch of edge. */
  targetAt(event) {
    const pt = this.svgPoint(event), pts = this.points().map(project), px = this.pixel();
    let best = null, reach = CORNER_HIT * px;
    pts.forEach((q, corner) => {
      const distance = Math.hypot(q[0] - pt.x, q[1] - pt.y);
      if (distance <= reach) { reach = distance; best = {corner}; }
    });
    if (best || this.base.length >= MAX_CORNERS) return best;
    reach = EDGE_HIT * px;
    pts.forEach((a, edge) => {
      const b = pts[(edge + 1) % pts.length], dx = b[0] - a[0], dy = b[1] - a[1];
      const t = ((pt.x - a[0]) * dx + (pt.y - a[1]) * dy) / (dx * dx + dy * dy);
      if (!(t > 0 && t < 1)) return;
      const distance = Math.hypot(pt.x - a[0] - t * dx, pt.y - a[1] - t * dy);
      if (distance > reach) return;
      // Exactly on the edge, not snapped: snapping could pull it inside the shape.
      const from = this.base[edge], to = this.base[(edge + 1) % pts.length];
      reach = distance;
      best = {edge, point: from.map((v, i) => v + t * (to[i] - v))};
    });
    return best;
  }
  pointerDown(event) {
    if (event.button !== 0 || this.press) return;
    if (this.closed) return this.pressShape(event);
    const pt = this.svgPoint(event), p = this.toBase(event), last = this.base.at(-1);
    if (this.base.length >= 3) {
      const first = project(this.points()[0]);
      if (Math.hypot(first[0] - pt.x, first[1] - pt.y) <= CLOSE_HIT) return this.close();
    }
    if (this.base.length >= MAX_CORNERS) return;
    if (last && Math.hypot(p[0] - last[0], p[1] - last[1]) < 1e-9) return;
    this.remember();
    this.base.push(p);
    this.changed();
  }
  pressShape(event) {
    const target = this.targetAt(event);
    this.hover = null;
    this.selected = null;
    if (!target) return this.draw();
    const added = target.edge !== undefined, index = added ? target.edge + 1 : target.corner;
    if (added) { this.remember(); this.base.splice(index, 0, target.point); }
    this.selected = index;
    this.press = {pointerId: event.pointerId, index, added, moved: false, saved: added,
      start: [event.clientX, event.clientY], grabbed: this.pointerBase(event), from: this.base[index]};
    this.svg.setPointerCapture(event.pointerId);
    this.svg.style.cursor = 'grabbing';
    if (added) this.changed(); else this.draw();
  }
  pointerMove(event) {
    if (this.press) return this.dragCorner(event);
    this.cursor = this.toBase(event);
    this.hover = this.closed ? this.targetAt(event) : null;
    this.svg.style.cursor = !this.closed ? 'crosshair' : !this.hover ? 'default' : this.hover.edge === undefined ? 'grab' : 'copy';
    this.draw();
  }
  dragCorner(event) {
    const press = this.press;
    if (event.pointerId !== press.pointerId) return;
    if (!press.moved && Math.hypot(event.clientX - press.start[0], event.clientY - press.start[1]) < DRAG_START) return;
    press.moved = true;
    // Move by the pointer's travel, so grabbing a corner off-center doesn't make it jump.
    const now = this.pointerBase(event);
    const p = this.snapped(press.from.map((v, i) => v + now[i] - press.grabbed[i])), current = this.base[press.index];
    if (p[0] === current[0] && p[1] === current[1]) return;
    if (!press.saved) { this.remember(); press.saved = true; }
    this.base[press.index] = p;
    this.changed();
  }
  pointerUp(event) {
    const press = this.press;
    if (!press || event.pointerId !== press.pointerId) return;
    this.press = null;
    this.svg.style.cursor = 'grab';
    // Dragged back to where it started: nothing changed, so leave no undo step.
    const p = this.base[press.index];
    if (press.saved && !press.added && p[0] === press.from[0] && p[1] === press.from[1]) this.history.pop();
    if (press.moved) this.changed(); else this.draw();
  }
  keyDown(event) {
    if (event.key !== 'Delete' && event.key !== 'Backspace') return;
    if (this.selected === null || this.svg.closest('[hidden]') || event.target.matches?.('input, textarea, select')) return;
    event.preventDefault();
    this.removeSelected();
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
      if (this.cursor && pts.length < MAX_CORNERS) {
        const c = project(rotate(this.cursor, -this.pitch));
        node('line', {x1: pts.at(-1)[0], y1: pts.at(-1)[1], x2: c[0], y2: c[1], stroke: '#e8eef6', 'stroke-dasharray': '4 5', opacity: .6}, g);
      }
    }
    if (this.hover?.point) {  // where a click would add a corner
      const [cx, cy] = project(rotate(this.hover.point, -this.pitch));
      node('circle', {cx, cy, r: 5, class: 'add-hint', fill: '#62dece', opacity: .55}, g);
    }
    pts.forEach((p, i) => {
      const flagged = problem?.vertex === i, first = i === 0 && !this.closed && pts.length >= 3;
      const selected = this.selected === i, active = selected || this.hover?.corner === i;
      const color = flagged ? '#ff6b6b' : '#62dece';
      if (active) node('circle', {cx: p[0], cy: p[1], r: 14, fill: color, opacity: .25}, g);
      node('circle', {cx: p[0], cy: p[1], r: active ? 8 : 6, class: selected ? 'handle selected' : 'handle',
        fill: flagged || first || selected ? color : '#0b1018', stroke: selected ? '#ffffff' : color, 'stroke-width': 2}, g);
    });
  }
}
