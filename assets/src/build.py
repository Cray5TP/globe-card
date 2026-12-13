"""Builds data.js and the frame JPEGs used by the HTML figures from analysis/results.json and the demo videos in out/.
Run: python analysis/measure.py && python assets/src/build.py && python assets/src/render.py"""
import json, os, subprocess, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, ROOT)
import globe_card, earth

R = json.load(open(os.path.join(ROOT, "analysis", "results.json"))); rk = R["places"]["reykjavik"]
OUT = os.path.join(ROOT, "out")
FPS = 24; t_text = 6 - 1.9


def frame(mp4, t):
    cap = cv2.VideoCapture(mp4); cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * FPS))); ok, f = cap.read(); assert ok; return f


def save(name, f, w=960): cv2.imwrite(os.path.join(HERE, name), cv2.resize(f, (w, int(w * 9 / 16)), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])


def km(a): return f"{a / 1000:,.0f} km"


cur = globe_card.alt_curve(2.0, t_text, 6.0); strip = []
for i, t in enumerate([0.5, 2.5, 3.4, 4.0, 5.9]):
    save(f"strip{i}.jpg", frame(os.path.join(OUT, "reykjavik.mp4"), t), 480)
    strip.append({"t": t, "img": f"strip{i}.jpg", "alt": "altitude " + km(float(np.exp(cur(t))))})
save("reykjavik_final.jpg", frame(os.path.join(OUT, "reykjavik.mp4"), 5.9)); save("nairobi_final.jpg", frame(os.path.join(OUT, "nairobi.mp4"), 5.9), 440)
ko = os.path.join(OUT, "reykjavik_ko_f140.png")
if os.path.exists(ko): save("reykjavik_ko.jpg", cv2.imread(ko), 440)
def switch_alt(name):  # altitude below which a plate starts to blend in: footprint = 12 x plate resolution (earth.fade)
    bb = json.load(open(os.path.join(ROOT, "cache", "64.1466_-21.9426", f"plate_{name}.json")))["bbox"]
    mpp = (bb[2] - bb[0]) / 6144 * np.cos(np.radians(64.1466)); return 12 * mpp / earth.FOOT


D = {"sw_region": switch_alt("region"), "sw_mid": switch_alt("mid"), "date": R["date"], "cpu": R["cpu"], "cores": R["cores"], "by_altitude_ms": rk["by_altitude_ms"], "series": rk["frame_render_ms_series"],
     "fr": rk["frame_render_ms"], "text_at": t_text, "places": R["places"], "strip": strip}
open(os.path.join(HERE, "data.js"), "w").write("const D=" + json.dumps(D) + ";")
# demo gif: cut straight from the real video (512x288, 10 fps)
gif = os.path.join(os.path.dirname(HERE), "demo.gif")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "reykjavik.mp4"), "-vf",
                "fps=10,scale=512:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle", "-loop", "0", gif], check=True)
print("demo.gif", os.path.getsize(gif) // 1024, "KB")
