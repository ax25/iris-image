"use strict"
// La ventana: registro a la izquierda, imagen en el centro, mensaje a la derecha. El editor esta en editor.js.
const api = new Proxy({}, { get: (_, n) => (...a) => window.pywebview ? window.pywebview.api[n](...a) : window.puente(n, a) })
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c])
const num = n => Number(n).toLocaleString("en-US"), hm = t => new Date(t * 1000).toISOString().slice(11, 16), dia = t => new Date(t * 1000).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }), hoy = t => dia(t) === dia(Date.now() / 1000)
const pon = (e, h) => { if (e._h !== h) { e._h = h; e.innerHTML = h } }
const db = v => `${v < 0 ? "\u2212" : ""}${Math.abs(v)}<i>dB</i>`
let aj = {}, est = {}, gal = [], vista = "edit", sel = null, sigue = true, seg = 60, r = null, col = 0, vgal = 0
// Donde se esta. Recibir: "vivo" (el directo) o "mira" (una linea del registro). Transmitir: "disena" (el editor) o "listo" (r: un mensaje corto, o una imagen mia tal cual). Solo se emite desde los dos ultimos.
const modo = () => vista === "log" ? sel ? "mira" : "vivo" : r ? "listo" : "disena"
const FLOJA = "The last signal was too weak to read"
const nuevos = new Set()                                                     // lo que ha llegado y aun no se ha mirado
const F = $("#ficha"), avisa = (t, c = "") => { $("#aviso").textContent = t || ""; $("#aviso").className = c }
const di = r => { if (r?.error) avisa(r.error); else if (r?.ok) avisa(r.ok, "ok"); return r }
const yo = () => (aj.indicativo || "").toUpperCase(), de = i => gal.find(d => d.id === i)

// ---------- registro
const propia = d => d.tipo === "rx" && d.call === yo()                      // mi propia senal, oida en otro receptor
const para = d => d.msj ? d.msj.a : (d.ficha?.destino || "").toUpperCase()
const clase = d => d.tipo === "tx" || d.call === yo() ? "yo" : para(d) === "CQ" ? "cq" : para(d) && para(d) === yo() ? "mi" : ""
const cruce = d => `${para(d) ? esc(para(d)) + " " : ""}DE `
const QUE = { "PSE HD": "HD", "PSE AGN": "AGN", REPORT: "RPT" }
const cual = n => n != null ? "picture " + n : "the last picture"
const VA = { tx: "Transmitting", cancelled: "Cancelled", failed: "Not sent" }             // una emision mia que no ha acabado, o no bien
const dice = (d, corta) => {                                                          // el mensaje, en una linea
  if (d.va) return VA[d.va]
  if (d.msj) return corto(d.msj)
  const f = d.ficha || {}; return [f.num != null ? "Picture " + f.num : "Picture", propia(d) ? "heard back" : d.otra ? "sent again" : corta ? "" : f.locator, f.rsv ? "RSV " + f.rsv : "", f.pide === "PSE HD" ? "asks for HD" : f.pide === "PSE AGN" ? "asks for a repeat" : "", d.sin_ficha ? "details not decoded" : ""].filter(Boolean).join(", ")
}
const corto = m => (m.pide === "REPORT" ? ["Report", cual(m.num)] : [`Please ${m.pide === "PSE HD" ? "send" : "repeat"} ${cual(m.num)}${m.pide === "PSE HD" ? " in HD" : ""}`]).concat(m.snr != null && m.snr !== "" ? m.snr + " dB" : [], m.rsv ? "RSV " + m.rsv : []).join(", ")
const foto = d => !d ? "" : !d.msj ? d.id : de(d.img) ? d.img : ""
function oida(d) {                                                            // con cuanto recibieron una imagen mia
  if (d.tipo !== "tx" || d.msj || d.va) return null
  const v = gal.filter(x => x.tipo === "rx" && x.t > d.t && para(x) === yo() && (x.msj ? x.img === d.id && x.msj.snr != null : x.ficha?.snr != null && (para(d) === "CQ" || para(d) === x.call) && !gal.some(y => y.tipo === "tx" && !y.msj && !y.va && y.t > d.t && y.t < x.t)))
  return v.length ? { snr: v[0].msj ? v[0].msj.snr : v[0].ficha.snr, call: v[0].call } : null
}
function lista(arriba) {                                                      // lo mas nuevo, arriba
  const L = $("#lista"), marca = modo() === "disena" ? E.e.suya?.id : r ? r.id : sel, y = L.scrollTop, fija = arriba || y < 30 ? null : [...L.children].find(e => e.dataset.i && e.offsetTop + e.offsetHeight > L.offsetTop + y), dy = fija && fija.offsetTop - y, ver = gal.filter(d => !d.viejo), v = ver.slice(0, 300), ocultos = gal.length - ver.length
  let h = v.map(d => { const o = oida(d), s = d.tipo === "rx" ? d.snr : o?.snr; return `<div class="q ${clase(d)} ${marca === d.id ? "on" : ""} ${nuevos.has(d.id) ? "nue" : ""}" data-i="${d.id}" tabindex="0" ${o ? `title="${esc(o.call)} received it at ${o.snr} dB"` : ""}>${d.msj ? `<div class="tx">${QUE[d.msj.pide]}</div>` : `<img src="/g/${d.id}.png" loading="lazy" alt="">`}<div class="l"><span>${cruce(d)}</span><b>${esc(d.call)}</b><p>${esc(dice(d))}</p></div><div class="h">${hoy(d.t) ? hm(d.t) : dia(d.t)}</div><div class="n">${s != null ? db(s) : ""}</div></div>` }).join("")
  const w = est.vivo; if (w) { const d = { ...w, tipo: "rx" }; h = `<div class="q ${clase(d)} ${modo() === "vivo" ? "on" : "nue"}" data-i="" tabindex="0"><img src="/vivo/0.png?${w.version}" alt=""><div class="l"><span>${cruce(d)}</span><b>${esc(w.call)}</b><p>Receiving</p></div><div class="h">${hm(Date.now() / 1000)}</div><div class="n">${w.snr != null ? db(w.snr) : ""}</div></div>` + h }
  pon(L, h || `<p class="nada">${ocultos ? "Nothing new yet." : "What you send and receive appears here."}</p>`)
  for (const e of L.querySelectorAll(".nue")) e.style.animationDelay ||= -(Date.now() % 1200) + "ms"             // todas a la vez, y sin saltos aunque la lista se rehaga
  $("#cab small").textContent = ver.length || ""; $("#vacia").hidden = !ver.length; $("#viejos").hidden = !ocultos; $("#viejos").textContent = `Show ${ocultos} older`
  const m = fija && [...L.children].find(e => e.dataset.i === fija.dataset.i); L.scrollTop = m ? m.offsetTop - dy : fija ? y : 0      // si se estaba mirando mas abajo, no se mueve
}
function elige(i, mio = true) {                                               // mio: lo ha elegido la persona, y entonces no se cambia solo
  sel = i || null; sigue = !(mio && sel); r = null; nuevos.delete(sel); ve("log")
}
$("#vacia").onclick = () => vacia(true); $("#viejos").onclick = () => vacia(false)
async function vacia(si) { di(await api.vacia(si)); if (si && vista === "log" && sel) elige(null) }              // solo se dejan de ver: siguen contando para sumar repeticiones y para los informes
$("#lista").onclick = ev => { const f = ev.target.closest(".q"); if (f) { elige(f.dataset.i); [...$("#lista").children].find(e => e.dataset?.i === f.dataset.i)?.focus({ preventScroll: true }) } }
$("#lista").onkeydown = ev => {
  const f = ev.target.closest(".q"); if (!f) return; if (ev.key === "Enter") return elige(f.dataset.i)
  const n = ev.key === "ArrowDown" ? f.nextElementSibling : ev.key === "ArrowUp" ? f.previousElementSibling : null; if (!n) return
  ev.preventDefault(); const i = n.dataset.i; elige(i); const m = [...$("#lista").children].find(e => e.dataset.i === i); m?.focus({ preventScroll: true }); m?.scrollIntoView({ block: "nearest" })
}
$("#modo").onclick = ev => {
  const m = ev.target.closest("button")?.dataset.m, n = !est.vivo && est.senal == null && gal.find(d => nuevos.has(d.id))
  if (m === "log") elige(n ? n.id : null, false); else if (m && modo() !== "disena") { if (hecho) aCualquiera(); disena() }
}
const disena = () => { r = null; ve("edit") }, prepara = q => { r = q; ve("edit") }
$("#radio").onclick = () => $("#radio").className === "va" ? ajustes() : elige(null)
$("#wav").onclick = async () => { const x = await api.abre_grabacion(); if (!x) return; elige(null); abreAudio(x) }

// ---------- que se ve
function ve(v) {
  vista = v; if (v === "edit") sel = null; const e = modo() === "disena"
  for (const [q, s] of [["#pills", e], ["#dis", e], ["#est", e], ["#ficha", e], ["#prx", !e]]) $(q).hidden = !s
  $("#cuerpo").scrollTop = 0; avisa(""); if (e) { E.barra(); E.pinta(); E.panel(); E.tira() } else panel(); lista(); refresca(); guarda()
}
async function abre(f) { if (!f) return; try { await E.carga(f); if (modo() !== "disena") disena(); refresca() } catch (e) { avisa(e.message) } }
$("#fich").onchange = ev => { abre(ev.target.files[0]); ev.target.value = "" }
const trae = ev => [...ev.dataTransfer?.types || []].includes("Files")
addEventListener("dragover", ev => { if (trae(ev)) { ev.preventDefault(); $("#soltar").hidden = false } }); addEventListener("dragleave", ev => { if (!ev.relatedTarget) $("#soltar").hidden = true })
addEventListener("drop", ev => { if (!trae(ev)) return; ev.preventDefault(); $("#soltar").hidden = true; abre(ev.dataTransfer.files[0]) })
addEventListener("paste", ev => { const f = [...ev.clipboardData.files][0]; if (f) abre(f) })
addEventListener("keydown", ev => {
  if (document.querySelector("dialog[open]")) return; const k = ev.key.toLowerCase(), t = ev.target.matches("textarea,input:not([type=range]):not([type=checkbox]):not([type=color])")
  const e = modo() === "disena"
  if (e && ev.ctrlKey && !t && (k === "z" || k === "y")) { ev.preventDefault(); k === "y" || ev.shiftKey ? E.vuelve(E.reh, E.hist) : E.vuelve(E.hist, E.reh) }
  if (e && ev.ctrlKey && !t && k === "d") { ev.preventDefault(); E.dobla() }
  if (k === "escape") { if (vista === "log") elige(null); else if (r) elige(r.id) }
})
$("#vacio").onclick = ev => { const a = ev.target.dataset.a; if (a === "foto") $("#fich").click(); if (a === "color") { E.util = "Photo"; E.cambio(e => e.foto.fondo = 0); E.todo(); refresca() } if (a === "ajustes") ajustes() }

// ---------- el iris: lo que oye el receptor, en redondo. El angulo es la frecuencia (0 Hz arriba, 3000 abajo, igual a los dos lados) y el radio el tiempo: nace en la pupila y sale hacia fuera
const NT = 170, oido = new Uint8Array(NT * 128), cola = []; let punta = 0
const TONOS = [[5, 20, 27], [12, 74, 94], [28, 146, 168], [104, 214, 222], [255, 186, 72], [255, 244, 220]], TINTE = Array.from({ length: 256 }, (_, i) => { const x = i / 255 * 5, a = Math.min(4, x | 0), f = x - a; return TONOS[a].map((v, k) => v + (TONOS[a + 1][k] - v) * f) })
const HEBRA = Array.from({ length: 512 }, (_, i) => { const a = Math.sin(i * 12.9898) * 43758.5453; return a - Math.floor(a) })
function mapa(c, pupila) {                                                    // para cada punto: que instante, que frecuencia, cuanta luz y las hebras de fondo, que se ven tambien en silencio
  const n = c.width, q = new Int32Array(n * n).fill(-1), hebras = new Uint8Array(n * n), g = c.getContext("2d"), im = g.createImageData(n, n)
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const dx = x + .5 - n / 2, dy = y + .5 - n / 2, p = Math.hypot(dx, dy) / (n / 2), i = y * n + x; if (p < pupila || p > 1) continue
    const u = (p - pupila) / (1 - pupila); q[i] = Math.min(NT - 1, u * NT | 0) << 7 | Math.min(127, Math.atan2(Math.abs(dx), -dy) / Math.PI * 128 | 0)
    const w = (Math.atan2(dy, dx) / Math.PI + 1) * 180 + Math.sin(u * 5) * 2, k = w | 0, m = HEBRA[k % 360] + (HEBRA[(k + 1) % 360] - HEBRA[k % 360]) * (w - k); hebras[i] = (18 + 62 * m * m) * (1 - .55 * u) + 26 * Math.max(0, 1 - u * 5)
    im.data[i * 4 + 3] = 255 * Math.min(1, u * 18) * Math.min(1, (1 - u) * 3)
  }
  return () => { const D = im.data; for (let i = 0; i < q.length; i++) { const k = q[i]; if (k < 0) continue; const p = TINTE[Math.min(255, hebras[i] + oido[(punta - (k >> 7) + NT) % NT << 7 | k & 127])], o = i * 4; D[o] = p[0]; D[o + 1] = p[1]; D[o + 2] = p[2] } g.putImageData(im, 0, 0) }
}
const ojito = mapa($("#ojo"), .3), ojazo = mapa($("#iris"), .36)
function traga(k) { const a = punta; punta = (punta + 1) % NT; for (let i = 0; i < 128; i++) oido[punta * 128 + i] = oido[a * 128 + i] * .45 + k.charCodeAt(i) * .55 }
function columnas(b) { const d = atob(b), n = d.length / 128; for (let i = Math.max(0, n - NT); i < n; i++) cola.push(d.slice(i * 128, i * 128 + 128)); while (cola.length > 8) traga(cola.shift()) }
setInterval(() => { if (!cola.length || document.hidden) return; traga(cola.shift()); ojito(); if (!$("#iris").hidden) { ojazo(); ambiente() } }, 80)

// ---------- la ventana coge la luz de la imagen que ensena
const luz = $("#amb").getContext("2d"); let _la = 0
function ambiente() {
  if (_la) return; _la = setTimeout(() => { _la = 0; const f = $("#foto"), c = modo() === "disena" ? E.hay && $("#lienzo") : !f.hidden ? f.complete && f.naturalWidth && f : !$("#iris").hidden && $("#iris"); luz.clearRect(0, 0, 32, 24); if (!c) return; if (c !== $("#iris")) return luz.drawImage(c, 0, 0, 32, 24)
    const m = c.getBoundingClientRect(), w = innerWidth, h = innerHeight, l = m.width * 1.35, x = (m.left + m.right - l) / 2, y = (m.top + m.bottom - l) / 2; luz.drawImage(c, (x / w + .12) / 1.24 * 32, (y / h + .12) / 1.24 * 24, l / w / 1.24 * 32, l / h / 1.24 * 24)          // el halo, justo detras del iris
  }, 120)
}
$("#foto").onload = ambiente; E.tras = ambiente

// ---------- lo recibido y la respuesta
const ultima = c => gal.find(d => d.tipo === "rx" && !d.msj && d.call === c), sabe = c => gal.find(d => d.tipo === "rx" && !d.msj && d.call === c && d.ficha?.locator)
const FIJOS = () => ({ locator: aj.locator, nombre: aj.nombre, watts: aj.watts, hora: "ahora" })                 // salen de Settings
const pie = d => { const u = d.msj ? ultima(d.call) : d; return { id: d.id, a: d.call, num: u?.ficha?.num ?? "", snr: (u || d).snr, rsv: "595", img: u?.id || null } }        // para contestar a quien envio d
function repite(d) {                                                          // la misma emision otra vez: la mia, o la que me piden
  const m = d.msj; if (d.tipo === "tx") return m ? { id: d.id, que: m.pide, a: m.a, num: m.num ?? "", snr: m.snr ?? "", rsv: m.rsv || "", img: d.img } : { id: d.id, que: "FOTO", misma: d.id, seg: d.seg, a: para(d) || "CQ", num: d.ficha?.num ?? "", numMia: d.va ? aj.num : undefined, snr: d.ficha?.snr ?? "", rsv: d.ficha?.rsv || "" }
  const mia = m && para(d) === yo() && m.pide !== "REPORT" && de(d.img); return mia ? { ...pie(d), que: "FOTO", misma: mia.id, seg: m.pide === "PSE HD" ? 60 : mia.seg, numMia: mia.ficha?.num, snr: d.snr } : null
}
const mensajeDe = () => ({ a: r.a, pide: r.que, num: r.num, snr: r.snr, rsv: r.que === "REPORT" ? r.rsv : "" })
const llama = d => { const a = para(d); return !a ? d.sin_ficha ? "Reading the details" : "" : a === "CQ" ? "Calling CQ" : a === yo() ? "Calling you" : "Calling " + a }
function dicho(d, vivo) {                                                           // lo que dice la linea elegida
  const f = d.ficha || {}, tx = d.tipo === "tx", m = d.msj, s = m && !tx ? sabe(d.call) : d, p = s?.ficha || {}, o = tx ? oida(d) : null, mio = para(d) === yo(), su = tx || m || !mio ? null : f.snr
  return `<div class="blo"><h2><span>${cruce(d)}</span><b>${esc(d.call)}</b></h2><p>${esc(vivo ? llama(d) : dice(d, true))}</p>` + [
    tx ? "" : [p.nombre, p.locator, !m && f.watts ? num(f.watts) + " W" : ""].filter(Boolean).join(", "), s?.km != null && !propia(d) ? `${num(s.km)} km, bearing ${s.rumbo}°` : "",
    su != null ? `Hears you at ${su} dB` : "", o ? `${o.call} received it at ${o.snr} dB` : "", !tx && d.suma > 1 ? `Sum of ${d.suma} receptions` : "",
    vivo && f.num != null ? "Picture " + f.num : "", mio && !tx && m && m.pide !== "REPORT" && !foto(d) ? "That picture is no longer in your log" : ""].filter(Boolean).map(x => `<p class="g">${esc(x)}</p>`).join("") + `</div>`
}
const casilla = (k, v, n, et, ph = "?") => `<input data-c="${k}" value="${esc(v)}" maxlength="${n}" aria-label="${et}" placeholder="${ph}">`
function panel() {                                                            // lo que se mira, o el mensaje preparado: una frase que se escribe encima y no se rehace mientras tanto
  const P = $("#prx"), v = est.vivo, m = modo()
  if (m !== "listo") return pon(P, m === "mira" ? dicho(de(sel)) : v ? dicho({ ...v, tipo: "rx" }, true) : "")
  const db_ = `<span>${casilla("snr", r.snr, 3, "SNR in dB")} dB</span>`, rs = `, <span>RSV ${casilla("rsv", r.rsv, 3, "RSV")}</span>`, n = casilla("num", r.num, 3, "Picture number", "last"); P._h = null
  pon(P, `<form class="frase" autocomplete="off" spellcheck="false"><p>${casilla("a", r.a, 10, "To")} DE <b>${esc(yo() || "?")}</b></p><p>`
    + (r.misma ? `Picture ${esc(r.numMia ?? r.num)} again` + (r.a.toUpperCase() === "CQ" ? "" : `, ${db_}${rs}`) : r.que === "REPORT" ? `Report, picture ${n}, ${db_}${rs}` : `Please ${r.que === "PSE HD" ? "send" : "repeat"} picture ${n}${r.que === "PSE HD" ? " in HD" : ""}, ${db_}`) + `</p></form>`)
}
$("#prx").addEventListener("input", ev => { const c = ev.target.dataset.c; if (!c || !r) return; r[c] = ev.target.value; guarda() })
$("#prx").addEventListener("submit", ev => ev.preventDefault())
let hecho = false, delEditor = false                                          // hecho: a quien pone en Transmit ya se le envio su imagen
const aCualquiera = () => { hecho = false; va({ a: "CQ", snr: "", rsv: "" }); if (E.e.suya) E.quitaSuya() }
E.escrito = k => {                                                            // lo que se teclea se ve tal cual; y si con ese corresponsal ya se acabo, un CQ es una llamada nueva
  const cq = /^\s*CQ(?![\w/])/i.test(k.t); if (cq && hecho) { aCualquiera(); refresca() }
  if (cq && !aCQ()) k.tal = true; else delete k.tal
}
function va(q) { F.destino.value = q.a; F.snr.value = q.snr; F.rsv.value = q.rsv }
function contesta(d) {                                                        // al editor, con su destinatario y su imagen en una esquina
  const q = pie(d); if (q.a !== F.destino.value.trim().toUpperCase()) for (const k of E.e.capas) delete k.tal
  hecho = false; va(q); if (q.img) E.ponSuya(q.img, q.a); disena(); if (E.hay && E.e.suya) { E.util = "Theirs"; E.elige() }
}

async function abreAudio(r) {                                                // MP3 y demas: los descomprime el navegador y vuelven como sonido
  if (!r || !r.lee) return di(r)
  avisa("Reading the recording", "nota")
  let x
  try { x = await new OfflineAudioContext(1, 1, 12000).decodeAudioData(await (await fetch("/grabacion/" + r.lee)).arrayBuffer()) }
  catch { return di({ error: "This audio file cannot be read" }) }
  if (x.duration > 1800) return di({ error: "The recording is longer than 30 minutes" })
  const c = Array.from({ length: x.numberOfChannels }, (_, i) => x.getChannelData(i)), N = 600000
  for (let a = 0; a < x.length || !a; a += N) {
    const n = Math.min(N, x.length - a), p = new Int16Array(n)
    for (let i = 0; i < n; i++) { let v = 0; for (const k of c) v += k[a + i]; p[i] = Math.max(-1, Math.min(1, v / c.length)) * 32767 }
    const b = new Uint8Array(p.buffer); let t = ""; for (let i = 0; i < b.length; i += 32768) t += String.fromCharCode(...b.subarray(i, i + 32768))
    const e = await api.audio_leido(r.lee, btoa(t), a + N >= x.length); if (e && e.error) return di(e)
  }
  avisa("")
}
const aCQ = () => /^(CQ)?$/i.test(F.destino.value.trim())
const ficha = () => ({ destino: F.destino.value.trim() || "CQ", snr: aCQ() ? "" : F.snr.value, rsv: aCQ() ? "" : F.rsv.value, num: aj.num, ...FIJOS() })
const otraVez = () => ({ destino: r.a, snr: r.snr, rsv: r.rsv, num: r.numMia ?? de(r.misma)?.ficha?.num, ...FIJOS() })
F.oninput = () => { hecho = false; refresca(); guarda(); E.pinta(); E.panel() }; F.onsubmit = ev => ev.preventDefault()
$("#acq").onclick = () => { aCualquiera(); F.oninput() }
$("#seg").onclick = ev => { const s = +ev.target.dataset.s; if (!s) return; if (r) { r.seg = s; guarda() } else { seg = s; api.ajusta({ seg }) } refresca() }
function refresca() {
  const v = est.vivo, tx = est.tx, m = modo(), d = m === "mira" ? de(sel) : null, e = m === "disena", aire = tx?.que === "tx", f = $("#foto"); let h = "", vac = "", src = "", dur = 0, dura = ""
  const queda = tx ? `${Math.max(0, Math.round(tx.total - tx.s))} s left` : "", bot = (b, t, c = "", x = "") => `<button class="${c}" data-b="${b}" ${x}>${t}</button>`, sale = (b, no) => bot(b, "Transmit<span></span>", "m", no)
  const solo = m === "vivo" && !v
  document.body.className = (solo ? "solo " : "") + (aire ? "tx" : "")
  if (e) {
    dur = seg; dura = `${seg + 9} s`; h = sale("emite", E.hay ? "" : "disabled") + (E.hay ? `<div class="mas">${bot("previa", "Preview", "sutil")}</div>` : "")
    if (!E.hay) vac = `<div><b>Start with a photo</b>Choose it, drop it here or paste it</div><div><button class="t" data-a="foto">Choose photo</button><button data-a="color">Plain color</button></div>`
  } else if (m === "listo") {
    const i = r.misma || de(r.img)?.id; if (i) src = `/g/${i}.png`; else vac = `<div><b>${esc(corto(mensajeDe()))}</b></div>`
    if (r.misma) { dur = r.seg; dura = `${r.seg + 9} s`; h = sale("repite") } else { dura = "7 s"; h = sale("mensaje") }
    h += `<div class="mas">${r.misma ? bot("previa", "Preview", "sutil") : ""}${bot("vuelve", "Cancel", "sutil")}</div>`
  } else if (d) {                                                             // mirar: desde aqui no se emite nada, solo se prepara
    const otra = repite(d), tuya = d.tipo === "tx" || propia(d), p = d.msj ? "" : bot("guarda", "Save picture", "sutil"), a = [], g = "t uno"
    if (foto(d)) src = `/g/${foto(d)}.png`; else vac = `<div><b>${esc(dice(d))}</b></div>`
    if (d.tipo === "tx") { h = bot("otra", "Send again", g); if (!d.msj) a.push(bot("edita", "Edit a copy")) }
    else if (!tuya) { h = otra ? bot("otra", `Send picture ${esc(otra.numMia ?? "")} again`, g) : bot("contesta", "Reply with a picture", g); if (otra) a.push(bot("contesta", "Reply with a picture")); else if (!d.msj) a.push(bot("informa", "Report only"), bot("pide", "Ask to repeat")) }
    h += (a.length ? `<div class="dos">${a.join("")}</div>` : "") + `<div class="mas">${p}${bot("quita", "Remove", "sutil")}</div>`
  } else if (v) src = `/vivo/0.png?${v.version}`
  else if (tx) vac = `<div><b>Paused</b>${queda}</div>`
  else vac = est.audio === "ok" ? `<div><b>${est.senal != null ? "Signal detected" : "Listening"}</b></div>` : `<div><b>${est.audio === "off" ? "Choose the receiver audio" : "No receiver audio"}</b>${est.audio === "off" ? "" : esc(est.audio)}</div><button class="t" data-a="ajustes">Open Settings</button>`
  const ojo = solo && (est.audio === "ok" || !!tx), nace = !$("#iris").hidden && !!v && m === "vivo"
  if (tx) { h = bot("para", "Stop<span></span>", "stop"); dur = 0; dura = queda }
  pon($("#acc"), h); const s2 = $("#acc .m span, #acc .stop span"); if (s2 && s2.textContent !== dura) s2.textContent = dura; if (tx) $("#acc .stop").style.setProperty("--p", tx.s / tx.total * 100 + "%")
  $("#seg").hidden = !dur; for (const b of $("#seg").children) { b.classList.toggle("on", +b.dataset.s === dur); b.setAttribute("aria-pressed", +b.dataset.s === dur) }
  if (e) { pon($("#txa"), esc(yo() || "?")); $("#acq").hidden = $("#rep").hidden = aCQ() }
  const ab = $("#aviso"), pi = solo ? $("#der") : $("#pie"); if (ab.parentNode !== pi) pi.insertBefore(ab, pi === $("#der") ? pi.firstChild : $("#acc"))                              // sin panel derecho, los avisos van arriba: nunca encima de la imagen
  const pega = !tx && est.pega && h.includes('class="m"') ? est.pega : ""; if (tx || !pega && ab.className === "nota") avisa(""); else if (pega && !ab.textContent) avisa(pega, "nota")
  pon($("#vacio"), vac); $("#vacio").className = ojo ? "pupila" : ""; if ($("#iris").hidden === ojo) { $("#iris").hidden = !ojo; if (ojo) ojazo(); ambiente() }
  if (f.hidden !== !src) { f.hidden = !src; ambiente() } if (src && f.getAttribute("src") !== src) f.src = src; if (nace) { f.classList.remove("nace"); f.offsetWidth; f.classList.add("nace") } else if (m !== "vivo") f.classList.remove("nace"); $("#hoja").hidden = !e || !E.hay
  const w = $("#wav"), lee = est.fichero, pc = lee?.total ? Math.round(100 * lee.s / lee.total) : 0, wt = lee ? `Reading the recording, ${pc}%` : "Open recording"; w.disabled = !!(lee || tx); if (w.textContent !== wt) w.textContent = wt; w.style.setProperty("--p", lee ? pc + "%" : "0%")
  recibe(v, m, tx); $('#modo [data-m="edit"]').classList.toggle("on", vista === "edit"); for (const b of $("#modo").children) b.setAttribute("aria-pressed", (b.dataset.m === "edit") === (vista === "edit"))
  const mal = est.audio !== "ok" ? "No receiver audio" : est.nivel < -70 ? "Receiver is silent" : est.nivel > -1 ? "Receiver is too loud" : est.control && !est.radio ? `${est.control} is off` : ""          // que hace la radio, estes donde estes
  $("#radio").className = tx ? "" : mal ? "va" : ""
  $("#radio b").textContent = aire ? `TX  ${queda}` : tx ? `Playing, ${queda}` : mal || `RX  ${est.khz ? est.khz.toFixed(1) + " " + (est.modo || "").toUpperCase() : ""}`
  $("#baj").hidden = $("#ver").hidden = !!tx; novedad(); $("#alto2").hidden = !tx
}
function recibe(v, m, tx) {                                                    // el boton Receive: se enciende en cuanto entra algo, estes donde estes
  const b = $('#modo [data-m="log"]'), llega = !tx && (v || est.senal != null), fal = v ? Math.max(0, Math.round(v.seg - v.s)) : 0, n = !llega && nuevos.size || "", t = !llega ? "Receive" : v ? `${para(v) ? para(v) + " " : ""}DE ${v.call}` : "Signal detected", q = v ? fal + " s" : ""
  b.className = llega ? "llega" : m === "vivo" || m === "mira" && sigue ? "on" : m === "mira" ? "mira" : ""; b.style.setProperty("--x", v ? Math.min(100, v.s / v.seg * 100) + "%" : "0%"); b.title = llega ? "Watch it live" : n ? `${n} new` : m === "mira" ? "Back to live reception" : ""
  const [a, c] = b.children; if (a.textContent !== t) a.textContent = t; if (c.textContent !== q) c.textContent = q; if (n) b.dataset.n = n; else delete b.dataset.n
}
// ---------- como llegaria, como mucho: la emision de verdad leida por el receptor, sin ruido ni canal
let pv = null
async function previa() {
  const p = pv = { ve: r ? r.seg : seg }; if (r) p[0] = `/g/${r.misma}.png`; else { await E.listaSuya(); p[0] = E.exporta() }
  if (pv !== p) return; const u = r ? "g:" + r.misma : p[0], f = r ? otraVez() : ficha(); pintaPrevia(); $("#dp").showModal()
  for (const s of [p.ve, 90 - p.ve]) api.previa(u, f, s).then(x => x, e => ({ error: String(e) })).then(x => { p[s] = x?.png || ""; p["e" + s] = x?.error || "The preview could not be made"; if (pv === p) pintaPrevia() })
}
function pintaPrevia() {
  const s = pv.ve, u = pv[s], im = $("#dp img"); im.src = u || pv[0]; im.className = u ? "" : "va"
  $("#dp p").textContent = !s ? "What you send" : u ? "The best it can arrive, with a perfect signal" : u === "" ? pv["e" + s] : "Calculating"
  for (const b of $("#dp .tabs").children) { b.classList.toggle("on", +b.dataset.p === s); b.setAttribute("aria-pressed", +b.dataset.p === s) }
}
$("#dp").onclick = ev => { const s = ev.target.dataset.p; if (s === "x") $("#dp").close(); else if (s) { pv.ve = +s; pintaPrevia() } }
$("#dp").onclose = () => { pv = null; $("#dp img").removeAttribute("src") }
const pregunta = (q, f) => { const d = $(q); d.returnValue = ""; d.showModal(); d.onclose = () => { if (d.returnValue === "si") f() } }
$("#alto2").onclick = () => api.para()
$("#acc").onclick = async ev => {
  const o = ev.target.closest("button"), b = o?.dataset.b, d = de(sel); if (!b) return; if (b === "para") return api.para()
  if (b === "contesta") return contesta(d); if (b === "otra") return prepara(repite(d)); if (b === "vuelve") return elige(r.id); if (b === "previa") return previa()
  if (b === "informa") return prepara({ ...pie(d), que: "REPORT" }); if (b === "pide") return prepara({ ...pie(d), que: "PSE AGN" })
  avisa(""); o.disabled = true; $("#acc")._h = null
  delEditor = b === "emite"
  if (b === "emite") { await E.listaSuya(); di(await api.emite(E.exporta(), ficha(), seg)) }
  if (b === "mensaje") di(await api.mensaje(mensajeDe(), r.img))
  if (b === "repite") di(await api.emite("g:" + r.misma, otraVez(), r.seg))
  if (b === "edita") { const q = repite(d); await E.carga(await (await fetch(`/g/${q.misma}.png`)).blob(), { efecto: "Original", ...LUZ0, ...structuredClone(EXTRAS0) }); E.e.capas = []; E.e.marco.n = "None"; E.e.suya = null; E.sel = -1; hecho = false; va(q); disena(); avisa("Undo brings your previous design back.", "ok") }
  if (b === "guarda") di(await api.exporta(d.id))
  if (b === "quita") { $("#dqt").textContent = "It moves to the folder galeria\\deleted, inside the data folder, so you can still recover it."; pregunta("#dq", async () => { await api.quita(d.id); elige(null) }) }
  o.disabled = false; refresca()
}
E.guardaDiseno = () => { $("#dn input").value = ""; pregunta("#dn", async () => { const x = di(await api.guarda_diseno($("#dn input").value, { ...E.e, suya: null }, E.mini(), !!E.foto && E.e.foto.fondo < 0)); if (x.disenos) { E.disenos = x.disenos; E.tira() } }) }
E.quitaDiseno = i => { $("#dqt").textContent = "It moves to the folder disenos\\deleted, inside the data folder, so you can still recover it."; pregunta("#dq", async () => { const x = di(await api.quita_diseno(i)); if (x.disenos) { E.disenos = x.disenos; E.tira() } }) }

// ---------- ajustes
const A = $("#dlg form")
async function ajustes() {
  const d = await api.dispositivos(), op = (v, x) => `<option value="">Not chosen</option>` + [...new Set(x ? [...v, x] : v)].map(n => `<option ${n === x ? "selected" : ""}>${esc(n)}</option>`).join("")
  A.entrada.innerHTML = op(d.entradas, aj.entrada); A.salida.innerHTML = op(d.salidas, aj.salida)
  for (const k of ["indicativo", "locator", "nombre", "watts", "nivel", "control", "tci", "cat", "baudios", "hamlib", "linea", "plan"]) A[k].value = aj[k]; A.puerto.innerHTML = op(d.puertos, aj.puerto); $("#pcat").innerHTML = ["127.0.0.1:13013", ...d.puertos].map(p => `<option>${esc(p)}</option>`).join(""); A.control.onchange(); A.nivel.oninput(); $("#amal").textContent = ""; $("#dlg").showModal()
}
const CONTROL = { tci: "Turn on the TCI server in your SDR program.", cat: "Works with Kenwood, Elecraft and Thetis. Thetis uses 127.0.0.1:13013.", hamlib: "Works with most Icom, Yaesu and other radios. Start rigctld first.", serial: "The radio does not report its frequency, so the band plan is not checked.", vox: "The program only plays the audio. Your radio switches by VOX, or you press PTT. The band plan is not checked." }
A.control.onchange = () => { for (const l of A.querySelectorAll("[data-de]")) l.hidden = !l.dataset.de.split(" ").includes(A.control.value); $("#acon").textContent = CONTROL[A.control.value] + " Use USB, a transmit filter from 250 to 2750 Hz, and no compressor or equaliser." }
A.nivel.oninput = () => A.nivel.nextSibling.textContent = A.nivel.value + "%"
A.onkeydown = ev => { if (ev.key === "Enter" && ev.target.matches("input")) { ev.preventDefault(); $("#aok").click() } }
$("#aok").onclick = async () => {
  const d = Object.fromEntries(new FormData(A)); d.nivel = +d.nivel; const r = await api.ajusta(d); if (r.error) return $("#amal").textContent = r.error
  aj = r.ajustes; $("#dlg").close(); vgal = 0; E.tira(); E.pinta(); E.panel(); lista(); refresca()
}
$("#baj").onclick = ajustes

// ---------- acerca de, version y actualizaciones
let version = "", instalado = false
function novedad() {
  const a = est.act || {}, b = $("#ver"), t = a.estado === "lista" ? "Update to " + a.nueva : a.estado === "mano" ? a.nueva + " available" : "v" + version, h = a.estado === "lista" || a.estado === "mano"
  if (b.textContent !== t) b.textContent = t; b.classList.toggle("hay", h)
  if (!$("#da").open) return
  const q = !instalado ? "Running from the source code: it does not update itself." : { baja: `Downloading version ${a.nueva}, ${a.parte}%`, lista: `Version ${a.nueva} is ready. ${aj.actualiza ? "It will be installed when you close the program, or restart now." : "Restart to install it."}`, mano: `Version ${a.nueva} is available. Please install it from the download page.`, error: "Could not check for updates. It will try again later." }[a.estado] || (a.vista ? "You have the latest version." : "")
  if ($("#act").textContent !== q) $("#act").textContent = q
  const o = $("#abu"), n = a.estado === "lista" ? "Restart and update" : a.estado === "mano" ? "Download page" : "Check now"; if (o.textContent !== n) o.textContent = n; o.hidden = !instalado || a.estado === "baja"
}
$("#ver").onclick = () => { $("#av").textContent = version; $("#aau").checked = aj.actualiza; $("#da").showModal(); novedad() }
$("#aau").onchange = async () => { const r = await api.ajusta({ actualiza: $("#aau").checked }); if (r.ajustes) aj = r.ajustes; novedad() }
$("#abu").onclick = async () => { const e = est.act?.estado; if (e === "lista") { $("#abu").disabled = true; const r = await api.reinicia(); $("#abu").disabled = false; if (r?.error) $("#act").textContent = r.error } else if (e === "mano") api.abre_enlace("version"); else { $("#act").textContent = "Checking"; await api.busca_version() } }
$("#da .enl").onclick = ev => { const l = ev.target.dataset.l; if (l === "datos") api.abre_datos(); else if (l) api.abre_enlace(l) }

// ---------- guardar como esta todo, para volver a abrirlo igual
let tg = 0, ultimo = "", listo = false, subiendo = Promise.resolve()
const ESTADO = () => ({ v: 2, vista, sel, sigue, r, hecho, nuevos: [...nuevos], util: E.util, capa: E.sel, e: E.e, campos: Object.fromEntries(new FormData(F)) })
function guarda() { if (!listo || tg) return; tg = setTimeout(async () => { tg = 0; const s = ESTADO(), j = JSON.stringify(s); if (j === ultimo) return; ultimo = j; di(await api.guarda_estado(s)) }, 250) }
E.cambia = () => { E.barra(); if (modo() === "disena") refresca(); guarda() }
E.avisa = avisa
E.claves = () => ({ MYCALL: yo(), CALL: F.destino.value.trim().toUpperCase(), LOC: (aj.locator || "").toUpperCase(), REPORT: aCQ() ? "" : [F.rsv.value.trim(), F.snr.value.trim() && F.snr.value.trim() + " dB"].filter(Boolean).join(", ") })
E.cambiaFoto = () => {                                                        // el fichero original, tal cual, para que al abrir salga identica
  const f = E.fich; subiendo = subiendo.then(async () => {
    if (E.fich !== f) return; const b = f ? new Uint8Array(await f.arrayBuffer()) : new Uint8Array(0), N = 1.5e6
    for (let a = 0; a < b.length || !a; a += N) { const q = b.subarray(a, a + N); let t = ""; for (let i = 0; i < q.length; i += 32768) t += String.fromCharCode(...q.subarray(i, i + 32768)); const x = await api.guarda_foto(btoa(t), !a, a + N >= b.length); if (x?.error) return di(x) }
  }).catch(e => avisa("The photo could not be kept for the next start: " + e.message))
}

// ---------- marcha
async function late() {
  try {
    const x = await api.estado(col, vgal), habia = est.vivo, oia = est.senal, salia = est.tx; est = x; if (x.col < col) col = 0; columnas(x.cascada); col = x.col
    if (x.galeria) {
      const antes = new Set(gal.map(d => d.id)); gal = x.galeria; vgal = x.vgal; for (const d of gal) if (d.tipo === "rx" && !antes.has(d.id)) nuevos.add(d.id); for (const i of nuevos) if (!de(i) || de(i).viejo) nuevos.delete(i)
      if (sel && (!de(sel) || de(sel).viejo)) { sel = null; sigue = true } if (r && !de(r.id)) { r = null; if (vista === "edit") disena() } const g = await api.inicio(); aj.num = g.ajustes.num
    }
    if (salia?.que !== "tx" && x.tx?.que === "tx") { const d = gal.find(d => d.va === "tx"); if (d) elige(d.id, false) }                      // al empezar a emitir, a su linea; si luego entra algo, se pasa solo al directo
    if (salia?.que === "tx" && !x.tx && x.aviso?.ok && delEditor && !aCQ()) { hecho = true; guarda() }
    if (x.aviso) di(x.aviso)
    if (oia > 15 && x.senal == null && !x.vivo && !x.nueva && !x.tx && vista === "log") avisa(FLOJA, "va"); else if ($("#aviso").textContent === FLOJA && (x.vivo || x.senal != null || x.nueva)) avisa("")
    if (x.nueva && vista === "log" && sigue) { const t = $("#aviso").textContent, c = $("#aviso").className; elige(x.nueva, false); if (x.aviso) avisa(t, c); lista(true) }
    if (!habia && x.vivo && vista === "log" && sigue && sel) elige(null, false)     // si la persona mira otra linea o esta en el editor, no se la mueve: la nueva parpadea
    if (!habia !== !x.vivo || x.galeria || x.vivo) { lista(!salia && !!x.tx); if (vista === "log") panel() }
    refresca()
  } catch (e) { console.error(e) }
  setTimeout(late, 250)
}
async function empieza() {
  const x = await api.inicio(), s = x.estado; aj = x.ajustes; version = x.version; instalado = x.instalado; seg = aj.seg; E.disenos = x.disenos; F.destino.value = "CQ"
  if (x.foto) try { E.fich = await (await fetch("/foto/actual")).blob(); E.foto = await E.abre(E.fich) } catch (e) { console.error(e) }
  try {
    const g = await api.estado(0, 0); gal = g.galeria || []; est = g
    if (s) {
      E.e = E.pone(s.e); E.util = UTILES.includes(s.util) ? s.util : "Text"; E.sel = E.e.capas[s.capa] ? s.capa : -1;
      for (const k in s.campos) if (F[k]) F[k].value = s.campos[k]
      if (E.util === "Theirs" && !E.e.suya) E.util = "Text"
      hecho = !!s.hecho
      for (const i of s.nuevos || []) if (de(i)) nuevos.add(i)
      if (s.vista === "log") { sel = de(s.sel) ? s.sel : null; sigue = !sel || s.sigue; vista = "log" } else if (de(s.r?.id)) r = s.r
    }
  } catch (e) { console.error(e) }
  ve(vista); lista(true); if (sel) $("#lista .on")?.scrollIntoView({ block: "nearest" }); document.documentElement.className = ""; listo = true; late()
}
if (window.pywebview?.api?.inicio) empieza(); else addEventListener(window.puente ? "load" : "pywebviewready", empieza)
