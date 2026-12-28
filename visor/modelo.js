import * as T from 'three'
import {OrbitControls} from './vendor/OrbitControls.js'
import {RoundedBoxGeometry} from './vendor/RoundedBoxGeometry.js'

const canvas=el('scene'), renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
renderer.setPixelRatio(Math.min(devicePixelRatio,2))
const scene=new T.Scene(), camera=new T.PerspectiveCamera(32,1,.1,100)
camera.up.set(0,0,1)
const controls=new OrbitControls(camera,canvas)
controls.enablePan=false
controls.minDistance=4
controls.maxDistance=65
controls.maxPolarAngle=1.51
controls.minPolarAngle=.001
let dirty=false
function draw(){
 if(dirty||document.hidden)return
 dirty=true
 requestAnimationFrame(()=>{dirty=false;renderer.render(scene,camera)})
}
controls.addEventListener('change',draw)
document.addEventListener('visibilitychange',draw)
scene.add(new T.HemisphereLight(0xfffaff,0xb6c9ef,1.7))
function light(x,y,z,color,power){
 const l=new T.DirectionalLight(color,power)
 l.position.set(x,y,z);scene.add(l)
}
light(-5,-6,10,0xffe1bc,2.1)
light(4,6,4,0xbadbff,2.2)
const ink=0x27272c,cream=0xeddabc
const geometry=new Map()
function box(parent,w,h,d,x,y,z,color,r=.08){
 const id=[w,h,d,r].join()
 if(!geometry.has(id))geometry.set(id,new RoundedBoxGeometry(w,h,d,2,r))
 const mesh=new T.Mesh(geometry.get(id),new T.MeshStandardMaterial({color,roughness:.68}))
 mesh.position.set(x,y,z);parent.add(mesh);return mesh
}
function paint(w,h){
 const c=document.createElement('canvas');c.width=w;c.height=h
 const texture=new T.CanvasTexture(c);texture.colorSpace=T.SRGBColorSpace
 texture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy())
 return {ctx:c.getContext('2d'),texture}
}
function face(parent,w,h,x,y,z,texture){
 const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false}))
 m.position.set(x,y,z);parent.add(m);return m
}
box(scene,19.94,6.92,.56,0,0,-.32,0xa48a6e,.25)
box(scene,19.98,6.93,.43,0,0,-.07,cream,.2)
box(scene,19.57,6.53,.13,0,0,.14,0x897d74)
const deck=box(scene,19.48,6.46,.055,0,0,.225,0x8a7657)
deck.material.emissive.set(0x5a4326)
const shadow=paint(512,256),sc=shadow.ctx
sc.filter='blur(14px)';sc.fillStyle='rgba(0,0,0,.84)';sc.fillRect(30,38,452,185)
face(scene,22.8,9.8,.04,-.15,-.67,shadow.texture)
const caps=new Map(), targets=[]
const codeFor=s=>/^[A-Z]$/.test(s)?'Key'+s:/^[0-9]$/.test(s)?'Digit'+s:s
function cap(x,y,code,label,width,dark){
 const g=new T.Group()
 g.position.set(x+width/2-9.68,y,.26);scene.add(g)
 const color=dark?ink:cream
 const base=box(g,width-.045,.955,.22,0,0,.11,dark?0x17171d:0xb9a78f,.055)
 const top=box(g,width-.115,.86,.34,0,.015,.31,color,.095)
 const {ctx,texture}=paint(Math.round(128*width),120)
 ctx.fillStyle=dark?'#fff1d7':'#271e20'
 ctx.font='600 '+(label.length>3?24:label.length>1?29:40)+'px Segoe UI'
 ctx.textBaseline='middle';ctx.textAlign='center'
 ctx.fillText(label,ctx.canvas.width/2,57,ctx.canvas.width-12)
 face(g,width-.22,.7,0,.025,.483,texture)
 g.userData={code,top,base,color,label:label||'Espacio'}
 caps.set(code,g);targets.push(top,base)
}
function row(y,start,items){
 let x=start
 for(const item of items){
  if(typeof item==='number'){x+=item;continue}
  const [code,label,width=1,dark=true]=typeof item==='string'?[codeFor(item),item,1,false]:item
  cap(x,y,code,label,width,dark);x+=width
 }
}
const white=(code,label,w=1)=>[code,label,w,false]
const fn=n=>Array.from({length:4},(_,i)=>['F'+(i+n),'F'+(i+n),1,n===5])
row(2.66,0,[['Escape','Esc'],.68,...fn(1),.48,...fn(5),.48,...fn(9),.36,['Delete','Del'],.32,['PrintScreen','Print'],['ScrollLock','Scroll'],['Pause','Pause']])
row(1.47,0,[white('Backquote','~'),...'1234567890',white('Minus','−'),white('Equal','+'),['Backspace','← Backspace',2],['Home','Home']])
row(.47,0,[['Tab','Tab',1.5],...'QWERTYUIOP',white('BracketLeft','['),white('BracketRight',']'),white('Backslash','\\',1.5),['PageUp','PgUp']])
row(-.53,0,[['CapsLock','Caps Lock',1.75],...'ASDFGHJKL',white('Semicolon',';'),white('Quote',"'"),['Enter','↵ Enter',2.25],['PageDown','PgDn']])
row(-1.53,0,[['ShiftLeft','⇧ Shift',2.25],...'ZXCVBNM',white('Comma',','),white('Period','.'),white('Slash','/'),['ShiftRight','⇧ Shift',1.75],['ArrowUp','↑'],['End','End']])
row(-2.53,0,[['ControlLeft','Ctrl',1.25],['MetaLeft','Win',1.25],['AltLeft','Alt',1.25],['Space','',6.25],['Fn','Fn',1.25],['ControlRight','Ctrl',1.25],.5,['ArrowLeft','←'],['ArrowDown','↓'],['ArrowRight','→']])
const sx=8.095,sy=-.54
box(scene,3.25,5.18,.21,sx,sy,.32,0x0e1018,.105)
const lcd=paint(640,960),ctx=lcd.ctx
ctx.scale(2,2)
const screen=face(scene,2.99,4.485,sx,sy,.431,lcd.texture)
targets.push(screen)
let active='',state={},seq=0
const digits='7894561230'
// Mismas medidas que el aviso (simbolos.py), en la proporción de la pantalla del teclado.
const spots=[...digits].map((k,i)=>i===9?{k,x:13,y:425,w:294,h:42}:{k,x:13+i%3*100.4,y:62+Math.floor(i/3)*121,w:93.2,h:114})
function fill(x,y,w,h,r,color,to){
 if(to){const g=ctx.createLinearGradient(0,y,0,y+h);g.addColorStop(0,color);g.addColorStop(1,to);color=g}
 ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fill()
}
function write(text,x,y,size,color,width,align='center'){
 ctx.font=`600 ${size}px Barlow,"Segoe UI"`;ctx.fillStyle=color;ctx.textAlign=align;ctx.textBaseline='middle'
 ctx.fillText(text,x,y,width)
}
/** Ícono, número o logo, centrado. */
function mark(name,look,isLayer,x,y,size,color,light){
 if(!art?.images)return
 const file=!look.icono&&art.logos[name],image=file&&art.images[file]
 if(image){
  ctx.filter=art.white.includes(file)&&!light?'brightness(.15)':'none'
  ctx.drawImage(image,x-size/2,y-size/2,size,size);ctx.filter='none'
 }else if(!look.icono&&!isLayer&&art.text[name])write(art.text[name],x,y,size*1.15,color,size*2)
 else{
  ctx.font=`${size}px Simbolos`;ctx.fillStyle=color;ctx.textAlign='center';ctx.textBaseline='middle'
  ctx.fillText(code(iconName(name,look,isLayer)),x,y)
 }
}
function display(){
 const edit=!el('layers').hidden,layer=edit?layerName():peek||state.layer,on=edit?chosen:active
 const actions=edit||peek?null:state.actions||{},color=layer?layerColor(layer):MINT
 fill(0,0,320,480,0,'#d8c4a5','#bfa885')
 fill(12,10,296,42,9,'#a48e6e');fill(12,10,296,41,9,'#15171c')
 const title=layer||state.profile||'Mini Numpad'
 if(layer)mark(layer,own(layer),true,34,31,23,color,true)
 write(title,layer?55:26,32,22,color,240,'left')
 for(const {k,x,y,w,h} of spots){
  const zero=k==='0',pressed=k===on
  const {name,look,isLayer,tint}=zero?{name:!actions?'Menú':actions[k]||'Libre',look:{},tint:color}:layer?legend(layer,k,actions):{name:actions[k]||'Libre',look:{},tint:MINT}
  const free=name==='Libre',dark=deep(tint)
  const [side,top,bottom,ink,number]=pressed?[dark,dark,dark,'#fff','#fff']:zero?['#0d0e11','#34363d','#292b31','#fbf0dc','#c9bfae']:
   free?['#b39c79','#cbb594','#c6b08e','#5c4b31','#5c4b31']:['#9b8462','#fbf0dc','#f0e0c4','#27242a','#75654d']
  fill(x,y+2,w,h,10,free?side:'#7e6b50');fill(x,y,w,h,10,side);fill(x+3,y+1,w-6,h-7,8,top,bottom)
  if(zero){write(k,x+18,y+20,18,number,20);write(name,x+w/2,y+20,18,ink,220);continue}
  write(k,x+15,y+16,17,number,20)
  if(free)continue
  mark(name,look,isLayer,x+w/2,y+48,36,pressed?'#fff':dark,pressed)
  write(name==='App'?'App al frente':name,x+w/2,y+h-22,17,ink,w-12)
 }
 lcd.texture.needsUpdate=true;draw()
}
window.redrawPanel=display
document.fonts.load('600 20px Barlow').then(display)
const down=new Set(),timers=new Map()
function press(code,on){
 const g=caps.get(code)
 if(!g)return
 if(on)down.add(code);else down.delete(code)
 g.position.z=on?.145:.26
 g.userData.top.material.color.set(on?0xc05a4a:g.userData.color)
 draw()
}
function pulse(code){
 press(code,true);clearTimeout(timers.get(code))
 timers.set(code,setTimeout(()=>press(code,false),240))
}
window.tapKey=k=>{
 num(k,'Simulación')
 if(window.current)send('tap',JSON.stringify([k,performance.now()]))
}
let release
function num(k,source,hold=false){
 active=k;display();tray(k);clearTimeout(release)
 el('event').textContent=source+' · '+k+' · '+(state.actions?.[k]||'Numpad')
 if(!hold)release=setTimeout(()=>{active='';display();tray()},390)
}
window.refresh=s=>{
 state=s
 if(s.seq!==seq&&s.key){
  seq=s.seq
  num(s.key,s.sim?'Simulación':'Atajo Windows',!!s.held.length)
  if(!s.held.length&&!s.sim&&['7','4'].includes(s.key))el('event').textContent='Modificadores liberados'
 }
 for(const [vk,code] of [[163,'ControlRight'],[161,'ShiftRight']])press(code,s.held.includes(vk))
 if(!s.held.length&&active&&!s.sim){clearTimeout(release);release=setTimeout(()=>{active='';display();tray()},390)}
 display()
}
if(window.current)window.refresh(window.current);else display()
window.addEventListener('keydown',e=>{
 if(e.ctrlKey&&['KeyR','KeyP'].includes(e.code))e.preventDefault()
 if(e.repeat)return
 if(/^Numpad[0-9]$/.test(e.code))num(e.code.slice(-1),'Ventana')
 else if(caps.has(e.code)){
  press(e.code,true)
  el('event').textContent='Ventana · '+caps.get(e.code).userData.label
 }
 if(el('probe').getAttribute('aria-pressed')==='true'){
  el('event').textContent=e.code+' · VK '+e.keyCode+' · Bloq Num '+(e.getModifierState('NumLock')?'sí':'no')
 }
})
window.addEventListener('keyup',e=>press(e.code,false))
window.addEventListener('blur',()=>{
 for(const k of down)press(k,false)
 if(!state.held?.length)el('event').textContent='Enfoca el visor para probar'
})
const ray=new T.Raycaster(),pointer=new T.Vector2()
let start
canvas.onpointerdown=e=>{start=[e.clientX,e.clientY];canvas.focus()}
canvas.onpointerup=e=>{
 if(!start||Math.hypot(e.clientX-start[0],e.clientY-start[1])>5)return
 const r=canvas.getBoundingClientRect()
 pointer.set((e.clientX-r.left)*2/r.width-1,1-(e.clientY-r.top)*2/r.height)
 ray.setFromCamera(pointer,camera)
 const hit=ray.intersectObjects(targets,false)[0]
 if(!hit)return
 if(hit.object===screen){
  const x=hit.uv.x*320,y=(1-hit.uv.y)*480
  const key=spots.find(s=>x>=s.x&&x<s.x+s.w&&y>=s.y&&y<s.y+s.h)?.k
  if(!key)return
  if(!el('layers').hidden){if(key!=='0')pick(key);return}
  touchKey(key)
 }else{
  const data=hit.object.parent.userData
  pulse(data.code);el('event').textContent='Simulación · '+data.label
 }
}
let view='perspective'
function fit(){
 const r=canvas.getBoundingClientRect()
 if(!r.width||!r.height)return
 renderer.setSize(r.width,r.height,false)
 camera.aspect=r.width/r.height;camera.updateProjectionMatrix()
 const close=view==='display',angled=view==='perspective'
 const dist=Math.max(close?5.9:angled?10.4:9,(close?5.2:23.4)/camera.aspect)/(2*Math.tan(camera.fov*Math.PI/360))
 // De cerca, el borde derecho del teclado queda junto al de la ventana si sobra ancho.
 const half=dist*Math.tan(camera.fov*Math.PI/360)*camera.aspect
 controls.target.set(close?Math.min(sx,Math.max(0,sx+2.3-half)):0,close?sy:0,.2)
 camera.position.set(angled?1.25:0,angled?-8:-.01,angled?13:10).setLength(dist).add(controls.target)
 controls.update();draw()
}
new ResizeObserver(fit).observe(canvas.parentElement)
document.querySelectorAll('[data-view]').forEach(btn=>btn.onclick=()=>{
 view=btn.dataset.view;document.body.classList.toggle('close',view==='display')
 document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',b===btn))
 fit()
})
el('light').onclick=()=>{
 const on=el('light').getAttribute('aria-pressed')!=='true'
 el('light').setAttribute('aria-pressed',on)
 deck.material.emissiveIntensity=on?1:0;draw()
}
fit()
canvas.dataset.keys=caps.size

