// Правила игры: шаг 1/60 с, никакой случайности и ничего от браузера. Одинаковые нажатия дают одинаковую игру.
import { chapter, FINALE } from './levels.js';
export const DT = 1 / 60, R = .34, H = 1.2, CH = 1.3, FREEZE = 5, RELOAD = 2.5;
const G = 26, RUN = 6, JUMP = 9.4, JUMP2 = 8.8, ABL = ['umbrella', 'magnet', 'watch'];
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, tri = t => { t = ((t % 2) + 2) % 2; return t < 1 ? t : 2 - t; }, sm = t => t * t * (3 - 2 * t);
const over = (s, x0, y0, z0, x1, y1, z1) => x0 < s.x1 && x1 > s.x0 && z0 < s.z1 && z1 > s.z0 && y0 < s.y1 && y1 > s.y0 && (!s.r || Math.hypot((x0 + x1) / 2 - s.cx, (z0 + z1) / 2 - s.cz) < s.r + (x1 - x0) / 2 * .8);

export class Sim {
  constructor() { this.events = []; this.start(1); }
  start(ch, save) {
    this.tick = 0; this.hp = 3; this.sparks = save?.sparks ?? 0; this.deaths = save?.deaths ?? 0; this.total = save?.total ?? 0; this.phase = 'play'; this.taken = new Set(save?.taken ?? []);
    this.abl = save?.abl ?? ABL.slice(0, ch < 2 ? 0 : ch < 4 ? ch - 1 : ch - 1 > 3 ? 3 : ch - 1); this.gears = save?.gears ?? clamp(ch - 2, 0, 3); if (ch === 3 && !save) this.abl = ['umbrella']; if (ch === 4 && !save) this.abl = ['umbrella', 'magnet']; if (ch === 2 && !save) this.abl = ['umbrella'];
    this.load(ch, save?.lamp ?? -1);
  }
  load(ch, lamp = -1) {
    const L = this.L = chapter(ch); this.ch = ch; this.T = 0; this.freezeT = 0; this.cool = 0; this.q = []; this.line = null; this.scene = null; this.hold = null; this.out = 0; this.bot = { i: 0, t: 0 };
    for (const m of L.movers) { m.ox = m.oy = m.oz = 0; this.place(m, 0); m.dx = m.dy = m.dz = 0; } for (const c of L.crates) Object.assign(c, { x: c.hx, y: c.hy, z: c.hz, vx: 0, vy: 0, vz: 0 });
    L.lamps.forEach((l, i) => l.lit = i <= lamp); this.lamp = lamp; this.p = { x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, face: L.face, ground: null, coyote: 0, buf: 0, dbl: 0, cut: false, inv: 0, glide: false, run: 0, land: 0 }; this.prev = {}; this.respawn(true);
    L.talks.forEach(t => t.done = lamp >= 0 && t.lamp <= lamp); this.boss = L.boss ? { x: L.boss.x, y: L.boss.y, z: L.boss.z, hp: 7, on: false, t: 0, n: 0, rings: [], arm: 0, hurt: 0, open: false, dead: 0, ph: 1 } : null; this.ev('chapter');
  }
  ev(n, d) { if (this.events.length < 200) this.events.push([n, d]); }
  respawn(first) { const L = this.L, l = this.lamp < 0 ? L.spawn : L.lamps[this.lamp].at, p = this.p; Object.assign(p, { x: l[0], y: l[1] + .02, z: l[2], vx: 0, vy: 0, vz: 0, ground: null, glide: false, dbl: 0, inv: first ? 0 : 1.5 }); this.low = l[1]; this.hold = null; this.freezeT = 0; this.cool = 0; this.back = (this.back ?? 0) + 1; for (const c of L.crates) if (c.shell) c.gone = true; if (this.boss && !this.boss.dead) { this.boss.rings = []; this.boss.t = 0; this.boss.n = 0; this.boss.on = false; } this.bot.lost = true; }
  hurt(x, z, k = 1) { const p = this.p; if (p.inv > 0 || this.scene) return; this.hp--; p.inv = 1.4; const d = Math.hypot(p.x - x, p.z - z) || 1; p.vx = (p.x - x) / d * 5 * k; p.vz = (p.z - z) / d * 5 * k; p.vy = 6; p.ground = null; p.stun = .25; this.hold = null; this.ev('hurt'); if (this.hp <= 0) this.die(); }
  fall() { this.hp--; this.ev('fall'); if (this.hp <= 0) this.die(); else { this.deaths++; this.respawn(); } }
  die() { this.deaths++; this.hp = 3; this.ev('die'); this.respawn(); }
  say(lines) { for (const l of lines) this.q.push(l); }
  // положение движущихся площадок зависит только от времени мира, секундомер его останавливает
  place(m, T) {
    let x = m.x, y = m.y, z = m.z; const k = m.kind;
    if (k === 'slide') { const t = sm(clamp(tri(T / m.time + m.ph) * (1 + 2 * m.rest) - m.rest, 0, 1)); x += m.ax * t; y += m.ay * t; z += m.az * t; }
    else if (k === 'press') { const t = ((T / m.time + m.ph) % 1 + 1) % 1; y += m.ay * (t < .5 ? 1 : t < .56 ? 1 - (t - .5) / .06 : t < .72 ? 0 : (t - .72) / .28); }
    else if (k === 'piston') { const t = ((T / m.time + m.ph) % 1 + 1) % 1; y += m.ay * (t < .18 ? 0 : t < .5 ? sm((t - .18) / .32) : t < .64 ? 1 : 1 - sm((t - .64) / .36)); }
    else if (k === 'swing') { const a = Math.sin(T * 2 * Math.PI / m.time + m.ph) * m.amp; x += Math.sin(a) * m.len * m.ux; z += Math.sin(a) * m.len * m.uz; y += m.len - Math.cos(a) * m.len; m.a = a; }
    else if (k === 'door') { m.o = clamp(m.o + (m.want ? 1 : -1) * DT * 1.6, 0, 1); y += m.ay * sm(m.o); }
    else if (k === 'fall') { if (m.st > 0 && (m.st += DT) > .62) { y -= 60; if (m.st > 3.6) m.st = 0; } }
    else if (k === 'wheel') { const a = T * m.w + m.ph; x += Math.cos(a) * m.len * m.ux; z += Math.cos(a) * m.len * m.uz; y += Math.sin(a) * m.len; }
    m.dx = x - m.cx; m.dy = y - m.cy; m.dz = z - m.cz; m.cx = x; m.cy = y; m.cz = z; m.x0 = x - m.w2; m.x1 = x + m.w2; m.z0 = z - m.d2; m.z1 = z + m.d2; m.y0 = y - m.h; m.y1 = y; if (Math.abs(m.dy) > 20) m.dx = m.dy = m.dz = 0; m.spin = m.kind === 'disc' ? m.w * (this.freezeT > 0 ? 0 : DT) : 0;
  }
  *solids(skip) { const L = this.L; yield* L.boxes; for (const m of L.movers) if (!m.hazard) yield m; for (const c of L.crates) if (c !== skip && !c.gone && c !== this.hold && !(c.shell && c.fly)) yield c; if (this.boss && !this.boss.dead) yield this.boss.box ??= { x0: this.boss.x - 1.8, x1: this.boss.x + 1.8, z0: this.boss.z - 1.8, z1: this.boss.z + 1.8, y0: this.boss.y, y1: this.boss.y + 5, r: 1.8, cx: this.boss.x, cz: this.boss.z, head: true }; }
  near(x, y, z, r, skip) { const a = []; for (const s of this.solids(skip)) if (x - r < s.x1 && x + r > s.x0 && z - r < s.z1 && z + r > s.z0 && y - 2.5 < s.y1 && y + 3.2 > s.y0) a.push(s); return a; }
  // движение тела по осям; возвращает опору
  move(b, r, h, S, dx, dy, dz) {
    const hit = (x, y, z) => S.find(s => over(s, x - r, y, z - r, x + r, y + h, z + r)); let g = null, s;
    if (dx) { if ((s = hit(b.x + dx, b.y + .02, b.z))) { if (s.y1 - b.y < .32 && s.y1 - b.y > 0 && !hit(b.x + dx, s.y1 + .01, b.z) && b.vy <= 0) { b.y = s.y1 + .001; b.x += dx; } else { if (!s.r) b.x = dx > 0 ? Math.min(b.x + dx, Math.max(b.x, s.x0 - r - .001)) : Math.max(b.x + dx, Math.min(b.x, s.x1 + r + .001)); b.vx = 0; } } else b.x += dx; }
    if (dz) { if ((s = hit(b.x, b.y + .02, b.z + dz))) { if (s.y1 - b.y < .32 && s.y1 - b.y > 0 && !hit(b.x, s.y1 + .01, b.z + dz) && b.vy <= 0) { b.y = s.y1 + .001; b.z += dz; } else { if (!s.r) b.z = dz > 0 ? Math.min(b.z + dz, Math.max(b.z, s.z0 - r - .001)) : Math.max(b.z + dz, Math.min(b.z, s.z1 + r + .001)); b.vz = 0; } } else b.z += dz; }
    if ((s = hit(b.x, b.y + dy, b.z))) { if (dy <= 0) { let y = -1e9; for (const q of S) if (over(q, b.x - r, b.y + dy, b.z - r, b.x + r, b.y + dy + h, b.z + r) && q.y1 > y && q.y1 - b.y < .7) { y = q.y1; g = q; } if (g) { b.y = y; b.vy = 0; } } else { b.y = Math.max(b.y, Math.min(b.y + dy, s.y0 - h - .001)); b.vy = 0; } } else b.y += dy; return g;
  }
  step(inp) {
    if (this.phase !== 'play') return; this.tick++; this.total++; const L = this.L, p = this.p, pr = this.prev, fz = this.freezeT > 0, i = this.scene || p.stun > 0 || this.out > 0 ? { x: 0, z: 0 } : inp, has = a => this.abl.includes(a);
    if (p.stun > 0) p.stun -= DT; if (p.inv > 0) p.inv -= DT; if (p.land > 0) p.land -= DT;
    // реплики и сцены
    if (this.line && (this.line.t -= DT) <= 0) this.line = null; if (!this.line && this.q.length) { const [who, text] = this.q.shift(); this.line = { who, text, t: Math.max(2.1, text.length * .058) }; this.ev('line', who); }
    if (this.scene && (this.scene.t += DT) > this.scene.dur) { const s = this.scene; this.scene = null; if (s.then) s.then(this); if (this.phase !== 'play') return; }
    if (this.out > 0 && (this.out -= DT) <= 0) { const a = this.hp; this.load(this.ch + 1); this.hp = Math.max(a, 3); return; }
    // секундомер
    if (fz) { this.freezeT -= DT; if (this.freezeT <= 0) { this.freezeT = 0; this.cool = RELOAD; this.ev('unfreeze'); } } else if (this.cool > 0) this.cool -= DT; if (i.freeze && !pr.freeze && has('watch') && !fz && this.cool <= 0) { this.freezeT = FREEZE; this.ev('freeze'); } if (!fz) this.T += DT;
    for (const m of L.movers) if (fz && m.kind !== 'door' && m.kind !== 'fall') m.dx = m.dy = m.dz = m.spin = 0; else this.place(m, this.T);
    // плиты и двери
    for (const q of L.plates) { q.on = L.crates.some(c => !c.gone && c !== this.hold && Math.abs(c.x - q.x) < 1.35 && Math.abs(c.z - q.z) < 1.35 && Math.abs(c.y - q.y) < .6); if (q.on && !q.was) this.ev('plate'); q.was = q.on; } for (const m of L.movers) if (m.kind === 'door') { const w = L.plates.filter(q => q.id === m.id).every(q => q.on); if (w !== m.want) { m.want = w; this.ev('door'); } }
    this.crates(); if (this.boss) this.fight();
    // опора уносит игрока
    const g = p.ground; if (g && g.dx !== undefined) { p.x += g.dx; p.y += g.dy; p.z += g.dz; if (g.spin) { const a = g.spin, x = p.x - g.cx, z = p.z - g.cz; p.x = g.cx + x * Math.cos(a) - z * Math.sin(a); p.z = g.cz + x * Math.sin(a) + z * Math.cos(a); p.face -= a; } }
    let S = this.near(p.x, p.y, p.z, 1.2); for (const s of S) if (s.dx !== undefined && over(s, p.x - R, p.y + .02, p.z - R, p.x + R, p.y + H, p.z + R)) { if (s.y1 - p.y < .6) { p.y = s.y1; p.vy = Math.max(0, p.vy); } else if (!s.r) { const a = [s.x1 - p.x + R, p.x + R - s.x0, s.z1 - p.z + R, p.z + R - s.z0], k = a.indexOf(Math.min(...a)); if (k === 0) p.x = s.x1 + R; else if (k === 1) p.x = s.x0 - R; else if (k === 2) p.z = s.z1 + R; else p.z = s.z0 - R; } }
    // бег
    let ix = i.x || 0, iz = i.z || 0; const il = Math.hypot(ix, iz); if (il > 1) { ix /= il; iz /= il; } const ac = p.ground ? 52 : p.glide ? 22 : 30, tx = ix * RUN, tz = iz * RUN; p.vx += clamp(tx - p.vx, -ac * DT, ac * DT); p.vz += clamp(tz - p.vz, -ac * DT, ac * DT);
    if (il > .12) { let d = Math.atan2(ix, iz) - p.face; d = Math.atan2(Math.sin(d), Math.cos(d)); p.face += d * (this.hold ? .2 : .3); } p.run += Math.hypot(p.vx, p.vz) * DT;
    // прыжок
    const J = i.jump && !pr.jump; p.coyote = p.ground ? .11 : p.coyote - DT; p.buf = J ? .12 : p.buf - DT;
    if (p.buf > 0 && p.coyote > 0) { p.vy = JUMP + Math.max(0, g?.dy / DT || 0) * .5; p.buf = 0; p.coyote = 0; p.ground = null; p.dbl = 1; p.cut = true; this.ev('jump'); } else if (J && p.coyote <= 0 && p.dbl > 0) { p.vy = JUMP2; p.dbl = 0; p.buf = 0; p.cut = true; this.ev('jump2'); } if (p.cut && !i.jump && p.vy > 4) { p.vy = 4; p.cut = false; }
    p.vy -= G * DT; const gl = !!(i.glide && has('umbrella') && !p.ground && p.vy < 1.5); if (gl !== p.glide) this.ev(gl ? 'open' : 'close'); p.glide = gl; if (gl) p.vy = Math.max(p.vy, -1.6);
    p.wind = 0; for (const w of L.winds) { w.live = !w.off && (!w.time || ((this.T / w.time + w.ph) % 1 + 1) % 1 < .62); if (gl && w.live && p.x > w.x0 && p.x < w.x1 && p.z > w.z0 && p.z < w.z1 && p.y > w.y0 && p.y < w.y1) { p.vy += (w.power - p.vy) * .09; p.wind = 1; } }
    p.vy = Math.max(p.vy, -20); S = this.near(p.x, p.y, p.z, 1); let cx = 0, cz = 0; if (g?.belt && !fz) { cx = g.bx; cz = g.bz; }
    const vy = p.vy, n = this.move(p, R, H, S, (p.vx + cx) * DT, p.vy * DT, (p.vz + cz) * DT); if (n && !p.ground) { p.land = .2; this.ev('land', vy); } p.ground = n; if (n) { p.glide = false; p.cut = false; if (n.kind === 'fall' && !n.st) { n.st = DT; this.ev('crack'); } }
    for (const q of L.pads) if (vy < 0 && Math.hypot(p.x - q.x, p.z - q.z) < q.r + .15 && p.y < q.y + .55 && p.y > q.y - .5) { p.vy = q.v; p.y = q.y + .56; p.ground = null; p.dbl = 1; p.cut = false; q.hit = this.tick; this.ev('pad'); }
    this.magnet(i, has('magnet')); this.touch(vy); if (p.ground) this.low = p.y; if (p.y < this.low + L.kill) this.fall();
    this.prev = { jump: i.jump, freeze: i.freeze, magnet: i.magnet };
  }
  crates() {
    const p = this.p; for (const c of this.L.crates) { if (c.gone) continue; if (c.fly) { c.ft += DT * (this.freezeT > 0 && !c.back ? 0 : 1); const t = Math.min(1, c.ft / c.fd); c.x = c.fx + (c.tx - c.fx) * t; c.z = c.fz + (c.tz - c.fz) * t; c.y = c.fy + (c.ty - c.fy) * t + Math.sin(t * Math.PI) * c.arc; if (t >= 1) { c.fly = false; c.vx = c.vy = c.vz = 0; if (c.back) { c.gone = true; this.strike(1); } else { this.ev('thud'); if (Math.hypot(p.x - c.x, p.z - c.z) < 1.5 && p.y < c.y + 1) this.hurt(c.x, c.z); } } this.cbox(c); continue; }
      const S = this.near(c.x, c.y, c.z, 1.6, c), r = CH / 2 - .01; const ox = c.x, oy = c.y, oz = c.z;
      if (c === this.hold) { const d = 1.35, tx = p.x + Math.sin(p.face) * d, ty = p.y + .55, tz = p.z + Math.cos(p.face) * d, k = 11; c.vx = clamp((tx - c.x) * k, -12, 12); c.vy = clamp((ty - c.y) * k, -12, 12); c.vz = clamp((tz - c.z) * k, -12, 12); if (Math.hypot(tx - c.x, ty - c.y, tz - c.z) > 4.2) { this.hold = null; this.ev('drop'); } }
      else { const g = c.g; if (g && g.dx !== undefined) { c.x += g.dx; c.y += g.dy; c.z += g.dz; } c.vx *= g ? .8 : .99; c.vz *= g ? .8 : .99; if (g?.belt && this.freezeT <= 0) { c.x += g.bx * DT; c.z += g.bz * DT; } c.vy = Math.max(-18, c.vy - G * DT); }
      const w = c.g; c.g = this.move(c, r, CH, S, c.vx * DT, c.vy * DT, c.vz * DT); if (c.g && !w && c !== this.hold) this.ev('thud'); if (c.y < this.low + this.L.kill - 6) { if (c.shell) c.gone = true; else { c.x = c.hx; c.y = c.hy; c.z = c.hz; c.vx = c.vy = c.vz = 0; } if (this.hold === c) this.hold = null; } this.cbox(c); c.dx = c.x - ox; c.dy = c.y - oy; c.dz = c.z - oz; }
  }
  cbox(c) { const r = CH / 2; c.x0 = c.x - r; c.x1 = c.x + r; c.z0 = c.z - r; c.z1 = c.z + r; c.y0 = c.y; c.y1 = c.y + CH; }
  magnet(i, has) {
    const p = this.p; if (!has) return; if (i.magnet && !this.prev.magnet && !this.hold) { let b = null, bd = 6.2; for (const c of this.L.crates) { if (c.gone || c.fly) continue; const d = Math.hypot(c.x - p.x, c.y + .6 - p.y - .6, c.z - p.z), f = ((c.x - p.x) * Math.sin(p.face) + (c.z - p.z) * Math.cos(p.face)) / (d || 1); if (d - f * 1.5 < bd && d < 6.2) { b = c; bd = d - f * 1.5; } } if (b && b !== p.ground) { this.hold = b; this.ev('grab'); } else this.ev('empty'); }
    if (!i.magnet && this.hold) { const c = this.hold, b = this.boss; this.hold = null; this.ev('drop'); if (c.shell && b && !b.dead && b.ph === 1) { const d = Math.hypot(b.x - c.x, b.z - c.z), f = ((b.x - p.x) * Math.sin(p.face) + (b.z - p.z) * Math.cos(p.face)) / (Math.hypot(b.x - p.x, b.z - p.z) || 1); if (f > .5 && d < 16) this.toss(c, b.x, b.y + 3, b.z, .2 + d / 22, .8, true); } else { c.vx = p.vx * .6; c.vz = p.vz * .6; c.vy = 0; } }
  }
  toss(c, x, y, z, d, arc, back) { Object.assign(c, { fly: true, ft: 0, fd: d, fx: c.x, fy: c.y, fz: c.z, tx: x, ty: y, tz: z, arc, back, gone: false }); this.ev('toss'); }
  touch(vy) {
    const L = this.L, p = this.p, at = (o, r, h = 1.6) => Math.hypot(o.x - p.x, o.z - p.z) < r && Math.abs(o.y - p.y) < h;
    for (const s of L.sparks) if (!s.got && at(s, 1, 1.5)) { s.got = true; const k = this.ch + ':' + s.i; if (!this.taken.has(k)) { this.taken.add(k); this.sparks++; } this.ev('spark', [s.x, s.y, s.z]); }
    L.lamps.forEach((l, n) => { if (!l.lit && Math.hypot(l.at[0] - p.x, l.at[2] - p.z) < 3 && Math.abs(l.y - p.y) < 2) { l.lit = true; l.lt = this.tick; this.hp = 3; if (n > this.lamp) this.lamp = n; this.ev('lamp', n); } });
    for (const t of L.talks) if (!t.done && at(t, t.r, 4)) { t.done = true; this.say(t.lines); }
    for (const k of L.items) if (!k.got && at(k, 1.2)) { k.got = true; if (k.type === 'gear') { this.gears = Math.max(this.gears, k.n); this.ev('gear'); } else { if (!this.abl.includes(k.type)) this.abl = [...this.abl, k.type]; this.ev('item', k.type); } this.scene = { t: 0, dur: 2.6, kind: 'item', type: k.type, at: [k.x, k.y, k.z] }; p.vx = p.vz = 0; if (k.lines) this.say(k.lines); }
    for (const b of L.bugs) { if (b.dead) { b.dead += DT; continue; } const t = tri(this.T / b.time + b.ph); b.x = b.ax + (b.bx - b.ax) * t; b.z = b.az + (b.bz - b.az) * t; b.dir = ((this.T / b.time + b.ph) % 2 + 2) % 2 < 1 ? 1 : -1; if (Math.hypot(b.x - p.x, b.z - p.z) < .95 && p.y < b.y + 1 && p.y + H > b.y) { if (vy < -1 && p.y > b.y + .25) { b.dead = DT; p.vy = 8.5; p.dbl = 1; p.cut = false; p.ground = null; this.ev('stomp', [b.x, b.y, b.z]); } else if (this.freezeT <= 0) this.hurt(b.x, b.z); } }
    for (const s of L.spikes) if (p.x + R > s.x0 && p.x - R < s.x1 && p.z + R > s.z0 && p.z - R < s.z1 && p.y < s.y + .45 && p.y > s.y - .8) this.hurt(s.hx ?? (s.x0 + s.x1) / 2, s.hz ?? (s.z0 + s.z1) / 2, 1.4);
    for (const m of L.movers) if (m.hazard && this.freezeT <= 0) { if (m.ball) { if (Math.hypot(m.cx - p.x, m.cy - p.y - .6, m.cz - p.z) < m.ball + .4) this.hurt(m.cx, m.cz, 1.2); } else if (over(m, p.x - R, p.y + .1, p.z - R, p.x + R, p.y + H, p.z + R)) this.hurt(m.cx - m.bx0, m.cz - m.bz0, 1.3); }
    if (L.exit && !this.out && at(L.exit, 1.7, 2.5)) { this.out = 1.2; this.ev('exit'); }
    if (L.heart && this.boss?.dead > 3 && !this.scene && at(L.heart, 2, 3)) { this.q = []; this.line = null; this.say(FINALE); this.ev('finale'); this.scene = { t: 0, dur: FINALE.reduce((s, l) => s + Math.max(2.1, l[1].length * .058) + .03, 1.5), kind: 'finale', then: s => { s.phase = 'won'; s.ev('won'); } }; }
  }
  strike(n) { const b = this.boss; if (!b || b.dead || b.hurt > 0) return; b.hp -= n; b.hurt = 1.6; b.rings = []; b.t = 0; b.n = 0; this.ev('strike', b.hp); const ph = b.hp > 4 ? 1 : b.hp > 2 ? 2 : 3; if (b.hp <= 0) { b.dead = DT; b.rings = []; this.freezeT = 0; this.say(this.L.boss.end); this.scene = { t: 0, dur: 5, kind: 'fallen' }; this.ev('bossdead'); } else if (ph !== b.ph) { b.ph = ph; this.say(this.L.boss.talk[ph]); this.ev('phase', ph); } for (const c of this.L.crates) if (c.shell && c !== this.hold) c.gone = true; }
  fight() {
    const b = this.boss, p = this.p, L = this.L, d = Math.hypot(p.x - b.x, p.z - b.z), fl = b.y; if (b.dead) { b.dead += DT; return; } if (!b.on) { if (d < 11.5 && Math.abs(p.y - fl) < 2) { b.on = true; if (!b.met) { b.met = true; this.say(L.boss.talk[1]); this.scene = { t: 0, dur: 4, kind: 'boss' }; } this.ev('bosson'); } return; } if (this.scene) return;
    for (const w of L.winds) if (w.boss) w.off = b.ph !== 2; if (b.hurt > 0) b.hurt -= DT; const fz = this.freezeT > 0;
    if (!fz) { b.t += DT; const gap = b.ph === 1 ? 5 : b.ph === 2 ? 3.4 : 1e9; if (b.t > gap) { b.t -= gap; b.n++; } b.slam = b.ph < 3 ? b.t : 9; const k = Math.round(b.t * 60); if (b.ph < 3 && k === 60) { b.rings.push({ r: 2 }); this.ev('slam'); } if (b.ph === 1 && k === 130) { const c = L.crates.find(c => c.shell && c.gone); if (c) { const a = Math.atan2(p.x - b.x, p.z - b.z) + .5, q = clamp(d, 5, 9.5); c.x = b.x; c.y = fl + 4.4; c.z = b.z; this.toss(c, b.x + Math.sin(a) * q, fl, b.z + Math.cos(a) * q, 1.2, 4, false); } }
      for (const r of b.rings) { r.r += 7.5 * DT; if (Math.abs(r.r - d) < .45 && p.y < fl + .55 && p.y > fl - 1) this.hurt(b.x, b.z); } b.rings = b.rings.filter(r => r.r < 15); if (b.ph === 3) { b.arm += 1.7 * DT; for (let k = 0; k < 2; k++) { const a = b.arm + k * Math.PI, x = p.x - b.x, z = p.z - b.z, u = x * Math.sin(a) + z * Math.cos(a), v = Math.abs(x * Math.cos(a) - z * Math.sin(a)); if (u > 1.5 && u < 11.5 && v < .6 && p.y < fl + .9) this.hurt(b.x - Math.cos(a), b.z + Math.sin(a), .6); } } }
    b.open = b.ph === 3 && fz; if (b.ph === 2 && p.ground?.head) { this.strike(1); p.vy = 9; p.ground = null; const a = Math.atan2(p.x - b.x || .1, p.z - b.z); p.vx = Math.sin(a) * 6; p.vz = Math.cos(a) * 6; p.stun = .5; } else if (p.ground?.head) { p.vy = 8; p.vx = 5; p.stun = .5; p.ground = null; }
    if (b.open && d < 2.5 && p.y < fl + 3) { this.strike(1); this.freezeT = .01; p.vy = 7; const a = Math.atan2(p.x - b.x, p.z - b.z); p.vx = Math.sin(a) * 6; p.vz = Math.cos(a) * 6; p.stun = .6; p.ground = null; p.inv = 1.5; }
    if (b.ph < 3 && d < 2.35 && p.y < fl + 3 && !b.hurt) this.hurt(b.x, b.z);
  }
  save() { return { ch: this.ch, lamp: this.lamp, abl: this.abl, gears: this.gears, sparks: this.sparks, deaths: this.deaths, total: this.total, taken: [...this.taken] }; }
  state() { const p = this.p, L = this.L, r = v => Math.round(v * 1e4) / 1e4, c = this.lamp < 0 ? L.spawn : L.lamps[this.lamp].at; return { phase: this.phase, chapter: this.ch, tick: this.tick, player: [r(p.x), r(p.y), r(p.z)], grounded: !!p.ground, lives: this.hp, abilities: [...this.abl], gears: this.gears, sparks: this.sparks, deaths: this.deaths, checkpoint: c.map(r), line: this.line && { who: this.line.who, text: this.line.text }, boss: this.boss && this.boss.on ? this.boss.hp : null, movers: [...L.movers.map(m => [r(m.cx), r(m.cy), r(m.cz)]), ...L.bugs.filter(b => !b.dead).map(b => [r(b.x), r(b.y), r(b.z)])], crates: L.crates.filter(c => !c.gone).map(c => [r(c.x), r(c.y), r(c.z)]) }; }
}
