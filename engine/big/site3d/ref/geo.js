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
