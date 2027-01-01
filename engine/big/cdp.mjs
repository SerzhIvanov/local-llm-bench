// Маленький клиент Chrome DevTools без зависимостей: свой Chrome, свой сервер папки, интернет закрыт.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import {spawn} from 'node:child_process';
const CH=process.env.CHROME||['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/usr/bin/google-chrome','/usr/bin/chromium'].find(f=>fs.existsSync(f));
const T={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.woff2':'font/woff2','.glb':'model/gltf-binary','.wasm':'application/wasm'};
export const sleep=ms=>new Promise(r=>setTimeout(r,ms));
export async function browser(dir,{webgl=true,reduced=false}={}){
  dir=fs.realpathSync(dir);
  const srv=http.createServer((q,s)=>{let f=path.join(dir,decodeURIComponent(new URL(q.url,'http://x').pathname)); try{ if(fs.statSync(f).isDirectory()) f=path.join(f,'index.html'); f=fs.realpathSync(f); if(!f.startsWith(dir+path.sep)) throw 0; const b=fs.readFileSync(f); s.writeHead(200,{'content-type':T[path.extname(f)]||'application/octet-stream'}); s.end(b)}catch{ s.writeHead(404); s.end() }});
  await new Promise(r=>srv.listen(0,'127.0.0.1',r)); const base=`http://127.0.0.1:${srv.address().port}`;
  const prof=fs.mkdtempSync(path.join(os.tmpdir(),'bench-chrome-'));
  const p=spawn(CH,['--headless=new','--remote-debugging-port=0','--user-data-dir='+prof,'--no-first-run','--mute-audio','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--force-device-scale-factor=1',...(webgl?['--enable-unsafe-swiftshader']:['--disable-3d-apis','--disable-gpu']),...(reduced?['--force-prefers-reduced-motion']:[]),'about:blank'],{stdio:['ignore','ignore','pipe']});
  let log=''; const ws=await new Promise((ok,no)=>{let b=''; p.stderr.on('data',d=>{log=(log+d).slice(-2000); b+=d; const m=b.match(/ws:\/\/\S+/); if(m) ok(m[0])}); p.on('exit',()=>no(new Error('Chrome не запустился: '+b.slice(-300)))); setTimeout(()=>no(new Error('Chrome молчит')),20000)});
  const list=await (await fetch(`http://127.0.0.1:${new URL(ws).port}/json`)).json(); const S=new WebSocket(list.find(x=>x.type==='page').webSocketDebuggerUrl); await new Promise(r=>S.onopen=r);
  let id=0; const W=new Map(), P={errors:[],external:[],base,dir};
  const send=(method,params={})=>new Promise((ok,no)=>{const i=++id; const t=setTimeout(()=>{W.delete(i); no(new Error('нет ответа: '+method))},20000); W.set(i,[v=>{clearTimeout(t);ok(v)},e=>{clearTimeout(t);no(e)}]); S.send(JSON.stringify({id:i,method,params}))});
  let loaded=()=>{},closing=false; p.on('exit',(c,g)=>{if(closing) return; console.error('Chrome упал: '+c+' '+g+' '+log.slice(-400)); console.log('RES'+JSON.stringify([['браузер не упал',false]])); process.exit(1)});
  S.onmessage=e=>{const m=JSON.parse(e.data); if(m.id){const w=W.get(m.id); if(w){W.delete(m.id); m.error?w[1](new Error(m.error.message)):w[0](m.result)}}
    else if(m.method==='Runtime.exceptionThrown') P.errors.push((m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text).slice(0,200));
    else if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error') P.errors.push('console: '+m.params.args.map(a=>a.value??a.description).join(' ').slice(0,200));
    else if(m.method==='Network.requestWillBeSent'){const u=m.params.request.url; if(/^(https?|wss?):/.test(u)&&!u.startsWith(base)) P.external.push(u.slice(0,120))}
    else if(m.method==='Network.responseReceived'&&m.params.response.status>=400&&!m.params.response.url.endsWith('/favicon.ico')) P.errors.push(`HTTP ${m.params.response.status} ${m.params.response.url.slice(base.length)}`);
    else if(m.method==='Page.loadEventFired') loaded()
    else if(m.method==='Page.javascriptDialogOpening') send('Page.handleJavaScriptDialog',{accept:true}).catch(()=>{})};
  await Promise.all(['Page.enable','Runtime.enable','Network.enable'].map(x=>send(x)));
  P.send=send;
  P.size=(w,h,mobile=false)=>send('Emulation.setDeviceMetricsOverride',{width:w,height:h,deviceScaleFactor:1,mobile}).then(()=>send('Emulation.setTouchEmulationEnabled',{enabled:mobile}));
  P.go=async(u,wait=400)=>{const l=new Promise(r=>loaded=r); await send('Page.navigate',{url:base+u}); await Promise.race([l,sleep(8000)]); await sleep(wait)};
  P.eval=async x=>{const r=await send('Runtime.evaluate',{expression:x,awaitPromise:true,returnByValue:true}); if(r.exceptionDetails) throw new Error((r.exceptionDetails.exception?.description||r.exceptionDetails.text).slice(0,200)); return r.result.value};
  const K={Up:38,Down:40,Left:37,Right:39};
  P.key=async k=>{const a=/^(Up|Down|Left|Right)$/.test(k), d=a?{key:'Arrow'+k,code:'Arrow'+k,windowsVirtualKeyCode:K[k]}:k==='Tab'||k==='Enter'?{key:k,code:k,windowsVirtualKeyCode:k==='Tab'?9:13,...(k==='Enter'?{text:'\r'}:{})}:{key:k,code:'Key'+k.toUpperCase(),windowsVirtualKeyCode:k.toUpperCase().charCodeAt(0),text:k}; await send('Input.dispatchKeyEvent',{type:'keyDown',...d}); await send('Input.dispatchKeyEvent',{type:'keyUp',...d})};
  const mouse=(type,x,y,o={})=>send('Input.dispatchMouseEvent',{type,x,y,button:'left',buttons:type==='mouseReleased'?0:1,clickCount:1,...o});
  P.box=s=>P.eval(`(()=>{const e=document.querySelector(${JSON.stringify(s)}); if(!e) return null; e.scrollIntoView({block:'center',behavior:'instant'}); const r=e.getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}})()`);
  P.click=async s=>{const b=await P.box(s); if(!b||!b.width) throw new Error('нет элемента '+s); const x=b.x+b.width/2,y=b.y+b.height/2; await send('Input.dispatchMouseEvent',{type:'mouseMoved',x,y}); await mouse('mousePressed',x,y); await mouse('mouseReleased',x,y); await sleep(120)};
  P.tap=async s=>{const b=await P.box(s); if(!b||!b.width) throw new Error('нет элемента '+s); await send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:b.x+b.width/2,y:b.y+b.height/2}]}); await send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]}); await sleep(150)};
  P.drag=async(x,y,dx,dy)=>{await mouse('mousePressed',x,y); for(let i=1;i<=10;i++){await mouse('mouseMoved',x+dx*i/10,y+dy*i/10); await sleep(16)} await mouse('mouseReleased',x+dx,y+dy)};
  P.wheel=(x,y,d)=>send('Input.dispatchMouseEvent',{type:'mouseWheel',x,y,deltaX:0,deltaY:d});
  P.fill=(s,v)=>P.eval(`(()=>{const e=document.querySelector(${JSON.stringify(s)}); if(!e) throw new Error('нет поля '+${JSON.stringify(s)}); const p=e.tagName==='SELECT'?HTMLSelectElement:e.tagName==='TEXTAREA'?HTMLTextAreaElement:HTMLInputElement; Object.getOwnPropertyDescriptor(p.prototype,'value').set.call(e,${JSON.stringify(v)}); e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true}))})()`).then(()=>sleep(200));
  P.shot=async(f,clip)=>{const r=await send('Page.captureScreenshot',{format:'png',...(clip?{clip:{...clip,scale:1}}:{})}); if(f) fs.writeFileSync(f,Buffer.from(r.data,'base64')); return r.data};
  P.overflow=()=>P.eval('document.documentElement.scrollWidth-document.documentElement.clientWidth');
  P.close=async()=>{closing=true; try{S.close()}catch{} p.kill('SIGKILL'); await new Promise(r=>{p.exitCode===null&&p.signalCode===null?p.on('exit',r):r()}); srv.close(); srv.closeAllConnections?.(); try{fs.rmSync(prof,{recursive:true,force:true,maxRetries:5})}catch{}};
  return P;
}
export function checks(){const R=[]; const t=async(n,f)=>{try{const v=await f(); R.push([n,v!==false])}catch(e){R.push([n,false]); console.error(n+': '+String(e.message||e).slice(0,250))}}; t.done=()=>process.stdout.write('RES'+JSON.stringify(R)+'\n',()=>process.exit(0)); return t}
export const eq=(a,b,w='')=>{const x=JSON.stringify(a),y=JSON.stringify(b); if(x!==y) throw new Error(`${w} получено ${x?.slice(0,160)}, нужно ${y?.slice(0,160)}`)};
export const ok=(v,w)=>{if(!v) throw new Error(w)};
