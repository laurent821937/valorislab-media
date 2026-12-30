// Moteur des Reels premium : tout est fonction du temps t (en secondes), donc rendu exact image par image.
const $ = q => document.querySelector(q), $$ = q => [...document.querySelectorAll(q)];
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const out5 = x => 1 - Math.pow(1 - cl(x), 5);
const io5 = x => { x = cl(x); return x < .5 ? 16 * x ** 5 : 1 - Math.pow(-2 * x + 2, 5) / 2; };
const spring = x => x <= 0 ? 0 : 1 - Math.exp(-6.2 * x) * Math.cos(7.5 * x);
const seg = (t, a, d) => out5((t - a) / d), mid = (t, a, d) => io5((t - a) / d), lin = (t, a, d) => cl((t - a) / d);
const nf = (x, n = 0) => x.toLocaleString('fr-FR', {minimumFractionDigits: n, maximumFractionDigits: n}).replace(/[\u202f\u00a0]/g, '\u00a0');
// compteurs : le texte ne change qu'une fois par image, jamais dans les sous-images du flou de mouvement
let NOW = 0;
const txt = (q, s) => { const e = $(q), f = Math.floor(NOW * 30 + .001); if (e._f !== f) { e._f = f; e.textContent = s; } };
const css = (q, o) => Object.assign((typeof q == 'string' ? $(q) : q).style, o);

// titre : chaque ligne sort de son masque
function lines(q, t, a, st = .09) {
  $$(q + ' .ln>span').forEach((e, i) => {
    const k = seg(t, a + i * st, .85);
    css(e, {transform: `translateY(${(1 - k) * 112}%) rotate(${(1 - k) * 2.2}deg)`, transformOrigin: '0 100%'});
  });
}
function pill(q, t, a) { const k = seg(t, a, .7); css(q, {clipPath: `inset(0 ${(1 - k) * 100}% 0 0 round 60px)`, opacity: cl(k * 3)}); }
function rule(q, t, a) { css(q, {width: 96 * seg(t, a, .8) + 'px'}); }
function rise(q, t, a, dy = 70) { const k = seg(t, a, .9); css(q, {opacity: cl(k * 1.6), transform: `translateY(${(1 - k) * dy}px)`}); }
// carte vitrée : arrive en perspective puis un reflet la traverse
function card(q, t, a) {
  const k = seg(t, a, 1.05);
  css(q, {opacity: cl(k * 1.8), transform: `perspective(1800px) translateY(${(1 - k) * 150}px) rotateX(${(1 - k) * 16}deg) scale(${.93 + .07 * k})`, transformOrigin: '50% 100%'});
  const s = $(q + ' .shine'); if (s) s.style.left = (-30 + 160 * mid(t, a + .45, 1.1)) + '%';
}
function btn(q, t, a) {
  const k = spring((t - a) / .95);
  css(q, {opacity: cl((t - a) * 6), transform: `scale(${.82 + .18 * k + .012 * Math.sin(Math.max(0, t - a - 1) * 4.2)})`, transformOrigin: '0 50%'});
  $(q + ' .shine').style.left = (-40 + 170 * mid(t, a + .7, 1.2)) + '%';
}
// scènes : la sortante monte et se floute, l'entrante arrive déjà en mouvement
function scenes(t, L) {
  NOW = t;
  L.forEach(([q, a, b], i) => {
    const last = i == L.length - 1, o = last ? 0 : Math.pow(lin(t, b - .38, .38), 2.2), on = t >= a - .001 && (last || t < b);
    css(q, {opacity: on ? 1 - o : 0, visibility: on ? 'visible' : 'hidden', transform: `translateY(${-150 * o}px) scale(${1 - .03 * o})`, filter: o > 0 ? `blur(${14 * o}px)` : 'none'});
  });
}
// fonds photo : fondu enchaîné et lent mouvement de caméra (parallaxe entre l'arrière-plan flou et la photo nette)
function bgs(t, L) {
  L.forEach(([q, a, b], i) => {
    const k = i ? mid(t, a - .45, .9) : 1, u = (t - a) / (b - a), p = $(q + ' .pic');
    css(q, {opacity: k, visibility: k > 0 && t < b + .6 ? 'visible' : 'hidden'});
    if (p) p.style.transform = `translate(${-14 * u}px,${-10 * u}px) scale(${1.02 + .075 * u})`;
    $(q + ' .far').style.transform = `translate(${20 * u}px,${-26 * u}px) scale(${1.05 + .07 * u})`;
  });
}
// signature : le fond nuit s'ouvre en cercle, l'anneau se trace, l'étoile se pose, le nom et la devise se dévoilent
function signature(t, a) {
  const k = mid(t, a, .85), p = 100 * mid(t, a + .4, .95), s = spring((t - a - 1.05) / .9), n = seg(t, a + 1.15, .8), d = seg(t, a + 1.45, .9), l = Math.max(0, t - a);
  css('#z', {visibility: k > 0 ? 'visible' : 'hidden', clipPath: `circle(${1500 * k}px at 540px 760px)`});
  css('#z .lg', {transform: `scale(${1 + .012 * l})`});
  css('#z1', {webkitMaskImage: `conic-gradient(from 8deg at 50% 36%,#000 ${p}%,transparent ${p + .6}%)`});
  css('#z2', {opacity: cl((t - a - 1.05) * 8), transform: `translateY(${-90 * (1 - Math.min(1, s))}px) scale(${.5 + .5 * s})`, transformOrigin: '50% 16%'});
  css('#zg', {opacity: s > 0 ? .35 + .65 * Math.exp(-3 * Math.max(0, t - a - 1.2)) : 0, transform: `scale(${.4 + .6 * cl(s)})`});
  css('#z3 img', {transform: `translateY(${(1 - n) * 110}%)`});
  css('#z5', {clipPath: `inset(0 ${50 * (1 - d)}% 0 ${50 * (1 - d)}%)`, opacity: d});
  css('#z4', {opacity: seg(t, a + 1.75, .7)});
}
function chrome(t) {
  const k = seg(t, -.35, 1);
  css('.head', {opacity: k}); css('#hair', {width: 936 * k + 'px'});
  css('#leak', {left: -700 + 900 * Math.sin(t * .26) + 'px', top: -520 + 220 * Math.cos(t * .34) + 'px'});
}
window.ready = async () => {
  for (const w of [400, 500, 600]) { await document.fonts.load(w + ' 40px O', 'A1'); await document.fonts.load(w + ' 40px O', '€'); }
  await document.fonts.ready;
  await Promise.all([...document.images].map(i => i.decode()));
  await Promise.all($$('.pic,.far').map(e => { const i = new Image(); i.src = getComputedStyle(e).backgroundImage.slice(5, -2); return i.decode(); }));
};
