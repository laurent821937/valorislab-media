#!/usr/bin/env node
// Transforme un contenu carrousel VALORISLAB (content/<semaine>/<id>.json, charte v7) en projet
// HyperFrames 1080x1920 animé : video-projects/reel-<id>/index.html.
// Utilisation : npm run reel -- ../content/2026-W49/<id>.json [--slug reel-xxx] [--force]
import { existsSync, mkdirSync, readFileSync, writeFileSync, copyFileSync, rmSync, readdirSync } from 'node:fs';
import { resolve, dirname, join, basename } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const repo = resolve(root, '..');
const kit = join(repo, 'kit');
const args = process.argv.slice(2);
const src = args.find(a => !a.startsWith('--') && args[args.indexOf(a) - 1] !== '--slug');
if (!src) { console.log('Utilisation : npm run reel -- <chemin du contenu .json> [--slug reel-xxx] [--force]'); process.exit(1); }
const content = JSON.parse(readFileSync(resolve(process.cwd(), src), 'utf8'));
const slug = args.includes('--slug') ? args[args.indexOf('--slug') + 1] : `reel-${content.id}`;
if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) throw new Error(`Slug invalide : ${slug}`);
const dest = join(root, 'video-projects', slug);
if (existsSync(dest)) {
  if (!args.includes('--force')) throw new Error(`Le projet existe déjà : ${slug} (ajoutez --force pour le régénérer).`);
  rmSync(join(dest, 'index.html'), { force: true });
}

const FORMAT_TAGS = { F1: 'La boucle ouverte', F2: 'Le tribunal du mythe', F3: 'Dossier', F4: "Trouve l'erreur",
  F5: 'Le classement révélé', F6: 'La facture cachée', F7: 'Le message suspect', F8: 'Épisode' };
const W = 1080, H = 1920, T = 0.5;

// ---------- texte ----------
const nb = s => String(s ?? '').replace(/ ([?!:;»%€])/g, '\u00a0$1').replace(/« /g, '«\u00a0');
const esc = s => nb(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const md = s => esc(s).replace(/\n/g, ' ').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\*(.+?)\*/g, '<b>$1</b>');
const plain = s => String(s ?? '').replace(/\*+/g, '');
const words = s => plain(s).split(/\s+/).filter(Boolean).length;
function titleHtml(t) {
  // mots animés un par un ; le passage *…* devient l'étiquette en dégradé (un seul bloc)
  const parts = nb(t).split(/(\*[^*]+\*)/).filter(Boolean);
  let n = 0;
  const html = parts.map(p => {
    if (p.startsWith('*')) return `<span class="hl">${esc(p.slice(1, -1))}</span>`;
    return p.split(/ +/).filter(Boolean).map(w => { n++; return `<span class="w">${esc(w)}</span>`; }).join(' ');
  }).join(' ');
  return { html, n, hasHl: /\*[^*]+\*/.test(t) };
}

// ---------- visuels ----------
function visual(s, id) {
  const v = [], a = []; // html, animations [(offset, code)]
  const sel = x => JSON.stringify(`#${id} ${x}`);
  if (s.messages) {
    const ph = s.phone || {};
    v.push(`<div class="phone"><div class="ph-top"><span>${esc(ph.contact || 'Inconnu')}</span><small>${esc(ph.status || 'en ligne')} · ${esc(ph.time || '21:47')}</small></div>
      <div class="ph-body">${s.messages.map(m => `<div class="msg ${m.from === 'me' ? 'me' : 'them'}${m.flag ? ' flag' : ''}">${md(m.text)}</div>`).join('')}</div>
      <div class="ph-foot">Conversation fictive</div></div>`);
    a.push([0, `tl.from(${sel('.phone')},{y:80,opacity:0,duration:.55,ease:'expo.out'},AT)`]);
    a.push([0.45, `tl.from(${sel('.msg')},{y:26,opacity:0,scale:.96,transformOrigin:'left bottom',duration:.4,stagger:.55,ease:'back.out(1.5)'},AT)`]);
    a.push([0.45 + s.messages.length * 0.55, `tl.from(${sel('.msg.flag')},{boxShadow:'0 0 0 0px rgba(200,150,58,0)',duration:.5,ease:'power2.out'},AT)`]);
  }
  if (s.options) {
    v.push(`<div class="opts">${s.options.map(o => `<div class="opt ${o.state || ''}"><i>${esc(o.letter)}</i><div class="od"><div class="ol">${esc(o.label)}</div>${o.detail ? `<div class="odt">${esc(o.detail)}</div>` : ''}</div>${o.value ? `<div class="ov">${esc(o.value)}</div>` : ''}</div>`).join('')}</div>`);
    a.push([0, `tl.from(${sel('.opt')},{x:90,opacity:0,duration:.5,stagger:.35,ease:'expo.out'},AT)`]);
    if (s.options.some(o => o.state === 'win')) a.push([0.4 + s.options.length * 0.35, `tl.from(${sel('.opt.win')},{scale:.94,duration:.45,ease:'back.out(2)'},AT)`]);
  }
  if (s.tiles) {
    v.push(`<div class="tiles">${s.tiles.map(t => `<div class="tile"><div class="tn">${esc(t.name)}</div><div class="tp">${esc(t.price)}</div>${t.change ? `<div class="chip">▲ ${esc(t.change)}</div>` : ''}${t.gain ? `<div class="tg">${esc(t.gain)}</div>` : ''}${t.sub ? `<div class="ts">${esc(t.sub)}</div>` : ''}</div>`).join('')}</div>`);
    a.push([0, `tl.from(${sel('.tile')},{y:70,opacity:0,duration:.5,stagger:.3,ease:'expo.out'},AT)`]);
  }
  if (s.app) {
    const ap = s.app;
    v.push(`<div class="app"><div class="ap-bar"><i></i><i></i><i></i><span>${esc(ap.title || 'appli fictive')}</span></div><div class="ap-l">${esc(ap.label || '')}</div><div class="ap-v">${esc(ap.value || '')}${ap.chip ? ` <span class="chip">${esc(ap.chip)}</span>` : ''}</div>${ap.chart ? `<svg viewBox="0 0 520 150" class="ap-c"><path d="M0 140 C80 130 120 120 170 100 S260 90 300 70 S420 30 520 12" fill="none" stroke="#1E8C78" stroke-width="7" stroke-linecap="round" pathLength="1" stroke-dasharray="1" /></svg>` : ''}</div>`);
    a.push([0, `tl.from(${sel('.app')},{y:80,opacity:0,duration:.55,ease:'expo.out'},AT)`]);
    if (ap.chart) a.push([0.4, `tl.from(${sel('.ap-c path')},{strokeDashoffset:1,duration:1.1,ease:'power2.inOut'},AT)`]);
  }
  if (s.receipt) {
    const r = s.receipt;
    v.push(`<div class="receipt"><div class="rh">${esc(r.title || 'Ticket')}</div>${(r.rows || []).map(x => `<div class="rr"><span>${esc(x[0])}</span><span>${esc(x[1])}</span></div>`).join('')}${r.total ? `<div class="rt"><span>${esc(r.total[0])}</span><span>${esc(r.total[1])}</span></div>` : ''}${r.foot ? `<div class="rf">${esc(r.foot)}</div>` : ''}</div>`);
    a.push([0, `tl.from(${sel('.receipt')},{y:-60,opacity:0,duration:.5,ease:'expo.out'},AT)`]);
    a.push([0.35, `tl.from(${sel('.rr')},{opacity:0,x:-20,duration:.3,stagger:.22,ease:'power2.out'},AT)`]);
    a.push([0.45 + (r.rows || []).length * 0.22, `tl.from(${sel('.rt span:last-child')},{scale:.4,opacity:0,duration:.45,ease:'back.out(2)'},AT)`]);
  }
  if (s.dots) {
    const d = s.dots, cols = d.cols || 10;
    v.push(`<div class="dots" style="grid-template-columns:repeat(${cols},1fr)">${Array.from({ length: d.count }, (_, k) => `<i${k < (d.on || 0) ? ' class="on"' : ''}><b></b></i>`).join('')}</div>${d.label ? `<div class="dots-lab">${md(d.label)}</div>` : ''}`);
    a.push([0, `tl.from(${sel('.dots i')},{scale:0,opacity:0,duration:.3,stagger:{each:.018,grid:'auto',from:'start'},ease:'back.out(1.8)'},AT)`]);
    a.push([0.3 + d.count * 0.018, `tl.from(${sel('.dots i.on b')},{scale:0,duration:.35,stagger:.09,ease:'back.out(2.2)'},AT)`]);
    if (d.label) a.push([0.5 + d.count * 0.018 + (d.on || 0) * 0.09, `tl.from(${sel('.dots-lab')},{y:20,opacity:0,duration:.45,ease:'power3.out'},AT)`]);
  }
  if (s.steps) {
    v.push(`<div class="steps">${s.steps.map((st, k) => `<div class="step"><i>${k + 1}</i><span>${md(st.title)}</span></div>`).join('')}</div>`);
    a.push([0, `tl.from(${sel('.step')},{x:-70,opacity:0,duration:.45,stagger:.32,ease:'expo.out'},AT)`]);
  }
  if (s.script) {
    v.push(`<div class="card script"><div class="sh">${esc(s.script.head || 'Ce que tu peux dire')}</div>${s.script.lines.map(l => `<p>« ${md(l)} »</p>`).join('')}</div>`);
    a.push([0, `tl.from(${sel('.script')},{y:60,opacity:0,duration:.5,ease:'expo.out'},AT)`]);
    a.push([0.3, `tl.from(${sel('.script p')},{opacity:0,y:16,duration:.4,stagger:.4,ease:'power2.out'},AT)`]);
  }
  if (s.recap) {
    v.push(`<div class="card recap"><div class="sh">${esc(s.recap.head || 'À enregistrer')}</div>${s.recap.items.map(r => `<div class="r"><b>✓</b><span>${md(r)}</span></div>`).join('')}</div>`);
    a.push([0, `tl.from(${sel('.recap')},{y:60,opacity:0,duration:.5,ease:'expo.out'},AT)`]);
    a.push([0.3, `tl.from(${sel('.recap .r b')},{scale:0,duration:.35,stagger:.35,ease:'back.out(2.4)'},AT)`]);
    a.push([0.35, `tl.from(${sel('.recap .r span')},{opacity:0,x:-14,duration:.35,stagger:.35,ease:'power2.out'},AT)`]);
  }
  if (s.big) {
    v.push(`<div class="big">${esc(s.big.value)}</div>${s.big.label ? `<div class="big-lab">${md(s.big.label)}</div>` : ''}`);
    a.push([0, `tl.from(${sel('.big')},{scale:.3,opacity:0,duration:.6,ease:'back.out(1.7)'},AT)`]);
    if (s.big.label) a.push([0.45, `tl.from(${sel('.big-lab')},{y:20,opacity:0,duration:.45,ease:'power3.out'},AT)`]);
  }
  if (s.stamp && s.type === 'verdict') {
    v.push(`<div class="stamp-wrap"><div class="stamp">${esc(s.stamp)}</div></div>`);
    a.push([0, `tl.from(${sel('.stamp')},{scale:2.6,opacity:0,rotation:-22,duration:.38,ease:'power4.in'},AT)`]);
  }
  if (s.ann) {
    v.push(`<div class="anns">${s.ann.map(t => `<div class="ann"><i>↑</i><span>${md(t)}</span></div>`).join('')}</div>`);
    a.push([1.2, `tl.from(${sel('.ann')},{x:50,opacity:0,duration:.4,stagger:.3,ease:'back.out(1.6)'},AT)`]);
  }
  const span = a.reduce((m, [o, c]) => Math.max(m, o + (/stagger:\.(\d+)/.test(c) ? 0.6 : 0.5)), 0);
  return { html: v.join('\n'), anims: a, span };
}

// ---------- scènes ----------
const slides = content.slides;
const n = slides.length;
const assets = new Set();
const scenePhoto = name => {
  if (!name) return null;
  const f = join(kit, 'assets/scenes', `${name}.jpg`);
  if (!existsSync(f)) { console.warn(`Image absente : ${f}`); return null; }
  assets.add(f); return `assets/${name}.jpg`;
};

let t = 0;
const scenes = [], tlc = [];
const reveal = n - 2; // la révélation est sur l'avant-dernière slide
slides.forEach((s, i) => {
  const id = `s${i + 1}`;
  const v = s.visual || {};
  const start = t;
  const t0 = start + (i === 0 ? 0.05 : T / 2 + 0.1);
  const isCover = s.type === 'cover' || s.type === 'hook';
  const ti = titleHtml(s.title || '');
  let html = '', after = t0;
  const add = (off, code) => tlc.push(code.replace('AT', (off).toFixed(2)));

  if (s.type === 'cover' || s.type === 'hook') {
    const photo = v.type === 'photo' ? scenePhoto(v.photo) : null;
    const tag = content.tag || FORMAT_TAGS[content.format] || '';
    html = `${photo ? `<div class="photo"><img src="${photo}" alt="" style="object-position:${esc(v.pos || '50% 50%')}"></div><div class="fade"></div>` : ''}
    <div class="scene-content cover${photo ? ' has-photo' : ''}">
      ${tag ? `<div class="ftag"><i></i>${esc(tag)}</div>` : ''}
      ${s.number ? `<div class="big cover-num">${esc(s.number)}</div>` : ''}
      ${v.bubble ? `<div class="bubble"><small>${esc(v.bubble_head || 'Inconnu · 21:47')}</small>${md(v.bubble)}</div>` : ''}
      <div class="title cover-title">${ti.html}</div>
      ${s.subtitle ? `<div class="fict">${esc(plain(s.subtitle))}</div>` : ''}
      ${v.tiles && !photo ? `<div class="doc">${v.tiles.map(x => `<div class="row"><div><div class="rn">${esc(x.name)}</div><div class="rp">${esc(x.price)}</div></div><div class="rv">${esc(x.value)}</div></div>`).join('')}</div>` : ''}
      ${v.stamp ? `<div class="stamp-wrap"><div class="stamp small">${esc(v.stamp)}</div></div>` : ''}
    </div>
    <div class="next">${esc(s.next || 'je te montre')}<span>→</span></div>`;
    if (photo) add(start, `tl.fromTo(${JSON.stringify(`#${id} .photo img`)},{scale:1.08},{scale:1,duration:4,ease:'sine.out'},AT)`);
    after = t0 + 0.05;
    if (v.bubble) { add(after, `tl.from(${JSON.stringify(`#${id} .bubble`)},{y:30,opacity:0,scale:.9,transformOrigin:'left bottom',duration:.45,ease:'back.out(1.6)'},AT)`); after += 0.35; }
  } else if (s.type === 'cta') {
    const photo = scenePhoto(content.cta_photo);
    html = `${photo ? `<div class="photo cta-photo"><img src="${photo}" alt=""></div><div class="fade cta-fade"></div>` : ''}
    <div class="scene-content cta${photo ? ' has-photo' : ''}">
      <div class="title cta-title">${ti.html}</div>
      <div class="band"><div class="bg">Guide gratuit <span>LIEN EN BIO</span></div>
        <p>${md(s.body || 'Les 20 erreurs à éviter quand on débute.')}</p>
        <small>valorislab.be · Contenu éducatif, pas un conseil financier</small></div>
    </div>`;
    if (photo) add(start, `tl.fromTo(${JSON.stringify(`#${id} .photo img`)},{scale:1},{scale:1.06,duration:6,ease:'none'},AT)`);
  } else {
    const vi = visual(s, id);
    html = `<div class="scene-content">
      ${s.kicker ? `<div class="badge"><i>${esc(s.icon || '→')}</i>${esc(s.kicker)}</div>` : ''}
      <div class="title">${ti.html}</div>
      ${s.body ? `<div class="body">${md(s.body)}</div>` : ''}
      ${vi.html ? `<div class="stage">${vi.html}</div>` : ''}
      ${s.note || s.source ? `<div class="meta">${s.note ? `<span>${md(s.note)}</span>` : ''}${s.source ? `<span>Source : ${esc(s.source)}</span>` : ''}</div>` : ''}
    </div>
    ${s.next ? `<div class="next">${esc(s.next)}<span>→</span></div>` : ''}`;
    if (s.kicker) add(t0, `tl.from(${JSON.stringify(`#${id} .badge`)},{x:-50,opacity:0,duration:.4,ease:'power3.out'},AT)`);
    after = t0 + 0.15;
    s.__vi = vi;
  }

  // titre mot à mot, puis l'étiquette du mot fort
  const st = isCover ? 0.04 : 0.07;
  // couverture : titre visible dès la 1re image (miniature, rétention) ; seul le mot fort entre
  if (ti.n && !isCover) add(after, `tl.from(${JSON.stringify(`#${id} .title .w`)},{y:46,opacity:0,duration:${isCover ? .3 : .45},stagger:${st},ease:'power3.out'},AT)`);
  after += isCover ? 0.1 : ti.n * st + 0.25;
  if (ti.hasHl) { add(after, `tl.from(${JSON.stringify(`#${id} .title .hl`)},{scaleX:0,opacity:0,rotation:-6,transformOrigin:'left center',duration:.5,ease:'back.out(1.6)'},AT)`); after += 0.45; }
  if (s.type === 'cover' || s.type === 'hook') {
    if (s.subtitle) add(after, `tl.from(${JSON.stringify(`#${id} .fict`)},{opacity:0,y:14,duration:.35,ease:'power2.out'},AT)`);
    if (v.tiles && v.type !== 'photo') add(after, `tl.from(${JSON.stringify(`#${id} .doc`)},{y:60,opacity:0,duration:.4,ease:'power3.out'},AT)`);
    if (v.tiles && v.type !== 'photo') add(after + 0.15, `tl.from(${JSON.stringify(`#${id} .doc .row`)},{x:80,opacity:0,duration:.45,stagger:.25,ease:'expo.out'},AT)`);
    if (v.stamp) add(after + 0.8, `tl.from(${JSON.stringify(`#${id} .stamp`)},{scale:2.4,opacity:0,rotation:-20,duration:.36,ease:'power4.in'},AT)`);
    after += 1.0;
  } else if (s.type === 'cta') {
    add(after, `tl.from(${JSON.stringify(`#${id} .band`)},{y:90,opacity:0,duration:.55,ease:'expo.out'},AT)`);
    add(after + 0.4, `tl.from(${JSON.stringify(`#${id} .band .bg span`)},{scale:.5,opacity:0,duration:.4,ease:'back.out(2)'},AT)`);
    after += 1.0;
  } else {
    if (s.body) { add(after, `tl.from(${JSON.stringify(`#${id} .body`)},{y:24,opacity:0,duration:.45,ease:'power2.out'},AT)`); after += 0.35; }
    for (const [off, code] of s.__vi.anims) add(after + off, code);
    after += s.__vi.span;
    if (s.note || s.source) add(after, `tl.from(${JSON.stringify(`#${id} .meta`)},{opacity:0,duration:.5,ease:'power1.out'},AT)`);
    delete s.__vi;
  }

  // durée de la scène : temps des entrées + temps de lecture
  const txt = [s.title, s.body, s.subtitle, s.next, ...(s.options || []).map(o => `${o.label} ${o.detail || ''}`), ...(s.steps || []).map(x => x.title),
    ...(s.messages || []).map(m => m.text), ...(s.ann || []), s.big?.label, s.dots?.label, ...(s.recap?.items || []), ...(s.script?.lines || []), s.note].filter(Boolean).join(' ');
  const read = 1.0 + words(txt) / 4.2;
  let dur = Math.max(after - start + 1.2, read);
  if (s.type === 'cover') dur = Math.min(Math.max(dur, 3.0), 4.6);
  else if (s.type === 'cta') dur = Math.max(dur, 4.8);
  else dur = Math.min(Math.max(dur, 3.6), 7.0);
  if (i === reveal) dur += 0.6;
  dur = Math.round(dur * 10) / 10;
  if (s.type !== 'cta') add(start + dur - 1.05, `tl.from(${JSON.stringify(`#${id} .next`)},{scale:.6,opacity:0,x:40,duration:.4,ease:'back.out(1.8)'},AT)`);
  scenes.push({ id, start, dur, html, cls: s.type });
  t += dur;
});
const total = Math.round((t + 0.2) * 100) / 100;

// transitions : balayage vers le haut, zoom vers la dernière scène, fondu final
const tr = [];
scenes.forEach((sc, i) => {
  if (i === 0) return;
  const prev = `#${scenes[i - 1].id}`, cur = `#${sc.id}`, b = sc.start - T / 2;
  if (i === scenes.length - 1) {
    tr.push(`tl.set(${JSON.stringify(cur)},{opacity:0,scale:1.08},${(b - 0.01).toFixed(2)})`);
    tr.push(`tl.to(${JSON.stringify(cur)},{opacity:1,scale:1,duration:.6,ease:'power3.inOut'},${b.toFixed(2)})`);
    tr.push(`tl.to(${JSON.stringify(prev)},{opacity:0,scale:.95,duration:.6,ease:'power3.inOut'},${b.toFixed(2)})`);
  } else {
    tr.push(`tl.set(${JSON.stringify(cur)},{opacity:1,y:${H}},${(b - 0.01).toFixed(2)})`);
    tr.push(`tl.to(${JSON.stringify(cur)},{y:0,duration:${T},ease:'power2.inOut'},${b.toFixed(2)})`);
    tr.push(`tl.to(${JSON.stringify(prev)},{y:-420,scale:.94,opacity:0,duration:${T},ease:'power2.inOut'},${b.toFixed(2)})`);
  }
});
const last = scenes[scenes.length - 1];
tr.push(`tl.to(${JSON.stringify(`#${last.id}`)},{opacity:0,duration:.5,ease:'power1.in'},${(total - 0.5).toFixed(2)})`);
tr.push(`tl.to('#hud',{opacity:0,duration:.5,ease:'power1.in'},${(total - 0.5).toFixed(2)})`);
// barre de progression façon story
const prog = scenes.map((sc, i) => `tl.fromTo('#hud .seg:nth-child(${i + 1}) b',{scaleX:0},{scaleX:1,duration:${sc.dur},ease:'none'},${sc.start.toFixed(2)})`);

const bg = content.bg === 'champagne' ? '#EFE5D6' : '#F7F2EC';
const font = (fam, w, f) => `@font-face{font-family:'${fam}';font-weight:${w};src:url(assets/fonts/${f})}`;
const fonts = [
  ...[400, 700, 800].map(w => font('Inter', w, `inter-latin-${w}-normal.woff2`)),
  ...[400, 700, 800].map(w => font('Inter', w, `inter-latin-ext-${w}-normal.woff2`).replace('}', ';unicode-range:U+0100-024F,U+20AC}')),
  ...[700, 800].map(w => font('Plus Jakarta Sans', w, `plus-jakarta-sans-latin-${w}-normal.woff2`)),
];

const htmlOut = `<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><title>${esc(content.captions?.tiktok_title || content.id)}</title>
<script src="assets/gsap.min.js"></script>
<style>
${fonts.join('\n')}
:root{--bg:${bg};--ink:#141414;--mute:#6B645B;--line:#E4D9C8;--teal:#1E8C78;--gold:#C8963A;--grad:linear-gradient(100deg,#1E8C78 0%,#5DA66A 50%,#C8963A 100%)}
*{box-sizing:border-box}
html,body{margin:0;width:${W}px;height:${H}px;overflow:hidden;background:var(--bg);color:var(--ink);font-family:'Inter',sans-serif}
#root{position:relative;width:${W}px;height:${H}px;overflow:hidden;background:var(--bg)}
.scene{position:absolute;top:0;left:0;width:${W}px;height:${H}px;overflow:hidden;background:radial-gradient(1100px 900px at 70% 30%,rgba(255,255,255,.95) 0,rgba(255,255,255,0) 70%),var(--bg)}
${scenes.map((s, i) => `#${s.id}{z-index:${i + 1}${i ? ';opacity:0' : ''}}`).join('')}
.scene-content{width:100%;height:100%;padding:340px 150px 360px 90px;display:flex;flex-direction:column;justify-content:center;gap:34px;box-sizing:border-box;position:relative;z-index:2}
#hud{position:absolute;left:90px;top:196px;width:840px;z-index:60}
#hud .bar{display:flex;gap:10px}#hud .seg{flex:1;height:7px;border-radius:4px;background:rgba(20,20,20,.13);overflow:hidden}
#hud .seg b{display:block;height:100%;background:var(--ink);transform-origin:left center}
#hud .mono{display:flex;align-items:center;gap:14px;margin-top:22px}
#hud .mono img{width:52px;height:52px;border-radius:50%}
#hud .mono div{font-weight:800;font-size:26px;letter-spacing:.2em;line-height:1.1}
#hud .mono small{display:block;font-weight:400;font-size:20px;letter-spacing:0;color:var(--mute);margin-top:4px}
.title{font-weight:800;text-transform:uppercase;letter-spacing:-.045em;font-size:86px;line-height:1.0}
.title .w{display:inline-block}
.title .hl{display:inline-block;font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;text-transform:none;letter-spacing:-.02em;color:#fff;background:var(--grad);border-radius:20px;padding:2px 22px 12px;margin-top:10px;transform:rotate(-2deg);box-shadow:0 16px 36px rgba(30,140,120,.22)}
.cover-title{font-size:112px}.cta-title{font-size:84px}
.body{font-size:40px;line-height:1.32;color:var(--mute);max-width:820px}.body b,.big-lab b,.dots-lab b,.step b,.r b+span b{color:var(--ink);font-weight:700}
.badge{align-self:flex-start;display:inline-flex;align-items:center;gap:16px;background:var(--ink);color:#fff;border-radius:999px;padding:10px 30px 10px 10px;font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:30px;text-transform:uppercase;letter-spacing:.04em}
.badge i{font-style:normal;width:52px;height:52px;border-radius:50%;background:var(--grad);display:grid;place-items:center;font-size:28px}
.ftag{align-self:flex-start;display:inline-flex;align-items:center;gap:14px;border:3px solid var(--ink);border-radius:999px;padding:10px 26px;font-weight:800;font-size:28px;text-transform:uppercase;letter-spacing:.08em}
.ftag i{width:18px;height:18px;border-radius:50%;background:var(--grad)}
.fict{align-self:flex-start;background:rgba(20,20,20,.08);border-radius:999px;padding:8px 22px;font-size:26px;color:var(--mute)}
.stage{display:flex;flex-direction:column;gap:22px}
.meta{display:flex;flex-direction:column;gap:6px;font-size:24px;color:var(--mute)}
.next{position:absolute;right:150px;bottom:340px;z-index:5;display:flex;align-items:center;gap:18px;background:var(--grad);color:#fff;font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:36px;border-radius:999px;padding:14px 14px 14px 36px;box-shadow:0 14px 34px rgba(0,0,0,.14)}
.next span{width:58px;height:58px;border-radius:50%;background:var(--ink);display:grid;place-items:center;font-size:30px}
.card,.opt,.tile,.step,.app,.doc{background:#fff;border:1px solid var(--line);border-radius:26px;box-shadow:0 24px 54px rgba(40,30,20,.10)}
.opts{display:flex;flex-direction:column;gap:20px}
.opt{display:flex;align-items:center;gap:24px;padding:26px 30px}
.opt i{font-style:normal;flex:none;width:72px;height:72px;border-radius:50%;background:var(--ink);color:#fff;display:grid;place-items:center;font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:36px}
.opt .od{flex:1;min-width:0}.ol{font-family:ui-monospace,Menlo,monospace;font-weight:700;font-size:36px}.odt{font-size:28px;color:var(--mute);margin-top:6px}
.ov{font-weight:800;font-size:40px;font-variant-numeric:tabular-nums}
.opt.out{opacity:.45}.opt.out .ol{text-decoration:line-through}
.opt.win{border:4px solid var(--teal)}
.big{font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:200px;line-height:.95;letter-spacing:-.04em;background:var(--grad);-webkit-background-clip:text;background-clip:text;color:rgba(0,0,0,0);align-self:flex-start;padding-bottom:10px;font-variant-numeric:tabular-nums}
.cover-num{font-size:190px}
.big-lab,.dots-lab{font-size:36px;line-height:1.3;color:var(--mute)}
.dots{display:grid;gap:18px;width:820px}
.dots i{aspect-ratio:1;border-radius:50%;background:rgba(20,20,20,.12);position:relative;overflow:hidden}
.dots i b{position:absolute;inset:0;border-radius:50%;background:var(--grad)}
.dots i:not(.on) b{display:none}
.steps{display:flex;flex-direction:column;gap:18px}
.step{display:flex;align-items:center;gap:24px;padding:24px 28px;font-size:36px;font-weight:700;line-height:1.2}
.step i{font-style:normal;flex:none;width:64px;height:64px;border-radius:50%;background:var(--grad);color:#fff;display:grid;place-items:center;font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:32px}
.tiles{display:flex;gap:20px}.tile{flex:1;padding:26px}
.tn{font-weight:800;font-size:28px}.tp{font-size:26px;color:var(--mute);margin-top:6px}.tg{font-weight:800;font-size:54px;margin-top:10px}.ts{font-size:24px;color:var(--mute)}
.chip{display:inline-block;background:rgba(30,140,120,.12);color:var(--teal);font-weight:800;font-size:26px;border-radius:999px;padding:4px 14px;margin-top:10px}
.app{padding:0 0 30px;overflow:hidden}.ap-bar{display:flex;align-items:center;gap:10px;padding:18px 24px;border-bottom:1px solid var(--line);font-size:24px;color:var(--mute)}
.ap-bar i{width:14px;height:14px;border-radius:50%;background:var(--line)}.ap-bar span{margin-left:10px}
.ap-l{font-size:28px;color:var(--mute);padding:26px 30px 0}.ap-v{font-weight:800;font-size:84px;padding:0 30px}.ap-c{width:100%;padding:10px 30px 0}
.receipt{align-self:flex-start;width:660px;background:#fff;padding:36px 40px 54px;box-shadow:0 30px 70px rgba(40,30,20,.16);font-family:ui-monospace,Menlo,monospace;-webkit-mask:conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) 50%/34px 100%}
.rh{font-family:'Inter';font-weight:800;text-transform:uppercase;letter-spacing:.06em;font-size:26px;color:var(--mute);padding-bottom:18px;border-bottom:3px dashed #ddd}
.rr{display:flex;justify-content:space-between;font-size:32px;padding:14px 0;border-bottom:1px dashed #e6e0d6}
.rt{display:flex;justify-content:space-between;align-items:center;font-family:'Inter';font-weight:800;font-size:46px;padding-top:22px}.rt span:last-child{display:inline-block;background:var(--grad);color:#fff;border-radius:14px;padding:0 16px 4px}
.rf{font-family:'Inter';font-size:24px;color:var(--mute);margin-top:12px}
.phone{align-self:flex-start;width:700px;background:#fff;border:10px solid var(--ink);border-radius:56px;overflow:hidden;box-shadow:0 30px 70px rgba(40,30,20,.18)}
.ph-top{background:#F2EEE8;padding:22px 30px;display:flex;flex-direction:column;font-weight:800;font-size:30px}.ph-top small{font-weight:400;font-size:22px;color:var(--mute)}
.ph-body{display:flex;flex-direction:column;gap:18px;padding:28px 26px}
.msg{max-width:82%;font-size:32px;line-height:1.3;padding:18px 24px;border-radius:28px}
.msg.them{align-self:flex-start;background:#F2EEE8;border-bottom-left-radius:8px}
.msg.me{align-self:flex-end;background:var(--grad);color:#fff;border-bottom-right-radius:8px}
.msg.flag{box-shadow:0 0 0 5px var(--gold)}
.ph-foot{font-size:22px;color:var(--mute);text-align:center;padding:0 0 22px}
.anns{display:flex;flex-direction:column;gap:14px;align-items:flex-start}
.ann{display:flex;align-items:center;gap:14px;background:var(--ink);color:#fff;border-radius:999px;padding:12px 26px 12px 12px;font-size:28px;font-weight:700}
.ann i{font-style:normal;width:44px;height:44px;border-radius:50%;background:var(--grad);display:grid;place-items:center}
.card{padding:30px 34px}.sh{font-weight:800;text-transform:uppercase;letter-spacing:.08em;font-size:26px;color:var(--mute);margin-bottom:14px}
.script p{font-size:38px;font-weight:700;line-height:1.3;margin:10px 0}
.recap .r{display:flex;gap:18px;align-items:flex-start;font-size:34px;line-height:1.3;margin:12px 0}.recap .r b{flex:none;width:48px;height:48px;border-radius:50%;background:var(--grad);color:#fff;display:grid;place-items:center;font-size:26px}
.stamp-wrap{display:flex;justify-content:center;padding:20px 0}
.stamp{font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:150px;text-transform:uppercase;color:#B2442E;border:12px solid #B2442E;border-radius:28px;padding:6px 44px 18px;transform:rotate(-8deg)}
.stamp.small{font-size:72px;border-width:8px}
.doc{padding:10px 30px}
.doc .row{display:flex;justify-content:space-between;align-items:center;padding:24px 0;border-bottom:1px solid var(--line)}.doc .row:last-child{border-bottom:0}
.rn{font-weight:800;font-size:34px}.rp{font-size:26px;color:var(--mute);margin-top:4px}.rv{font-family:ui-monospace,Menlo,monospace;font-weight:700;font-size:36px}
.bubble{align-self:flex-start;max-width:760px;background:#fff;border-radius:34px;border-bottom-left-radius:8px;padding:20px 28px;font-size:36px;line-height:1.3;box-shadow:0 0 0 5px var(--gold),0 20px 44px rgba(0,0,0,.12)}
.bubble small{display:block;font-size:22px;color:var(--mute);margin-bottom:6px}
.photo{position:absolute;left:0;top:0;width:${W}px;height:1350px;overflow:hidden;z-index:1}
.photo img{width:100%;height:100%;object-fit:cover}
.fade{position:absolute;left:0;top:0;width:${W}px;height:1350px;z-index:1;background:linear-gradient(180deg,rgba(0,0,0,0) 55%,${bg} 100%)}
.cover.has-photo,.cta.has-photo{justify-content:flex-end}
.band{background:var(--ink);color:#fff;border-radius:30px;padding:34px 36px}
.band .bg{font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:44px;display:flex;align-items:center;gap:18px;flex-wrap:wrap}
.band .bg span{background:var(--grad);border-radius:999px;padding:6px 22px 10px;font-size:34px}
.band p{font-size:34px;line-height:1.3;margin:18px 0 14px;color:#E9E3DA}.band small{font-size:24px;color:#B9B2A7}
</style></head><body>
<div id="root" data-composition-id="reel" data-start="0" data-duration="${total}" data-width="${W}" data-height="${H}">
<div id="hud"><div class="bar">${scenes.map(() => '<div class="seg"><b></b></div>').join('')}</div>
<div class="mono"><img src="assets/logo-emblem.webp" alt=""><div>VALORISLAB<small>Contenu éducatif, pas un conseil financier</small></div></div></div>
${scenes.map(s => `<section id="${s.id}" class="scene t-${s.cls}">\n${s.html}\n</section>`).join('\n')}
</div>
<script>
const tl = gsap.timeline({ paused: true });
${prog.join(';\n')};
${tlc.join(';\n')};
${tr.join(';\n')};
window.__timelines = window.__timelines || {};
window.__timelines['reel'] = tl;
</script>
</body></html>
`;

// ---------- projet ----------
for (const d of ['assets/fonts', 'compositions', 'renders']) mkdirSync(join(dest, d), { recursive: true });
const gsap = join(root, 'node_modules/gsap/dist/gsap.min.js');
if (!existsSync(gsap)) throw new Error("Lancez d'abord npm ci dans montage/.");
copyFileSync(gsap, join(dest, 'assets/gsap.min.js'));
copyFileSync(join(kit, 'assets/logo-emblem.webp'), join(dest, 'assets/logo-emblem.webp'));
const fdir = join(kit, 'fonts');
if (!existsSync(fdir)) throw new Error('Polices absentes : lancez bash kit/setup.sh à la racine du dépôt.');
for (const f of readdirSync(fdir)) if (/^(inter|plus-jakarta-sans)-latin/.test(f)) copyFileSync(join(fdir, f), join(dest, 'assets/fonts', f));
for (const f of assets) copyFileSync(f, join(dest, 'assets', basename(f)));
copyFileSync(join(root, 'brand/valorislab/DESIGN.md'), join(dest, 'DESIGN.md'));
copyFileSync(join(root, 'examples/starter/hyperframes.json'), join(dest, 'hyperframes.json'));
writeFileSync(join(dest, 'meta.json'), JSON.stringify({ id: 'reel', name: slug, width: W, height: H, fps: 30, source: content.id }, null, 2) + '\n');
writeFileSync(join(dest, 'index.html'), htmlOut);
writeFileSync(join(dest, 'scenes.json'), JSON.stringify(scenes.map(s => ({ id: s.id, type: s.cls, start: +s.start.toFixed(2), duration: s.dur })), null, 2) + '\n');
console.log(`video-projects/${slug} créé : ${scenes.length} scènes, ${total} s.`);
console.log(scenes.map(s => `  ${s.id} ${s.cls.padEnd(7)} ${s.start.toFixed(1).padStart(5)} s  +${s.dur} s`).join('\n'));
console.log(`Ensuite : cd video-projects/${slug} && npx hyperframes lint && npx hyperframes render --quality draft --output renders/${slug}.mp4`);
