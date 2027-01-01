// Матрицы и построение моделей. Вершина: место 3, нормаль 3, цвет 3, материал 1.
export const mul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
export const persp = (f, a, n, z) => { const t = 1 / Math.tan(f / 2); return new Float32Array([t / a, 0, 0, 0, 0, t, 0, 0, 0, 0, (z + n) / (n - z), -1, 0, 0, 2 * z * n / (n - z), 0]); };
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], norm = a => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
export const look = (e, t, up = [0, 1, 0]) => { const z = norm(sub(e, t)), x = norm(cross(up, z)), y = cross(z, x); return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, e), -dot(y, e), -dot(z, e), 1]); };
export const ID = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
export const pose = (p, rx = 0, ry = 0, rz = 0) => { const m = (a, i, j) => { const o = ID.slice(), c = Math.cos(a), s = Math.sin(a); o[i * 5] = c; o[j * 5] = c; o[i * 4 + j] = s; o[j * 4 + i] = -s; return o; }, t = ID.slice(); t.set(p, 12); return mul(t, mul(m(ry, 2, 0), mul(m(rx, 1, 2), m(rz, 0, 1)))); };
export const inv = m => { const a = [...m], o = [...ID]; for (let i = 0; i < 4; i++) { let p = i; for (let r = i; r < 4; r++) if (Math.abs(a[i * 4 + r]) > Math.abs(a[i * 4 + p])) p = r; for (let c = 0; c < 4; c++) { [a[c * 4 + i], a[c * 4 + p]] = [a[c * 4 + p], a[c * 4 + i]]; [o[c * 4 + i], o[c * 4 + p]] = [o[c * 4 + p], o[c * 4 + i]]; } const d = a[i * 5]; for (let c = 0; c < 4; c++) { a[c * 4 + i] /= d; o[c * 4 + i] /= d; } for (let r = 0; r < 4; r++) if (r !== i) { const f = a[i * 4 + r]; for (let c = 0; c < 4; c++) { a[c * 4 + r] -= f * a[c * 4 + i]; o[c * 4 + r] -= f * o[c * 4 + i]; } } } return new Float32Array(o); };
export const apply = (m, p) => { const w = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15]; return [(m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12]) / w, (m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13]) / w, (m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]) / w, w]; };
export const rng = s => () => (s = (s * 16807 + 11) % 2147483647) / 2147483647;

export class Mesh {
  constructor() { this.v = []; }
  vert(p, n, c, m) { this.v.push(...p, ...n, ...c, m); }
  quad(a, b, c, d, n, col, m) { for (const [p, q] of [[a, 0], [b, 1], [c, 2], [a, 0], [c, 2], [d, 3]]) this.vert(p, Array.isArray(n[0]) ? n[q] : n, col, m); return this; }
  // коробка со скруглёнными краями, чтобы на рёбрах были блики
  box(x0, y0, z0, x1, y1, z1, col, m = 0, r = .006) {
    const C = [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], H = [(x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2]; r = Math.min(r, ...H.map(h => h * .9));
    const P = q => { const i = q.map((v, k) => Math.max(-(H[k] - r), Math.min(H[k] - r, v))), n = norm(sub(q, i)); return [i.map((v, k) => C[k] + v + n[k] * r), n]; };
    for (let ax = 0; ax < 3; ax++) for (const s of [-1, 1]) { const u = (ax + 1) % 3, w = (ax + 2) % 3, g = h => [-h, -h + r, h - r, h], U = g(H[u]), W = g(H[w]), at = (i, j) => { const q = []; q[ax] = s * H[ax]; q[u] = U[i]; q[w] = W[j]; return P(q); };
      for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) { const k = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]; this.quad(...k.map(x => x[0]), k.map(x => x[1]), col, m); } } return this;
  }
  // тело вращения вокруг оси y: профиль [[радиус, высота], …]
  lathe(pr, o, col, m = 0, n = 40, f = p => p) {
    for (let k = 0; k < pr.length - 1; k++) { const [r0, y0] = pr[k], [r1, y1] = pr[k + 1], nr = y1 - y0, ny = r0 - r1, l = Math.hypot(nr, ny) || 1, N = a => [Math.cos(a) * nr / l, ny / l, Math.sin(a) * nr / l], V = (r, y, a) => [o[0] + Math.cos(a) * r, o[1] + y, o[2] + Math.sin(a) * r];
      for (let i = 0; i < n; i++) { const a = i / n * 2 * Math.PI, b = (i + 1) / n * 2 * Math.PI; this.quad(f(V(r0, y0, a)), f(V(r0, y0, b)), f(V(r1, y1, b)), f(V(r1, y1, a)), [N(a), N(b), N(b), N(a)].map(q => f(q, true)), col, m); } } return this;
  }
  tube(pts, r, col, m = 0, n = 14) {
    let up = [0, 0, 1]; const R = pts.map((p, i) => { const t = norm(sub(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)])); if (Math.abs(dot(t, up)) > .95) up = [1, 0, 0]; const a = norm(cross(up, t)), b = cross(t, a); up = cross(t, a).map(v => v); return Array.from({ length: n + 1 }, (_, k) => { const w = k / n * 2 * Math.PI, d = a.map((v, j) => v * Math.cos(w) + b[j] * Math.sin(w)); return [p.map((v, j) => v + d[j] * r), d]; }); });
    for (let i = 0; i < R.length - 1; i++) for (let k = 0; k < n; k++) { const q = [R[i][k], R[i][k + 1], R[i + 1][k + 1], R[i + 1][k]]; this.quad(...q.map(x => x[0]), q.map(x => x[1]), col, m); } return this;
  }
}
// ---- добавки для игры: простая коробка, шестерня, шар, лист
Object.assign(Mesh.prototype, {
  cube(x0, y0, z0, x1, y1, z1, c, m = 0) { const P = [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]; for (const [a, b, d, e, n] of [[1, 0, 3, 2, [0, 0, -1]], [4, 5, 6, 7, [0, 0, 1]], [0, 4, 7, 3, [-1, 0, 0]], [5, 1, 2, 6, [1, 0, 0]], [3, 7, 6, 2, [0, 1, 0]], [0, 1, 5, 4, [0, -1, 0]]]) this.quad(P[a], P[b], P[d], P[e], n, c, m); return this; },
  ball(o, r, c, m = 0, n = 18, sy = 1) { const p = []; for (let i = 0; i <= n / 2; i++) { const a = -Math.PI / 2 + i / (n / 2) * Math.PI; p.push([Math.cos(a) * r, Math.sin(a) * r * sy]); } return this.lathe(p, o, c, m, n); },
  // шестерня в плоскости xz: зубья, обод, спицы
  gear(o, r, h, teeth, c, m = 3, hub = .22, spokes = 6) { const q = [], n = teeth * 4; for (let i = 0; i < n; i++) { const a = (i + .5) / n * 2 * Math.PI, k = i % 4, R = k === 0 || k === 1 ? r : r * (1 - 1.9 / teeth); q.push([Math.cos(a) * R, Math.sin(a) * R]); } const [x, y, z] = o, ri = r * (1 - 1.9 / teeth) * .76;
    for (let i = 0; i < n; i++) { const a = q[i], b = q[(i + 1) % n], nn = norm([b[1] - a[1], 0, a[0] - b[0]]), ia = (i + .5) / n * 2 * Math.PI, ib = (i + 1.5) / n * 2 * Math.PI, A = [Math.cos(ia) * ri, Math.sin(ia) * ri], B = [Math.cos(ib) * ri, Math.sin(ib) * ri], P = (v, t) => [x + v[0], y + t, z + v[1]]; this.quad(P(a, 0), P(b, 0), P(b, h), P(a, h), nn, c, m); this.quad(P(A, h), P(a, h), P(b, h), P(B, h), [0, 1, 0], c, m); this.quad(P(A, 0), P(a, 0), P(b, 0), P(B, 0), [0, -1, 0], c, m); this.quad(P(A, 0), P(B, 0), P(B, h), P(A, h), [-A[0] / ri, 0, -A[1] / ri], c, m); }
    for (let i = 0; i < spokes; i++) { const a = i / spokes * 2 * Math.PI, u = [Math.cos(a), Math.sin(a)], w = r * .07, P = (t, s, e) => [x + u[0] * t - u[1] * s, y + e, z + u[1] * t + u[0] * s], r0 = r * hub * .8, e0 = h * .2, e1 = h * .8; this.quad(P(r0, -w, e1), P(ri, -w, e1), P(ri, w, e1), P(r0, w, e1), [0, 1, 0], c, m); this.quad(P(r0, -w, e0), P(ri, -w, e0), P(ri, w, e0), P(r0, w, e0), [0, -1, 0], c, m); this.quad(P(r0, -w, e0), P(ri, -w, e0), P(ri, -w, e1), P(r0, -w, e1), [u[1], 0, -u[0]], c, m); this.quad(P(r0, w, e0), P(ri, w, e0), P(ri, w, e1), P(r0, w, e1), [-u[1], 0, u[0]], c, m); }
    return this.lathe([[0, 0], [r * hub, 0], [r * hub, h], [r * hub * .8, h * 1.15], [0, h * 1.15]], o, c, m, 20); },
  // лист: изогнутая лента, сужается к концу
  leaf(o, a, len, w, up, c, m = 4, n = 5) { let P = []; for (let i = 0; i <= n; i++) { const t = i / n, x = Math.cos(a) * len * t, z = Math.sin(a) * len * t, y = up * Math.sin(t * 2.2) - t * t * len * .45, k = w * Math.sin(Math.min(1, t * 1.25 + .12) * Math.PI) * .5 + .005; P.push([[o[0] + x - Math.sin(a) * k, o[1] + y, o[2] + z + Math.cos(a) * k], [o[0] + x, o[1] + y - k * .35, o[2] + z], [o[0] + x + Math.sin(a) * k, o[1] + y, o[2] + z - Math.cos(a) * k]]); } for (let i = 0; i < n; i++) for (const j of [0, 1]) { const A = P[i][j], B = P[i + 1][j], C = P[i + 1][j + 1], E = P[i][j + 1]; let N = norm(cross(sub(B, A), sub(E, A))); if (N[1] < 0) N = N.map(v => -v); this.quad(A, B, C, E, N, c, m); } return this; }
});
