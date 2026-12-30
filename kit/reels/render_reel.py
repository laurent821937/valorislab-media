#!/usr/bin/env python3
"""Reel Instagram 1080x1920, 30 i/s, H.264 + piste audio silencieuse. Usage : render_reel.py kit/reels/<x>.html <sortie.mp4> [--sheet sortie.jpg]
La page expose window.ready(), window.DUR (s) et window.seek(t)."""
import sys,pathlib,subprocess,tempfile,concurrent.futures as cf
from playwright.sync_api import sync_playwright
FPS=30
def part(a):
    url,d,k,n=a
    with sync_playwright() as p:
        b=p.chromium.launch(); pg=b.new_page(viewport={"width":1080,"height":1920}); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto(url); pg.evaluate("ready()"); N=round(pg.evaluate("DUR")*FPS)
        for i in range(k,N,n): pg.evaluate("t=>seek(t)",i/FPS); pg.screenshot(path=f"{d}/{i:05d}.jpg",type="jpeg",quality=93)
        b.close(); assert not errs,errs
        return N
if __name__=="__main__":
    src,out=pathlib.Path(sys.argv[1]).resolve(),sys.argv[2]
    if "--sheet" in sys.argv:
        from PIL import Image; import io
        with sync_playwright() as p:
            b=p.chromium.launch(); pg=b.new_page(viewport={"width":1080,"height":1920}); pg.on("pageerror",lambda e:print("ERREUR",e)); pg.goto(src.as_uri()); pg.evaluate("ready()"); D=pg.evaluate("DUR"); T=[.3,2.8,6,9.2 if D<25 else 9,11.5,13.9,17,19.6,23]
            s=Image.new("RGB",(len(T)*330,587))
            for k,t in enumerate(T): pg.evaluate("t=>seek(t)",t); s.paste(Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((326,580)),(k*330,3))
            s.save(sys.argv[sys.argv.index("--sheet")+1],quality=88)
        sys.exit()
    with tempfile.TemporaryDirectory() as d:
        with cf.ProcessPoolExecutor(4) as ex: N=list(ex.map(part,[(src.as_uri(),d,k,4) for k in range(4)]))[0]
        subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(FPS),"-i",f"{d}/%05d.jpg","-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-shortest","-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-profile:v","high","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-vf","scale=in_range=pc:out_range=tv:out_color_matrix=bt709","-c:a","aac","-b:a","128k","-movflags","+faststart",out],check=True)
