import * as T from 'three'
import {OrbitControls} from './vendor/OrbitControls.js'
import {RoundedBoxGeometry} from './vendor/RoundedBoxGeometry.js'
import {RoomEnvironment} from './vendor/RoomEnvironment.js'
const canvas=document.querySelector('canvas'), renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
renderer.setPixelRatio(Math.min(2,devicePixelRatio))
const scene=new T.Scene(),camera=new T.PerspectiveCamera(32,1,1,1500),orbit=new OrbitControls(camera,canvas)
orbit.enablePan=false;orbit.minDistance=84;orbit.maxDistance=520
const env=new RoomEnvironment(),pm=new T.PMREMGenerator(renderer)
scene.environment=pm.fromScene(env,.04).texture;env.dispose();pm.dispose()
scene.environmentIntensity=.79
let queued=false
function draw(){if(!queued){queued=true;requestAnimationFrame(()=>{queued=false;renderer.render(scene,camera)})}}
orbit.addEventListener('change',draw)
function light(x,y,z,color,i){const l=new T.DirectionalLight(color,i);l.position.set(x,y,z);scene.add(l)}
light(-4,7,3,0xffecdd,1.6);light(2,1,-4,0xffc0cb,2.4);light(5,2,4,0xcbdeff,.5)
const mat=(color,metalness=.25,roughness=.47)=>new T.MeshStandardMaterial({color,metalness,roughness})
const basic=color=>new T.MeshBasicMaterial({color})
const black=mat(0x101016),rim=mat(0x686872,.8),hole=basic(0x030309),white=basic(0xfdf9f2)
function mesh(group,geo,m,x,y,z){
 const v=new T.Mesh(geo,m);group.add(v);v.position.set(x,y,z);return v
}
const box=(g,w,h,d,r,m,...p)=>mesh(g,new RoundedBoxGeometry(w,h,d,3,r),m,...p)
function cyl(g,x,y,z,r,d,m){
 const v=mesh(g,new T.CylinderGeometry(r,r,d,80),m,x,y,z);v.rotation.x=Math.PI/2;return v
}
function ring(g,x,y,z,r,t,m,arc=2*Math.PI){
 const v=mesh(g,new T.TorusGeometry(r,t,10,90,arc),m,x,y,z)
 v.rotation.z=(Math.PI-arc)/2;return v
}
function text(g,label,x,y,z,h,w,color='#eeeef9'){
 const c=document.createElement('canvas');c.width=Math.round(92*w/h);c.height=100
 const ctx=c.getContext('2d');ctx.font='600 76px Segoe UI';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillStyle=color
 ctx.fillText(label,c.width/2,48,c.width-3)
 const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;map.anisotropy=8
 return mesh(g,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map,transparent:true,depthWrite:false}),x,y,z)
}
function shell(w,h,d,r,m,z){
 const s=new T.Shape()
 s.moveTo(-w/2+r,-h/2);s.lineTo(w/2-r,-h/2);s.absarc(w/2-r,-h/2+r,r,-Math.PI/2,0)
 s.absarc(w/2-r,h/2-r,r,0,Math.PI/2);s.absarc(-w/2+r,h/2-r,r,Math.PI/2,Math.PI)
 s.absarc(-w/2+r,-h/2+r,r,Math.PI,1.5*Math.PI)
 return mesh(scene,new T.ExtrudeGeometry(s,{depth:d,bevelThickness:.3,bevelSize:.28,bevelSegments:4,curveSegments:20}),m,0,0,z-d/2)
}
shell(142.4,43.5,88,5,mat(0xd21232,.72,.32),0)
const logo=text(scene,'Focusrite',0,22.14,0,12,55,'#351220');logo.rotation.x=-Math.PI/2
for(const x of [-57,57])for(const z of [-33,33])box(scene,12,3.4,14,1.6,black,x,-22.8,z)
const front=new T.Group(),back=new T.Group();scene.add(front,back);back.rotation.y=Math.PI
const info={},targets=[],knobs={},switches={}
function entry(id,title,desc,side=front){
 info[id]={title,desc,side};$('pick').add(new Option(title,id))
}
entry('studio','Mi estudio','NUX MG-50Li L/MONO → IN 1 frontal. Micrófono e835 → IN 2 trasera. Esquema de referencia, sin detección de cables.')
for(const side of [front,back]){
 shell(138.2,39.5,.6,3.6,mat(0x161621,.18,.53),side===front?44.12:-44.12)
}
function target(v,id){v.userData.id=id;targets.push(v)}
function label(s,x,y,w,h=3.2,g=front){return text(g,s,x,y,44.8,h,w)}
function knob(id,x,y,r,d,value){
 const g=new T.Group();front.add(g);g.position.set(x,y,45)
 cyl(g,0,0,.2,r+.5,1,hole)
 const body=cyl(g,0,0,d/2,r,d,mat(0x212127,.52,.42))
 const face=cyl(g,0,0,d,r-.18,.24,mat(0x34343b,.52,.4))
 ring(g,0,0,d,r-.18,.14,rim)
 box(g,.64,r*.56,.25,.1,white,0,r*.66,d+.17)
 target(body,id);target(face,id)
 knobs[id]={g,value}
 g.rotation.z=(50-value)*.05236
}
function jack(id,g,x,y){
 cyl(g,x,y,44.9,4.7,.55,black)
 ring(g,x,y,45.3,3.97,.46,rim)
 target(cyl(g,x,y,45.4,3.45,.4,hole),id)
}
function button(id,x,y,s,options=['Apagado','Activo']){
 label(s,x,y+6.5,15)
 cyl(front,x,y,44.9,3.55,1,hole)
 const obj=cyl(front,x,y,45.7,3,1.3,mat(0x393942))
 target(obj,id);switches[id]={obj,index:0,options}
}
entry('in1','IN 1 · Línea / instrumento','Jack de 6,35 mm para la salida L/MONO de la NUX. La conexión física no se puede verificar desde Windows.')
jack('in1',front,-56,-7.7)
for(const [id,x,n] of [['gain1',-48.5,'1'],['gain2',-19,'2']]){
 entry(id,'Ganancia '+n,n==='1'?'Ajuste virtual de la entrada frontal. El aro muestra la posición simulada.':'Ajuste virtual del micrófono conectado por XLR en el dorso.')
 label(n,x-8.4,15.4,3)
 ring(front,x,9.5,44.97,7.1,.44,basic(0x7befbb),Math.PI*1.5)
 knob(id,x,9.5,5.65,5,40)
}
entry('inst','Inst','Cambia la entrada 1 entre línea e instrumento en la simulación.')
button('inst',-40.5,-9.1,'Inst',['Línea','Instrumento'])
entry('48','48 V','Alimentación phantom para la entrada XLR. Este botón solo cambia el modelo virtual.')
button('48',-25.6,-9.1,'48V')
entry('air','Air','Explorá los modos Air del preamplificador de micrófono. No se procesa el audio.')
button('air',-12.5,-9.1,'Air',['Apagado','Presence','Presence + Drive'])
box(front,.23,34,.09,.02,rim,-3.8,0,44.8)
entry('out','Monitores','Control virtual de las dos salidas traseras. El medidor inferior lee el pico digital de Windows antes de la perilla física.')
label('Output',14.6,15.7,20);knob('out',14.6,-.3,12.5,7,50)
entry('direct','Direct Monitor','Escucha directa de las entradas. Con monitoreo directo, evitá duplicar la señal en REAPER. Estado físico desconocido.')
button('direct',39.2,9.6,'Direct')
entry('phones','Auriculares','Nivel virtual de auriculares, independiente del control de monitores.')
knob('phones',56.4,9.6,5.2,5,35)
entry('jack','Salida de auriculares','Conector estéreo frontal de 6,35 mm.')
jack('jack',front,56.4,-7.7)
ring(front,56.4,.2,44.93,1.25,.17,white,Math.PI)
for(const x of [55.2,57.6])box(front,.55,1.5,.15,.07,white,x,-.17,45)
label('Scarlett Solo',39.5,-16.2,32,4.6)
const usb=label('USB',27.5,15.7,7,2.8)
window.led=()=>{usb.material.color.set(window.usb?0x65fca5:0x9c9caa);draw()};window.led()
label('Focusrite',-57,15,22,4.7,back)
entry('lock','Anclaje','Ranura de seguridad Kensington.',back)
target(box(back,7.5,3,1,.45,hole,-44,1,44.9),'lock');label('K',-44,6,4,3,back)
entry('usb','USB-C','Puerto de alimentación y datos. El indicador superior comprueba el identificador USB de la Scarlett Solo de 4.ª generación.',back)
label('USB',-44,-8.6,10,3,back)
box(back,9.4,3.1,.95,.46,rim,-44,-13,45);target(box(back,8.7,2.4,.6,.29,hole,-44,-13,45.5),'usb')
box(back,6,.45,.1,.04,rim,-44,-13,45.86)
for(const [x,id] of [[-4,'R'],[14,'L']]){
 entry(id,'Salida '+id,'Salida balanceada TRS de 6,35 mm para el monitor '+(id==='R'?'derecho.':'izquierdo.'),back)
 jack(id,back,x,-7.6);label(id,x,0,4,3,back)
}
label('Outputs',5,0,13,2.8,back)
entry('xlr','IN 2 · Micrófono','Entrada XLR trasera para tu Sennheiser e835. Elegí la entrada mono 2 para la voz en REAPER.',back)
label('Input 2',39,12.4,19,3.4,back)
cyl(back,39,-2,45,11,1,black);ring(back,39,-2,45.55,10.65,.45,rim)
target(cyl(back,39,-2,45.65,8.1,.8,mat(0x34333e)),'xlr')
for(const [x,y] of [[35,-2],[43,-2],[39,-6]]){ring(back,x,y,46.1,1.63,.15,rim);cyl(back,x,y,46.1,1.52,.2,hole)}
box(back,4,1.9,.5,.2,rim,39,7.6,46)
let view='3D'
function frame(){
 const w=canvas.clientWidth,h=canvas.clientHeight
 if(!w||!h)return
 renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()
 const perspective=view==='3D'
 const dist=Math.max((perspective?194:167)/camera.aspect,perspective?108:62)/(.574)+(perspective?27:53)
 camera.position.set(...(perspective?[.36,.33,1]:[0,0,view==='back'?-1:1])).setLength(dist)
 orbit.update();draw()
}
new ResizeObserver(frame).observe(canvas.parentElement)
function orient(next){
 view=next;document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.view===view));frame()
}
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>orient(b.dataset.view))
function select(id,move=false){
 const item=info[id];$('pick').value=id;$('title').textContent=item.title;$('detail').textContent=item.desc
 if(move)orient(id==='studio'?'3D':item.side===back?'back':'front')
 const c=$('control');c.replaceChildren()
 const knob=knobs[id],sw=switches[id]
 if(knob){
  const label=document.createElement('small'),range=document.createElement('input')
  range.type='range';range.value=knob.value;range.ariaLabel=item.title
  range.oninput=()=>{knob.value=+range.value;knob.g.rotation.z=(50-knob.value)*Math.PI/60;label.textContent='SIM · '+knob.value+' %';draw()}
  c.append(label,range);range.oninput()
 }else if(sw){
  const btn=document.createElement('button');c.append(btn)
  btn.textContent='Sim · '+sw.options[sw.index]
  btn.onclick=()=>toggle(id)
 }else c.textContent='Referencia'
}
function toggle(id){
 const sw=switches[id];sw.index=(sw.index+1)%sw.options.length
 sw.obj.material.color.set(sw.index===2?0xfbaa45:sw.index?id==='48'?0xff324c:0x50efb8:0x393942)
 select(id);draw()
}
$('pick').onchange=()=>select($('pick').value,true)
let start
const ray=new T.Raycaster(),point=new T.Vector2()
function hit(e){
 const r=canvas.getBoundingClientRect()
 point.set((e.clientX-r.left)/r.width*2-1,1-2*(e.clientY-r.top)/r.height)
 ray.setFromCamera(point,camera)
 return ray.intersectObjects(targets,false).find(h=>Math.sign(h.point.z)*camera.position.z>43)?.object.userData.id
}
canvas.onpointerdown=e=>{start=[e.clientX,e.clientY]}
canvas.onpointermove=e=>{if(!e.buttons)canvas.style.cursor=hit(e)?'pointer':'grab'}
canvas.onpointerup=e=>{
 if(!start||Math.hypot(e.clientX-start[0],e.clientY-start[1])>5)return
 const id=hit(e);if(!id)return
 if(switches[id])toggle(id);else select(id)
}
select('studio');frame()
