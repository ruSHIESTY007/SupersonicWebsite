const definitions = [
 ['mach','Freestream Mach','M∞',1.01,10,.01,2],
 ['included_angle','Included wedge angle','deg',.1,45,.1,12],
 ['alpha','Angle of attack','deg',-25,25,.1,3],
 ['temperature','Static temperature','K',100,1000,.01,293.15],
];
export function setupControls(onChange) {
 const container=document.querySelector('#controls');
 for (const [key,label,unit,min,max,step,value] of definitions) {
  const el=document.createElement('div'); el.className='control';
  el.innerHTML=`<div class="control-title"><label for="${key}">${label}</label><span>${unit}</span></div><div class="control-row"><input aria-label="${label} slider" type="range" min="${min}" max="${max}" step="${step}" value="${value}"><input id="${key}" name="${key}" type="number" required min="${min}" max="${max}" step="${step}" value="${value}"></div>`;
  const [slider,number]=el.querySelectorAll('input');
  slider.addEventListener('input',()=>{number.value=slider.value;onChange();});
  number.addEventListener('input',()=>{slider.value=number.value;onChange();});
  container.append(el);
 }
 return ()=>Object.fromEntries(definitions.map(([key])=>[key,Number(document.getElementById(key).value)]));
}
