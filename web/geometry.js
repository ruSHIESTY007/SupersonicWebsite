// Rendering projection only; all geometry and wave directions arrive from Python.
export const project = ([x,y]) => [240+x*500, 310-y*500];
export function nearestPanel(point, panels) {
 let best=null;
 for(const panel of panels){
  const a=project(panel.start), b=project(panel.end), dx=b[0]-a[0],dy=b[1]-a[1];
  const t=Math.max(0,Math.min(1,((point[0]-a[0])*dx+(point[1]-a[1])*dy)/(dx*dx+dy*dy)));
  const q=[a[0]+t*dx,a[1]+t*dy],distance=Math.hypot(point[0]-q[0],point[1]-q[1]);
  if(!best || distance<best.distance)best={panel,distance,q,position:panel.start.map((v,i)=>v+t*(panel.end[i]-v))};
 }
 return best?.distance<24 ? best:null;
}
