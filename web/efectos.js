"use strict"
// Textos, efectos de foto y marcos: canvas a 640 x 480, lo mismo que se emite. Los mandos van de 0 a 100 (o de -100 a 100).
const W = 640, H = 480
const nuevo = (w, h) => { const c = document.createElement("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c }
const copia = c => { const d = nuevo(c.width, c.height); d.getContext("2d", { willReadFrequently: true }).drawImage(c, 0, 0); return d }
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16))
const oscuro = (h, k) => "#" + rgb(h).map(v => Math.round(v * k).toString(16).padStart(2, "0")).join("")
const alfa = (h, a) => `rgba(${rgb(h)},${a})`

// ---------- colores
const LISOS = ["#ffffff", "#ffe600", "#ff9a3c", "#ff5a4d", "#ff4fa8", "#8d5bff", "#4fd8ff", "#46cf86", "#10181c"]
const GRAD = [["#fff27a", "#ff9a3c", "#ff3d77"], ["#45f0ff", "#8d5bff", "#ff4fa8"], ["#f8fdff", "#9fc3da@42", "#25425c@50", "#dcebf5@56", "#ffffff"], ["#ffffff", "#c5f1ff", "#56b8f0"], ["#d8ff5a", "#0fd6a0", "#0a6e7a"],
  ["#ffd6f2", "#ff6fc4"], ["#fff6cf", "#e2a72e@40", "#8a560c@52", "#ffe9a0@62", "#c98a1b"], ["#ffef9a", "#ff7a1a", "#b3120a"], ["#ff4d4d", "#ffb020", "#ffee55", "#46cf86", "#4fa8ff", "#a55bff"]]
const PROPIO = GRAD.length, coloresDe = k => k.g === PROPIO ? [k.c, k.c2] : GRAD[k.g] || GRAD[0], horizontal = g => g === 8
const FONDOS = [["#1b1147", "#6b2a8f", "#ff7a59"], ["#021b2e", "#0b5c7a", "#5fd6c8"], ["#0b1026", "#2b2f77", "#8d5bff"], ["#3a0a1c", "#c2304a", "#ffb35c"], ["#06281c", "#138a5a", "#d8f279"], ["#101820", "#2f4858", "#8fb3c2"], ["#ffcf4a", "#ff8a3c", "#e8425a"], ["#bdeaff", "#7ab8ff", "#5a6bff"]]
const TINTAS = [["#1b1147", "#d6336c", "#ffe9b0"], ["#3b1fa8", "#0fd6a0", "#1e5bff"], ["#032b43", "#3f88c5", "#ffba08"], ["#052e16", "#4ade80", "#fef08a"], ["#2b0a3d", "#ff4fa8", "#45f0ff"], ["#0a0a0a", "#8a8a8a", "#ffffff"], ["#06242e", "#1f7a83", "#ffb27a"], ["#3d0c02", "#e2571e", "#ffe08a"]]
const css = (cs, h) => `linear-gradient(${h ? 90 : 180}deg,${cs.map(c => c.replace("@", " ") + (c.includes("@") ? "%" : "")).join(",")})`
function degrada(g, cs, x0, y0, x1, y1) { const q = g.createLinearGradient(x0, y0, x1, y1); cs.forEach((c, i) => { const [h, p] = c.split("@"); q.addColorStop(p ? p / 100 : i / (cs.length - 1), h) }); return q }

// ---------- textos
const _med = nuevo(8, 8).getContext("2d")
const FUENTES = ["Bahnschrift", "Segoe UI", "Segoe UI Black", "Arial", "Arial Narrow", "Arial Black", "Impact", "Franklin Gothic Medium", "Trebuchet MS", "Verdana", "Candara", "Georgia", "Constantia", "Palatino Linotype", "Times New Roman", "Consolas", "Courier New", "Comic Sans MS", "Gabriola", "Segoe Script", "Segoe Print", "Ink Free"]
  .filter(f => { const m = b => { _med.font = `40px ${b}`; return _med.measureText("mWQ3gl").width }; return ["monospace", "serif"].some(b => m(`"${f}",${b}`) !== m(b)) || f === "Courier New" || f === "Times New Roman" })
const eje = k => k.f !== "Bahnschrift" ? ["normal", 100] : k.an <= 81 ? ["condensed", 75] : k.an <= 93 ? ["semi-condensed", 87.5] : ["normal", 100]
const pluma = (g, k) => { g.font = `${k.it ? "italic " : ""}${k.w} ${k.tam}px "${k.f}", "Segoe UI", sans-serif`; g.fontStretch = eje(k)[0]; g.letterSpacing = k.sp / 100 * k.tam + "px"; g.textAlign = "center"; g.textBaseline = "alphabetic"; g.lineJoin = "round" }
// Un texto es una cadena o { t, st }: st lleva, por letra, null o lo que tiene distinto de la capa (letra, peso, ancho, espacio, color; z: tamano respecto a la capa).
function mide(k, x) {                                                          // tamano sin girar, y donde va cada linea y cada trozo del mismo estilo
  const t = x.t ?? x, st = x.st, sx = k.an / eje(k)[1], L = []; let n = 0
  for (const s of t.split("\n")) {
    const l = { v: [], an: 0, al: 0, ba: 0, T: 0 }; L.push(l)
    for (let i = 0, j; i < s.length || !i && L.length === 1 && !t.includes("\n"); i = j) {
      const q = st?.[n + i] || null; j = i + 1; while (j < s.length && (st?.[n + j] || null) === q) j++; if (!q) while (j < s.length && !st?.[n + j]) j++
      const kr = q ? { ...k, ...q, tam: k.tam * (q.z || 1) } : k; pluma(_med, kr); const m = _med.measureText(s.slice(i, j)), e = q ? kr.an / eje(kr)[1] / sx : 1
      l.v.push({ s: s.slice(i, j), i: n + i, k: kr, e, x: l.an, an: m.width * e }); l.an += m.width * e; l.al = Math.max(l.al, m.actualBoundingBoxAscent); l.ba = Math.max(l.ba, m.actualBoundingBoxDescent); l.T = Math.max(l.T, kr.tam)
    }
    l.T ||= k.tam; n += s.length + 1
  }
  if (L.length > 1) for (const l of L) l.al = Math.max(l.al, .5 * l.T)
  const an = Math.max(...L.map(l => l.an)); let y = 0; L.forEach((l, i) => { if (i) y += 1.08 * l.T; l.y = y })
  const h0 = L[0].al + y + L.at(-1).ba; let w = an, h = h0, R = 0, baja = 0
  for (const l of L) { l.y += L[0].al - h0 / 2; l.x = k.al === "left" ? -an / 2 : k.al === "right" ? an / 2 - l.an : -l.an / 2; for (const r of l.v) r.x += l.x + r.an / 2 }          // r.x: el centro del trozo
  if (k.arco && an) { const a = Math.abs(k.arco) * Math.PI / 180; R = an / (k.arco * Math.PI / 180); const s = Math.abs(R) * (1 - Math.cos(a / 2)); w = a < Math.PI ? 2 * Math.abs(R) * Math.sin(a / 2) + h * Math.sin(a / 2) : 2 * Math.abs(R) + h; h += s; baja = -Math.sign(R) * s / 2 }
  return { L, an, sx, R, baja, w: w * sx, h, varios: L.some(l => l.v.some(r => r.k !== k)) }
}
function sitios(k, x) {                                                        // cada letra: i, su centro, su giro y su tamano, sin girar la capa
  const m = mide(k, x), v = []
  for (const l of m.L) for (const r of l.v) { let a = r.x - r.an / 2, i = r.i; pluma(_med, r.k); for (const c of r.s) { const an = _med.measureText(c).width * r.e, q = a + an / 2, b = m.R ? q / m.R : 0; v.push({ i, an: an * m.sx, al: l.al, ba: l.ba, b, x: (m.R ? m.R * Math.sin(b) - l.y * Math.sin(b) : q) * m.sx, y: m.R ? m.baja + m.R - m.R * Math.cos(b) + l.y * Math.cos(b) : l.y }); a += an; i += c.length } }
  return v
}
const _hechos = new Map()
function capaTexto(k, t) {                                                     // el texto ya pintado, centrado en su propio canvas
  const llave = JSON.stringify([{ ...k, x: 0, y: 0 }, t.t ?? t, t.st]), y = _hechos.get(llave); if (y) return y
  const m = mide(k, t), T = k.tam, on = n => k[n][0] ? k[n][1] / 100 : 0
  const borde = on("borde") * .2 * T, vol = on("vol") * .45 * T, glow = on("glow") * .4 * T, som = on("sombra"), L = on("brillo") * .04 * T, px = on("placa") * T, py = px * .56
  const mg = borde + vol + glow * 2.6 + som * .35 * T + 6, w = m.w / 2 + Math.max(mg, px + 3), h = m.h / 2 + Math.max(mg, py + 3) + T * .15, a = k.rot * Math.PI / 180, co = Math.abs(Math.cos(a)), se = Math.abs(Math.sin(a))
  const cw = Math.min(2200, Math.ceil(w * co + h * se) * 2), ch = Math.min(2200, Math.ceil(w * se + h * co) * 2), sal = nuevo(cw, ch), ctx = sal.getContext("2d")
  const letras = (g, dx = 0, dy = 0, raya, solo) => {
    const op = (s, x, y, e) => { if (e !== 1) { g.save(); g.translate(x, y); g.scale(e, 1); x = y = 0 } raya ? g.strokeText(s, x, y) : g.fillText(s, x, y); if (e !== 1) g.restore() }
    for (const l of m.L) for (const r of l.v) {
      if (solo && !solo(r, l)) continue; if (m.varios) pluma(g, r.k)
      if (!m.R) { op(r.s, dx + r.x, dy + l.y, r.e); continue }
      let x = r.x - r.an / 2; for (const c of r.s) { const lw = _ancho(r.k, c) * r.e, b = (x + lw / 2) / m.R; g.save(); g.translate(dx + m.R * Math.sin(b), dy + m.baja + m.R - m.R * Math.cos(b)); g.rotate(b); op(c, 0, l.y, r.e); g.restore(); x += lw }
    }
  }
  const capa = f => { const c = nuevo(cw, ch), g = c.getContext("2d"); g.translate(cw / 2, ch / 2); g.rotate(a); g.scale(m.sx, 1); pluma(g, k); f(g); return c }
  const trozos = m.L.flatMap(l => l.v), nada = r => r.k.rel === "nada", lleno = r => !nada(r), hueco = k.op < 100 || trozos.some(nada), pinta = trozos.some(lleno), vacia = g => { if (hueco) { g.filter = "none"; g.globalCompositeOperation = "destination-out"; g.fillStyle = "#000"; letras(g, 0, 0, 0, k.op < 100 ? null : nada) } }
  const echa = (c, op = 1) => { ctx.globalAlpha = op; ctx.drawImage(c, 0, 0); ctx.globalAlpha = 1 }
  if (px) echa(capa(g => { g.fillStyle = k.placa[2]; g.beginPath(); g.roundRect(-m.w / m.sx / 2 - px, -m.h / 2 - py, m.w / m.sx + 2 * px, m.h + 2 * py, k.placa[3] / 100 * (m.h / 2 + py)); g.fill() }))
  if (som) echa(capa(g => { g.filter = `blur(${(.025 + som * .06) * T}px)`; g.fillStyle = g.strokeStyle = k.sombra[2]; g.lineWidth = borde; const d = som * .14 * T; if (pinta) letras(g, d * .7, d, 0, lleno); if (borde) letras(g, d * .7, d, 1); vacia(g) }), .5 + som * .4)
  if (glow) for (const [r, o] of [[1, .9], [.45, .9], [.18, .8]]) echa(capa(g => { g.filter = `blur(${glow * r}px)`; g.fillStyle = g.strokeStyle = k.glow[2]; g.lineWidth = glow * r * .35; letras(g); letras(g, 0, 0, 1); vacia(g) }), o)
  if (vol) echa(capa(g => { const o = oscuro(k.vol[2], .55); g.lineWidth = borde; for (let i = vol; i > 0; i -= Math.max(.5, vol / 60)) { g.fillStyle = g.strokeStyle = i > vol / 2 ? o : k.vol[2]; const d = i * .7071; if (borde) letras(g, d, d, 1); letras(g, d, d) } vacia(g) }))
  if (borde) echa(capa(g => { g.strokeStyle = k.borde[2]; g.lineWidth = borde; letras(g, 0, 0, 1); vacia(g) }))
  const tinta = r => JSON.stringify([r.k.rel, r.k.c, r.k.c2, r.k.g])                                              // cada linea y cada color, por su lado: asi el degradado empieza y acaba en su linea
  for (const l of m.L) for (const ll of new Set(l.v.filter(lleno).map(tinta))) {
    const solo = (r, q) => q === l && tinta(r) === ll, q = l.v.find(r => tinta(r) === ll).k
    echa(capa(g => {
      const ar = m.R ? -m.h / 2 : l.y - l.al, ab = m.R ? m.h / 2 : l.y + l.ba, me = (ar + ab) / 2, iz = l.x; g.fillStyle = q.rel === "solid" ? q.c : horizontal(q.g) ? degrada(g, coloresDe(q), iz, 0, iz + l.an, 0) : degrada(g, coloresDe(q), 0, ar, 0, ab); letras(g, 0, 0, 0, solo); g.globalCompositeOperation = "source-atop"
      if (q.rel === "rayas") { g.fillStyle = oscuro(k.borde[2], .9); for (let y = 0; y < ab - me; y += T * .085) g.fillRect(iz - T, me + y, l.an + 2 * T, T * .012 + y * .075) }
      if (L) for (const [d, c] of [[L, alfa(k.brillo[2], .85)], [-L, "rgba(0,0,0,.35)"]]) {
        const b = capa(q => { q.save(); q.resetTransform(); q.fillStyle = c; q.fillRect(0, 0, cw, ch); q.restore(); q.globalCompositeOperation = "destination-out"; q.fillStyle = "#000"; letras(q, d, d, 0, solo) }); g.save(); g.resetTransform(); g.drawImage(b, 0, 0); g.restore()
      }
    }), k.op / 100)
  }
  if (_hechos.size > 90) _hechos.delete(_hechos.keys().next().value)
  _hechos.set(llave, sal); return sal
}
const _ancho = (k, c) => { pluma(_med, k); return _med.measureText(c).width }
const ponTexto = (g, k, t) => { if (!(t.t ?? t).trim()) return; const c = capaTexto(k, t); g.drawImage(c, Math.round(k.x - c.width / 2), Math.round(k.y - c.height / 2)) }

const BASE = { f: "Bahnschrift", w: 700, an: 100, it: 0, sp: 0, rot: 0, arco: 0, rel: "solid", c: "#ffffff", c2: "#4fd8ff", g: 0, op: 100, borde: [0, 25, "#000000"], sombra: [0, 50, "#000000"], glow: [0, 50, "#ff2bd6"], vol: [0, 25, "#8e1c5c"], brillo: [0, 35, "#ffffff"], placa: [0, 50, "#ffd23c", 100] }
const ESTILOS = {
  "Sunset 3D": { an: 75, rel: "grad", g: 0, borde: [1, 25, "#3a0a3d"], vol: [1, 22, "#8e1c5c"], brillo: [1, 35, "#ffffff"], sombra: [1, 80, "#12001f"] },
  "Glass": { f: "Segoe UI Black", w: 900, op: 24, borde: [1, 12, "#ffffff"], sombra: [1, 35, "#0a2a4a"] },
  "Neon": { an: 75, w: 400, c: "#fdf3ff", glow: [1, 60, "#ff2bd6"] },
  "Chrome": { f: "Impact", w: 400, rel: "grad", g: 2, borde: [1, 25, "#0f2231"], brillo: [1, 30, "#ffffff"], sombra: [1, 55, "#000000"] },
  "Retro": { f: "Arial Black", w: 900, it: 1, rel: "rayas", g: 1, borde: [1, 35, "#17093a"], glow: [1, 22, "#ff4fa8"] },
  "Ice": { rel: "grad", g: 3, borde: [1, 22, "#0c4a86"], brillo: [1, 40, "#ffffff"], glow: [1, 38, "#7fdcff"] },
  "Outline": { an: 75, rel: "nada", borde: [1, 22, "#ffffff"], sombra: [1, 35, "#000000"] },
  "Script": { f: "Segoe Script", sombra: [1, 50, "#081c38"] },
  "Badge": { w: 600, c: "#1c1200", placa: [1, 50, "#ffb82e", 100] },
  "Comic": { f: "Impact", w: 400, c: "#ffe600", borde: [1, 50, "#000000"], vol: [1, 20, "#e0251b"] },
  "Gold": { f: "Georgia", rel: "grad", g: 6, borde: [1, 22, "#3d2503"], brillo: [1, 35, "#ffffff"], sombra: [1, 55, "#000000"] },
  "Candy": { f: "Arial Black", w: 900, rel: "grad", g: 5, borde: [1, 55, "#ffffff"], vol: [1, 16, "#b3247c"], brillo: [1, 50, "#ffffff"] },
  "Lava": { f: "Impact", w: 400, rel: "grad", g: 7, borde: [1, 25, "#2a0503"], glow: [1, 40, "#ff5a1a"] },
  "Laser": { an: 75, w: 300, c: "#eaffff", glow: [1, 50, "#1ef0ff"] },
  "Sticker": { f: "Segoe UI Black", w: 900, c: "#d6336c", borde: [1, 85, "#ffffff"], sombra: [1, 40, "#000000"] },
  "Long shadow": { vol: [1, 93, "#c2541d"] },
  "Rainbow": { f: "Segoe UI Black", w: 900, rel: "grad", g: 8, borde: [1, 30, "#ffffff"], sombra: [1, 45, "#000000"] },
  "Ghost": { op: 38, glow: [1, 25, "#ffffff"] },
  "Marker": { f: "Ink Free", c: "#161616", placa: [1, 45, "#ffe94d", 6] },
  "Elegant": { f: "Gabriola", w: 400, sombra: [1, 30, "#0a1a2a"] },
}
const estila = (n, x) => ({ ...structuredClone(BASE), ...structuredClone(ESTILOS[n]), est: n, ...x })

// ---------- fotos
const pixeles = (c, f) => { const g = c.getContext("2d", { willReadFrequently: true }), d = g.getImageData(0, 0, c.width, c.height); f(d.data, c.width, c.height); g.putImageData(d, 0, 0) }
const filtra = f => c => { const t = copia(c), g = c.getContext("2d"); g.save(); g.clearRect(0, 0, c.width, c.height); g.filter = f; g.drawImage(t, 0, 0); g.restore(); g.globalCompositeOperation = "destination-over"; g.drawImage(t, 0, 0); g.globalCompositeOperation = "source-over" }
const vela = (modo, f) => (c, cs) => { const g = c.getContext("2d"); g.save(); g.globalCompositeOperation = modo; g.fillStyle = typeof f === "string" ? f : f(g, c.width, c.height, cs); g.fillRect(0, 0, c.width, c.height); g.restore() }
const radial = (g, x, y, r0, r1, ps) => { const q = g.createRadialGradient(x, y, r0, x, y, r1); for (const [p, c] of ps) q.addColorStop(p, c); return q }
const vin = (o, c = "#000014") => vela("multiply", (g, w, h) => radial(g, w / 2, h / 2, h * .35, h * .85, [[0, "#ffffff"], [1, `rgb(${rgb(c).map(v => 255 - (255 - v) * o)})`]]))
const fuga = (o, c) => vela("screen", (g, w, h) => radial(g, w * .93, h * .12, 0, h * 1.05, [[0, alfa(c, o)], [.35, alfa(c, o * .45)], [1, alfa(c, 0)]]))
const duo = fijo => (c, cs) => { const p = (fijo || cs).map(rgb); pixeles(c, d => { for (let i = 0; i < d.length; i += 4) { let l = (d[i] * .3 + d[i + 1] * .59 + d[i + 2] * .11) / 255; l = Math.max(0, Math.min(1, (l - .08) / .72)) * (p.length - 1); const a = Math.min(p.length - 2, l | 0), f = l - a; for (let k = 0; k < 3; k++) d[i + k] = p[a][k] + (p[a + 1][k] - p[a][k]) * f } }) }
const simplifica = v => c => pixeles(c, (d, w, h) => {                         // alisa texturas y respeta los bordes
  const r = Math.max(1, Math.round(w / 200)), z = 2 / (900 + v * 66), D = []; for (let y = -r; y <= r; y += r) for (let x = -r; x <= r; x += r) if (x || y) D.push((y * w + x) * 4)
  for (let n = 0; n < 1 + v / 34; n++) {
    const s = d.slice(); for (let y = r; y < h - r; y++) for (let x = r; x < w - r; x++) {
      const i = (y * w + x) * 4, a = s[i], b = s[i + 1], e = s[i + 2]; let R = a, G = b, B = e, t = 1
      for (let k = 0; k < 8; k++) { const j = i + D[k], u = s[j], v = s[j + 1], q = s[j + 2], x = u - a, y = v - b, o = q - e, p = 1 / (1 + (x * x + y * y + o * o) * z); R += u * p; G += v * p; B += q * p; t += p }
      d[i] = R / t; d[i + 1] = G / t; d[i + 2] = B / t
    }
  }
})
const FOTOS = {
  "Original": [],
  "Golden hour": [filtra("contrast(1.08) saturate(1.5) sepia(.25)"), vela("soft-light", (g, w, h) => degrada(g, ["#ff9a2e", "#ff9e6a@55", "#5a3cb0"], w, 0, 0, h)), vela("multiply", (g, w, h) => degrada(g, ["#ffd08a", "#ffc9b0@60", "#c9b4ee"], w, 0, 0, h)), fuga(.9, "#ff9648"), vin(.35)],
  "Aurora": [filtra("brightness(.62) contrast(1.15)"), vela("overlay", (g, w, h, cs) => degrada(g, cs, 0, 0, w, h)), vin(.5)],
  "Duotone": [duo()], "Film": [filtra("contrast(1.25) saturate(.7) sepia(.35)"), vin(.6)], "Noir": [filtra("grayscale(1) contrast(1.7)"), vin(.75)],
  "Poster": [c => filtra(`blur(${c.width / 400}px) contrast(1.5) saturate(1.8)`)(c), c => pixeles(c, d => { for (let i = 0; i < d.length; i++) if (i % 4 !== 3) d[i] = Math.round(d[i] / 51) * 51 })],
  "Glitch": [c => { const o = c.getContext("2d").getImageData(0, 0, c.width, c.height).data; pixeles(c, (d, w, h) => { const k = Math.round(w * .014); for (let y = 0; y < h; y++) { const s = (y / h * 40 | 0) % 9 === 3 ? k * 2 : 0, p = x => (y * w + Math.max(0, Math.min(w - 1, x))) * 4; for (let x = 0; x < w; x++) { const i = (y * w + x) * 4; d[i] = o[p(x + k + s)]; d[i + 1] = o[p(x + s) + 1]; d[i + 2] = o[p(x - k + s) + 2] } } }) }],
  "Teal and orange": [duo(["#06242e", "#1f7a83", "#ffb27a", "#fff1dc"])], "Thermal": [duo(["#050318", "#1c0b5e", "#a3127c", "#ff5a1a", "#ffe14d", "#ffffff"])], "Night vision": [duo(["#021a08", "#1d8f3a", "#d6ffd0"]), vin(.7)], "Blueprint": [duo(["#0a2a6b", "#2f6fd0", "#eaf4ff"])],
  "Dream": [c => { const t = copia(c), g = c.getContext("2d"); filtra(`blur(${c.width / 60}px) brightness(1.05) saturate(1.6)`)(t); g.save(); g.globalAlpha = .65; g.globalCompositeOperation = "soft-light"; g.drawImage(t, 0, 0); g.globalAlpha = .4; g.globalCompositeOperation = "lighten"; g.drawImage(t, 0, 0); g.restore() }, vela("soft-light", "#e58bd8")],
  "Vintage": [filtra("sepia(.75) contrast(.92) brightness(1.05)"), vela("lighten", "#3d2a3a"), vin(.45)],
  "Pixels": [c => { const t = nuevo(48, 36), g = c.getContext("2d"); t.getContext("2d").drawImage(c, 0, 0, 48, 36); g.save(); g.imageSmoothingEnabled = false; g.drawImage(t, 0, 0, c.width, c.height); g.restore() }, filtra("contrast(1.2) saturate(1.5)")],
  "Sketch": [filtra("grayscale(1)"), c => { const t = copia(c), g = c.getContext("2d"); filtra(`invert(1) blur(${Math.max(1, c.width / 160)}px)`)(t); g.save(); g.globalCompositeOperation = "color-dodge"; g.drawImage(t, 0, 0); g.restore() }, filtra("contrast(1.6) brightness(.92)")],
  "Sunburst": [vela("soft-light", (g, w, h) => { const q = g.createConicGradient(0, w * .8, h * .15); for (let i = 0; i <= 36; i++) q.addColorStop(i / 36, i % 2 ? "#ffcf6a" : "#8a2f6a"); return q }), filtra("saturate(1.4) contrast(1.1)")],
  "Weak signal": [simplifica(70), filtra("contrast(1.12) saturate(1.25)")],
}
const CON_TINTA = ["Aurora", "Duotone"]
const LUZ0 = { luz: 0, con: 0, col: 0, cal: 0, nit: 0 }, EXTRAS0 = { vin: [0, 50, "#0a1022"], fuga: [0, 60, "#ff9a2e"], desenf: [0, 40], grano: [0, 30], rayas: [0, 35, "#000000"], simple: [0, 50] }
let _ce = []
function conEfecto(base, p) {                                                  // lo mas lento; se guarda para que los demas mandos vayan sueltos
  const n = JSON.stringify([p.simple, p.efecto, p.cant, p.tinta]); if (_ce[0] === base && _ce[1] === n) return copia(_ce[2])
  const c = copia(base), g = c.getContext("2d"); if (p.simple[0]) simplifica(p.simple[1])(c)
  if (p.efecto !== "Original" && FOTOS[p.efecto]) { const d = copia(c); for (const f of FOTOS[p.efecto]) f(d, TINTAS[p.tinta] || TINTAS[1]); g.globalAlpha = p.cant / 100; g.drawImage(d, 0, 0); g.globalAlpha = 1 }
  _ce = [base, n, c]; return copia(c)
}
function aplicaFoto(base, p) {
  const on = n => p[n][0] ? p[n][1] / 100 : 0, c = conEfecto(base, p), g = c.getContext("2d")
  if (p.luz || p.con || p.col) filtra(`brightness(${1 + p.luz / 160}) contrast(${1 + p.con / 125}) saturate(${1 + p.col / 100})`)(c)
  if (p.cal) vela("soft-light", p.cal > 0 ? `rgba(255,140,30,${p.cal / 140})` : `rgba(30,120,255,${-p.cal / 140})`)(c)
  if (p.nit < 0) filtra(`blur(${-p.nit / 25}px)`)(c)
  if (p.nit > 0) { const b = copia(c); filtra("blur(1.6px)")(b); const o = b.getContext("2d").getImageData(0, 0, c.width, c.height).data, k = p.nit / 50; pixeles(c, d => { for (let i = 0; i < d.length; i++) if (i % 4 !== 3) d[i] += (d[i] - o[i]) * k }) }
  if (on("desenf")) { const b = copia(c), q = b.getContext("2d"); filtra(`blur(${2 + 12 * on("desenf")}px)`)(b); q.globalCompositeOperation = "destination-in"; q.fillStyle = radial(q, W / 2, H / 2, H * .28, H * .62, [[0, "rgba(0,0,0,0)"], [1, "#000"]]); q.fillRect(0, 0, W, H); g.drawImage(b, 0, 0) }
  if (on("fuga")) fuga(on("fuga"), p.fuga[2])(c)
  if (on("vin")) vin(on("vin"), p.vin[2])(c)
  if (on("rayas")) { g.fillStyle = alfa(p.rayas[2], on("rayas")); for (let y = 0; y < H; y += 6) g.fillRect(0, y, W, 3) }
  if (on("grano")) pixeles(c, d => { let s = 12345; const k = on("grano") * 90; for (let i = 0; i < d.length; i += 4) { s = s * 1103515245 + 12345 & 0x7fffffff; const r = ((s >> 12 & 255) / 255 - .5) * k; d[i] += r; d[i + 1] += r; d[i + 2] += r } })
  return c
}

// ---------- marcos: g, tamano 0 a 1, dos colores
const hueco = (g, x, y, w, h, r, c) => { g.fillStyle = c; g.beginPath(); g.rect(0, 0, W, H); g.roundRect(x, y, w, h, r); g.fill("evenodd") }
const linea = (g, d, n, c, r = 0) => { g.strokeStyle = c; g.lineWidth = n; g.beginPath(); g.roundRect(d, d, W - 2 * d, H - 2 * d, r); g.stroke() }
const MARCOS = {
  "None": () => {}, "Wide": (g, v, c) => { const n = 6 + v * 50; hueco(g, n, n, W - 2 * n, H - 2 * n, 0, c) }, "Rounded": (g, v, c) => { const n = 6 + v * 40; hueco(g, n, n, W - 2 * n, H - 2 * n, 20 + v * 40, c) },
  "Line": (g, v, c) => linea(g, 14, 2 + v * 10, c), "Double": (g, v, c) => { linea(g, 10, 2 + v * 8, c); linea(g, 20 + v * 12, 2, c) },
  "Polaroid": (g, v, c) => { const n = 10 + v * 24; hueco(g, n, n, W - 2 * n, H - n - 40 - v * 70, 0, c) }, "Cinema": (g, v, c) => { const n = 16 + v * 76; g.fillStyle = c; g.fillRect(0, 0, W, n); g.fillRect(0, H - n, W, n) },
  "Film": (g, v, c, d) => { const n = 26 + v * 34; g.fillStyle = c; g.fillRect(0, 0, W, n); g.fillRect(0, H - n, W, n); g.fillStyle = d; for (let x = 10; x < W; x += 38) for (const y of [n * .28, H - n * .72]) { g.beginPath(); g.roundRect(x, y, 20, n * .44, 3); g.fill() } },
  "Corners": (g, v, c) => { g.strokeStyle = c; g.lineWidth = 3 + v * 9; g.beginPath(); for (const [x, y, a, b] of [[18, 18, 1, 1], [W - 18, 18, -1, 1], [18, H - 18, 1, -1], [W - 18, H - 18, -1, -1]]) { g.moveTo(x + a * 60, y); g.lineTo(x, y); g.lineTo(x, y + b * 60) } g.stroke() },
  "Gradient": (g, v, c, d) => { const n = 8 + v * 40, q = degrada(g, [c, d], 0, 0, W, H); hueco(g, n, n, W - 2 * n, H - 2 * n, 14, q) },
  "Neon": (g, v, c) => { for (const [b, n] of [[14, 10], [6, 7], [0, 3]]) { g.filter = b ? `blur(${b * (.5 + v)}px)` : "none"; linea(g, 22, n * (.6 + v), b ? c : "#ffffff", 16) } g.filter = "none" },
  "Airmail": (g, v, c, d) => { const n = 12 + v * 28, t = nuevo(W, H), q = t.getContext("2d"); q.fillStyle = "#ffffff"; q.fillRect(0, 0, W, H); for (let x = -H, i = 0; x < W + H; x += 26, i++) { if (i % 2) continue; q.fillStyle = i % 4 ? d : c; q.beginPath(); q.moveTo(x, 0); q.lineTo(x + 26, 0); q.lineTo(x + 26 - H * .6, H); q.lineTo(x - H * .6, H); q.fill() } q.globalCompositeOperation = "destination-out"; q.fillRect(n, n, W - 2 * n, H - 2 * n); g.drawImage(t, 0, 0) },
  "Caption bar": (g, v, c) => { const n = 50 + v * 110; g.fillStyle = alfa(c, .72); g.fillRect(0, H - n, W, n) },
}
const MARCO_C = { "Wide": ["#ffffff"], "Rounded": ["#0a1519"], "Line": ["#ffffff"], "Double": ["#ffd23c"], "Polaroid": ["#fbfaf5"], "Cinema": ["#000000"], "Film": ["#0b0b0b", "#e8e8e8"], "Corners": ["#ffffff"], "Gradient": ["#ff4fa8", "#45f0ff"], "Neon": ["#1ef0ff"], "Airmail": ["#d8432f", "#2456a6"], "Caption bar": ["#071a22"] }
