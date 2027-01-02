// Две дорожки для ролика: node music.mjs папка. Написаны кодом, поэтому прав ни у кого спрашивать не нужно.
import {writeFileSync,rmSync} from 'node:fs'; import {execFileSync} from 'node:child_process';
const out=process.argv[2],SR=44100,hz=m=>440*2**((m-69)/12);
function track(name,bpm,bars,build){
  const beat=60/bpm,N=Math.round(bars*4*beat*SR),L=new Float32Array(N),R=new Float32Array(N); let seed=7; const rnd=()=>((seed=(seed*16807)%2147483647)/2147483647)*2-1;
  const add=(t,len,f,pan=0)=>{const a=Math.round(t*SR),n=Math.round(len*SR),l=Math.cos((pan+1)*Math.PI/4),r=Math.sin((pan+1)*Math.PI/4);for(let i=0;i<n&&a+i<N;i++){const v=f(i/SR,i);L[a+i]+=v*l;R[a+i]+=v*r}};
  const kick=(t,g)=>add(t,.32,x=>g*Math.sin(2*Math.PI*(48*x+9*(1-Math.exp(-x*32))))*Math.exp(-x*11));
  const noise=(t,g,len,d,hp,pan=0)=>{let p=0,q=0;add(t,len,x=>{const n=rnd();q=hp*(q+n-p);p=n;return g*q*Math.exp(-x*d)},pan)};
  const tone=(t,len,m,g,o)=>{const f=hz(m);let lp=0;add(t,len,x=>{let v=0;if(o.saw){for(const d of[-.006,.005]){const p=(f*(1+d)*x)%1;v+=p*2-1}v*=.5}else v=Math.sin(2*Math.PI*f*x+(o.fm||0)*Math.exp(-x*6)*Math.sin(4*Math.PI*f*x));const c=Math.min(1,(o.cut||1)*(1+(o.env||0)*Math.exp(-x*9)));lp+=c*(v-lp);return g*lp*Math.min(1,x/(o.a||.005))*Math.exp(-x*(o.d||0))*Math.min(1,(len-x)/.03)},o.pan||0)};
  build({beat,bars,kick,noise,tone});
  let m=0; for(let i=0;i<N;i++)m=Math.max(m,Math.abs(L[i]),Math.abs(R[i])); const B=Buffer.alloc(44+N*4); B.write('RIFF',0);B.writeUInt32LE(36+N*4,4);B.write('WAVEfmt ',8);B.writeUInt32LE(16,16);B.writeUInt16LE(1,20);B.writeUInt16LE(2,22);B.writeUInt32LE(SR,24);B.writeUInt32LE(SR*4,28);B.writeUInt16LE(4,32);B.writeUInt16LE(16,34);B.write('data',36);B.writeUInt32LE(N*4,40);
  const s=v=>Math.round(Math.tanh(v/m*1.5)/Math.tanh(1.5)*.8*32767); for(let i=0;i<N;i++){B.writeInt16LE(s(L[i]),44+i*4);B.writeInt16LE(s(R[i]),46+i*4)}
  writeFileSync(`${out}/${name}.wav`,B); return {bpm,first_beat:0,beat,seconds:+(N/SR).toFixed(3)};
}
const info={};
info['calm.wav']=track('calm',90,27,({beat:b,bars,kick,noise,tone})=>{const C=[[57,60,64,67],[53,57,60,64],[48,55,59,64],[55,59,62,65]];
  for(let k=0;k<bars;k++){const t=k*4*b,c=C[k%4]; c.forEach((m,i)=>{tone(t+i*.02,b*3.8,m,.13,{fm:1.4,d:.7,cut:.16,pan:(i-1.5)/3});tone(t+b*2.5,b*1.3,m+12,.035,{fm:.8,d:2,cut:.2,pan:(1.5-i)/3})}); tone(t,b*1.7,c[0]-24,.3,{d:1,cut:.08});tone(t+b*2.5,b*1.2,c[0]-24,.24,{d:1.4,cut:.08});
    if(k>1){kick(t,.6);kick(t+b*2.5,.5);for(const q of[1,3])noise(t+q*b,.2,.2,22,.75);for(let q=0;q<8;q++)noise(t+q*b/2+(q%2)*.03,.05+(q%2?0:.02),.06,70,.25,.3)}
    if(k%2)[7,4,2].forEach((i,j)=>tone(t+b*(1+j*.75),b,c[j]+24,.05,{fm:2,d:3,cut:.3,pan:-.4}))}});
info['drive.wav']=track('drive',120,36,({beat:b,bars,kick,noise,tone})=>{const C=[[45,57,60,64],[41,57,60,65],[48,55,60,64],[43,55,59,62]];
  for(let k=0;k<bars;k++){const t=k*4*b,c=C[(k>>1)%4]; for(let q=0;q<4;q++){kick(t+q*b,.95);noise(t+(q+.5)*b,.16,.12,30,.3,.2);if(q%2){noise(t+q*b,.42,.22,18,.7);noise(t+q*b+.012,.2,.16,24,.7,-.3)}}
    for(let q=0;q<16;q++){noise(t+q*b/4,.045,.04,90,.2,q%2?.5:-.5);if(q%4)tone(t+q*b/4,b/4,c[0]-12+(q%8==7?12:0),.34,{saw:1,d:4,cut:.1,env:2});if(k>=0)tone(t+q*b/4,b/3,c[1+(q*2)%3]+12+(q%8>5?12:0),.085,{saw:1,d:7,cut:.22,env:2,pan:Math.sin(q)*.6})}
    c.slice(1).forEach((m,i)=>{for(const q of[.5,1.5,2.5,3.5])tone(t+q*b,b*.42,m,.1,{saw:1,a:.02,d:1,cut:.14,pan:(i-1)*.7})})}});
for(const n of Object.keys(info)){const f=`${out}/${n}`;execFileSync('ffmpeg',['-v','error','-y','-i',f,'-c:a','aac','-b:a','160k',f.replace('.wav','.m4a')]);rmSync(f);info[n.replace('.wav','.m4a')]=info[n];delete info[n]}
writeFileSync(`${out}/beats.json`,JSON.stringify(info,null,1)+'\n');
