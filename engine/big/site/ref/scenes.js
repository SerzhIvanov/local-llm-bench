// Сцены при прокрутке. Положение каждой сцены зависит только от scrollY, поэтому назад всё собирается само.
import { land, plain, part, plate, hall, poster } from './art.js';
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), map = (x, a, b) => clamp((x - a) / (b - a)), ease = x => x * x * (3 - 2 * x), mix = (a, b, k) => a + (b - a) * k;
export const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

export function build(C, L, link, T, E, when) {
  const S = C.story, F = C.festival, scene = (n, body, pin = true) => `<section class="scene ${n}" data-testid="scene" data-scene="${n}">${pin ? `<div class="pin">${body}</div>` : body}</section>`;
  const days = [...new Set(C.sessions.map(s => s.start.slice(0, 10)))].sort();
  const name = F.name[L], m = name.match(/^(.*?)«(.+)»$/), big = m ? m[2] : name.replace(/ Film Festival$/, ''), small = m ? m[1].trim() : 'Film Festival';
  return scene('night', `<canvas class="sky" aria-hidden="true"></canvas>
    <div class="layer far" data-testid="layer" data-k=".05">${land.far}</div>
    <div class="layer mid" data-testid="layer" data-k=".12">${land.mid}</div>
    <div class="title" data-k="-.1"><h1>${L === 'ru' ? `<small>${E(small)}</small> ` : ''}<b>${E(big)}</b>${L === 'ru' ? '' : ` <small>${E(small)}</small>`}</h1></div>
    <div class="layer forest" data-testid="layer" data-k=".24">${land.forest}</div>
    <div class="layer snow" data-testid="layer" data-k=".46">${land.snow}</div>
    <div class="lead"><p>${E(F.tagline[L])}</p><p>${E(F.city[L])}, ${when(days[0], days.at(-1))}</p><a class="btn" href="#program">${T.toProgram}</a></div>`)
  + scene('projector', `<div class="glow"></div><h2>${E(S.projector.title[L])}</h2><div class="stage3d"><div class="rig"><div class="beam"></div>${S.projector.parts.map(p => { const a = part[p.id]; return `<div class="part" data-testid="part" data-id="${p.id}">${Array.from({ length: a.n }, (_, i) => `<div class="plate" style="transform:translateZ(${(i - a.n + 1) * 7}px)">${plate(p.id, i < a.n - 1)}</div>`).join('')}</div>`; }).join('')}</div></div>
    <ol class="notes">${S.projector.parts.map((p, i) => `<li data-testid="part-note" data-id="${p.id}"><i>${i + 1}</i><b>${E(p.name[L])}</b><span>${E(p.note[L])}</span></li>`).join('')}</ol><div class="flash"></div>`)
  + scene('reel', `<h2>${E(S.reel.title[L])}</h2><div class="strip">${C.films.map(f => `<a class="frame" data-testid="reel-item" data-id="${f.id}" href="${link({ film: f.id })}"><span class="pic">${poster(f.id, E(f.title[L]))}</span><b>${E(f.title[L])}</b><em>${E(f.genre[L])}, ${f.minutes} ${T.min}</em></a>`).join('')}</div>`)
  + scene('circle', `<div class="rings" aria-hidden="true"></div><h2>${E(S.circle.title[L])}</h2><div class="portal" data-testid="portal"><div class="plain">${plain()}</div><p>${E(S.circle.text[L])}</p></div>`)
  + scene('halls', S.halls.map(h => `<article class="hall ${h.id}" data-testid="hall" data-id="${h.id}"><div class="room">${hall[h.id]}</div><div class="sign"><h2>${E(F.venues[h.id][L])}</h2><p>${E(h.text[L])}</p><p class="n">${h.seats} ${T.seats(h.seats)}</p><a href="${link({ venue: h.id })}">${T.hallProgram}</a></div></article>`).join(''), false)
  + `<section class="manifesto"><p>${S.manifesto[L].split(' ').map(w => `<span>${E(w)}</span>`).join(' ')}</p></section>`;
}

// ---- сияние: шейдер на холсте, который рисует в половину размера
function aurora(c) {
  const g = c.getContext('webgl', { alpha: false, antialias: false }); if (!g) return null;
  const sh = (t, s) => { const o = g.createShader(t); g.shaderSource(o, s); g.compileShader(o); return o; }, p = g.createProgram();
  g.attachShader(p, sh(g.VERTEX_SHADER, 'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'));
  g.attachShader(p, sh(g.FRAGMENT_SHADER, `precision highp float;uniform vec2 r;uniform float t,s;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float v=0.,a=.5;for(int i=0;i<4;i++){v+=a*n(p);p=p*2.03+17.;a*=.5;}return v;}
void main(){vec2 u=gl_FragCoord.xy/r.y;float y=gl_FragCoord.y/r.y,x=u.x;
vec3 c=mix(vec3(.055,.16,.25),vec3(.012,.035,.085),smoothstep(.1,.95,y));
vec2 q=floor(gl_FragCoord.xy/2.),f=vec2(h(q),h(q+7.));c+=step(.9972,f.x)*(.35+.65*sin(t*1.5+f.y*40.)*.5+.3)*smoothstep(.25,.6,y);
for(int i=0;i<3;i++){float k=float(i),d=t*(.035+.012*k);
 float w=.50+.13*k+.16*(fb(vec2(x*1.1+d+k*9.,k*3.+t*.02))-.5)*2.+.05*sin(x*3.+d*6.+k);
 float ray=.45+.95*pow(fb(vec2(x*(9.+k*3.)+d*5.,t*.11+k*5.)),1.6);
 float b=y-w,i1=smoothstep(-.02,.012,b)*exp(-max(b,0.)*(5.2-k))*ray*(.55+.45*fb(vec2(x*.9-d*2.,k*7.)))*(1.05-.25*k);
 c+=i1*mix(vec3(.18,.95,.55),vec3(.45,.25,.85),smoothstep(.02,.42,b))*1.05;
 c+=exp(-abs(b)*7.)*.05*vec3(.2,.9,.6);}
c=c/(1.+c*.35);gl_FragColor=vec4(pow(c,vec3(.9))*(1.-s*.55),1.);}`));
  g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) return null; g.useProgram(p);
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW); g.enableVertexAttribArray(0); g.bindAttribLocation(p, 0, 'a'); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
  const u = k => g.getUniformLocation(p, k), R = u('r'), Ti = u('t'), Sc = u('s');
  return (t, s) => { const w = Math.round(c.clientWidth / 2), h = Math.round(c.clientHeight / 2); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } g.viewport(0, 0, w, h); g.uniform2f(R, w, h); g.uniform1f(Ti, t); g.uniform1f(Sc, s); g.drawArrays(g.TRIANGLES, 0, 3); };
}

export function run() {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const sky = aurora($('.sky')); if (!sky) $('.night').classList.add('nosky');
  if (calm) { sky?.(12, 0); addEventListener('resize', () => sky?.(12, 0)); return; }
  const sec = Object.fromEntries($$('.scene').map(e => [e.dataset.scene, e])), layers = $$('.night [data-k]'), lead = $('.lead'), parts = $$('.part'), notes = $$('.notes li'), rig = $('.rig'), beam = $('.beam'), flash = $('.flash'), glow = $('.glow'), strip = $('.strip'), frames = $$('.frame .poster'), portal = $('.portal'), inner = $('.plain'), ptext = $('.portal p'), ctitle = $('.circle h2'), rings = $('.rings'), halls = $$('.hall'), man = $('.manifesto'), words = $$('.manifesto span'), blades = $$('.part[data-id=shutter] .plate');
  const Z = { lamp: -2.5, condenser: -1.5, shutter: -.5, gate: .5, lens: 1.6, reel: .5 };
  const DAWN = [[10, 26, 51], [52, 30, 78], [176, 70, 84], [247, 158, 104], [255, 214, 160], [238, 243, 245]];
  let box = {}, vh = 0, vw = 0, last = -1, wideStrip = 0;
  const measure = () => { vh = innerHeight; vw = document.documentElement.clientWidth; const top = e => e.getBoundingClientRect().top + scrollY; box = Object.fromEntries(Object.entries(sec).map(([k, e]) => [k, [top(e), e.offsetHeight]])); box.man = [top(man), man.offsetHeight]; box.h = halls.map(e => e.offsetHeight); wideStrip = strip.scrollWidth; last = -1; };
  const prog = k => clamp((scrollY - box[k][0]) / Math.max(1, box[k][1] - vh)), near = k => scrollY > box[k][0] - vh * 1.1 && scrollY < box[k][0] + box[k][1] + vh * .1;
  const rgb = (a, b, k) => `rgb(${a.map((v, i) => Math.round(mix(v, b[i], k)))})`;
  function frame(y) {
    if (near('night')) { const d = clamp(y - box.night[0], 0, box.night[1] - vh); layers.forEach(e => e.style.transform = `translate3d(0,${(-d * +e.dataset.k).toFixed(1)}px,0)`); lead.style.opacity = 1 - map(d, vh * .1, vh * .45); lead.style.visibility = d > vh * .46 ? 'hidden' : ''; }
    if (near('projector')) {
      const p = prog('projector'), open = ease(map(p, .05, .3)), s = Math.min(vw / 1180, vh / 800), phone = vw < 700, k = phone ? .78 : 1, gap = mix(20, phone ? 92 : 178, open);
      rig.style.transform = `translate3d(${phone ? 0 : mix(0, -60, open)}px,${phone ? -vh * .12 : 0}px,0) scale(${(Math.max(s, phone ? .62 : .5) * k * mix(1.25, 1, open)).toFixed(3)}) rotateX(-14deg) rotateY(${mix(28, 54, open) + p * 8}deg)`;
      parts.forEach(e => { const id = e.dataset.id, up = id === 'reel' ? mix(-150, -215, open) : 0; e.style.transform = `translate3d(0,${up}px,${(Z[id] * gap).toFixed(1)}px)${id === 'reel' ? ' rotateZ(' + (p * 420).toFixed(1) + 'deg)' : ''}`; });
      blades.forEach((e, i) => e.style.transform = `translateZ(${(i - blades.length + 1) * 7}px) rotateZ(${(p * 900).toFixed(1)}deg)`);
      const at = map(p, .28, .84) * notes.length; notes.forEach((e, i) => { const a = clamp(Math.min((at - i) * 3.2, i === notes.length - 1 ? 9 : (i + 1 - at) * 3.2)); e.style.opacity = a.toFixed(3); e.style.transform = `translate3d(0,${((at > i + .5 ? -1 : 1) * (1 - a) * 26).toFixed(1)}px,0)`; e.style.visibility = a < .01 ? 'hidden' : ''; });
      const cur = p > .28 && p < .86 ? Math.min(notes.length - 1, Math.floor(at)) : -1; parts.forEach((e, i) => e.classList.toggle('on', i === cur)); rig.classList.toggle('pick', cur >= 0);
      const b = ease(map(p, .8, .93)); beam.style.transform = `translateZ(${(Z.lamp * gap).toFixed(1)}px) rotateY(-90deg) scaleX(${b.toFixed(3)})`; beam.style.opacity = b; glow.style.opacity = (.35 + .65 * b).toFixed(2);
      const fl = ease(map(p, .9, 1)); flash.style.transform = `translate(-50%,-50%) scale(${(fl * 1.02).toFixed(3)})`; flash.style.opacity = map(fl, 0, .2);
    }
    if (near('reel')) { const p = prog('reel'), x = (wideStrip - vw) * p; strip.style.transform = `translate3d(${(-x).toFixed(1)}px,0,0)`; frames.forEach((e, i) => { const c = (i + .5) / frames.length * wideStrip - x - vw / 2; e.style.transform = `translate3d(${clamp(-c / vw * 26, -24, 24).toFixed(1)}px,0,0) scale(1.18)`; }); }
    if (near('circle')) { const p = prog('circle'), k = ease(map(p, .08, .8)), d = Math.hypot(vw, vh) / 2 + 4; portal.style.clipPath = `circle(${mix(Math.min(vw, vh) * .17, d, k * k).toFixed(1)}px at 50% 50%)`; inner.style.transform = `scale(${mix(1.55, 1, k).toFixed(3)})`; ctitle.style.opacity = 1 - map(p, .25, .5); ctitle.style.transform = `translate(-50%,0) scale(${1 + k * .5})`; rings.style.transform = `translate(-50%,-50%) scale(${(1 + k * 2.4).toFixed(3)}) rotate(${(p * 40).toFixed(1)}deg)`; ptext.style.opacity = map(p, .7, .86); ptext.style.transform = `translate3d(0,${((1 - map(p, .7, .9)) * 40).toFixed(1)}px,0)`; }
    if (near('halls')) { const t = y - box.halls[0]; halls.forEach((e, i) => { const over = clamp((t - i * box.h[i] * 1.12) / box.h[i], 0, halls.length - 1 - i); e.style.transform = `translate3d(0,${(-over * 14).toFixed(1)}px,0) scale(${(1 - over * .06).toFixed(4)})`; e.style.setProperty('--dim', (over * .45).toFixed(3)); }); }
    const q = (y - box.man[0] + vh) / (box.man[1] + vh * .2); if (q > -.2) { const n = map(q, .28, .74) * words.length; words.forEach((w, i) => w.style.opacity = mix(.14, 1, clamp(n - i)).toFixed(2)); }
    const day = map(y, box.man[0] + vh * .1, box.man[0] + box.man[1] - vh * .25) * (DAWN.length - 1), at = Math.min(DAWN.length - 2, Math.floor(day)); document.body.style.backgroundColor = rgb(DAWN[at], DAWN[at + 1], day - at); man.style.color = day > 2.6 ? '#0b1d2c' : '#eef3f5'; document.body.classList.toggle('day', y > box.man[0] + box.man[1] - vh * .5);
    document.body.classList.toggle('bright', (y > box.projector[0] + (box.projector[1] - vh) * .94 && y < box.circle[0] + (box.circle[1] - vh) * .12) || day > 2.6);
  }
  const loop = ms => { const y = scrollY; if (y !== last) { last = y; frame(y); } if (sky && y < box.night[0] + box.night[1]) sky(ms / 1000, map(y, 0, vh)); requestAnimationFrame(loop); };
  measure(); frame(scrollY); addEventListener('resize', measure); new ResizeObserver(measure).observe(document.querySelector('#program') || document.body); requestAnimationFrame(loop);
}
