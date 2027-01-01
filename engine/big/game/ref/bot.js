// Автопилот: идёт по записанной дороге и возвращает нажатия. Игру не меняет, только свою закладку g.bot.
import { DT } from './sim.js';
const no = () => ({ x: 0, z: 0, jump: false, glide: false, magnet: false, freeze: false });
export function think(g) {
  const o = no(), p = g.p, b = g.bot, L = g.L; if (g.scene || g.out > 0 || g.phase !== 'play') { o.magnet = !!b.mag; return o; }
  if (b.lost) { b.lost = false; b.i = g.lamp < 0 ? 0 : L.ops.findIndex(q => q.k === 'lamp' && q.i === g.lamp) + 1; b.t = 0; b.s = 0; b.mag = false; }
  const to = (x, z, k = 6) => { const dx = x - p.x, dz = z - p.z, d = Math.hypot(dx, dz) || 1e-6, v = Math.min(1, d * k / 6); o.x = dx / d * v; o.z = dz / d * v; return d; }, next = () => { b.i++; b.t = 0; b.s = 0; }, tap = () => { if (b.s === 0) { o.jump = true; b.s = 1; return true; } };
  // общий прыжок к точке: разбег, второй толчок в верхней точке, зонт на спуске
  const leap = (x, z, y, d, gl) => { to(x, z, 7); if (b.s === 0) { if (!p.ground) return; o.jump = true; b.s = 1; } else if (b.s === 1) { o.jump = p.vy > .5; if (!o.jump) b.s = d ? 2 : 3; } else if (b.s === 2) { o.jump = true; b.s = 2.5; } else if (b.s === 2.5) { o.jump = p.vy > .5; if (!o.jump) b.s = 3; } if (b.s >= 3) o.glide = gl; };
  for (let n = 0; n < 6; n++) {
    const q = L.ops[b.i]; if (!q) break; if (n === 0) b.t += DT; o.magnet = !!b.mag;
    if (q.k === 'lamp') { next(); continue; }
    if (q.k === 'go') { if (to(q.x, q.z) < q.e && p.ground) { next(); continue; } if (b.t > 12) { b.t = 0; o.jump = true; } break; }
    if (q.k === 'jump') { if (b.s === 0 && !p.ground) break; if (b.s && p.ground && b.t > .15) { if (Math.abs(p.y - q.y) < .45) { next(); continue; } if (p.y < q.y - 1) b.s = 0; else { next(); continue; } } leap(q.x, q.z, q.y, q.d, q.g); break; }
    if (q.k === 'board') { const m = q.m; if (p.ground === m) { next(); continue; } if (b.s === 0) { const v = q.mid ? Math.hypot(m.cx - q.mid[0], m.cz - q.mid[1]) < 1.6 : Math.hypot(m.cx - m.x, m.cy - m.y, m.cz - m.z) < .25 && (m.time < 2 || p.coyote > 0); if (!v || !p.ground) { if (p.ground && p.ground.dx !== undefined) to(p.ground.cx, p.ground.cz); break; } } leap(m.cx, m.cz, m.cy, true, false); if (p.ground && b.s > 1) b.s = 0; break; }
    if (q.k === 'ride') { const m = q.m; to(m.cx, m.cz); if (Math.hypot(m.cx - m.x - m.ax, m.cy - m.y - m.ay, m.cz - m.z - m.az) < .2) { next(); continue; } break; }
    if (q.k === 'mid') { to(q.m.cx, q.m.cz); if (Math.hypot(q.m.cx - q.at[0], q.m.cz - q.at[1]) < 1.2 && p.ground === q.m && b.t > .1) { next(); continue; } break; }
    if (q.k === 'wait') { if (q.stay) to(q.stay.cx, q.stay.cz); if (q.f(g)) { next(); continue; } break; }
    if (q.k === 'fz') { if (q.stay) to(q.stay.cx, q.stay.cz); if (g.freezeT > 0) { next(); continue; } o.freeze = !g.prev.freeze; break; }
    if (q.k === 'stomp') { const u = q.b; if (u.dead) { if (!p.ground) { o.x = o.z = 0; break; } next(); continue; } const d = Math.hypot(u.x - p.x, u.z - p.z); if (b.s === 0) { if (d > 3) to(u.x, u.z); else if (d < 1.9) to(p.x * 2 - u.x, p.z * 2 - u.z); else if (p.ground) { o.jump = true; b.s = 1; } } else { o.jump = p.vy > .5; to(u.x + u.dir * (u.bx - u.ax) / u.time * .12, u.z + u.dir * (u.bz - u.az) / u.time * .12, 9); if (p.ground && b.t > .1) b.s = b.s === 1 && p.vy >= 0 ? 0 : 0; } break; }
    if (q.k === 'soar') { const w = q.w; if (b.s && p.ground && Math.abs(p.y - q.y) < .4) { next(); continue; } if (b.s === 0) { const ph = ((g.T / w.time + w.ph) % 1 + 1) % 1; if (w.time && !(ph < .12)) break; } else if (p.ground && b.t > .3 && p.y < q.y - 1) b.s = 0; const up = b.up === b.i || p.y > q.y + 1.1; if (up) b.up = b.i; if (b.s === 0) b.up = -1; leap(up ? q.x : q.cx, up ? q.z : q.cz, q.y, false, true); if (b.s >= 1 && p.vy < 1.4) o.glide = true; if (b.s >= 3) o.glide = true; break; }
    if (q.k === 'pad') { if (b.s === 0) { to(q.x, q.z); if (p.vy > 8) b.s = 1; } else { to(q.tx, q.tz); if (p.vy < 1 && b.s === 1 && p.y < q.y + 2) { o.jump = true; b.s = 2; } else if (b.s === 2) o.jump = p.vy > .5; if (p.vy < 0) o.glide = g.abl.includes('umbrella'); if (p.ground) { if (Math.abs(p.y - q.y) < .4) { next(); continue; } b.s = 0; } } break; }
    if (q.k === 'calm') { next(); continue; }
    if (q.k === 'grab') { const c = q.c; if (g.hold === c) { b.mag = true; next(); continue; } const d = to(c.x, c.z); if (d < 2.6) { o.x *= .2; o.z *= .2; const f = Math.sin(p.face) * (c.x - p.x) + Math.cos(p.face) * (c.z - p.z); o.magnet = f > d * .9 && !g.prev.magnet; } break; }
    if (q.k === 'put') { const c = q.c; if (b.s === 0) { const tx = q.x - q.ux * 1.35, tz = q.z - q.uz * 1.35, far = Math.hypot(tx - p.x, tz - p.z); if (Math.abs((q.x - p.x) * q.uz - (q.z - p.z) * q.ux) > .6 && ((q.x - p.x) * q.ux + (q.z - p.z) * q.uz) < 3.2) to(tx - q.ux * 2, tz - q.uz * 2); else if (far > .18) to(tx, tz, 5); else { o.x = q.ux * .13; o.z = q.uz * .13; if (Math.hypot(c.x - q.x, c.z - q.z) < .3 || b.t > 6) { b.s = 1; b.w = 0; } } if (g.hold !== c) { b.i--; b.t = 0; b.mag = false; } } else { b.mag = false; o.magnet = false; b.w += DT; to(q.x - q.ux * 3, q.z - q.uz * 3); if (b.w > .5) { next(); continue; } } break; }
    if (q.k === 'boss') { if (g.boss.dead) { if (g.boss.dead > 3.2) { next(); continue; } break; } duel(g, o, to, b); break; }
    break;
  }
  return o;
}
function duel(g, o, to, b) {
  const p = g.p, s = g.boss, d = Math.hypot(p.x - s.x, p.z - s.z), up = (x, z) => to(x, z), ring = s.rings.some(r => d - r.r < 1.5 && d - r.r > -.2), fl = s.y; if (!s.on) { to(s.x, s.z); return; }
  const around = r => { const a = Math.atan2(p.x - s.x, p.z - s.z) + .25; to(s.x + Math.sin(a) * r, s.z + Math.cos(a) * r); };
  const jump = () => { o.jump = p.ground ? !g.prev.jump : p.vy > 0; };
  if (s.ph === 1) {
    if (g.hold) { o.magnet = true; const c = g.hold; b.h = (b.h || 0) + 1; to(s.x, s.z); o.x *= d < 6 ? .15 : 1; o.z *= d < 6 ? .15 : 1; if (b.h > 25 && d < 13 && s.hurt <= 0) { o.magnet = false; b.h = 0; } } else { b.h = 0; const c = g.L.crates.find(c => c.shell && !c.gone && !c.fly); if (c) { const e = to(c.x, c.z); if (e < 3.4) { o.x *= .2; o.z *= .2; const f = Math.sin(p.face) * (c.x - p.x) + Math.cos(p.face) * (c.z - p.z); o.magnet = f > e * .85 && !g.prev.magnet; } const q = Math.hypot(c.x - s.x, c.z - s.z); if (d < 4) around(6); } else around(9); } if (ring || !p.ground) jump();
  } else if (s.ph === 2) {
    const W = g.L.winds.filter(w => w.boss).sort((a, c) => Math.hypot((a.x0 + a.x1) / 2 - p.x, (a.z0 + a.z1) / 2 - p.z) - Math.hypot((c.x0 + c.x1) / 2 - p.x, (c.z0 + c.z1) / 2 - p.z))[0], wx = (W.x0 + W.x1) / 2, wz = (W.z0 + W.z1) / 2;
    if (p.ground) b.sky = false; if (p.y > fl + 7.5) b.sky = true; if (b.sky) { const e = to(s.x, s.z); o.glide = e > .7; } else { const e = to(wx, wz); if (e < 1.2 || !p.ground) { jump(); o.glide = p.vy < 1.4; } else if (d < 4.5) around(6); } if (ring && p.ground) jump();
  } else {
    const back = g.freezeT <= 0; if (!back) { to(s.x, s.z); } else { const ready = g.cool <= 0 && s.hurt <= 0; if (d > 12.4) to(s.x, s.z); else { const a = Math.atan2(p.x - s.x, p.z - s.z); to(s.x + Math.sin(a) * 12.7, s.z + Math.cos(a) * 12.7); } if (ready && p.ground && d > 11.3) o.freeze = !g.prev.freeze; }
  }
}
