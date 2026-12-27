const fmt = (v, digits, suffix = '') => v === null || v === undefined ? '—' : v.toFixed(digits) + suffix;

// Fills every [data-out] element inside a tab with values from a solution.
export function renderResults(root, solution) {
  const out = name => root.querySelector(`[data-out=${name}]`);
  const set = (name, value) => { const el = out(name); if (el) el.textContent = value; };
  const r = solution?.results;
  set('cl', r ? r.CL.toFixed(4) : '—');
  set('cd', r ? r.CD.toFixed(5) : '—');
  set('sound', r ? r.speed_of_sound.toFixed(1) + ' m/s' : '—');
  set('incidence', r && r.incidence !== undefined ? r.incidence.toFixed(2) + '°' : '—');
  set('chord', solution?.geometry ? solution.geometry.chord.toFixed(3) : '—');
  if (!solution) set('case', 'NO SOLUTION');
  if (solution?.mode === 'parametric') set('case', `M ${solution.inputs.mach.toFixed(2)} / α ${solution.inputs.alpha.toFixed(1)}°`);
  if (solution?.mode === 'shape') set('case', `M ${solution.inputs.mach.toFixed(2)} / ${solution.geometry.outline.length} corners`);
  const panels = solution?.panels ?? [];
  out('pressures').innerHTML = panels.map(p => `<div class="pressure-row"><span>${p.id} / ${p.surface}</span><strong>${p.pressure_ratio.toFixed(4)}</strong></div>`).join('');
  out('states').innerHTML = panels.map(p => `<tr><td>${p.id}</td><td>${p.surface}</td><td>${fmt(p.mach, 4)}</td><td>${p.pressure_ratio.toFixed(5)}</td><td>${p.cp.toFixed(5)}</td><td>${fmt(p.flow_angle, 2, '°')}</td><td>${
    p.wave_type === 'base' ? 'base · p∞ assumed' : p.wave_type + (p.shock_angle !== null ? ' · β ' + p.shock_angle.toFixed(2) + '°' : p.expansion_turn !== null ? ' · Δ ' + p.expansion_turn.toFixed(2) + '°' : '')}</td></tr>`).join('');
}
