export function renderResults(solution){
 document.querySelector('#cl').textContent=solution.results.CL.toFixed(4);
 document.querySelector('#cd').textContent=solution.results.CD.toFixed(5);
 document.querySelector('#sound').textContent=solution.results.speed_of_sound.toFixed(1)+' m/s';
 document.querySelector('#case-label').textContent=`M ${solution.inputs.mach.toFixed(2)} / α ${solution.inputs.alpha.toFixed(1)}°`;
 document.querySelector('#panel-results').innerHTML=solution.panels.map(p=>`<div class="pressure-row"><span>${p.id} / ${p.surface}</span><strong>${p.pressure_ratio.toFixed(4)}</strong></div>`).join('');
 document.querySelector('#states').innerHTML=solution.panels.map(p=>`<tr><td>${p.id}</td><td>${p.surface}</td><td>${p.mach.toFixed(4)}</td><td>${p.pressure_ratio.toFixed(5)}</td><td>${p.cp.toFixed(5)}</td><td>${p.flow_angle.toFixed(2)}°</td><td>${p.wave_type}${p.shock_angle!==null?' · β '+p.shock_angle.toFixed(2)+'°':p.expansion_turn!==null?' · Δ '+p.expansion_turn.toFixed(2)+'°':''}</td></tr>`).join('');
}
