import {solveCase} from './api.js';
import {setupControls} from './controls.js';
import {FlowView} from './visualization.js';
import {renderResults} from './results.js';
const status=document.querySelector('#status'),button=document.querySelector('#solve'),form=document.querySelector('#case-form');
let revision=0;
const inputs=setupControls(()=>{revision++;status.textContent='Inputs changed. Solve to update the displayed case.';});
const view=new FlowView();
async function calculate(){
 if(!form.reportValidity())return;
 const started=revision;button.disabled=true;status.textContent='Running Python shock–expansion solver…';
 try{
  const result=await solveCase(inputs());
  view.render(result);renderResults(result);
  status.textContent=started===revision?'Solution complete. Probe a surface panel.':'Inputs changed during calculation. Display shows the submitted case.';
 }catch(error){status.textContent=`Case failed: ${error.message} Previous solution, if present, is retained.`;}
 finally{button.disabled=false;}
}
form.addEventListener('submit',event=>{event.preventDefault();calculate();});
calculate();
