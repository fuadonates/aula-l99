// Bucle original de cuerdas luminosas. RGB lineal a 2x y paleta GIF común.
import {spawn} from 'node:child_process'
import {once} from 'node:events'
const w=640,h=960,n=80,T=Math.PI*2
const encoder=spawn('ffmpeg',['-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size',w+'x'+h,'-framerate','20','-i','pipe:0','-filter_complex','[0:v]scale=320:480:flags=lanczos,split[a][b];[a]palettegen=stats_mode=full:max_colors=256:reserve_transparent=0[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle','-loop','0','-y','media/Pulso.gif'],{stdio:['pipe','inherit','inherit']})
let seed=234
function random(){seed=(1664525*seed+1013904223)>>>0;return seed/4294967296}
const dust=Array.from({length:180},()=>[w*random(),h*random(),random()*T,random()**2])
const rgb=new Float32Array(w*h*3),out=Buffer.alloc(w*h*3)
const levels=Array.from({length:8192},(_,i)=>Math.round(255*(1-Math.exp(-i/235))))
function dab(x,y,r,power,c){
 const dx=Math.max(0,x-r|0),end=Math.min(w,x+r+1|0),dy=Math.max(0,y-r|0),bottom=Math.min(h,y+r+1|0)
 for(let j=dy;j<bottom;j++)for(let i=dx;i<end;i++){
  const q=1-((i-x)**2+(j-y)**2)/(r*r)
  if(q<=0)continue
  const k=3*(j*w+i),v=q*q*q*power
  for(let m=0;m<3;m++)rgb[k+m]+=v*c[m]
 }
}
const cold=[.04,.72,1.8],red=[1.7,.037,.18],warm=[1.5,.64,.18]
for(let f=0;f<n;f++){
 const t=T*f/n
 rgb.fill(0)
 dab(495,225,510,37,cold);dab(118,700,509,52,red)
 for(const [x,y,a,p] of dust)dab(x+10*Math.sin(t+a),y+17*Math.cos(t+a),1.4+2*p,30+150*p*(.55+.45*Math.cos(t*2+a)),x>320?cold:warm)
 for(let y=0;y<h;y++){
  const u=y/h,b=Math.sin(u*Math.PI),center=566-512*u+46*Math.sin(8*u+t)
  for(let j=0;j<42;j++){
   const l=j/41,phase=8*u-t+2.3*l,wire=j%7===3
   const x=center+(l-.5)*202+(112+35*Math.cos(t*2))*b*Math.sin(phase)+37*b*Math.cos(16*u+2*t+l*4)
   const hot=.5+.5*Math.cos(11*u+2*t-3*l)
   const col=l<.45?red:l<.6?warm:cold
   const radius=wire?68:3
   for(let i=Math.max(0,x-radius|0);i<Math.min(w,x+radius+1);i++){
    const d=(i-x)**2,k=3*(y*w+i)
    const core=wire?370/(1+d*.54):56/(1+d*3)
    const lum=(.34+.9*hot)*(core+(wire?16/(1+d/400):0))
    for(let m=0;m<3;m++)rgb[k+m]+=lum*col[m]+core*.42*hot
   }
   if(wire&&Math.abs(Math.sin(6*u+t+j))<.004){
    dab(x,y,48,195,col);dab(x,y,10,550,[1,1,1])
   }
  }
 }
 for(let i=0;i<out.length;i++)out[i]=levels[Math.min(8191,rgb[i]|0)]+(i%3===2?0:0)
 if(!encoder.stdin.write(out))await once(encoder.stdin,'drain')
}
encoder.stdin.end()
const [code]=await once(encoder,'exit')
process.exitCode=code
