// Small dense linear algebra for the browser engines: symmetric eigensolvers, least squares, Kabsch superposition.
// Pure functions over Float64Array / plain arrays, no DOM, so node tests can import them.
//
// symEig: Householder tridiagonalisation + implicit QL (the JAMA tred2/tql2 pair, public domain), giving every
// eigenpair of a dense symmetric matrix in ascending order. Used for the reduced elastic network (<= ~1500 dims).

// a: Float64Array n*n row-major symmetric (overwritten). Returns { values: Float64Array(n), vectors: Float64Array(n*n) }
// with vectors stored column-major by eigenpair: vector k is vectors[k*n .. k*n+n).
export function symEig(a, n) {
  const V = new Float64Array(n * n);
  V.set(a);
  const d = new Float64Array(n), e = new Float64Array(n);
  // Both stages work on the transpose of JAMA's layout (the input is symmetric, so tred2 starts from the same
  // numbers): the inner loops then sweep contiguous rows, several times faster than striding down columns, and
  // row k of the result is eigenvector k.
  tred2(V, d, e, n);
  tql2(V, d, e, n);
  return { values: d, vectors: V };
}

function tred2(V, d, e, n) {
  for (let j = 0; j < n; j++) d[j] = V[j * n + (n - 1)];
  for (let i = n - 1; i > 0; i--) {
    let scale = 0, h = 0;
    for (let k = 0; k < i; k++) scale += Math.abs(d[k]);
    if (scale === 0) {
      e[i] = d[i - 1];
      for (let j = 0; j < i; j++) { d[j] = V[j * n + (i - 1)]; V[j * n + i] = 0; V[i * n + j] = 0; }
    } else {
      for (let k = 0; k < i; k++) { d[k] /= scale; h += d[k] * d[k]; }
      let f = d[i - 1], g = Math.sqrt(h);
      if (f > 0) g = -g;
      e[i] = scale * g; h -= f * g; d[i - 1] = f - g;
      for (let j = 0; j < i; j++) e[j] = 0;
      for (let j = 0; j < i; j++) {
        f = d[j]; V[i * n + j] = f; g = e[j] + V[j * n + j] * f;
        for (let k = j + 1; k <= i - 1; k++) { g += V[j * n + k] * d[k]; e[k] += V[j * n + k] * f; }
        e[j] = g;
      }
      f = 0;
      for (let j = 0; j < i; j++) { e[j] /= h; f += e[j] * d[j]; }
      const hh = f / (h + h);
      for (let j = 0; j < i; j++) e[j] -= hh * d[j];
      for (let j = 0; j < i; j++) {
        f = d[j]; g = e[j];
        for (let k = j; k <= i - 1; k++) V[j * n + k] -= (f * e[k] + g * d[k]);
        d[j] = V[j * n + (i - 1)]; V[j * n + i] = 0;
      }
    }
    d[i] = h;
  }
  for (let i = 0; i < n - 1; i++) {
    V[i * n + (n - 1)] = V[i * n + i]; V[i * n + i] = 1;
    const h = d[i + 1];
    if (h !== 0) {
      for (let k = 0; k <= i; k++) d[k] = V[(i + 1) * n + k] / h;
      for (let j = 0; j <= i; j++) {
        let g = 0;
        for (let k = 0; k <= i; k++) g += V[(i + 1) * n + k] * V[j * n + k];
        for (let k = 0; k <= i; k++) V[j * n + k] -= g * d[k];
      }
    }
    for (let k = 0; k <= i; k++) V[(i + 1) * n + k] = 0;
  }
  for (let j = 0; j < n; j++) { d[j] = V[j * n + (n - 1)]; V[j * n + (n - 1)] = 0; }
  V[(n - 1) * n + (n - 1)] = 1; e[0] = 0;
}

function tql2(W, d, e, n) {
  for (let i = 1; i < n; i++) e[i - 1] = e[i];
  e[n - 1] = 0;
  let f = 0, tst1 = 0;
  const eps = 2 ** -52;
  for (let l = 0; l < n; l++) {
    tst1 = Math.max(tst1, Math.abs(d[l]) + Math.abs(e[l]));
    let m = l;
    while (m < n) { if (Math.abs(e[m]) <= eps * tst1) break; m++; }
    if (m > l) {
      do {
        let g = d[l], p = (d[l + 1] - g) / (2 * e[l]), r = Math.hypot(p, 1);
        if (p < 0) r = -r;
        d[l] = e[l] / (p + r); d[l + 1] = e[l] * (p + r);
        const dl1 = d[l + 1]; let h = g - d[l];
        for (let i = l + 2; i < n; i++) d[i] -= h;
        f += h;
        p = d[m];
        let c = 1, c2 = c, c3 = c, el1 = e[l + 1], s = 0, s2 = 0;
        for (let i = m - 1; i >= l; i--) {
          c3 = c2; c2 = c; s2 = s;
          g = c * e[i]; h = c * p; r = Math.hypot(p, e[i]);
          e[i + 1] = s * r; s = e[i] / r; c = p / r;
          p = c * d[i] - s * g; d[i + 1] = h + s * (c * g + s * d[i]);
          const r0 = i * n, r1 = r0 + n;
          for (let k = 0; k < n; k++) {
            h = W[r1 + k];
            W[r1 + k] = s * W[r0 + k] + c * h;
            W[r0 + k] = c * W[r0 + k] - s * h;
          }
        }
        p = -s * s2 * c3 * el1 * e[l] / dl1; e[l] = s * p; d[l] = c * p;
      } while (Math.abs(e[l]) > eps * tst1);
    }
    d[l] += f; e[l] = 0;
  }
  // sort ascending
  for (let i = 0; i < n - 1; i++) {
    let k = i, p = d[i];
    for (let j = i + 1; j < n; j++) if (d[j] < p) { k = j; p = d[j]; }
    if (k !== i) {
      d[k] = d[i]; d[i] = p;
      for (let j = 0; j < n; j++) { const t = W[i * n + j]; W[i * n + j] = W[k * n + j]; W[k * n + j] = t; }
    }
  }
}

// Jacobi eigen-decomposition of a small symmetric matrix (array of arrays). Returns { values, vectors (columns) }.
export function jacobi(A) {
  const n = A.length, a = A.map(r => r.slice()), v = A.map((_, i) => A.map((__, j) => (i === j ? 1 : 0)));
  for (let sweep = 0; sweep < 100; sweep++) {
    let off = 0;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) off += a[p][q] ** 2;
    if (off < 1e-30) break;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) {
      if (Math.abs(a[p][q]) < 1e-300) continue;
      const th = (a[q][q] - a[p][p]) / (2 * a[p][q]);
      const t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1));
      const c = 1 / Math.sqrt(t * t + 1), s = t * c;
      for (let k = 0; k < n; k++) {
        const akp = a[k][p], akq = a[k][q];
        a[k][p] = c * akp - s * akq; a[k][q] = s * akp + c * akq;
      }
      for (let k = 0; k < n; k++) {
        const apk = a[p][k], aqk = a[q][k];
        a[p][k] = c * apk - s * aqk; a[q][k] = s * apk + c * aqk;
      }
      for (let k = 0; k < n; k++) {
        const vkp = v[k][p], vkq = v[k][q];
        v[k][p] = c * vkp - s * vkq; v[k][q] = s * vkp + c * vkq;
      }
    }
  }
  return { values: a.map((r, i) => r[i]), vectors: v };
}

// Least squares min |Ax - b| for a tall m x k matrix (array of rows) by Householder QR.
export function lstsq(A, b) {
  const m = A.length, k = A[0].length, R = A.map(r => r.slice()), y = b.slice();
  for (let j = 0; j < k; j++) {
    let norm = 0;
    for (let i = j; i < m; i++) norm += R[i][j] ** 2;
    norm = Math.sqrt(norm);
    if (norm === 0) continue;
    const alpha = R[j][j] > 0 ? -norm : norm;
    const v = new Float64Array(m);
    for (let i = j; i < m; i++) v[i] = R[i][j];
    v[j] -= alpha;
    let vv = 0;
    for (let i = j; i < m; i++) vv += v[i] * v[i];
    if (vv === 0) continue;
    for (let c = j; c < k; c++) {
      let s = 0;
      for (let i = j; i < m; i++) s += v[i] * R[i][c];
      s = 2 * s / vv;
      for (let i = j; i < m; i++) R[i][c] -= s * v[i];
    }
    let s = 0;
    for (let i = j; i < m; i++) s += v[i] * y[i];
    s = 2 * s / vv;
    for (let i = j; i < m; i++) y[i] -= s * v[i];
  }
  const x = new Array(k).fill(0);
  for (let j = k - 1; j >= 0; j--) {
    let s = y[j];
    for (let c = j + 1; c < k; c++) s -= R[j][c] * x[c];
    x[j] = s / R[j][j];
  }
  return x;
}

// Kabsch via Horn's quaternion: optimal proper rotation mapping mobile onto target (arrays of [x,y,z]).
// Returns { rot (3x3, applies as x @ rot.T), ct, cm, q } matching piezo1.structure.superpose.kabsch.
export function kabsch(mobile, target) {
  const n = mobile.length, cm = [0, 0, 0], ct = [0, 0, 0];
  for (let i = 0; i < n; i++) for (let a = 0; a < 3; a++) { cm[a] += mobile[i][a] / n; ct[a] += target[i][a] / n; }
  const S = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  for (let i = 0; i < n; i++) for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++)
    S[a][b] += (mobile[i][a] - cm[a]) * (target[i][b] - ct[b]);
  const [[xx, xy, xz], [yx, yy, yz], [zx, zy, zz]] = S;
  const N = [[xx + yy + zz, yz - zy, zx - xz, xy - yx], [yz - zy, xx - yy - zz, xy + yx, zx + xz],
    [zx - xz, xy + yx, -xx + yy - zz, yz + zy], [xy - yx, zx + xz, yz + zy, -xx - yy + zz]];
  const { values, vectors } = jacobi(N);
  let best = 0;
  for (let i = 1; i < 4; i++) if (values[i] > values[best]) best = i;
  let q = [0, 1, 2, 3].map(i => vectors[i][best]);
  if (q[0] < 0) q = q.map(x => -x);
  const [w, x, y, z] = q;
  const rot = [[w * w + x * x - y * y - z * z, 2 * (x * y - w * z), 2 * (x * z + w * y)],
    [2 * (x * y + w * z), w * w - x * x + y * y - z * z, 2 * (y * z - w * x)],
    [2 * (x * z - w * y), 2 * (y * z + w * x), w * w - x * x - y * y + z * z]];
  return { rot, ct, cm, q };
}

export function applyFit(points, { rot, ct, cm }) {
  return points.map(p => {
    const d = [p[0] - cm[0], p[1] - cm[1], p[2] - cm[2]];
    return [0, 1, 2].map(a => rot[a][0] * d[0] + rot[a][1] * d[1] + rot[a][2] * d[2] + ct[a]);
  });
}

export function rmsd(a, b) {
  let s = 0;
  for (let i = 0; i < a.length; i++) s += (a[i][0] - b[i][0]) ** 2 + (a[i][1] - b[i][1]) ** 2 + (a[i][2] - b[i][2]) ** 2;
  return Math.sqrt(s / a.length);
}

// Rodrigues rotation matrix, as piezo1.structure.superpose.rotation_matrix.
export function rotationMatrix(axis, angle) {
  const L = Math.hypot(...axis), [x, y, z] = axis.map(v => v / L), c = Math.cos(angle), s = Math.sin(angle), C = 1 - c;
  return [[x * x * C + c, x * y * C - z * s, x * z * C + y * s],
    [y * x * C + z * s, y * y * C + c, y * z * C - x * s],
    [z * x * C - y * s, z * y * C + x * s, z * z * C + c]];
}

// Three-fold axis from three equivalent chains (piezo1.structure.superpose.detect_c3_axis). The axis is the
// rotation axis of the best fit of chain 0 onto chain 1, signed so the rotation about it is positive (q0 >= 0).
export function detectC3Axis(chains) {
  const n = Math.min(...chains.map(c => c.length));
  const a = chains[0].slice(0, n), b = chains[1].slice(0, n);
  const fit = kabsch(a, b);
  const err = rmsd(applyFit(a, fit), b);
  const [w, x, y, z] = fit.q, sv = Math.hypot(x, y, z);
  const direction = sv > 0 ? [x / sv, y / sv, z / sv] : [0, 0, 1];
  const angle = 2 * Math.atan2(sv, w) * 180 / Math.PI;
  const point = [0, 0, 0];
  for (const c of chains) {
    const m = [0, 0, 0];
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) m[k] += c[i][k] / n;
    for (let k = 0; k < 3; k++) point[k] += m[k] / chains.length;
  }
  return { point, direction, rmsd: err, angleDeg: angle };
}

// numpy.quantile with the default linear interpolation.
export function quantile(values, q) {
  const s = Float64Array.from(values).sort(), pos = (s.length - 1) * q, lo = Math.floor(pos), hi = Math.ceil(pos);
  return s[lo] + (s[hi] - s[lo]) * (pos - lo);
}
