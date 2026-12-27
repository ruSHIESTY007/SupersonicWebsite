import {solveCase, solveShape} from './api.js';
import {createControls, PARAMETRIC, DRAW} from './controls.js';
import {FlowView} from './visualization.js';
import {renderResults} from './results.js';
import {ShapeEditor, PRESETS, MAX_CORNERS} from './draw.js';

// Live feedback (HIG): re-solve shortly after inputs change. Only the newest
// request is allowed to update the page, so slow responses can't overwrite fast ones.
function liveSolver(request, onResult, onError, delay = 90) {
  let timer = null, latest = 0;
  const run = async () => {
    const id = ++latest;
    try {
      const result = await request();
      if (id === latest) onResult(result);
    } catch (error) {
      if (id === latest) onError(error);
    }
  };
  return {
    soon() { clearTimeout(timer); timer = setTimeout(run, delay); },
    now() { clearTimeout(timer); return run(); },
    cancel() { clearTimeout(timer); latest++; },
  };
}

// ── Parametric tab ─────────────────────────────────────────
const parametric = document.getElementById('tab-parametric');
const pStatus = parametric.querySelector('.status');
const pForm = parametric.querySelector('#case-form');
const pView = new FlowView(parametric.querySelector('.flow-view'));
const pControls = createControls(parametric.querySelector('.controls-list'), PARAMETRIC, () => {
  if (pControls.valid()) pSolver.soon();
  else pStatus.textContent = 'Enter values inside the slider ranges.';
});
const pSolver = liveSolver(
  () => solveCase(pControls.values()),
  result => { pControls.setMachRange(result.mach_range); pView.render(result); renderResults(parametric, result); pStatus.textContent = 'Solution complete. Probe a surface panel.'; },
  error => {
    pControls.setMachRange(error.machRange);
    pView.clear();
    pView.empty.textContent = 'No solution at these settings.';
    pView.empty.hidden = false;
    renderResults(parametric, null);
    pStatus.textContent = error.message;
  },
);
pForm.addEventListener('submit', event => { event.preventDefault(); if (pForm.reportValidity()) pSolver.now(); });
pSolver.now();

// ── Draw tab ───────────────────────────────────────────────
const draw = document.getElementById('tab-draw');
const dStatus = draw.querySelector('.status');
const validity = draw.querySelector('.validity');
const [undoButton, clearButton, closeButton] = ['undo', 'clear', 'close'].map(name => draw.querySelector(`[data-action=${name}]`));
let editor;
const dView = new FlowView(draw.querySelector('.flow-view'), {canProbe: () => !editor.busy()});
editor = new ShapeEditor(dView.svg, onShapeChange);
const dControls = createControls(draw.querySelector('.controls-list'), DRAW, key => {
  if (key === 'pitch') editor.setPitch(dControls.values().pitch);
  onShapeChange();
}, 'draw-');
const dSolver = liveSolver(
  () => { const {mach, temperature} = dControls.values(); return solveShape({mach, temperature, vertices: editor.points()}); },
  result => { dControls.setMachRange(result.mach_range); dView.render(result); renderResults(draw, result); dStatus.textContent = 'Solution updated. Probe a surface panel.'; },
  error => { dControls.setMachRange(error.machRange); dView.clear(); renderResults(draw, null); dStatus.textContent = error.message; },
);

function onShapeChange() {
  const problem = editor.problem(), n = editor.base.length;
  dView.empty.hidden = n > 0;
  undoButton.disabled = !editor.history.length;
  clearButton.disabled = !n;
  closeButton.disabled = editor.closed || n < 3;
  if (!editor.closed) {
    validity.dataset.state = problem ? 'bad' : 'idle';
    validity.textContent = problem ? problem.reason
      : n < 3 ? `Click to place corners (${n} so far).`
      : (n >= MAX_CORNERS ? `${MAX_CORNERS}-corner limit reached. ` : '') + 'Click the first corner or Finish shape to complete it.';
  } else {
    validity.dataset.state = problem ? 'bad' : 'good';
    validity.textContent = problem ? problem.reason : `Convex shape · ${n} corners${n >= MAX_CORNERS ? ' (maximum)' : ''}`;
  }
  if (!editor.closed || problem || !dControls.valid()) {
    dSolver.cancel();
    if (!editor.closed || problem) dControls.setMachRange(null);
    dView.clear();
    renderResults(draw, null);
    dStatus.textContent = '';
    return;
  }
  dSolver.soon();
}

editor.setPitch(dControls.values().pitch);
for (const button of draw.querySelectorAll('[data-preset]')) button.addEventListener('click', () => editor.load(PRESETS[button.dataset.preset]));
undoButton.addEventListener('click', () => editor.undo());
clearButton.addEventListener('click', () => editor.clear());
closeButton.addEventListener('click', () => editor.close());
draw.querySelector('[data-toggle=snap]').addEventListener('change', event => editor.setSnap(event.target.checked));
document.addEventListener('keydown', event => {
  if (draw.hidden || event.target.matches('input')) return;
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') { event.preventDefault(); editor.undo(); }
  else if (event.key === 'Enter' && !event.target.matches('button')) editor.close();  // Enter on a button presses it
  else if (event.key === 'Backspace' && !editor.closed) { event.preventDefault(); editor.undo(); }
});
editor.load(PRESETS.diamond);
editor.history = [];
onShapeChange();

// ── Tabs (segmented control) ───────────────────────────────
const tabs = [...document.querySelectorAll('[role=tab]')];
function selectTab(name) {
  for (const tab of tabs) {
    const selected = tab.dataset.tab === name;
    tab.setAttribute('aria-selected', selected);
    tab.tabIndex = selected ? 0 : -1;
    document.getElementById(tab.getAttribute('aria-controls')).hidden = !selected;
  }
  document.getElementById('intro-text').textContent = document.getElementById(`tab-${name}`).dataset.intro;
  try { localStorage.setItem('machlab-tab', name); } catch {}
}
for (const tab of tabs) {
  tab.addEventListener('click', () => selectTab(tab.dataset.tab));
  tab.addEventListener('keydown', event => {
    const step = {ArrowRight: 1, ArrowLeft: -1}[event.key];
    if (!step) return;
    const next = tabs[(tabs.indexOf(tab) + step + tabs.length) % tabs.length];
    selectTab(next.dataset.tab);
    next.focus();
  });
}
let saved = null;
try { saved = localStorage.getItem('machlab-tab'); } catch {}
if (saved && document.getElementById(`tab-${saved}`)) selectTab(saved);
