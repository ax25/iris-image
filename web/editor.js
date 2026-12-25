"use strict"
// El diseno en curso: foto o fondo, efectos, marco y textos en capas. Lo que se ve es exactamente lo que se emite (640 x 480).
const $ = s => document.querySelector(s)
const FOTO0 = () => ({ zoom: 1, x: 0, y: 0, giro: 0, fino: 0, espejo: 0, fondo: -1, efecto: "Original", cant: 100, tinta: 1, ...LUZ0, ...structuredClone(EXTRAS0) })
const DIS0 = () => ({ foto: FOTO0(), marco: { n: "None", v: 40, c: "#ffffff", c2: "#4fd8ff" }, capas: [estila("Sunset 3D", { t: "CQ {MYCALL}", tam: 84, x: 320, y: 408 })], suya: null })
const PLANTILLAS = {
  "Sunset CQ": { foto: { efecto: "Golden hour" }, capas: [estila("Glass", { t: "CQ", tam: 178, x: 478, y: 92, sp: -2 }), estila("Sunset 3D", { t: "{MYCALL}", tam: 95, x: 474, y: 400 }), estila("Badge", { t: "{LOC}", tam: 19, x: 60, y: 30 })] },
  "Neon night": { foto: { efecto: "Aurora", tinta: 1 }, marco: { n: "Neon", v: 30, c: "#ff2bd6" }, capas: [estila("Neon", { t: "CQ CQ", tam: 110, x: 320, y: 105 }), estila("Laser", { t: "{MYCALL}", tam: 90, x: 320, y: 385 })] },
  "Postcard": { foto: { efecto: "Vintage" }, marco: { n: "Airmail", v: 40, c: "#d8432f", c2: "#2456a6" }, capas: [estila("Script", { t: "73 from {LOC}", tam: 38, x: 320, y: 90 }), estila("Gold", { t: "{MYCALL}", tam: 84, x: 320, y: 395 })] },
  "QSL": { marco: { n: "Caption bar", v: 45, c: "#071a22" }, capas: [estila("Ice", { t: "{MYCALL}", tam: 62, x: 170, y: 430 }), estila("Badge", { t: "{CALL}", tam: 24, x: 480, y: 412, placa: [1, 40, "#4fd8ff", 100] }), estila("Elegant", { t: "{REPORT}", tam: 34, x: 480, y: 454 })] },
  "Comic": { foto: { efecto: "Poster" }, marco: { n: "Wide", v: 20, c: "#ffffff" }, capas: [estila("Comic", { t: "CQ CQ CQ", tam: 92, x: 320, y: 90, rot: -5 }), estila("Sticker", { t: "{MYCALL}", tam: 62, x: 450, y: 400, rot: 4 })] },
  "Big and simple": { foto: { fondo: 0 }, capas: [estila("Sticker", { t: "{MYCALL}", tam: 128, an: 90, x: 320, y: 200 }), estila("Badge", { t: "CQ  {LOC}", tam: 52, x: 320, y: 360 })] },
}
const CLAVES = [["Your call", "{MYCALL}"], ["Their call", "{CALL}"], ["Locator", "{LOC}"], ["Report", "{REPORT}"]]
const SUYA0 = { id: "", call: "", esq: 3, x: 0, y: 0, tam: 25, borde: 4, c: "#ffffff" }, MARGEN = 14                    // la imagen del corresponsal, en pequeno. esq: 0-3 esquina, -1 donde se deje; tam: % del ancho
const E = {
  foto: null, fich: null, e: DIS0(), sel: 0, util: "Text", hist: [], reh: [], disenos: [], cambia: () => {}, cambiaFoto: () => {}, escrito: () => {}, avisa: () => {}, claves: () => ({}),
  get hay() { return !!this.foto && this.e.foto.fondo < 0 || this.e.foto.fondo >= 0 },
  get capa() { return this.e.capas[this.sel] },
  dice(k, cq) { return this.rico(k, cq).t },
  rico(k, cq = this._cq || k.tal) {                                           // lo que se ve, con el estilo de cada letra (st) y de que letras del original sale (de). Al contestar, el CQ del comienzo es quien recibe: "CQ EA3GNU" se ve "F4XYZ DE EA3GNU". El diseno guarda el CQ. Si se escribio a mano mientras se contestaba (tal), se deja como esta
    let t = k.t; const st = k.tr ? this.letras(k) : null, de = Array.from({ length: t.length }, (_, i) => [i, i + 1])
    const pone = (a, z, s) => { t = t.slice(0, a) + s + t.slice(z); if (st) st.splice(a, z - a, ...Array(s.length).fill(st[a] || null)); const o = de[a] && [de[a][0], de[z - 1][1]]; de.splice(a, z - a, ...Array(s.length).fill(o)) }
    const c = this.claves(), a = c.CALL || "", m = !cq && a.length > 2 && /\d/.test(a) && /^(\s*)CQ(?:\s+CQ)*(?:\s+DX)?(?![\w/])(\s+DE(?!\w))?/i.exec(t)
    if (m) { const y = t.slice(m[0].length).trimStart().toUpperCase(); pone(m[1].length, m[0].length, a + (m[2] || y.startsWith("{MYCALL}") || c.MYCALL && y.startsWith(c.MYCALL) ? " DE" : "")) }
    for (let q, i = 0; q = /\{(MYCALL|CALL|LOC|REPORT)\}/.exec(t.slice(i));) { const s = c[q[1]] || ""; pone(i + q.index, i + q.index + q[0].length, s); i += q.index + s.length }
    return { t, st, de }
  },

  // ---------- estilo por letras. k.tr: [cuantas, estilo o 0], ... ; si no hay, todo es como la capa
  letras(k) { const v = []; for (const [n, s] of k.tr || []) for (let i = 0; i < n; i++) v.push(s || null); v.length = k.t.length; return Array.from(v, s => s || null) },
  ponLetras(k, v) {
    const r = []; let u; for (const s of v) { const j = s && Object.keys(s).length ? JSON.stringify(s) : ""; if (r.length && j === u) r.at(-1)[0]++; else r.push([1, j ? JSON.parse(j) : 0]); u = j }
    if (r.some(q => q[1])) k.tr = r; else delete k.tr
  },
  escribe(k, t) {                                                             // cambia el texto; lo nuevo toma el estilo de la letra de antes
    const a = k.t, v = this.letras(k); let i = 0, f = 0; while (i < a.length && i < t.length && a[i] === t[i]) i++; while (f < a.length - i && f < t.length - i && a.at(-1 - f) === t.at(-1 - f)) f++
    v.splice(i, a.length - i - f, ...Array(t.length - i - f).fill(v[i ? i - 1 : 0] || null)); k.t = t; this.ponLetras(k, v)
  },
  _mar: null,                                                                 // lo seleccionado: { i: capa, a, z }
  get mar() { const m = this._mar, k = this.capa; return this.util === "Text" && k && m?.i === this.sel && m.a < m.z && m.z <= k.t.length ? m : null },
  marca(a, z) { this._mar = a == null || a >= z ? null : { i: this.sel, a, z } },
  pon(n, x) {                                                                 // en lo seleccionado, o en todo el texto
    const k = this.capa, m = this.mar, color = ["rel", "c", "c2", "g"]
    if (m) { const v = this.letras(k); for (let i = m.a; i < m.z; i++) { v[i] = { ...v[i] }; if (n === "tam") v[i].z = +(x / k.tam).toFixed(3); else v[i][n] = x } return this.ponLetras(k, v) }
    k[n] = x; if (k.tr && n !== "tam") this.ponLetras(k, this.letras(k).map(s => { if (!s) return s; s = { ...s }; for (const q of color.includes(n) ? color : [n]) delete s[q]; return s }))
  },
  como() { const k = this.capa, m = this.mar, v = this.ve(k), s = m && this.letras(k)[m.a]; return m ? { ...k, ...s, tam: Math.round(v.tam * (s?.z || 1)) } : { ...k, tam: v.tam } },          // lo que ensenan los mandos

  // ---------- deshacer
  foto1() { return { c: JSON.stringify(this.e), f: this.foto, b: this.fich } },
  apunta() { const n = this.foto1(), u = this.hist.at(-1); if (u?.c !== n.c || u?.f !== n.f) this.hist.push(n); if (this.hist.length > 80) this.hist.shift(); this.reh = [] },
  vuelve(de, a) { const n = de.pop(); if (!n) return; a.push(this.foto1()); const otra = n.f !== this.foto; this.e = JSON.parse(n.c); this.foto = n.f; this.fich = n.b; if (this.sel >= this.e.capas.length) this.sel = -1; if (otra) this.cambiaFoto(); this.todo() },
  cambio(f, junto) { if (!junto) this.apunta(); f(this.e); this.pinta(); this.cambia() },
  todo() { this.vale(); this.pinta(); this.panel(); this.tira(); this.cambia() },

  // ---------- pintar
  async abre(fich) {                                                          // un Blob; no toca el diseno
    const u = URL.createObjectURL(fich), im = new Image(); im.src = u
    try { await im.decode() } catch { URL.revokeObjectURL(u); throw Error("This file is not a picture that can be opened") }
    const k = Math.min(1, 2600 / Math.max(im.naturalWidth, im.naturalHeight)), c = nuevo(im.naturalWidth * k, im.naturalHeight * k); c.getContext("2d").drawImage(im, 0, 0, c.width, c.height); URL.revokeObjectURL(u); return c
  },
  async carga(fich, f = {}) { const c = await this.abre(fich); this.apunta(); this.foto = c; this.fich = fich; Object.assign(this.e.foto, { zoom: 1, x: 0, y: 0, giro: 0, fino: 0, espejo: 0, fondo: -1 }, f); this.cambiaFoto(); this.todo() },
  encuadre() {                                                                // cuanto se amplia y cuanto se puede desplazar, tambien inclinada
    const f = this.foto, e = this.e.foto, g = e.giro % 180 !== 0, w = g ? f.height : f.width, h = g ? f.width : f.height, a = e.fino * Math.PI / 180, c = Math.cos(a), s = Math.abs(Math.sin(a)), pw = W * c + H * s, ph = W * s + H * c, k = Math.max(pw / w, ph / h) * e.zoom
    const sn = Math.sin(a), lim = (v, m) => Math.max(-m, Math.min(m, v)), u = lim(e.x * c + e.y * sn, (w * k - pw) / 2), v = lim(-e.x * sn + e.y * c, (h * k - ph) / 2)
    e.x = u * c - v * sn; e.y = u * sn + v * c; return k
  },
  base() {                                                                    // la misma mientras no cambie el encuadre
    if (this.foto) this.encuadre(); const q = this.e.foto, n = JSON.stringify([q.zoom, q.x, q.y, q.giro, q.fino, q.espejo, q.fondo])
    if (this._bn !== n || this._bf !== this.foto) { this._bn = n; this._bf = this.foto; this._b = this.pintaBase() } return this._b
  },
  pintaBase() {
    const c = nuevo(W, H), g = c.getContext("2d", { willReadFrequently: true }), e = this.e.foto
    if (e.fondo >= 0) { g.fillStyle = degrada(g, FONDOS[e.fondo] || FONDOS[0], 0, 0, W, H); g.fillRect(0, 0, W, H); return c }
    g.fillStyle = "#0e1d22"; g.fillRect(0, 0, W, H); if (!this.foto) return c
    const k = this.encuadre(); g.imageSmoothingQuality = "high"; g.translate(W / 2 + e.x, H / 2 + e.y); g.rotate((e.giro + e.fino) * Math.PI / 180); g.scale(e.espejo ? -k : k, k); g.drawImage(this.foto, -this.foto.width / 2, -this.foto.height / 2); return c
  },
  conFoto() {                                                                 // foto con efectos; se rehace solo si algo suyo cambia
    if (this.foto) this.encuadre(); const n = JSON.stringify(this.e.foto); if (this._n !== n || this._f !== this.foto) { this._n = n; this._f = this.foto; this._c = aplicaFoto(this.base(), this.e.foto) } return this._c
  },
  dibuja(g, suya = true) { g.drawImage(this.conFoto(), 0, 0); const m = this.e.marco; g.save(); (MARCOS[m.n] || MARCOS.None)(g, m.v / 100, m.c, m.c2); g.restore(); for (const k of this.e.capas) ponTexto(g, this.ve(k), this.rico(k)); if (suya) this.ponMini(g) },
  exporta() { const c = nuevo(W, H); this.dibuja(c.getContext("2d")); return c.toDataURL("image/png") },
  mini() { const c = nuevo(W, H), d = nuevo(200, 150), g = d.getContext("2d"); this._cq = true; this.dibuja(c.getContext("2d"), false); this._cq = false; g.imageSmoothingQuality = "high"; g.drawImage(c, 0, 0, 200, 150); return d.toDataURL("image/png") },
  pinta() { if (this._p) return; this._p = requestAnimationFrame(() => { this._p = 0; this.ya() }) },
  ya() {
    const g = $("#lienzo").getContext("2d"); this.dibuja(g); this.asas()
    if (this.util === "Photo" && this.foto && this.e.foto.fondo < 0) { g.strokeStyle = "rgba(255,255,255,.45)"; g.lineWidth = 1; g.beginPath(); for (const i of [1, 2]) { g.moveTo(W * i / 3, 0); g.lineTo(W * i / 3, H); g.moveTo(0, H * i / 3); g.lineTo(W, H * i / 3) } g.stroke() }
    for (const [d, l] of [["v", this.guia?.[0]], ["h", this.guia?.[1]]]) { if (!l) continue; g.strokeStyle = "#ffb020"; g.lineWidth = 1; g.beginPath(); if (d === "v") { g.moveTo(W / 2, 0); g.lineTo(W / 2, H) } else { g.moveTo(0, H / 2); g.lineTo(W, H / 2) } g.stroke() }
    if (this.mar) { /* subrayado: un fondo cambiaria el color que se esta eligiendo */ const m = this.mar, k = this.ve(this.capa), r = this.rico(this.capa); g.save(); g.translate(k.x, k.y); g.rotate(k.rot * Math.PI / 180); for (const c of sitios(k, r)) if (r.de[c.i]?.[0] < m.z && r.de[c.i][1] > m.a) { g.save(); g.translate(c.x, c.y); g.rotate(c.b); for (const [q, y, h] of [["#06222c", 6, 6], ["#4fd8ff", 7, 4]]) { g.fillStyle = q; g.fillRect(-c.an / 2, c.ba + y, c.an + .5, h) } g.restore() } g.restore() }
    this.tras?.()
  },
  caja(k) { k = this.ve(k); return { ...this.medida(k, this.rico(k)), x: k.x, y: k.y } },
  ve(k) {                                                                     // la capa tal como se pinta: si el indicativo alarga el texto, se aparta del borde y, si aun no cabe, encoge. La guardada no cambia
    const t = this.rico(k), o = this.rico(k, true); if (t.t === o.t) return k
    const a = k.rot * Math.PI / 180, co = Math.abs(Math.cos(a)), se = Math.abs(Math.sin(a)), q = (k, t) => { const b = this.medida(k, t); return [b.w * co + b.h * se, b.w * se + b.h * co] }
    const [w0, h0] = q(k, o), v = { ...k }; let [w, h] = q(k, t); const z = Math.min(Math.max(w0, W - 24) / w, Math.max(h0, H - 24) / h); if (z < 1) { v.tam = Math.max(10, Math.floor(k.tam * z)); [w, h] = q(v, t) }
    const mete = (x, l0, l, L) => { const i = Math.min(12, x - l0 / 2), f = Math.max(L - 12, x + l0 / 2); return l >= f - i ? (i + f) / 2 : Math.max(i + l / 2, Math.min(f - l / 2, x)) }
    v.x = Math.round(mete(k.x, w0, w, W)); v.y = Math.round(mete(k.y, h0, h, H)); return v
  },
  medida(k, t) { const m = mide(k, (t.t ?? t) ? t : " "), p = k.placa[0] ? k.placa[1] / 100 * k.tam : 0, b = k.borde[0] ? k.borde[1] / 500 * k.tam : 0; return { w: Math.max(14, m.w) + 2 * p + b + 12, h: Math.max(14, m.h) + 1.12 * p + b + 12 } },
  asas() {
    const u = this.util === "Theirs" && this.e.suya, k = this.util === "Text" && this.capa, c = $("#caja"); c.hidden = !k && !u; c.classList.toggle("lisa", !!u)
    if (u) { const { w, h, b } = this.sitio(); c.style.cssText = `left:${(u.x - w / 2 - b) / W * 100}%;top:${(u.y - h / 2 - b) / H * 100}%;width:${(w + 2 * b) / W * 100}%;height:${(h + 2 * b) / H * 100}%`; return }
    if (!k) return
    const b = this.caja(k); c.style.cssText = `left:${b.x / W * 100}%;top:${b.y / H * 100}%;width:${b.w / W * 100}%;height:${b.h / H * 100}%;transform:translate(-50%,-50%) rotate(${k.rot}deg)`
    c.classList.toggle("alta", k.y + b.h / 2 > H - 30)
  },

  // ---------- la imagen de quien me escribe, en una esquina: "te he recibido asi"
  _su: {},                                                                    // por clave: la imagen ya abierta, o la promesa
  sitio() {                                                                   // la mantiene en su esquina y dentro de la imagen
    const s = this.e.suya, w = s.tam / 100 * W, h = w * H / W, b = s.borde, mx = w / 2 + b, my = h / 2 + b, d = MARGEN
    if (s.esq >= 0) { s.x = s.esq & 1 ? W - d - mx : d + mx; s.y = s.esq & 2 ? H - d - my : d + my }
    s.x = Math.max(mx, Math.min(W - mx, s.x)); s.y = Math.max(my, Math.min(H - my, s.y)); return { w, h, b }
  },
  traeSuya(i) {
    return this._su[i] ||= fetch(`/g/${i}.png`).then(async x => { if (!x.ok) throw Error(); this._su[i] = await this.abre(await x.blob()); this.pinta() })
      .catch(() => { delete this._su[i]; if (this.e.suya?.id === i) { this.e.suya = null; this.elige(); this.avisa("Their picture is no longer available") } })
  },
  async listaSuya() { const s = this.e.suya; if (s) await this.traeSuya(s.id) },
  ponMini(g) {
    const s = this.e.suya; if (!s) return; const { w, h, b } = this.sitio(), im = this._su[s.id]; if (!im?.getContext) return void this.traeSuya(s.id)
    if (b) { g.fillStyle = s.c; g.fillRect(s.x - w / 2 - b, s.y - h / 2 - b, w + 2 * b, h + 2 * b) } g.save(); g.imageSmoothingQuality = "high"; g.drawImage(im, s.x - w / 2, s.y - h / 2, w, h); g.restore()
  },
  ponSuya(id, call) {                                                         // en la esquina que menos texto tape; el tamano y el borde, los de la ultima vez
    if (this.e.suya?.id === id) return; this.cambio(e => e.suya = this.libre({ ...SUYA0, ...this.e.suya || this._usada, id, call }))
  },
  libre(s) {                                                                  // la misma, en la esquina donde tape menos texto; si da igual, donde estaba
    if (!s) return null; s = { ...s }; const antes = s.esq, tapa = q => { s.esq = q; const e = this.e; this.e = { ...e, suya: s }; const { w, h } = this.sitio(); this.e = e
      return e.capas.reduce((t, k) => { const c = this.caja(k), v = (p, a, z, l) => Math.max(0, Math.min(p + a / 2, z + l / 2) - Math.max(p - a / 2, z - l / 2)); return t + v(s.x, w, c.x, c.w) * v(s.y, h, c.y, c.h) }, 0) }
    s.esq = [...new Set([antes < 0 ? 3 : antes, 3, 2, 1, 0])].map(q => [tapa(q), q]).reduce((a, b) => b[0] < a[0] ? b : a)[1]; return s
  },
  quitaSuya() { if (!this.e.suya) return; this._usada = this.e.suya; this.apunta(); this.e.suya = null; this.todo() },
  vale() { if (this.util === "Theirs" && !this.e.suya) this.util = "Text" },

  // ---------- capas
  nueva(est) { this.apunta(); const s = est || "Sticker"; this.e.capas.push(estila(s, { t: "Text", tam: s === "Badge" ? 34 : 64, x: 320, y: Math.min(420, 90 + 70 * (this.e.capas.length % 5)) })); this.sel = this.e.capas.length - 1; this.util = "Text"; this.todo(); const i = $("#dis .ent"); i.focus(); i.select() },
  estilo(n) { const k = this.capa; if (!k) return this.nueva(n); this.apunta(); this.e.capas[this.sel] = estila(n, { t: k.t, tam: k.tam, x: k.x, y: k.y, rot: k.rot, arco: k.arco, sp: k.sp, tal: k.tal, al: k.al }); this.todo() },
  borra(i = this.sel) { if (!this.e.capas[i]) return; this.apunta(); this.e.capas.splice(i, 1); this.marca(); this.sel = i === this.sel ? -1 : this.sel > i ? this.sel - 1 : this.sel; this.todo() },
  dobla() { const k = this.capa; if (!k) return; this.apunta(); this.e.capas.push({ ...structuredClone(k), x: Math.min(W, k.x + 18), y: Math.min(H, k.y + 18) }); this.sel = this.e.capas.length - 1; this.todo() },
  cabe() {                                                                    // tan grande como quepa, girado y todo, y centrado a lo ancho
    const k = this.capa; if (!k || !this.dice(k).trim()) return; this.apunta(); const a = k.rot * Math.PI / 180, co = Math.abs(Math.cos(a)), se = Math.abs(Math.sin(a)), v = k.tam; k.tam = 100
    const t = this.rico(k), b = this.medida(k, t), w = b.w * co + b.h * se, h = b.w * se + b.h * co; k.tam = Math.max(10, Math.min(260, Math.floor(100 * Math.min((W - 24) / w, (H - 24) / h)))); const r = this.medida(k, t), y = (r.w * se + r.h * co) / 2 + 6
    k.x = W / 2; k.y = Math.round(Math.max(y, Math.min(H - y, k.y))); this.todo()
  },
  pone(d) { const b = DIS0(), f = { ...b.foto, ...structuredClone(d.foto || {}) }; for (const n in EXTRAS0) if (!Array.isArray(f[n])) f[n] = EXTRAS0[n]; return { foto: f, marco: { ...b.marco, ...d.marco }, capas: (d.capas || []).map(k => ({ ...structuredClone(BASE), t: "", tam: 60, x: 320, y: 240, est: "", ...structuredClone(k) })), suya: d.suya?.id ? { ...SUYA0, ...d.suya } : null } },
  plantilla(d) { this.apunta(); const f = this.e.foto, n = this.pone(d); if (!(d.foto?.fondo >= 0)) for (const q of ["zoom", "x", "y", "giro", "fino", "espejo"]) n.foto[q] = f[q]; if (!this.foto && n.foto.fondo < 0) n.foto.fondo = Math.max(0, f.fondo); const s = this.e.suya; this.e = n; n.suya = s?.esq < 0 ? s : this.libre(s); this.sel = -1; this.todo() },
  async diseno(d) { let c = null, b = null; if (d.foto) { b = await (await fetch("/foto/" + d.id)).blob(); c = await this.abre(b) } this.apunta(); const s = this.e.suya; this.e = this.pone(d.e); this.e.suya = s?.esq < 0 ? s : this.libre(s); if (c) { this.foto = c; this.fich = b; this.cambiaFoto() } this.sel = -1; this.todo() },
}

// ---------- panel derecho
const _sl = (n, ruta, v, a, b, t = String) => `<label class="sl">${n}<input type="range" data-v="${ruta}" min="${a}" max="${b}" value="${v}" style="--p:${(v - a) / (b - a) * 100}%"><span>${t(v)}</span></label>`
const _TXT = { an: v => v <= 81 ? "Condensed" : v < 97 ? "Narrow" : v <= 104 ? "Normal" : "Wide", w: v => v <= 350 ? "Light" : v <= 450 ? "Normal" : v <= 650 ? "Medium" : v <= 750 ? "Bold" : "Black", rot: v => v + "°", arco: v => v + "°", op: v => v + "%", cant: v => v + "%", zoom: v => (v / 100).toFixed(1) + "×", fino: v => v + "°" }
const _mas = v => (v > 0 ? "+" : "") + v
const _ef = (n, ruta, x) => `<div class="ef ${x[0] ? "" : "no2"}"><input type="checkbox" data-on="${ruta}" ${x[0] ? "checked" : ""} aria-label="${n}"><b>${n}</b><input type="range" data-v="${ruta}.1" min="2" max="100" value="${x[1]}" style="--p:${(x[1] - 2) / 98 * 100}%" aria-label="${n} amount">${x[2] ? `<input type="color" data-v="${ruta}.2" value="${x[2]}" aria-label="${n} color">` : "<i></i>"}</div>`
const _tabs = (l, o, d) => `<div class="tabs">${l.map(([v, t]) => `<button data-${d}="${v}" class="${v === o ? "on" : ""}">${t}</button>`).join("")}</div>`
const _es = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c])
E.panel = function () {
  const k = this.util === "Text" && this.capa, f = this.e.foto, m = this.e.marco, u = this.util, s = this.e.suya
  let h = `<div class="ti">Layers<button data-a="mas">+ Add text</button></div>` + (s ? `<div class="ca ${u === "Theirs" ? "on" : ""}" data-i="suya" tabindex="0"><i style="background:url(/g/${s.id}.png) center/cover"></i><p>Picture from ${_es(s.call)}</p><span>${s.tam}%</span><button data-q="suya" aria-label="Remove their picture" title="Remove their picture">×</button></div>` : "") + this.e.capas.map((c, i) => `<div class="ca ${i === this.sel && u === "Text" ? "on" : ""}" data-i="${i}" draggable="true" tabindex="0"><i style="background:${c.placa[0] ? c.placa[2] : c.rel === "solid" ? c.c : c.rel === "nada" ? "none" : css(coloresDe(c), horizontal(c.g))}"></i><p>${_es(this.dice(c).trim() || c.t || "Empty text")}</p><span>${c.est}</span><button data-q="${i}" aria-label="Delete text" title="Delete text">×</button></div>`).reverse().join("")
    + `<div class="ca ${u === "Effects" ? "on" : ""}" data-i="foto" tabindex="0"><i style="background:${f.fondo >= 0 ? css(FONDOS[f.fondo]) : "#93aab0"}"></i><p>${f.fondo >= 0 ? "Background" : "Photo"}</p><span>${f.efecto}</span></div>`
  const q = k && this.como(), solo = k && this.mar
  if (u === "Text") h += !k ? `<p class="g pis">Click a text to edit it, or pick a style below to add a new one.</p>` : `<div class="ti">Text<span><button data-a="cabe" title="Make the text as large as fits inside the picture">Fit</button><button data-a="dobla">Duplicate</button></span></div><textarea class="ent" data-v="t" maxlength="200" rows="${Math.min(6, k.t.split("\n").length)}" aria-label="Text" spellcheck="false">\n${_es(k.t)}</textarea><div class="chi">${CLAVES.map(([n, c]) => `<button data-k="${c}">${n}</button>`).join("")}</div>${k.t.includes("\n") ? _tabs([["left", "Left"], ["center", "Center"], ["right", "Right"]], k.al || "center", "al").replace("tabs", "tabs alin") : ""}
    ${this.mar ? `<div class="mar"><p>Only “${_es(k.t.slice(this.mar.a, this.mar.z).replace(/\n/g, " "))}”</p><button data-a="todo">Whole text</button></div>` : k.t.trim().length > 1 ? `<p class="g pis">Select part of the text to change only that part.</p>` : ""}
    <div class="fu"><select data-v="f" aria-label="Font" style="font-family:'${q.f}'">${[...new Set([...FUENTES, q.f])].map(n => `<option ${n === q.f ? "selected" : ""} style="font-family:'${n}'">${n}</option>`).join("")}</select><button data-a="negra" class="${q.w >= 600 ? "on" : ""}" aria-label="Bold"><b>B</b></button><button data-a="cursiva" class="${q.it ? "on" : ""}" aria-label="Italic"><i>I</i></button></div>
    ${_sl("Size", "tam", q.tam, 10, 260)}${_sl("Width", "an", q.an, 50, 170, _TXT.an)}${_sl("Weight", "w", q.w, 300, 900, _TXT.w)}${_sl("Spacing", "sp", q.sp, -10, 60)}${solo ? "" : _sl("Rotate", "rot", k.rot, -180, 180, _TXT.rot) + _sl("Curve", "arco", k.arco, -180, 180, _TXT.arco)}
    <div class="ti">Color</div>${_tabs([["solid", "Solid"], ["grad", "Gradient"], ["rayas", "Stripes"], ["nada", "None"]], q.rel, "rel")}${q.rel === "nada" ? "" : `<div class="mu">${q.rel === "solid" ? LISOS.map(c => `<button data-c="${c}" class="${q.c === c ? "on" : ""}" style="background:${c}" aria-label="${c}"></button>`).join("") + `<input type="color" data-v="c" value="${q.c}" aria-label="Your own color" title="Your own color">` : GRAD.map((c, i) => `<button data-g="${i}" class="${q.g === i ? "on" : ""}" style="background:${css(c, horizontal(i))}" aria-label="Gradient ${i + 1}"></button>`).join("") + `<button data-g="${PROPIO}" class="${q.g === PROPIO ? "on" : ""}" style="background:${css([q.c, q.c2])}" title="Your own gradient" aria-label="Your own gradient"></button>`}</div>${q.rel !== "solid" && q.g === PROPIO ? `<div class="dosc">From<input type="color" data-v="c" value="${q.c}">to<input type="color" data-v="c2" value="${q.c2}"></div>` : ""}${solo ? "" : _sl("Opacity", "op", k.op, 0, 100, _TXT.op)}`}${solo ? "" : `<div class="ti">Effects</div>${_ef("Outline", "borde", k.borde)}${_ef("Shadow", "sombra", k.sombra)}${_ef("Glow", "glow", k.glow)}${_ef("Volume", "vol", k.vol)}${_ef("Shine", "brillo", k.brillo)}${_ef("Plate", "placa", k.placa)}`}`
  if (u === "Theirs" && s) h += `<div class="ti">Their picture<button data-q="suya">Remove</button></div><div class="esq">${["Top left", "Top right", "Bottom left", "Bottom right"].map((n, i) => `<button data-e="${i}" class="${s.esq === i ? "on" : ""}" aria-label="${n}" title="${n}"><i></i></button>`).join("")}</div>${_sl("Size", "suya.tam", s.tam, 12, 60, v => v + "%")}${_sl("Border", "suya.borde", s.borde, 0, 16)}<div class="dosc">Border color<input type="color" data-v="suya.c" value="${s.c}"></div>`
  if (u === "Photo") h += `<div class="ti">Crop<button data-a="encuadre">Reset</button></div>${this.foto && f.fondo < 0 ? `<div class="bo"><button data-a="gira">Rotate 90°</button><button data-a="espejo">Mirror</button></div>` : ""}` + (this.foto && f.fondo < 0 ? `${_sl("Zoom", "foto.zoom", Math.round(f.zoom * 100), 100, 600, _TXT.zoom)}${_sl("Straighten", "foto.fino", f.fino, -20, 20, _TXT.fino)}<p class="g pis">Drag the photo to frame it. The mouse wheel zooms.</p>` : `<p class="g pis">Pick a color background below, or choose a photo.</p>`)
  if (u === "Effects") h += (f.efecto === "Original" ? "" : `<div class="ti">${f.efecto}<button data-a="sin">Remove</button></div>${_sl("Amount", "foto.cant", f.cant, 0, 100, _TXT.cant)}${CON_TINTA.includes(f.efecto) ? `<div class="mu">${TINTAS.map((c, i) => `<button data-p="${i}" class="${f.tinta === i ? "on" : ""}" style="background:${css(c)}" aria-label="Colors ${i + 1}"></button>`).join("")}</div>` : ""}`)
    + `<div class="ti">Light and color<button data-a="luz">Reset</button></div>${_sl("Light", "foto.luz", f.luz, -100, 100, _mas)}${_sl("Contrast", "foto.con", f.con, -100, 100, _mas)}${_sl("Color", "foto.col", f.col, -100, 100, _mas)}${_sl("Warmth", "foto.cal", f.cal, -100, 100, _mas)}${_sl("Sharpness", "foto.nit", f.nit, -100, 100, _mas)}
    <div class="ti">Extras</div>${_ef("Vignette", "foto.vin", f.vin)}${_ef("Light leak", "foto.fuga", f.fuga)}${_ef("Blur edges", "foto.desenf", f.desenf)}${_ef("Grain", "foto.grano", f.grano)}${_ef("Stripes", "foto.rayas", f.rayas)}${_ef("Simplify", "foto.simple", f.simple)}<p class="g pis">Simplify removes fine texture, which is hard to receive when signals are weak.</p>`
  if (u === "Frame") h += `<div class="ti">Frame</div>` + (m.n === "None" ? `<p class="g pis">Pick a frame below.</p>` : `${_sl("Size", "marco.v", m.v, 0, 100)}<div class="dosc">Color<input type="color" data-v="marco.c" value="${m.c}">${MARCO_C[m.n]?.[1] ? `and<input type="color" data-v="marco.c2" value="${m.c2}">` : ""}</div>`)
  if (u === "Templates") h += `<div class="ti">Your designs</div><p class="g pis">Save this design to use it again, with its photo. The other templates keep your photo and change the style.</p>`
  const v = $("#dis .ent"), foco = v && document.activeElement === v, sitio = v && [v.selectionStart, v.selectionEnd]; pon($("#dis"), h); const n = $("#dis .ent")
  if (n && n !== v) { const m = this.mar; if (m) n.setSelectionRange(m.a, m.z); else if (foco) n.setSelectionRange(...sitio); if (foco) n.focus({ preventScroll: true }) }
}
const _ruta = (r, k) => { const v = r.split("."), o = v[0] === "foto" ? E.e.foto : v[0] === "marco" ? E.e.marco : v[0] === "suya" ? E.e.suya : k; if (["foto", "marco", "suya"].includes(v[0])) v.shift(); return v.length > 1 ? [o[v[0]], +v[1]] : [o, v[0]] }
let _grupo = "", _tg = 0; const _suelta = () => { _grupo = "" }, _junta = n => { const j = _grupo === n && Date.now() - _tg < 900; _grupo = n; _tg = Date.now(); return j }
$("#dis").addEventListener("input", ev => {
  const i = ev.target, r = i.dataset.v; if (!r) { if (i.dataset.on) { E.cambio(() => { const [o, n] = _ruta(i.dataset.on + ".0", E.capa); o[n] = i.checked ? 1 : 0 }); E.panel() } return }
  const junto = _junta(r); let v = i.type === "range" ? +i.value : i.value; if (r === "foto.zoom") v /= 100
  E.cambio(() => {
    if (r === "t") { E.marca(); E.escribe(E.capa, v); return E.escrito(E.capa) } if (["f", "w", "an", "sp", "tam", "c", "c2"].includes(r)) return E.pon(r, v)
    const [o, n] = _ruta(r, E.capa); if (r === "foto.zoom") { o.x *= v / o.zoom; o.y *= v / o.zoom } o[n] = v
    if (Array.isArray(o) && !o[0]) { o[0] = 1; const d = i.closest(".ef"); d.classList.remove("no2"); d.querySelector("[data-on]").checked = true }        // mover su mando enciende el efecto
  }, junto)
  if (i.type === "range") { i.style.setProperty("--p", (i.value - i.min) / (i.max - i.min) * 100 + "%"); const s = i.nextElementSibling, n = r.split(".").at(-1); if (s?.tagName === "SPAN") s.textContent = (r === "suya.tam" ? v => v + "%" : _TXT[n] || (+i.min < 0 && r.startsWith("foto") ? _mas : String))(+i.value) }
  if (r === "f") i.style.fontFamily = `"${v}"`
  if (r === "t") { const c = $("#dis .ca.on p"); if (c) c.textContent = E.dice(E.capa).trim() || v || "Empty text" }
  $("#dis")._h = null
  if (r === "t") { i.rows = Math.min(6, v.split("\n").length); if (!ev.isComposing && (!$("#dis .alin") === v.includes("\n") || $("#dis .mar"))) E.panel() }
})
{                                                                              // lo que se selecciona en la casilla del texto es a lo que se aplican los mandos
  const mira = () => { const i = $("#dis .ent"); if (!i || document.activeElement !== i) return; const m = E.mar, a = i.selectionStart, z = i.selectionEnd; if (a === z ? !m : m && m.a === a && m.z === z) return; E.marca(a, z); E.panel(); E.pinta() }
  addEventListener("pointerup", () => setTimeout(mira)); $("#dis").addEventListener("keyup", mira)
}
$("#dis").addEventListener("change", ev => { _suelta(); if (ev.target.type === "color" || ev.target.tagName === "SELECT") E.panel(); E.tiraFoto(ev.target.dataset.v) })
$("#dis").addEventListener("click", ev => {
  const b = ev.target.closest("button"), c = ev.target.closest(".ca"), k = E.capa; if (ev.target.matches("input,select,textarea")) return
  if (b) {
    const d = b.dataset; _suelta()
    if (d.q === "suya") return E.quitaSuya()
    if (d.q) return E.borra(+d.q)
    if (d.e) E.cambio(e => e.suya.esq = +d.e)
    if (d.rel) E.cambio(() => E.pon("rel", d.rel)); if (d.c) E.cambio(() => E.pon("c", d.c)); if (d.g) E.cambio(() => E.pon("g", +d.g)); if (d.p) { E.cambio(() => E.e.foto.tinta = +d.p); E.tira() }
    if (d.al) E.cambio(() => k.al = d.al); if (d.a === "todo") { E.marca(); E.pinta() }
    if (d.k) { const i = $("#dis .ent"), a = i.selectionStart ?? k.t.length, z = i.selectionEnd ?? a; E.marca(); E.cambio(() => E.escribe(k, (k.t.slice(0, a) + d.k + k.t.slice(z)).slice(0, 200))); E.panel(); const n = $("#dis .ent"); n.focus(); n.setSelectionRange(a + d.k.length, a + d.k.length); return }
    switch (d.a) {
      case "mas": return E.nueva()
      case "dobla": return E.dobla()
      case "cabe": return E.cabe()
      case "negra": E.cambio(() => E.pon("w", E.como().w >= 600 ? 400 : 700)); break
      case "cursiva": E.cambio(() => E.pon("it", E.como().it ? 0 : 1)); break
      case "foto": return $("#fich").click()
      case "gira": E.cambio(e => { e.foto.giro = (e.foto.giro + 90) % 360; e.foto.x = e.foto.y = 0 }); return E.todo()
      case "espejo": E.cambio(e => e.foto.espejo = e.foto.espejo ? 0 : 1); return E.todo()
      case "encuadre": E.cambio(e => Object.assign(e.foto, { zoom: 1, x: 0, y: 0, giro: 0, fino: 0, espejo: 0 })); return E.todo()
      case "sin": E.cambio(e => e.foto.efecto = "Original"); return E.todo()
      case "luz": E.cambio(e => Object.assign(e.foto, LUZ0)); break
    }
    return E.panel()
  }
  if (c) { if (c.dataset.i === "foto") E.util = "Effects"; else if (c.dataset.i === "suya") E.util = "Theirs"; else { E.util = "Text"; E.sel = +c.dataset.i } E.elige() }
})
$("#dis").addEventListener("keydown", ev => { if (ev.key === "Enter" && ev.target.matches(".ca")) ev.target.click() })
{ let de = -1; const d = $("#dis"), fila = ev => ev.target.closest?.(".ca[draggable]")                                             // reordenar arrastrando
  d.addEventListener("dragstart", ev => { const c = fila(ev); if (!c) return; de = +c.dataset.i; ev.dataTransfer.setData("text/x-capa", de); ev.dataTransfer.effectAllowed = "move" })
  d.addEventListener("dragover", ev => { if (de < 0) return; ev.preventDefault(); for (const c of d.querySelectorAll(".ca")) c.classList.toggle("so", c === fila(ev)) })
  d.addEventListener("drop", ev => { const c = fila(ev); if (de < 0) return; ev.preventDefault(); ev.stopPropagation(); if (c && +c.dataset.i !== de) { const a = +c.dataset.i; E.apunta(); E.e.capas.splice(a, 0, E.e.capas.splice(de, 1)[0]); E.sel = a; E.util = "Text"; E.todo() } })
  d.addEventListener("dragend", () => { de = -1; for (const c of d.querySelectorAll(".so")) c.classList.remove("so") }) }

// ---------- barra y tira de miniaturas
const UTILES = ["Photo", "Text", "Effects", "Frame", "Templates", "Theirs"], NOMBRE = { Photo: "Crop", Theirs: "Their picture" }
E.elige = function () { this.vale(); this.pinta(); this.panel(); this.tira(); this.cambia() }
E.barra = function () { pon($("#pills"), `<button data-a="foto" class="t">${this.foto && this.e.foto.fondo < 0 ? "Change photo" : "Choose photo"}</button><em></em>` + UTILES.filter(x => x !== "Theirs" || this.e.suya).map(x => `<button data-u="${x}" class="${x === this.util ? "on" : ""}">${NOMBRE[x] || x}</button>`).join("") + `<em></em><button data-a="des" class="fl" title="Undo (Ctrl+Z)" aria-label="Undo" ${this.hist.length ? "" : "disabled"}>↶</button><button data-a="reh" class="fl" title="Redo (Ctrl+Y)" aria-label="Redo" ${this.reh.length ? "" : "disabled"}>↷</button>`) }
$("#pills").onclick = ev => { const d = ev.target.dataset; if (d.a === "foto") $("#fich").click(); if (d.u) { E.util = d.u; if (d.u === "Text" && !E.capa) E.sel = E.e.capas.length - 1; E.elige() } if (d.a === "des") E.vuelve(E.hist, E.reh); if (d.a === "reh") E.vuelve(E.reh, E.hist) }
E.baseMini = function (w, h) { const c = nuevo(w, h), g = c.getContext("2d", { willReadFrequently: true }); g.imageSmoothingQuality = "high"; g.drawImage(this.base(), 0, 0, w, h); return c }
E.tiraFoto = function (r) { if (r?.startsWith("foto.") && /zoom|fino/.test(r)) this.tira() }
E.tira = function () {
  this.barra(); const T = $("#est"), u = this.util, f = this.e.foto, k = this.capa, llave = JSON.stringify([u, u === "Effects" || u === "Text" || u === "Templates" ? [f.zoom, f.x, f.y, f.giro, f.fino, f.espejo, f.fondo, f.tinta] : 0, u === "Templates" ? [this.disenos.map(d => d.id), this.hay] : 0, u === "Photo" && !!this.foto])
  const on = u === "Text" ? k?.est : u === "Effects" ? f.efecto : u === "Frame" ? this.e.marco.n : u === "Photo" ? f.fondo < 0 ? "Photo" : "Color " + (f.fondo + 1) : ""
  if (this._t !== llave || this._tf !== this.foto) {
    this._t = llave; this._tf = this.foto; T.className = u; const caja = (n, c, d = {}) => { const e = document.createElement("div"); e.dataset.n = n; e.tabIndex = 0; Object.assign(e.dataset, d); e.append(c, Object.assign(document.createElement("span"), { textContent: d.id ? d.t : n })); return e }, v = []
    if (u === "Text") { const a = this.baseMini(180, 135), b = copia(a); vela("multiply", "#8296a0")(a); for (const f of FOTOS.Aurora) f(b, TINTAS[1]); for (const n in ESTILOS) { const c = nuevo(180, 100), g = c.getContext("2d"), ch = { Badge: ["Abc", 34], Script: ["Abc", 48], Marker: ["Abc", 42], Elegant: ["Abc", 62] }[n] || ["CQ", 62]; g.drawImage(["Neon", "Retro", "Laser", "Ghost", "Rainbow"].includes(n) ? b : a, 0, -20); ponTexto(g, estila(n, { tam: ch[1], x: 88, y: 48 }), ch[0]); v.push(caja(n, c)) } }
    if (u === "Effects") { const a = this.baseMini(200, 150); for (const n in FOTOS) { const c = copia(a); for (const q of FOTOS[n]) q(c, TINTAS[f.tinta] || TINTAS[1]); v.push(caja(n, c)) } }
    if (u === "Frame") { const a = this.baseMini(W, H); for (const n in MARCOS) { const c = copia(a), g = c.getContext("2d"), q = MARCO_C[n] || ["#ffffff"]; g.save(); MARCOS[n](g, .5, q[0], q[1] || "#4fd8ff"); g.restore(); const d = nuevo(200, 150), z = d.getContext("2d"); z.imageSmoothingQuality = "high"; z.drawImage(c, 0, 0, 200, 150); v.push(caja(n, d)) } }
    if (u === "Photo") { if (this.foto) { const fo = f.fondo; f.fondo = -1; v.push(caja("Photo", this.baseMini(200, 150))); f.fondo = fo } FONDOS.forEach((q, i) => { const c = nuevo(200, 150), g = c.getContext("2d"); g.fillStyle = degrada(g, q, 0, 0, 200, 150); g.fillRect(0, 0, 200, 150); v.push(caja("Color " + (i + 1), c, { f: i })) }) }
    if (u === "Templates") {
      if (this.hay) v.push(caja("Save this design", Object.assign(document.createElement("p"), { textContent: "+" }), { s: 1 }))
      for (const d of this.disenos) { const i = new Image(); i.src = `/d/${d.id}.png`; const e = caja(d.nombre, i, { id: d.id, t: d.nombre }); e.insertAdjacentHTML("beforeend", `<button data-x="${d.id}" aria-label="Remove design" title="Remove design">×</button>`); v.push(e) }
      const antes = [this.e, this.foto]; for (const n in PLANTILLAS) { const d = PLANTILLAS[n], q = this.pone(d); if (!(d.foto?.fondo >= 0)) for (const z of ["zoom", "x", "y", "giro", "fino", "espejo"]) q.foto[z] = f[z]; if (!this.foto && q.foto.fondo < 0) q.foto.fondo = Math.max(0, f.fondo); this.e = q; const c = nuevo(W, H), g = c.getContext("2d"), z = nuevo(200, 150), y = z.getContext("2d"); g.drawImage(aplicaFoto(this.base(), q.foto), 0, 0); g.save(); MARCOS[q.marco.n](g, q.marco.v / 100, q.marco.c, q.marco.c2); g.restore(); for (const w of q.capas) ponTexto(g, this.ve(w), this.rico(w)); y.imageSmoothingQuality = "high"; y.drawImage(c, 0, 0, 200, 150); this.e = antes[0]; v.push(caja(n, z)) }
    }
    T.replaceChildren(...v)
  }
  for (const d of T.children) d.classList.toggle("on", !d.dataset.id && d.dataset.n === on)
}
$("#est").onkeydown = ev => { if (ev.key === "Enter" && ev.target.matches("#est>div")) ev.target.click() }
$("#est").onclick = async ev => {
  const x = ev.target.closest("[data-x]"), c = ev.target.closest("#est>div"), u = E.util; if (x) return E.quitaDiseno(x.dataset.x); if (!c) return; if (c.dataset.s) return E.guardaDiseno(); const n = c.dataset.n
  if (u === "Text") return E.estilo(n)
  if (u === "Effects") { E.cambio(e => { e.foto.efecto = n; e.foto.cant = 100 }); E.panel(); E.tira() }
  if (u === "Frame") { E.cambio(e => { const q = MARCO_C[n] || []; if (e.marco.n !== n) Object.assign(e.marco, { n, c: q[0] || e.marco.c, c2: q[1] || e.marco.c2 }) }); E.panel(); E.tira() }
  if (u === "Photo") { E.cambio(e => e.foto.fondo = c.dataset.f != null ? +c.dataset.f : -1); E.todo() }
  if (u === "Templates") { try { if (c.dataset.id) await E.diseno(E.disenos.find(d => d.id === c.dataset.id)); else E.plantilla(PLANTILLAS[n]) } catch (e) { E.avisa(e.message) } }
}

// ---------- raton y teclado sobre la imagen
{
  const l = $("#lienzo"), hoja = $("#hoja"); let a = null
  const pos = ev => { const r = l.getBoundingClientRect(); return [(ev.clientX - r.left) / r.width * W, (ev.clientY - r.top) / r.height * H] }
  const local = (p, k) => { const q = -k.rot * Math.PI / 180, x = p[0] - k.x, y = p[1] - k.y; return [x * Math.cos(q) - y * Math.sin(q), x * Math.sin(q) + y * Math.cos(q)] }
  const toca = (p, k) => { const b = E.caja(k), [x, y] = local(p, { ...k, x: b.x, y: b.y }); return Math.abs(x) < b.w / 2 && Math.abs(y) < b.h / 2 }
  const cual = p => { if (E.util === "Text" && E.capa && toca(p, E.capa)) return E.sel; let i = E.e.capas.length - 1; while (i >= 0 && !toca(p, E.e.capas[i])) i--; return i }
  const foto = () => E.util === "Photo" && E.foto && E.e.foto.fondo < 0
  const suya = p => { const s = E.e.suya; if (!s || E.util === "Text" && E.capa && toca(p, E.capa)) return false; const { w, h, b } = E.sitio(); return Math.abs(p[0] - s.x) < w / 2 + b && Math.abs(p[1] - s.y) < h / 2 + b }
  const letra = p => {                                                        // las letras del texto que hay bajo el raton
    const k = E.ve(E.capa), r = E.rico(E.capa), [x, y] = local(p, k); let m = null, d = 1e9; for (const c of sitios(k, r)) { const q = Math.hypot(x - c.x, 3 * (y - c.y + (c.al - c.ba) / 2)); if (q < d && r.de[c.i]) { d = q; m = r.de[c.i] } } return m
  }
  const palabra = ([a, z], t) => { while (a > 0 && /\S/.test(t[a - 1]) && /\S/.test(t[a])) a--; while (z < t.length && /\S/.test(t[z]) && /\S/.test(t[z - 1])) z++; return [a, z] }
  let ultimo = [0, -99, -99, -1]
  hoja.onpointerdown = ev => {
    if (ev.button || !E.hay || ev.target.closest("#foto")) return; const p = pos(ev), asa = ev.target.dataset?.h, k = E.capa; hoja.setPointerCapture(ev.pointerId); l.focus()
    if (foto()) { a = { que: "foto", p, x: E.e.foto.x, y: E.e.foto.y }; return }
    if (E.util === "Theirs" && asa || suya(p)) { const s = E.e.suya; if (E.util !== "Theirs") { E.util = "Theirs"; E.elige() } a = { que: asa ? "stam" : "smueve", p, k: { ...s }, d: Math.hypot(p[0] - s.x, p[1] - s.y) }; return }
    if (asa) { const v = { ...E.ve(k) }; a = { que: asa, p, k: v, d: Math.hypot(p[0] - v.x, p[1] - v.y), lx: Math.abs(local(p, v)[0]) }; return }
    const i = cual(p), antes = E.sel + E.util; E.sel = i; if (i >= 0) E.util = "Text"
    const doble = i >= 0 && i === ultimo[3] && ev.timeStamp - ultimo[0] < 420 && Math.hypot(ev.clientX - ultimo[1], ev.clientY - ultimo[2]) < 6; ultimo = [ev.timeStamp, ev.clientX, ev.clientY, i]
    if (antes !== E.sel + E.util) E.elige()
    if (doble) { const q = letra(p); if (q) { const m = palabra(q, E.capa.t); E.marca(...m); E.panel(); E.pinta(); a = { que: "marca", m } } return }
    if (E.mar) { E.marca(); E.panel(); E.pinta() }
    if (i >= 0) a = { que: "mueve", p, k: { ...E.ve(E.capa) } }
  }
  hoja.onpointermove = ev => {
    const p = pos(ev); if (!a) { hoja.style.cursor = !E.hay ? "" : foto() ? "grab" : suya(p) || cual(p) >= 0 ? "move" : ""; return }
    if (a.que === "marca") { const q = letra(p); if (q) { E.marca(Math.min(a.m[0], q[0]), Math.max(a.m[1], q[1])); E.pinta() } return }
    const dx = p[0] - a.p[0], dy = p[1] - a.p[1], k = E.capa; if (!a.ya) { if (Math.hypot(dx, dy) < 2) return; a.ya = true; E.apunta() } E.guia = null
    if (a.que === "foto") { E.e.foto.x = a.x + dx; E.e.foto.y = a.y + dy }
    else if (a.que === "smueve") {                                            // cerca de una esquina se queda en ella
      const s = E.e.suya, x = a.k.x + dx, y = a.k.y + dy; s.esq = -1; if (!ev.altKey) for (const q of [0, 1, 2, 3]) { s.esq = q; E.sitio(); if (Math.hypot(s.x - x, s.y - y) < 18) break; s.esq = -1 } if (s.esq < 0) { s.x = Math.round(x); s.y = Math.round(y) }
    }
    else if (a.que === "stam") { const s = E.e.suya; s.tam = Math.round(Math.max(12, Math.min(60, a.k.tam * Math.hypot(p[0] - s.x, p[1] - s.y) / Math.max(8, a.d)))) }
    else if (a.que === "mueve") { let x = Math.round(Math.max(0, Math.min(W, a.k.x + dx))), y = Math.round(Math.max(0, Math.min(H, a.k.y + dy))); const gx = !ev.altKey && Math.abs(x - W / 2) < 6, gy = !ev.altKey && Math.abs(y - H / 2) < 6; if (gx) x = W / 2; if (gy) y = H / 2; E.guia = [gx, gy]; k.x = x; k.y = y }
    else if (a.que === "tam") k.tam = Math.round(Math.max(10, Math.min(260, a.k.tam * Math.hypot(p[0] - a.k.x, p[1] - a.k.y) / Math.max(8, a.d))))
    else if (a.que === "an") k.an = Math.round(Math.max(50, Math.min(170, a.k.an * Math.abs(local(p, a.k)[0]) / Math.max(8, a.lx))))
    else { let g = Math.atan2(p[1] - a.k.y, p[0] - a.k.x) * 180 / Math.PI - Math.atan2(a.p[1] - a.k.y, a.p[0] - a.k.x) * 180 / Math.PI + a.k.rot; g = Math.round((g + 540) % 360 - 180); for (const q of [-180, -90, 0, 90, 180]) if (!ev.altKey && Math.abs(g - q) < 4) g = q; k.rot = g }
    E.pinta()
  }
  hoja.onpointerup = hoja.onpointercancel = () => { if (!a) return; if (a.que === "marca") E.panel(); if (a.ya) { E.guia = null; E.todo() } a = null }
  hoja.addEventListener("wheel", ev => { if (!E.hay) return; const k = E.capa; if (foto()) { ev.preventDefault(); const j = _junta("rueda"); E.cambio(e => { const f = e.foto, z = f.zoom; f.zoom = Math.max(1, Math.min(6, z * Math.exp(-ev.deltaY / 900))); f.x *= f.zoom / z; f.y *= f.zoom / z }, j); E.panel() } else if (E.util === "Theirs" && E.e.suya) { ev.preventDefault(); const j = _junta("rueda"); E.cambio(e => e.suya.tam = Math.round(Math.max(12, Math.min(60, e.suya.tam - Math.sign(ev.deltaY)))), j); E.panel() } else if (E.util === "Text" && k && toca(pos(ev), k)) { ev.preventDefault(); const j = _junta("rueda"); E.cambio(() => k.tam = Math.round(Math.max(10, Math.min(260, E.ve(k).tam * Math.exp(-ev.deltaY / 1500)))), j); E.panel() } }, { passive: false })
  l.onkeydown = ev => {
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key], k = E.util === "Text" && E.capa, s = E.util === "Theirs" && E.e.suya
    if (s) { if (d) { ev.preventDefault(); const n = ev.shiftKey ? 10 : 1; E.cambio(() => { s.esq = -1; s.x += d[0] * n; s.y += d[1] * n }, _junta("teclas")); E.panel() } else if (ev.key === "Delete") E.quitaSuya(); else if (ev.key === "Escape") { E.util = "Text"; E.sel = -1; E.elige() } return }
    if (!k) return
    if (d) { ev.preventDefault(); const n = ev.shiftKey ? 10 : 1; E.cambio(() => { const v = E.ve(k); k.x = Math.max(0, Math.min(W, v.x + d[0] * n)); k.y = Math.max(0, Math.min(H, v.y + d[1] * n)) }, _junta("teclas")); E.barra() } else if (ev.key === "Delete") E.borra(); else if (ev.key === "Escape") { if (E.mar) E.marca(); else E.sel = -1; E.elige() }
  }
}
