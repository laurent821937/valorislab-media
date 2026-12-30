#!/usr/bin/env python3
"""Contrôle bloquant d'un Reel : check_reel.py <reel.html> <reel.mp4> [--sheet controle.jpg]

Vidéo : 1080x1920, H.264 yuv420p, 30 i/s, piste audio, 15 à 35 s, 25 Mo au plus, durée = DUR de la page.
Page  : nouveau logo (30/12/2026), signature finale, aucune ancienne couleur ni ancien logo, aucun bloc hors des zones.
Affiche un JSON ; code de sortie 1 en cas d'erreur.
"""
import json
import pathlib
import re
import subprocess
import sys

from playwright.sync_api import sync_playwright

OLD = ["logo-emblem", "#A97A2E", "#8A6424", "#4F6478", "#8E6A2C", "#2B2420"]
NEED = ["logo-2027-embleme.png", "logo-2027-nom.png", "logo-2027-n-embleme.png", "signature(t"]
BOXES = """() => [...document.querySelectorAll('.sc')].filter(s => getComputedStyle(s).visibility == 'visible' && +getComputedStyle(s).opacity > .95)
  .flatMap(s => [...s.querySelectorAll('.bx, .ln>span')].filter(e => +getComputedStyle(e).opacity > .95).map(e => {
    const r = e.getBoundingClientRect(), g = document.createRange(); g.selectNodeContents(e); const q = g.getBoundingClientRect();
    return [e.id || e.textContent.trim().slice(0, 30), Math.min(r.left, q.left || r.left), Math.max(e.matches('.card') ? r.right : 0, q.right), r.top, Math.max(e.matches('.card') ? r.bottom : 0, q.bottom)]; }))"""


def main():
    html, mp4 = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    errors = []
    src = html.read_text(encoding="utf-8")
    errors += [f"ancien élément de charte : {x}" for x in OLD if x.lower() in src.lower()]
    errors += [f"élément obligatoire absent : {x}" for x in NEED if x not in src]
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.on("pageerror", lambda e: errors.append(f"erreur JS : {e}"))
        pg.goto(html.resolve().as_uri())
        pg.evaluate("ready()")
        dur = pg.evaluate("DUR")
        run = {}  # hors zone pendant 0,5 s ou plus ; une entrée animée est ignorée
        for t in range(int((dur - 3) * 4)):
            pg.evaluate("t=>seek(t)", t / 4)
            out = {n: (x0, x1, y0, y1) for n, x0, x1, y0, y1 in pg.evaluate(BOXES) if x0 < 38 or x1 > 1042 or y0 < 250 or y1 > 1500}
            run = {n: run.get(n, 0) + 1 for n in out}
            for name, (x0, x1, y0, y1) in out.items():
                if run[name] == 3:
                    errors.append(f"« {name} » hors zone à {t / 4:.2f} s (x {x0:.0f}-{x1:.0f}, y {y0:.0f}-{y1:.0f})")
        b.close()
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4)], capture_output=True, check=True).stdout)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    got = (v["codec_name"], v["width"], v["height"], v["pix_fmt"], v["r_frame_rate"])
    if got != ("h264", 1080, 1920, "yuv420p", "30/1"):
        errors.append(f"format vidéo : {got}")
    if not any(s["codec_type"] == "audio" for s in info["streams"]):
        errors.append("piste audio absente")
    d, size = float(info["format"]["duration"]), int(info["format"]["size"])
    if not 15 <= d <= 35:
        errors.append(f"durée {d:.1f} s (15 à 35 attendues)")
    if abs(d - dur) > .2:
        errors.append(f"vidéo de {d:.1f} s mais page de {dur} s : refaire le rendu")
    if size > 25e6:
        errors.append(f"fichier de {size / 1e6:.1f} Mo (25 au plus)")
    if "--sheet" in sys.argv:
        out = sys.argv[sys.argv.index("--sheet") + 1]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf", f"fps={16 / d:.4f},scale=300:-1,tile=8x2", "-frames:v", "1", out], check=True)
    print(json.dumps({"ok": not errors, "duree": round(d, 1), "mo": round(size / 1e6, 1), "errors": errors}, ensure_ascii=False, indent=1))
    sys.exit(bool(errors))


if __name__ == "__main__":
    main()
