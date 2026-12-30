#!/usr/bin/env python3
"""Render a VALORISLAB content JSON into carousel JPEGs.

Charte v6 (contents with "charte": "v6", 20/11/2026): kit/templates/slide-v6.html.j2, see render_v6().
Charte v7 « moderne » (contents with "charte": "v7", validated by Laurent on 20/11/2026): kit/templates/slide-v7.html.j2,
same pipeline as v6 (render_v6(c, a, "v7")), CLIP_JS_V7 measures every block.
Older contents (charte v5) keep kit/templates/slide.html.j2.

Usage: python3 kit/render.py content/2026-W45/2026-11-03-frais-etf.json [--out media]

Produces, for each slide i:
  <out>/<YYYY>/<MM>/<id>/feed-<i>.jpg    1080x1350 (4:5), carousel for Instagram and TikTok
and <out>/<YYYY>/<MM>/<id>/fb-01.jpg     1080x1350 (4:5), single hook image for Facebook
(hook = title of the cover, or the optional `fb` block of the content: {title, subtitle, scene})
and a render-report.json next to them. Exits non-zero if any slide overflows.
"""
import html, json, re, sys, tempfile, pathlib, argparse
from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup
from PIL import Image
from playwright.sync_api import sync_playwright

SS = 2  # supersampling factor
KIT = pathlib.Path(__file__).resolve().parent
ROOT = KIT.parent

FORMATS = {
    # One 4:5 format for Instagram, Facebook and TikTok (TikTok shows 4:5 photos whole, letterboxed).
    # Text stays clear of the bottom 160 px and of the right edge, where TikTok draws its caption and buttons.
    # Charte v5 (docs/STYLE-CARROUSEL.md): content between y 290 and y 1060, footer rule at y 1084, nothing below.
    "feed": dict(W=1080, H=1350, col_w=540, fig_h=880, scene_max=560),
}
# Protagonist poses (kit/assets/pose-<name>.webp, cut from Laurent's white-background renders).
# side: where the figure stands; mirror: flip so the gesture points towards the text; crop: share of the
# figure height shown (head to mid-thigh), the rest fades out at the bottom of the slide.
POSES = {
    "reflexion":              dict(side="right", crop=0.64, mood="comprendre, question, principe"),
    "pointe":                 dict(side="right", crop=0.60, mirror=True, mood="expliquer, montrer un chiffre"),
    "graphique-hausse":       dict(side="right", crop=0.62, mood="croissance, intérêts composés, bonne nouvelle"),
    "checklist":              dict(side="right", crop=0.60, mood="liste, étapes, règles"),
    "pouce":                  dict(side="right", crop=0.62, mood="validation, bon réflexe, appel à l'action"),
    "stress-tablette":        dict(side="right", crop=0.62, mood="mauvaise surprise, frais cachés"),
    "stress-baisse":          dict(side="right", crop=0.60, mood="perte, krach, chute"),
    "choc-polo":              dict(side="right", crop=0.62, mood="erreur grave, choc"),
    "doute-telephone":        dict(side="right", crop=0.62, mood="message suspect, arnaque"),
    "doute-telephone-hoodie": dict(side="right", crop=0.62, mood="arnaque crypto, faux support"),
}
MAX_POSES = 0  # charte v5: no protagonist pose in the slides (set to 2 to allow them again)
MIN_SCALE_WITH_FIG = 0.86  # below this, the slide is re-rendered without the protagonist (full-width text)


def pick_poses(c):
    """Charte v4: a pose only where the content asks for one (`pose` on a point slide without a big figure,
    split bar, cards or box), never the same pose twice, at most MAX_POSES per carousel."""
    used, out = set(), []
    for s in c["slides"]:
        p = s.get("pose")
        plain_point = s["type"] == "point" and not any(s.get(k) for k in ("stat", "split", "cards", "card_note", "box"))
        if not plain_point or p not in POSES or p in used or len(used) >= MAX_POSES:
            p = None
        if p:
            used.add(p)
        out.append(p)
    return out


def fig_geometry(name, f):
    """Figure placement in px for a format."""
    meta = POSES[name]
    from PIL import Image as _I
    w0, h0 = _I.open(KIT / "assets" / f"pose-{name}.webp").size
    top_pad = 30
    vis_h = f["fig_h"]
    full_h = int((vis_h - top_pad) / meta["crop"])
    w = int(full_h * w0 / h0)
    offset = -int(w * 0.04)
    spot_d = int(full_h * 0.62)
    return dict(src=f"../assets/pose-{name}.webp", name=name, side=meta["side"], mirror=meta.get("mirror", False),
                vis_h=vis_h, full_h=full_h, w=w, top_pad=top_pad, offset=offset, bottom=0, fade_from=78,
                spot_x=offset + w // 2 - spot_d // 2, spot_y=f["H"] - vis_h - int(spot_d * 0.08), spot_d=spot_d)


def halo_for(seed):
    """Position (in %) of the faint warm halo behind the content, varied per slide."""
    import random
    r = random.Random(seed)
    return round(r.uniform(35, 70)), round(r.uniform(28, 48))


def md(text):
    """Escape, then **bold** -> <strong>, *accent* -> <em>."""
    t = html.escape(str(text))
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    # French typography: no orphan punctuation at line start
    t = re.sub(r"[ \u00a0]+([?!:;\u00bb])", "\u202f\\1", t)
    t = re.sub(r"\u00ab[ \u00a0]+", "\u00ab\u00a0", t)
    t = re.sub(r"(\d) (?=\S)", "\\1\u00a0", t)  # keep a number with the word that follows
    return Markup(t.replace("\n", "<br>"))


# Layout probe: geometry of every text block (and the protagonist pose) for kit/qa.py
LAYOUT_JS = """() => {
  const roles = {kicker: '.kicker', title: '.title', lead: '.lead', body: '.body p', index: 'ol.steps .n',
    stat: '.big,.card .val', statLabel: '.big-lab,.card .lab,.split .k', card: '.card,.box,.split', note: '.note,.source,.hl',
    listItem: 'ol.steps .t', button: '.cta-btn', book: '.mock img',
    brand: '.brand', count: '.count', next: 'footer .url,footer .disclaimer'};
  const boxes = [];
  for (const [role, q] of Object.entries(roles)) {
    document.querySelectorAll(q).forEach(e => {
      const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
      boxes.push({role, x: r.x, y: r.y, w: r.width, h: r.height, font: parseFloat(cs.fontSize),
                  color: cs.color, text: (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 70)});
    });
  }
  const h = document.querySelector('.hero');
  let hero = null;
  if (h) { const r = h.getBoundingClientRect();
    hero = {x: r.x, y: r.y, w: r.width, h: r.height, src: h.getAttribute('src'), nw: h.naturalWidth, nh: h.naturalHeight,
      mirror: getComputedStyle(h).transform.startsWith('matrix(-1')}; }
  return {boxes, hero};
}"""


def text_over_figure(layout, W, H):
    """Share of each text block covered by opaque protagonist pixels (max over blocks)."""
    import numpy as np
    hero = layout.get("hero")
    if not hero:
        return 0.0, None
    src = KIT / "templates" / hero["src"]
    alpha = Image.open(src).convert("RGBA").getchannel("A").resize(
        (max(1, int(round(hero["w"]))), max(1, int(round(hero["h"])))), Image.BILINEAR)
    if hero.get("mirror"):
        alpha = alpha.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.asarray(alpha, dtype=float) / 255
    worst, who = 0.0, None
    for b in layout["boxes"]:
        if b["role"] in {"brand", "count", "next"} or b["w"] < 3 or b["h"] < 3:
            continue
        x0 = int(max(b["x"], hero["x"]) - hero["x"]); x1 = int(min(b["x"] + b["w"], hero["x"] + hero["w"], W) - hero["x"])
        y0 = int(max(b["y"], hero["y"]) - hero["y"]); y1 = int(min(b["y"] + b["h"], hero["y"] + hero["h"], H) - hero["y"])
        if x1 > x0 and y1 > y0:
            cov = (a[y0:y1, x0:x1] > 0.35).sum() / max(1, b["w"] * b["h"])
            if cov > worst:
                worst, who = cov, b["text"][:40]
    return worst, who


def scene_catalog():
    cat_p = KIT / "assets" / "scenes" / "scenes.json"
    return json.loads(cat_p.read_text(encoding="utf-8")) if cat_p.exists() else {}


def pick_scenes(c):
    """Scene per slide: explicit `scene` on the cover / CTA slide, else an automatic choice.
    Covers: per-pillar preference rotated by ISO week, so the 3 contents of a week get 3 different scenes."""
    import datetime
    cat = scene_catalog()
    covers = [k for k, v in cat.items() if v.get("role") == "cover" and v.get("style") == "v5-sobre"] \
        or [k for k, v in cat.items() if v.get("role") == "cover"]  # sober decors first (charte v5, no gold)
    ctas = [k for k, v in cat.items() if v.get("role") == "cta"]
    week = datetime.date.fromisoformat(c["date"]).isocalendar()[1]
    pillar = c.get("pillar")
    out = []
    for s in c["slides"]:
        name = s.get("scene")
        if s["type"] != "cover" or name == "none":  # charte v4: only the cover carries a photo
            name = None
        elif not name and s["type"] == "cover" and covers:
            base = {"belgique": 0, "erreur": 1, "mecanisme": 2}.get(pillar, 0)
            name = sorted(covers)[(base + 3 * week) % len(covers)]  # 3 contents of a week never share a scene
        out.append(name if name in cat else None)
    return out


def load_scene(name, f):
    """Charte v5: the decor fills the lower part of the cover under the grid, the text sits above it."""
    if not name:
        return None
    meta = scene_catalog().get(name, {})
    src = KIT / "assets" / "scenes" / meta.get("file", f"{name}.jpg")
    if not src.exists():
        print(f"scène introuvable : {name}", file=sys.stderr)
        return None
    w0, h0 = Image.open(src).size
    h = f["scene_max"]
    return dict(src=f"../assets/scenes/{src.name}", name=name, hide_header=meta.get("hide_header", False),
                pos=meta.get("focus", "50% 0%"), h=h, upscale=round(max(f["W"] / w0, h / h0), 2))


# ---------------------------------------------------------------- charte v6 (20/11/2026)
FORMAT_TAGS = {"F1": "La boucle ouverte", "F2": "Le tribunal du mythe", "F3": "Dossier", "F4": "Trouve l'erreur",
               "F5": "Le classement révélé", "F6": "La facture cachée", "F7": "Le message suspect", "F8": "Épisode"}
LAYOUT_JS_V6 = """() => {
  const roles = {kicker: '.kicker,.tag', title: '.title', lead: '.sub,.next', body: '.body',
    stat: '.big,.cols .val,.opt .v,.stamp,.receipt .rt span:last-child,.tile .gn', statLabel: '.big-lab,.cols .lab,.flagnote,.who,.chead b,.chead span,.receipt .rh,.receipt .rt span:first-child,.tile .ch', card: '.card,.phone,.receipt,.tile', note: '.note,.source,.fict',
    listItem: 'ol.steps .t,.opt .t b,.opt .t span,.msg,.ticket .row,.cols .txt,.receipt .rr,.receipt .rf,.tile .nm,.tile .px,.tile .sb', button: '.cta-btn,.url',
    brand: '.mono', count: '.count', next: 'footer .disclaimer'};
  const boxes = [];
  for (const [role, q] of Object.entries(roles)) {
    document.querySelectorAll(q).forEach(e => {
      const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
      boxes.push({role, x: r.x, y: r.y, w: r.width, h: r.height, font: parseFloat(cs.fontSize),
                  color: cs.color, text: (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 70)});
    });
  }
  return {boxes, hero: null};
}"""


CLIP_JS = """() => {
  // Every framed element must sit fully inside its container, with room for outlines/shadows (flag, win: 10 px).
  const out = [];
  const M = document.getElementById('main').getBoundingClientRect();
  const check = (sel, box, label) => document.querySelectorAll(sel).forEach(e => {
    const r = e.getBoundingClientRect();
    const m = (e.classList.contains('flag') || e.classList.contains('win')) ? 10 : 0;
    if (r.width < 2) return;
    if (r.left < box.left + m - 0.5 || r.right > box.right - m + 0.5 || r.top < box.top - 0.5 || r.bottom > box.bottom + 0.5)
      out.push(`${label} « ${(e.innerText || e.className).replace(/\\s+/g, ' ').slice(0, 40)} » coupé ou collé au bord (${Math.round(r.left)}–${Math.round(r.right)} px, zone ${Math.round(box.left + m)}–${Math.round(box.right - m)})`);
  });
  check('main .msg:not(.screen .msg),main .card,main .stamp,main .flagnote:not(.screen .flagnote),main .receipt,main .tile,main .phone,main .cta-btn,main .title,main .body,main .big', M, 'élément');
  document.querySelectorAll('.screen').forEach(sc => { const S = sc.getBoundingClientRect(); check('.screen .msg,.screen .flagnote', {left: S.left + 14, right: S.right - 14, top: S.top, bottom: S.bottom}, 'bulle'); });
  // text must never be cut inside its own box
  document.querySelectorAll('main .msg,main .opt .t b,main .opt .t span,main .rr span,main .tile .gn,main .cols .val,main .big').forEach(e => {
    if (e.scrollWidth > e.clientWidth + 1) out.push(`texte coupé dans « ${(e.innerText || '').slice(0, 40)} »`); });
  return out;
}"""


# ---------------------------------------------------------------- charte v7 « moderne » (validée le 20/11/2026)
LAYOUT_JS_V7 = """() => {
  const roles = {kicker: '.ftag,.badge', title: '.title', lead: '.sub', body: '.ann span',
    stat: '.big,.card .v,.stamp,.wv,.tile .gn,.rt span:last-child', statLabel: '.wl,.chip,.tile .nm,.tile .px,.tile .sb,.chead b,.chead span,.rh,.rt span:first-child',
    card: '.card,.phone,.receipt,.tile,.win,.ann,.bubble', note: '.note,.source,.fict,.rf',
    listItem: '.msg,.card .t b,.card .t span,.rr,.script p,.recap .r,.dots-lab', button: '.band .bg,.next',
    brand: '.mono', count: '.count', next: '.band small,.band p,.mono small'};
  const boxes = [];
  for (const [role, q] of Object.entries(roles)) {
    document.querySelectorAll(q).forEach(e => {
      const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
      boxes.push({role, x: r.x, y: r.y, w: r.width, h: r.height, font: parseFloat(cs.fontSize),
                  color: cs.color, text: (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 70)});
    });
  }
  return {boxes, hero: null};
}"""

CLIP_JS_V7 = """() => {
  // Framed elements inside the slide (40 px margin) and above the TikTok zone (160 px), bubbles inside the
  // phone screen, no text cut, nothing hidden under the swipe button, the brand line or the cover bubble.
  const out = [], W = innerWidth, H = innerHeight;
  const lab = e => (e.innerText || e.className).replace(/\\s+/g, ' ').slice(0, 40);
  document.querySelectorAll('.title,.sub,.ann,.phone,.win,.card,.receipt,.tile,.stamp,.big,.next,.bubble,.fict,.badge,.ftag,.note,.source,.band .bg,.band p,.band small,.dots,.script,.recap').forEach(e => {
    const r = e.getBoundingClientRect();
    if (r.width < 2) return;
    if (r.left < 40 || r.right > W - 40 || r.top < 40 || r.bottom > H - 160)
      out.push(`élément « ${lab(e)} » hors zone (${Math.round(r.left)}–${Math.round(r.right)} × ${Math.round(r.top)}–${Math.round(r.bottom)} px)`);
  });
  const M = document.getElementById('main').getBoundingClientRect();
  document.querySelectorAll('#main .phone,#main .win,#main .cards,#main .receipt,#main .tiles,#main .anns .ann,#main .big,#main .note,#main .source,#main .sub,#main .title,#main .dots,#main .dots-lab,#main .script,#main .recap').forEach(e => {
    const r = e.getBoundingClientRect();
    if (r.bottom > M.bottom + 0.5 || r.right > M.right + 0.5) out.push(`élément « ${lab(e)} » coupé en bas ou à droite`);
  });
  document.querySelectorAll('.screen').forEach(sc => { const S = sc.getBoundingClientRect();
    sc.querySelectorAll('.msg').forEach(e => { const r = e.getBoundingClientRect();
      if (r.left < S.left + 14 || r.right > S.right - 14 || r.bottom > S.bottom - 10) out.push(`bulle « ${lab(e)} » coupée ou collée au bord de l'écran`); }); });
  document.querySelectorAll('.msg,.card .t b,.card .v,.tile .gn,.wv,.big,.rr span').forEach(e => {
    if (e.scrollWidth > e.clientWidth + 1) out.push(`texte coupé dans « ${lab(e)} »`); });
  const hit = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const blockers = [...document.querySelectorAll('.next,.mono,.bubble,.fict,.cstamp .stamp')];
  document.querySelectorAll('#main .title,#main .sub,#main .big,.ann,.phone,.win,.card,.receipt,.tile,.note,.source,.stamp.huge,.dots,.script,.recap').forEach(e => {
    const r = e.getBoundingClientRect();
    blockers.forEach(b => { if (b !== e && !b.contains(e) && !e.contains(b) && hit(r, b.getBoundingClientRect()))
      out.push(`« ${lab(e)} » chevauche « ${lab(b)} »`); });
  });
  // annotations: on the edge of the mock-up, never over its text
  document.querySelectorAll('.ann').forEach(a => { const r = a.getBoundingClientRect();
    document.querySelectorAll('.msg,.wv,.wl,.chip,.card .t,.rr,.rt').forEach(t => { if (hit(r, t.getBoundingClientRect())) out.push(`annotation « ${lab(a)} » sur le texte « ${lab(t)} »`); }); });
  return out;
}"""


def words(text):
    # words only: figures, symbols and units (2 080 €, ×, ÷, %) are not counted
    return len([w for w in re.sub(r"[*«»\"?!.,:;]", " ", str(text or "")).split() if re.search(r"[^\W\d_]", w)])


def render_v6(c, a, ver="v6"):
    """Charte v6: format tag, alternating dark/light background, big headline and key number, face photo
    (never cut out) or the format's own visual on the cover, swipe cue on every inner slide, guide slide last."""
    cid, date, slides = c["id"], c["date"], c["slides"]
    n = len(slides)
    f = FORMATS["feed"]
    bg = c.get("bg", "dark")
    fmt_code = c.get("format", "")
    tag = c.get("tag") or FORMAT_TAGS.get(fmt_code, "")
    cover = next(s for s in slides if s["type"] == "cover")
    cv = cover.get("visual") or {}
    cat = scene_catalog()
    photo = None
    if cv.get("type") in ("face", "photo"):
        meta = cat.get(cv.get("photo", ""), {})
        src = KIT / "assets" / "scenes" / meta.get("file", "")
        if not meta or not src.exists():
            print(f"photo du protagoniste introuvable : {cv.get('photo')}", file=sys.stderr)
            sys.exit(2)
        photo = dict(src=f"../assets/scenes/{src.name}", pos=cv.get("pos", meta.get("face_focus", meta.get("focus", "50% 0%"))), name=cv["photo"])
    cta_photo = None
    if ver == "v7" and c.get("cta_photo"):
        meta = cat.get(c["cta_photo"], {})
        src = KIT / "assets" / "scenes" / meta.get("file", "")
        if not meta or not src.exists():
            print(f"photo de la dernière slide introuvable : {c['cta_photo']}", file=sys.stderr)
            sys.exit(2)
        cta_photo = dict(src=f"../assets/scenes/{src.name}", pos=c.get("cta_photo_pos", meta.get("focus", "50% 20%")), name=c["cta_photo"])
    mock = next((KIT / "assets" / f"guide-mockup.{e}" for e in ("png", "webp", "jpg") if (KIT / "assets" / f"guide-mockup.{e}").exists()), None)
    out_dir = pathlib.Path(a.out) / date[:4] / date[5:7] / cid
    out_dir.mkdir(parents=True, exist_ok=True)
    env = Environment(loader=FileSystemLoader(str(KIT / "templates")), autoescape=True)
    env.filters["md"] = md
    tpl = env.get_template(f"slide-{ver}.html.j2")
    kit_version = (KIT / "RENDER_VERSION").read_text().strip()
    report = {"id": cid, "charte": ver, "kit_version": kit_version, "format": fmt_code, "bg": bg,
              "cover_visual": cv.get("type"), "files": [], "errors": [], "warnings": []}
    # brief section 4 / 5 checks on the text itself
    if words(cover["title"]) + (1 if cover.get("number") else 0) > 12:
        report["errors"].append(f"couverture : titre de {words(cover['title'])} mots (+ chiffre), 12 au maximum")
    if cover.get("subtitle") and words(cover["subtitle"]) > 6:
        report["errors"].append(f"couverture : sous-titre de {words(cover['subtitle'])} mots, 6 au maximum")
    if not 5 <= n <= 7:
        report["errors"].append(f"{n} slides : la charte {ver} en demande 5 à 7")
    if slides[-1]["type"] != "cta":
        report["errors"].append("la dernière slide doit être la slide du guide (type cta)")
    for i, s in enumerate(slides[1:-1], 2):
        txt = " ".join(str(s.get(k) or "") for k in ("title", "body", "note"))
        txt += " " + " ".join(m.get("text", "") for m in s.get("messages", []))
        txt += " " + " ".join(f"{o.get('label', '')} {o.get('detail', '')}" for o in s.get("options", []))
        if words(txt) > 25 + 6 * len(s.get("messages", [])):
            report["warnings"].append(f"slide {i} : {words(txt)} mots (une idée, 25 mots maximum hors bulles)")
        if not s.get("next") and i < n - 1:
            report["errors"].append(f"slide {i} : pas de raison de swiper (`next`)")
    tmp = pathlib.Path(tempfile.mkdtemp(dir=KIT / "templates"))
    tmp_html = KIT / "templates" / "_render.html"

    def shoot(page, s, i, nn, name, visual):
        hx, hy = halo_for(f"{cid}-{name}")
        ph = cta_photo if (s["type"] == "cta" and ver == "v7") else (photo if s["type"] in ("cover", "hook") or ver == "v6" else None)
        tmp_html.write_text(tpl.render(s=s, i=i, n=nn, bg=bg, tag=tag, visual=visual,
                                       guide_mockup=f"../assets/{mock.name}" if mock else None,
                                       photo_src=ph["src"] if ph else None, photo_pos=ph["pos"] if ph else None,
                                       halo_x=hx, halo_y=hy, **f), encoding="utf-8")
        page.goto(tmp_html.as_uri())
        fit, layout = page.evaluate("window.__fit()"), page.evaluate(LAYOUT_JS_V7 if ver == "v7" else LAYOUT_JS_V6)
        fit["clipped"] = page.evaluate(CLIP_JS_V7 if ver == "v7" else CLIP_JS)
        png = tmp / f"{name}.png"
        page.screenshot(path=str(png), type="png")
        jpg = out_dir / f"{name}.jpg"
        Image.open(png).convert("RGB").resize((f["W"], f["H"]), Image.LANCZOS).save(
            jpg, "JPEG", quality=a.quality, optimize=True, progressive=False, subsampling=0)
        return fit, layout, jpg

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": f["W"], "height": f["H"]}, device_scale_factor=SS)
        for i, s in enumerate(slides, 1):
            visual = cv.get("type") if s["type"] == "cover" else None
            fit, layout, jpg = shoot(page, s, i, n, f"feed-{i:02d}", visual)
            rec = {"file": str(jpg.relative_to(ROOT)), "format": "feed", "slide": i, "type": s["type"], "pose": None,
                   "scene": photo["name"] if (photo and s["type"] == "cover") else (cta_photo["name"] if (cta_photo and s["type"] == "cta") else None), "note": None,
                   "scale": fit["scale"], "overflow": fit["overflow"], "title_lines": fit["title_lines"],
                   "bytes": jpg.stat().st_size, "W": f["W"], "H": f["H"], "boxes": layout["boxes"], "hero": None}
            report["files"].append(rec)
            if fit["overflow"]:
                report["errors"].append(f"feed slide {i}: text overflows even at scale {fit['scale']} -> shorten it")
            for m in fit["clipped"]:
                report["errors"].append(f"feed slide {i}: {m}")
            if fit["scale"] < 0.9:
                report["warnings"].append(f"feed slide {i}: texte réduit à {int(fit['scale'] * 100)} % (raccourcir pour garder la taille de la charte)")
            if s["type"] == "cover":
                tb = next((b for b in layout["boxes"] if b["role"] == "title"), None)
                if tb and tb["font"] < 110:
                    report["errors"].append(f"couverture : titre à {tb['font']:.0f} px après ajustement (110 px minimum) -> raccourcir")
                if fit["title_lines"] > 4:
                    report["errors"].append(f"couverture : titre sur {fit['title_lines']} lignes (4 au maximum)")
        fb = c.get("fb") or {}
        hook = dict(cover, type="hook", title=fb.get("title", cover["title"]),
                    subtitle=fb.get("subtitle", cover.get("subtitle")), number=fb.get("number", cover.get("number")))
        fit, layout, jpg = shoot(page, hook, 1, 1, "fb-01", cv.get("type"))
        report["fb"] = {"file": str(jpg.relative_to(ROOT)), "scale": fit["scale"], "overflow": fit["overflow"],
                        "scene": photo["name"] if photo else None, "bytes": jpg.stat().st_size,
                        "W": f["W"], "H": f["H"], "boxes": layout["boxes"]}
        if fit["overflow"]:
            report["errors"].append(f"fb: text overflows even at scale {fit['scale']} -> shorten it")
        for m in fit["clipped"]:
            report["errors"].append(f"fb: {m}")
        browser.close()
    tmp_html.unlink(missing_ok=True)
    for x in tmp.iterdir():
        x.unlink()
    tmp.rmdir()
    (out_dir / "render-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"out": str(out_dir.relative_to(ROOT)), "charte": ver, "slides": n,
                      "min_scale": min(r["scale"] for r in report["files"]),
                      "warnings": report["warnings"], "errors": report["errors"]}, ensure_ascii=False))
    sys.exit(1 if report["errors"] else 0)


# ---------------------------------------------------------------- charte v8 « premium Bruxelles » (Laurent, 05/12/2026)
LAYOUT_JS_V8 = """() => {
  const roles = {kicker: '.pill', title: '.title', lead: '.sub,.cta-line', body: '.quote span,.qbox span',
    stat: '.big,.card .v,.rt span:last-child,.book b,.brow b', statLabel: '.big-l,.chead b,.chead span,.rh,.rt span:first-child',
    card: '.card,.phone,.receipt,.recap,.qbox,.chart,.book div', note: '.note,.source,.fict', listItem: '.brow span,.book span,.msg,.card .t b,.card .t span,.rr,.recap .r',
    button: '.cta', brand: '.brand b,.brand span', count: '.count', disclaimer: '.foot'};
  const boxes = [];
  for (const [role, q] of Object.entries(roles)) {
    document.querySelectorAll(q).forEach(e => {
      const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
      boxes.push({role, x: r.x, y: r.y, w: r.width, h: r.height, font: parseFloat(cs.fontSize),
                  color: cs.color, text: (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 70)});
    });
  }
  return {boxes, hero: null};
}"""

CLIP_JS_V8 = """() => {
  const out = [], W = innerWidth, H = innerHeight;
  const lab = e => (e.innerText || e.className).replace(/\\s+/g, ' ').slice(0, 40);
  document.querySelectorAll('.pill,.title,.sub,.quote,.card,.phone,.receipt,.recap,.chart,.chart text,.book div,.qbox,.big,.note,.source,.cta,.cta-line,.fict,.count,.foot').forEach(e => {
    const r = e.getBoundingClientRect();
    if (r.width < 2) return;
    if (r.left < 40 || r.right > W - 40 || r.top < 40 || r.bottom > H - 160)
      out.push(`élément « ${lab(e)} » hors zone (${Math.round(r.left)}–${Math.round(r.right)} × ${Math.round(r.top)}–${Math.round(r.bottom)} px)`);
  });
  const M = document.getElementById('main').getBoundingClientRect();
  document.querySelectorAll('#main > *, #main .stage > *').forEach(e => { const r = e.getBoundingClientRect();
    if (r.bottom > M.bottom + 0.5 || r.right > M.right + 0.5) out.push(`élément « ${lab(e)} » coupé en bas ou à droite`); });
  document.querySelectorAll('.screen').forEach(sc => { const S = sc.getBoundingClientRect();
    sc.querySelectorAll('.msg').forEach(e => { const r = e.getBoundingClientRect();
      if (r.left < S.left + 14 || r.right > S.right - 14 || r.bottom > S.bottom - 10) out.push(`bulle « ${lab(e)} » coupée ou collée au bord de l'écran`); }); });
  document.querySelectorAll('.msg,.card .t b,.card .v,.big,.rr span,.book b').forEach(e => {
    if (e.scrollWidth > e.clientWidth + 1) out.push(`texte coupé dans « ${lab(e)} »`); });
  const hit = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
  const blockers = [...document.querySelectorAll('.head,.fict,.foot')];
  document.querySelectorAll('#main > *').forEach(e => { const r = e.getBoundingClientRect();
    blockers.forEach(b => { if (hit(r, b.getBoundingClientRect())) out.push(`« ${lab(e)} » chevauche « ${lab(b)} »`); }); });
  return out;
}"""


def render_v8(c, a):
    """Charte v8: AI photo per slide (protagonist or scene), ivory veil on the text side, brand header and
    counter on every slide, kicker pill, Outfit title ending in gold, glass cards, guide CTA last."""
    cid, date, slides = c["id"], c["date"], c["slides"]
    n = len(slides)
    f = FORMATS["feed"]
    tag = c.get("tag") or FORMAT_TAGS.get(c.get("format", ""), "")
    cover = next(s for s in slides if s["type"] == "cover")
    cat = scene_catalog()

    def photo_of(key, pos=None):
        if not key:
            return None
        meta = cat.get(key, {})
        src = KIT / "assets" / "scenes" / meta.get("file", "")
        if not meta or not src.exists():
            print(f"photo introuvable dans le catalogue : {key}", file=sys.stderr)
            sys.exit(2)
        return dict(src=f"../assets/scenes/{src.name}", pos=pos or meta.get("focus", "50% 50%"), name=key,
                    veil=meta.get("veil", "side"))

    def slide_photo(s):
        if s["type"] in ("cover", "hook"):
            v = cover.get("visual") or {}
            return photo_of(v.get("photo"), v.get("pos"))
        if s["type"] == "cta":
            return photo_of(s.get("photo") or c.get("cta_photo"), s.get("photo_pos") or c.get("cta_photo_pos"))
        return photo_of(s.get("photo"), s.get("photo_pos"))

    out_dir = pathlib.Path(a.out) / date[:4] / date[5:7] / cid
    out_dir.mkdir(parents=True, exist_ok=True)
    env = Environment(loader=FileSystemLoader(str(KIT / "templates")), autoescape=True)
    env.filters["md"] = md
    tpl = env.get_template("slide-v8.html.j2")
    kit_version = (KIT / "RENDER_VERSION").read_text().strip()
    report = {"id": cid, "charte": "v8", "kit_version": kit_version, "format": c.get("format", ""), "bg": "light",
              "cover_visual": "photo", "files": [], "errors": [], "warnings": []}
    if words(cover["title"]) + (1 if cover.get("number") else 0) > 12:
        report["errors"].append(f"couverture : titre de {words(cover['title'])} mots (+ chiffre), 12 au maximum")
    if cover.get("subtitle") and words(cover["subtitle"]) > 14:
        report["errors"].append(f"couverture : sous-titre de {words(cover['subtitle'])} mots, 14 au maximum")
    if not 5 <= n <= 7:
        report["errors"].append(f"{n} slides : la charte v8 en demande 5 à 7")
    if slides[-1]["type"] != "cta":
        report["errors"].append("la dernière slide doit être la conclusion avec le guide (type cta)")
    if not (cover.get("visual") or {}).get("photo"):
        report["errors"].append("couverture : photo IA obligatoire en charte v8 (visual.photo)")
    for i, s in enumerate(slides[1:-1], 2):
        txt = " ".join(str(s.get(k) or "") for k in ("title", "body", "quote", "note", "qbox"))
        txt += " " + " ".join(m.get("text", "") for m in s.get("messages", []))
        txt += " " + " ".join(f"{o.get('label', '')} {o.get('detail', '')}" for o in s.get("options", []) + s.get("steps", []))
        if words(txt) > 32 + 6 * len(s.get("messages", [])):
            report["warnings"].append(f"slide {i} : {words(txt)} mots (une idée par slide, 32 mots maximum hors bulles)")
    tmp = pathlib.Path(tempfile.mkdtemp(dir=KIT / "templates"))
    tmp_html = KIT / "templates" / "_render.html"
    emblem = "../assets/logo-2027-embleme.png"  # logo officiel (Laurent, 30/12/2026)

    def shoot(page, s, i, nn, name):
        hx, hy = halo_for(f"{cid}-{name}")
        ph = slide_photo(s)
        veil = s.get("veil") or ((cover.get("visual") or {}).get("veil") if s["type"] in ("cover", "hook") else None) \
            or (ph["veil"] if ph else "none")
        tmp_html.write_text(tpl.render(s=s, i=i, n=nn, tag=tag, emblem=emblem, veil=veil,
                                       photo_src=ph["src"] if ph else None, photo_pos=ph["pos"] if ph else None,
                                       halo_x=hx, halo_y=hy, **f), encoding="utf-8")
        page.goto(tmp_html.as_uri())
        fit, layout = page.evaluate("window.__fit()"), page.evaluate(LAYOUT_JS_V8)
        fit["clipped"] = page.evaluate(CLIP_JS_V8)
        png = tmp / f"{name}.png"
        page.screenshot(path=str(png), type="png")
        jpg = out_dir / f"{name}.jpg"
        Image.open(png).convert("RGB").resize((f["W"], f["H"]), Image.LANCZOS).save(
            jpg, "JPEG", quality=a.quality, optimize=True, progressive=False, subsampling=0)
        return fit, layout, jpg, ph

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": f["W"], "height": f["H"]}, device_scale_factor=SS)
        for i, s in enumerate(slides, 1):
            fit, layout, jpg, ph = shoot(page, s, i, n, f"feed-{i:02d}")
            report["files"].append({"file": str(jpg.relative_to(ROOT)), "format": "feed", "slide": i, "type": s["type"],
                                    "pose": None, "scene": ph["name"] if ph else None, "note": None,
                                    "scale": fit["scale"], "overflow": fit["overflow"], "title_lines": fit["title_lines"],
                                    "bytes": jpg.stat().st_size, "W": f["W"], "H": f["H"], "boxes": layout["boxes"], "hero": None})
            if fit["overflow"]:
                report["errors"].append(f"feed slide {i}: text overflows even at scale {fit['scale']} -> shorten it")
            for m in fit["clipped"]:
                report["errors"].append(f"feed slide {i}: {m}")
            if fit["scale"] < 0.9:
                report["warnings"].append(f"feed slide {i}: texte réduit à {int(fit['scale'] * 100)} % (raccourcir)")
            if s["type"] == "cover":
                tb = next((b for b in layout["boxes"] if b["role"] == "title"), None)
                if tb and tb["font"] < 80:
                    report["errors"].append(f"couverture : titre à {tb['font']:.0f} px après ajustement (80 px minimum) -> raccourcir")
                if fit["title_lines"] > 5:
                    report["errors"].append(f"couverture : titre sur {fit['title_lines']} lignes (5 au maximum)")
        hook = dict(cover, type="hook")
        fit, layout, jpg, ph = shoot(page, hook, 1, 1, "fb-01")
        report["fb"] = {"file": str(jpg.relative_to(ROOT)), "scale": fit["scale"], "overflow": fit["overflow"],
                        "scene": ph["name"] if ph else None, "bytes": jpg.stat().st_size,
                        "W": f["W"], "H": f["H"], "boxes": layout["boxes"]}
        browser.close()
    tmp_html.unlink(missing_ok=True)
    for x in tmp.iterdir():
        x.unlink()
    tmp.rmdir()
    (out_dir / "render-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"out": str(out_dir.relative_to(ROOT)), "charte": "v8", "slides": n,
                      "min_scale": min(r["scale"] for r in report["files"]),
                      "warnings": report["warnings"], "errors": report["errors"]}, ensure_ascii=False))
    sys.exit(1 if report["errors"] else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("content")
    ap.add_argument("--out", default=str(ROOT / "media"))
    ap.add_argument("--quality", type=int, default=92)
    a = ap.parse_args()

    c = json.loads(pathlib.Path(a.content).read_text(encoding="utf-8"))
    if c.get("charte") == "v8":
        return render_v8(c, a)
    if c.get("charte") in ("v6", "v7"):
        return render_v6(c, a, c["charte"])
    cid, date = c["id"], c["date"]  # date: YYYY-MM-DD (planned publication week)
    theme = c.get("theme", "bourse")
    kicker = c["kicker"]
    slides = c["slides"]
    n = len(slides)
    for s in slides:
        if isinstance(s.get("body"), str):
            s["body_paras"] = [p for p in s["body"].split("\n\n") if p.strip()]
    poses = pick_poses(c)
    mock = next((KIT / "assets" / f"guide-mockup.{e}" for e in ("png", "webp", "jpg") if (KIT / "assets" / f"guide-mockup.{e}").exists()), None)
    guide_mockup = f"../assets/{mock.name}" if mock else None
    scenes = pick_scenes(c)

    out_dir = pathlib.Path(a.out) / date[:4] / date[5:7] / cid
    out_dir.mkdir(parents=True, exist_ok=True)

    env = Environment(loader=FileSystemLoader(str(KIT / "templates")), autoescape=True)
    env.filters["md"] = md
    tpl = env.get_template("slide.html.j2")

    kit_version = ((KIT / "RENDER_VERSION") if (KIT / "RENDER_VERSION").exists() else (KIT / "VERSION")).read_text().strip() if ((KIT / "RENDER_VERSION").exists() or (KIT / "VERSION").exists()) else "?"
    report = {"id": cid, "kit_version": kit_version, "files": [], "errors": []}
    tmp = pathlib.Path(tempfile.mkdtemp(dir=KIT / "templates"))  # same depth -> ../fonts resolves
    tmp_html = KIT / "templates" / "_render.html"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for fmt, f in FORMATS.items():
            page = browser.new_page(viewport={"width": f["W"], "height": f["H"]}, device_scale_factor=SS)
            for i, s in enumerate(slides, 1):
                scene = load_scene(scenes[i - 1], f)
                pose = None if scene else poses[i - 1]
                note = None
                hx, hy = halo_for(f"{cid}-{i}")

                def render(pose_name):
                    fig = fig_geometry(pose_name, f) if pose_name else None
                    tmp_html.write_text(tpl.render(s=s, i=i, n=n, kicker=kicker, theme=theme, fmt=fmt, date=date,
                                                   fig=fig, scene=scene, guide_mockup=guide_mockup,
                                                   halo_x=hx, halo_y=hy, **f), encoding="utf-8")
                    page.goto(tmp_html.as_uri())
                    return page.evaluate("window.__fit()"), page.evaluate(LAYOUT_JS)

                fit, layout = render(pose)
                if pose:
                    cov, who = text_over_figure(layout, f["W"], f["H"])
                    if fit["overflow"] or fit["scale"] < MIN_SCALE_WITH_FIG or cov > 0.02:
                        note = (f"pose {pose} retirée : texte trop long (échelle {fit['scale']})" if cov <= 0.02
                                else f"pose {pose} retirée : chevauche « {who} »")
                        pose = None
                        fit, layout = render(None)
                png = tmp / f"{fmt}-{i:02d}.png"
                page.screenshot(path=str(png), type="png")
                jpg = out_dir / f"{fmt}-{i:02d}.jpg"
                # supersampled render (2x) downscaled with Lanczos: crisper text, smoother gradients
                Image.open(png).convert("RGB").resize((f["W"], f["H"]), Image.LANCZOS).save(
                    jpg, "JPEG", quality=a.quality, optimize=True, progressive=False, subsampling=0)
                rec = {"file": str(jpg.relative_to(ROOT)), "format": fmt, "slide": i, "type": s["type"],
                       "pose": pose, "scene": scene["name"] if scene else None, "note": note,
                       "scale": fit["scale"], "overflow": fit["overflow"], "bytes": jpg.stat().st_size,
                       "W": f["W"], "H": f["H"], "boxes": layout["boxes"], "hero": layout["hero"]}
                report["files"].append(rec)
                if fit["overflow"]:
                    report["errors"].append(f"{fmt} slide {i}: text overflows even at scale {fit['scale']} -> shorten it")
            if fmt == "feed":
                # Facebook: one single image, the cover's hook as a big headline (same scene as the cover)
                cover = next(s for s in slides if s["type"] == "cover")
                fb = c.get("fb") or {}
                hook = dict(cover, type="hook", title=fb.get("title", cover["title"]),
                            subtitle=fb.get("subtitle", cover.get("subtitle")))
                hook.pop("scene", None)
                fb_scene = fb.get("scene")  # own AI decor for Facebook (kit/assets/scenes/ia-<slug>-fb.jpg), else the cover's scene
                scene = load_scene(fb_scene if fb_scene in scene_catalog() else scenes[slides.index(cover)], f)
                hx, hy = halo_for(f"{cid}-fb")
                tmp_html.write_text(tpl.render(s=hook, i=1, n=1, kicker=kicker, theme=theme, fmt="fb", date=date,
                                               fig=None, scene=scene, guide_mockup=None,
                                               halo_x=hx, halo_y=hy, **f), encoding="utf-8")
                page.goto(tmp_html.as_uri())
                fit, layout = page.evaluate("window.__fit()"), page.evaluate(LAYOUT_JS)
                png = tmp / "fb-01.png"
                page.screenshot(path=str(png), type="png")
                jpg = out_dir / "fb-01.jpg"
                Image.open(png).convert("RGB").resize((f["W"], f["H"]), Image.LANCZOS).save(
                    jpg, "JPEG", quality=a.quality, optimize=True, progressive=False, subsampling=0)
                report["fb"] = {"file": str(jpg.relative_to(ROOT)), "scale": fit["scale"], "overflow": fit["overflow"],
                                "scene": scene["name"] if scene else None, "bytes": jpg.stat().st_size,
                                "W": f["W"], "H": f["H"], "boxes": layout["boxes"]}
                if fit["overflow"]:
                    report["errors"].append(f"fb: text overflows even at scale {fit['scale']} -> shorten it")
            page.close()
        browser.close()
    tmp_html.unlink(missing_ok=True)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()

    (out_dir / "render-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"out": str(out_dir.relative_to(ROOT)), "slides": n,
                      "min_scale": min(r["scale"] for r in report["files"]),
                      "poses": [r["pose"] for r in report["files"] if r["format"] == "feed"],
                      "notes": [f"{r['format']} {r['slide']}: {r['note']}" for r in report["files"] if r["note"]],
                      "errors": report["errors"]}, ensure_ascii=False))
    sys.exit(1 if report["errors"] else 0)


if __name__ == "__main__":
    main()
