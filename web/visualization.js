import {project, nearestPanel} from './geometry.js';
const ns = 'http://www.w3.org/2000/svg';
const colors = {shock: '#f9ae6c', expansion: '#62dece'};
export function node(tag, attrs, parent) {
  const e = document.createElementNS(ns, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  parent.append(e);
  return e;
}
function line(a, b, attrs, parent) { return node('line', {x1: a[0], y1: a[1], x2: b[0], y2: b[1], ...attrs}, parent); }
function text(p, value, parent) { const e = node('text', {x: p[0], y: p[1]}, parent); e.textContent = value; }
const ray = (origin, angle) => [origin[0] + 1800 * Math.cos(angle * Math.PI / 180), origin[1] - 1800 * Math.sin(angle * Math.PI / 180)];

// Renders one solution (parametric or drawn shape) into a .flow-view panel.
export class FlowView {
  constructor(root, {canProbe = () => true} = {}) {
    this.root = root;
    this.svg = root.querySelector('.flow-svg');
    this.layer = node('g', {class: 'flow-layer'}, this.svg);
    this.probe = root.querySelector('.probe');
    this.empty = root.querySelector('.empty');
    this.canProbe = canProbe;
    this.svg.addEventListener('pointermove', e => this.inspect(e));
    this.svg.addEventListener('pointerleave', () => this.clearProbe());
    for (const toggle of root.querySelectorAll('[data-toggle=waves],[data-toggle=labels]')) {
      toggle.addEventListener('change', () => this.render(this.solution));
    }
  }
  shows(name) { return this.root.querySelector(`[data-toggle=${name}]`).checked; }
  clearProbe() { this.probe.hidden = true; this.crosshair?.remove(); this.crosshair = null; }
  clear() { this.solution = null; this.layer.replaceChildren(); this.clearProbe(); }
  render(solution) {
    this.solution = solution;
    this.layer.replaceChildren();
    this.clearProbe();
    if (!solution) return;
    this.empty.hidden = true;
    const g = this.layer, geometry = solution.geometry, labels = this.shows('labels');
    line([35, 310], [930, 310], {stroke: '#52657b', 'stroke-dasharray': '5 8', opacity: .35}, g);
    if (this.shows('waves')) {
      for (const wave of solution.waves) {
        const origin = project(wave.origin), ends = wave.directions.map(angle => ray(origin, angle));
        if (wave.type === 'expansion') {
          node('polygon', {points: [origin, ...ends].map(p => p.join(',')).join(' '), fill: colors.expansion, 'fill-opacity': .07}, g);
          for (let i = 0; i <= 7; i++) {
            const angle = wave.directions[0] + (wave.directions[1] - wave.directions[0]) * i / 7;
            line(origin, ray(origin, angle), {stroke: colors.expansion, 'stroke-opacity': i === 0 || i === 7 ? .8 : .3, 'stroke-width': 1}, g);
          }
        } else line(origin, ends[0], {stroke: colors.shock, 'stroke-width': 2}, g);
        if (labels) {
          const side = wave.side === 'upper' ? -1 : 1;
          text([origin[0] + 50, origin[1] + side * 100], `${wave.panel} · ${wave.type === 'shock' ? 'β ' + wave.beta.toFixed(2) + '°' : 'Δ ' + wave.turn.toFixed(2) + '°'}`, g);
        }
      }
    }
    node('polygon', {points: geometry.outline.map(p => project(p).join(',')).join(' '), fill: '#1e3145', stroke: '#b9cbdc', 'stroke-width': 2, class: 'body'}, g);
    line(project(geometry.leading_edge), project(geometry.trailing_edge), {stroke: '#788ea4', 'stroke-dasharray': '4 5', opacity: .6}, g);
    if (labels) {
      for (const panel of solution.panels) {
        if (panel.surface === 'base') continue;
        const a = project(panel.start), b = project(panel.end);
        text([(a[0] + b[0]) / 2 - 35, (a[1] + b[1]) / 2 + (panel.surface === 'upper' ? -16 : 24)], `${panel.id} · Cp ${panel.cp.toFixed(3)}`, g);
      }
    }
    const centerY = geometry.outline.reduce((sum, p) => sum + p[1], 0) / geometry.outline.length;
    for (const [k, p] of Object.entries(geometry.labels)) {
      const q = project(p);
      node('circle', {cx: q[0], cy: q[1], r: 3, fill: '#e8eef6'}, g);
      if (labels) text([q[0] - 4, q[1] + (p[1] < centerY - 1e-9 ? 24 : -14)], k, g);
    }
    text([35, 590], 'x/c →   y/c ↑', g);
  }
  inspect(event) {
    if (!this.solution || !this.canProbe()) return this.clearProbe();
    const pt = new DOMPoint(event.clientX, event.clientY).matrixTransform(this.svg.getScreenCTM().inverse());
    const hit = nearestPanel([pt.x, pt.y], this.solution.panels);
    this.clearProbe();
    if (!hit) return;
    const p = hit.panel;
    this.probe.innerHTML = p.surface === 'base'
      ? `<strong>${p.id} / base</strong><br>p/p∞ &nbsp; 1 (assumed)<br>Cp &nbsp; 0<br>Base flow is not modeled`
      : `<strong>${p.id} / ${p.surface} surface</strong><br>p/p∞ &nbsp; ${p.pressure_ratio.toFixed(5)}<br>Cp &nbsp; ${p.cp.toFixed(5)}<br>Mach &nbsp; ${p.mach.toFixed(4)}<br>Flow &nbsp; ${p.flow_angle.toFixed(2)}°<br>x/c &nbsp; ${hit.position[0].toFixed(3)}<br>Uniform panel state`;
    this.probe.hidden = false;
    const rect = this.svg.getBoundingClientRect();
    this.probe.style.left = `${Math.max(8, Math.min(event.clientX - rect.left + 16, rect.width - this.probe.offsetWidth - 8))}px`;
    this.probe.style.top = `${Math.max(8, Math.min(event.clientY - rect.top + 16, rect.height - this.probe.offsetHeight - 8))}px`;
    this.crosshair = node('g', {class: 'crosshair'}, this.layer);
    line([hit.q[0] - 8, hit.q[1]], [hit.q[0] + 8, hit.q[1]], {stroke: '#62dece'}, this.crosshair);
    line([hit.q[0], hit.q[1] - 8], [hit.q[0], hit.q[1] + 8], {stroke: '#62dece'}, this.crosshair);
  }
}
