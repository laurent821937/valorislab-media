#!/usr/bin/env python3
"""Reel premium 1080x1920, 30 i/s, H.264, avec flou de mouvement réel (4 sous-images par image, obturateur 180°).

Planche de contrôle : render_premium.py <reel.html> --sheet planche.jpg
Vidéo              : render_premium.py <reel.html> <sortie.mp4>
La page expose window.ready(), window.DUR (secondes), window.SHEET (instants de la planche) et window.seek(t).
"""
import concurrent.futures as cf
import io
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

FPS, SUB, WORKERS = 30, 4, 4
SIZE = {"width": 1080, "height": 1920}


def open_page(p, url):
    b = p.chromium.launch()
    pg = b.new_page(viewport=SIZE)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.evaluate("ready()")
    return b, pg, errs


def grab(pg, t):
    pg.evaluate("t=>seek(t)", t)
    return np.asarray(Image.open(io.BytesIO(pg.screenshot(type="jpeg", quality=95))).convert("RGB"), dtype=np.uint16)


def part(a):
    """Rend un tronçon continu en un fichier H.264 quasi sans perte."""
    url, first, last, out = a
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-pix_fmt", "yuv444p", out], stdin=subprocess.PIPE)
    with sync_playwright() as p:
        b, pg, errs = open_page(p, url)
        for i in range(first, last):
            acc = grab(pg, i / FPS)
            ref = acc
            moving = False
            for s in range(1, SUB):
                fr = grab(pg, (i + .5 * s / SUB) / FPS)
                moving = moving or bool(np.abs(fr.astype(np.int32) - ref).max() > 40)
                acc = acc + fr
                if s == 1 and not moving:
                    acc = ref * SUB
                    break
            ff.stdin.write(((acc + SUB // 2) // SUB).astype(np.uint8).tobytes())
        b.close()
    ff.stdin.close()
    assert ff.wait() == 0 and not errs, errs
    return out


def main():
    src = pathlib.Path(sys.argv[1]).resolve().as_uri()
    if sys.argv[2] == "--sheet":
        with sync_playwright() as p:
            b, pg, errs = open_page(p, src)
            times = pg.evaluate("SHEET")
            cols = (len(times) + 1) // 2
            sheet = Image.new("RGB", (cols * 364, 2 * 644))
            for k, t in enumerate(times):
                im = Image.fromarray(grab(pg, t).astype(np.uint8)).resize((360, 640), Image.LANCZOS)
                sheet.paste(im, ((k % cols) * 364, (k // cols) * 644))
            sheet.save(sys.argv[3], quality=90)
            print("erreurs JS :", errs)
            b.close()
        return
    out = pathlib.Path(sys.argv[2])
    work = pathlib.Path(sys.argv[3])
    work.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b, pg, _ = open_page(p, src)
        n = round(pg.evaluate("DUR") * FPS)
        b.close()
    cuts = [round(n * k / WORKERS) for k in range(WORKERS + 1)]
    jobs = [(src, cuts[k], cuts[k + 1], str(work / f"{out.stem}-{k}.mkv")) for k in range(WORKERS)]
    with cf.ProcessPoolExecutor(WORKERS) as ex:
        parts = list(ex.map(part, jobs))
    lst = work / f"{out.stem}.txt"
    lst.write_text("".join(f"file '{x}'\n" for x in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                    "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)], check=True)
    print("ok", out, n, "images")


if __name__ == "__main__":
    main()
