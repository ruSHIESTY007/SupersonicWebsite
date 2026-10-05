import {project,nearestPanel} from './geometry.js';
const ns='http://www.w3.org/2000/svg';
const colors={shock:'#f9ae6c',expansion:'#62dece'};
function node(tag,attrs,parent){const e=document.createElementNS(ns,tag);for(const[k,v]of Object.entries(attrs))e.setAttribute(k,v);parent.append(e);return e;}
function line(a,b,attrs,parent){return node('line',{x1:a[0],y1:a[1],x2:b[0],y2:b[1],...attrs},parent);}
function text(p,value,parent){const e=node('text',{x:p[0],y:p[1]},parent);e.textContent=value;}
export class FlowView {
 constructor(){
  this.svg=document.querySelector('#flow'); this.probe=document.querySelector('#probe');
  this.svg.addEventListener('pointermove',e=>this.inspect(e));
  this.svg.addEventListener('pointerleave',()=>this.clearProbe());
  for(const id of ['show-waves','show-labels'])document.getElementById(id).addEventListener('change',()=>this.render(this.solution));
 }
 clearProbe(){this.probe.hidden=true;this.svg.querySelector('#crosshair')?.remove();}
 render(solution){
  this.solution=solution;this.svg.replaceChildren();this.clearProbe();if(!solution)return;
  document.querySelector('#empty').hidden=true;
  const svg=this.svg, v=solution.geometry.vertices;
  line([35,310],[930,310],{stroke:'#52657b', 'stroke-dasharray':'5 8',opacity:.35},svg);
  if(document.querySelector('#show-waves').checked){
   for(const wave of solution.waves){
    const origin=project(wave.origin),ends=wave.directions.map(angle=>[origin[0]+1800*Math.cos(angle*Math.PI/180),origin[1]-1800*Math.sin(angle*Math.PI/180)]);
    if(wave.type==='expansion'){
     node('polygon',{points:[origin,...ends].map(p=>p.join(',')).join(' '),fill:colors.expansion,opacity:.07},svg);
     for(let i=0;i<=7;i++){
      const angle=wave.directions[0]+(wave.directions[1]-wave.directions[0])*i/7;
      line(origin,[origin[0]+1800*Math.cos(angle*Math.PI/180),origin[1]-1800*Math.sin(angle*Math.PI/180)],{stroke:colors.expansion,opacity:i===0||i===7?.8:.3,'stroke-width':1},svg);
     }
    }else line(origin,ends[0],{stroke:colors.shock,'stroke-width':2},svg);
    if(document.querySelector('#show-labels').checked){const p=ends[0],side=wave.panel==='AB'||wave.panel==='BC'?-1:1;text([origin[0]+50,origin[1]+side*100],`${wave.panel} · ${wave.type==='shock'?'β '+wave.beta.toFixed(2)+'°':'Δ '+wave.turn.toFixed(2)+'°'}`,svg);}
   }
  }
  node('polygon',{points:['A','B','C','D'].map(k=>project(v[k]).join(',')).join(' '),fill:'#1e3145',stroke:'#b9cbdc','stroke-width':2},svg);
  line(project(v.A),project(v.C),{stroke:'#788ea4','stroke-dasharray':'4 5',opacity:.6},svg);
  for(const panel of solution.panels){
   const a=project(panel.start),b=project(panel.end);
   if(document.querySelector('#show-labels').checked)text([(a[0]+b[0])/2-35,(a[1]+b[1])/2+(panel.surface==='upper'?-16:24)],`${panel.id} · Cp ${panel.cp.toFixed(3)}`,svg);
  }
  for(const[k,p]of Object.entries(v)){const q=project(p);node('circle',{cx:q[0],cy:q[1],r:3,fill:'#e8eef6'},svg);if(document.querySelector('#show-labels').checked)text([q[0]-4,q[1]+(k==='D'?24:-14)],k,svg);}
  text([35,590],'x/c →   y/c ↑',svg);
 }
 inspect(event){
  if(!this.solution)return;
  const pt=new DOMPoint(event.clientX,event.clientY).matrixTransform(this.svg.getScreenCTM().inverse());
  const hit=nearestPanel([pt.x,pt.y],this.solution.panels);this.clearProbe();if(!hit)return;
  const p=hit.panel;
  this.probe.innerHTML=`<strong>${p.id} / ${p.surface} surface</strong><br>p/p∞ &nbsp; ${p.pressure_ratio.toFixed(5)}<br>Cp &nbsp; ${p.cp.toFixed(5)}<br>Mach &nbsp; ${p.mach.toFixed(4)}<br>Flow &nbsp; ${p.flow_angle.toFixed(2)}°<br>x/c &nbsp; ${hit.position[0].toFixed(3)}<br>Uniform panel state`;
  this.probe.hidden=false;
  const rect=this.svg.getBoundingClientRect();
  this.probe.style.left=`${Math.max(8,Math.min(event.clientX-rect.left+16,rect.width-this.probe.offsetWidth-8))}px`;
  this.probe.style.top=`${Math.max(8,Math.min(event.clientY-rect.top+16,rect.height-this.probe.offsetHeight-8))}px`;
  const g=node('g',{id:'crosshair'},this.svg);line([hit.q[0]-8,hit.q[1]],[hit.q[0]+8,hit.q[1]],{stroke:'#62dece'},g);line([hit.q[0],hit.q[1]-8],[hit.q[0],hit.q[1]+8],{stroke:'#62dece'},g);
 }
}
