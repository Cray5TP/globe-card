"""globe-card: a spinning-earth-to-satellite zoom with a location pin and a two-line label card, rendered to video.
usage: python globe_card.py --lat 64.1466 --lon -21.9426 --country Iceland --region Reykjavik --out out/reykjavik.mp4 [--sec 6] [--fps 24]
output: out.mp4 (video only) - out.json (label onset, frames, imagery credit) - out_sheet.jpg (contact sheet)
        with --drum/--whoosh: also out_sfx.wav (48 kHz stereo stem) and out_preview.mp4 (video + sound)
CPU only (numpy + OpenCV), leaves 2 cores free. Satellite plates are downloaded once into <cache-dir>/<lat>_<lon>/."""
import os, sys, json, math, argparse, subprocess, numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import plates, earth
W, H = earth.W, earth.H
FONT = os.path.join(HERE, "font", "BlackHanSans-Regular.ttf")
SR = 48000


def alt_curve(t_zoom, t_text, sec):
    """Log-altitude PCHIP (continuous speed): 1.1e8 m (small globe) -> 3.5e7 m at zoom start -> ~150 km view width at label time -> ~60 km at the end."""
    return PchipInterpolator([0, t_zoom, t_text, sec], np.log([1.1e8, 3.5e7, 1.57e5, 6.5e4]))


def starfield(seed=7):
    rng = np.random.default_rng(seed); im = np.zeros((H, W), np.float32)
    for _ in range(1100):
        x, y = rng.integers(0, W), rng.integers(0, H); im[y, x] = rng.random() ** 3 * 1.0 + 0.15
    im = cv2.GaussianBlur(im, (0, 0), 0.9) * 5.0
    return np.clip(im[..., None] * np.array([255, 245, 235], np.float32) * 0.9, 0, 255)


def pin_sprite(h=58):
    """Yellow map pin (teardrop), drawn at 4x and shrunk so its screen size is fixed. Returns BGRA, the tip is bottom-centre."""
    s = 4; w = int(h * 0.66); im = np.zeros((h * s, w * s, 4), np.uint8); cx = w * s // 2; r = int(w * s * 0.5)
    cy = r + 2 * s
    cv2.circle(im, (cx, cy), r, (0, 190, 250, 255), -1, cv2.LINE_AA)
    cv2.fillConvexPoly(im, np.array([[cx - int(r * .87), cy + r // 2], [cx + int(r * .87), cy + r // 2], [cx, h * s - 2]]), (0, 190, 250, 255), cv2.LINE_AA)
    cv2.circle(im, (cx, cy), r // 3, (40, 60, 90, 255), -1, cv2.LINE_AA)
    return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)


def text_layer(country, region, font=FONT):
    """BGRA layer (soft shadow + white text) and the text mask.
    Layout: top line ~26% of the frame height (max 55% width), bottom line ~23% (max 80% width), a gap in between where the pin tip sits."""
    def ink(s, size):
        f = ImageFont.truetype(font, size); return f, f.getbbox(s)
    def fit(s, hpx, wmax):
        f, b = ink(s, 300); k = min(hpx / (b[3] - b[1]), wmax / (b[2] - b[0])); return ink(s, max(20, int(300 * k)))
    f1, b1 = fit(country, 0.26 * H, 0.55 * W); f2, b2 = fit(region, 0.23 * H, 0.80 * W)
    mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
    y1b = 0.445 * H; y2t = 0.555 * H          # the pin tip (screen centre) sits in the gap between the two lines
    for s, f, b, top in ((country, f1, b1, y1b - (b1[3] - b1[1])), (region, f2, b2, y2t)):
        d.text(((W - (b[2] - b[0])) / 2 - b[0], top - b[1]), s, font=f, fill=255)
    m = np.asarray(mask, np.float32) / 255
    sh = cv2.GaussianBlur(cv2.dilate(m, np.ones((15, 15), np.uint8)), (0, 0), 30)      # soft dark shadow
    sh = np.clip(sh * 1.7, 0, 0.88)
    # RGB = text mask * 255 (white text, black shadow), alpha = max(shadow, text)
    lay = np.dstack([255 * m, 255 * m, 255 * m, 255 * np.maximum(sh, m)])
    return lay, m


def over(base, lay, a_mult=1.0):
    """Composite a BGRA float layer over BGR."""
    a = (lay[..., 3:4] / 255) * a_mult
    return base * (1 - a) + lay[..., :3] * a


def sfx_stem(t_onset, sec, drum=None, whoosh=None, drum_db=-4.0, whoosh_db=-20.0, t_whoosh=1.8):
    """Optional sound stem: the drum's peak lands on the label onset, the whoosh starts at t_whoosh. Needs ffmpeg to decode."""
    def ld(p):
        b = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(b, np.float32).copy()
    def put(mix, x, t0, db):
        x = x / np.abs(x).max() * 10 ** (db / 20); i = int(round(t0 * SR)); i0 = max(0, -i); x = x[i0:]; i = max(i, 0)
        n = min(len(x), len(mix) - i); mix[i:i + n] += x[:n]
    mix = np.zeros(int(sec * SR), np.float32)
    if whoosh:
        wh = ld(whoosh); wh[:int(.15 * SR)] *= np.linspace(0, 1, int(.15 * SR)); wh[-int(.3 * SR):] *= np.linspace(1, 0, int(.3 * SR))
        put(mix, wh, t_whoosh, whoosh_db)
    if drum:
        d = ld(drum); dk = int(np.argmax(np.abs(d)))
        d = d[:int(1.2 * SR)]; d[-int(.15 * SR):] *= np.linspace(1, 0, int(.15 * SR))
        put(mix, d, t_onset - dk / SR, drum_db)
    return np.stack([mix, mix], 1)


def contact_sheet(mp4, out, n=8):
    cap = cv2.VideoCapture(mp4); tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps = cap.get(cv2.CAP_PROP_FPS); tiles = []
    for i in np.linspace(0, tot - 1, n).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i)); ok, f = cap.read(); f = cv2.resize(f, (480, 270), interpolation=cv2.INTER_AREA)
        cv2.putText(f, f"{i / fps:.2f}s #{i}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA); tiles.append(f)
    cv2.imwrite(out, np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])]), [cv2.IMWRITE_JPEG_QUALITY, 90])


def parse(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lat", type=float, required=True, help="latitude, degrees"); ap.add_argument("--lon", type=float, required=True, help="longitude, degrees")
    ap.add_argument("--country", required=True, help="top label line"); ap.add_argument("--region", required=True, help="bottom label line")
    ap.add_argument("--out", required=True, help="output .mp4 path")
    ap.add_argument("--sec", type=float, default=6.0, help="clip length in seconds"); ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--zoom-start", dest="zs", type=float, default=2.0, help="second at which the satellite zoom starts to accelerate")
    ap.add_argument("--text-at", type=float, default=None, help="second at which the label switches on (default: sec - 1.9)")
    ap.add_argument("--frames", default=None, help="debug: comma-separated frame numbers to export as PNG instead of a video")
    ap.add_argument("--cache-dir", default=os.path.join(HERE, "cache"), help="where satellite plates are stored (default: ./cache next to this script)")
    ap.add_argument("--world", default=os.path.join(HERE, "data", "bm_world.jpg"), help="equirectangular world base map")
    ap.add_argument("--font", default=FONT, help="TTF font for the label")
    ap.add_argument("--drum", default=None, help="optional sound file whose peak lands on the label onset")
    ap.add_argument("--whoosh", default=None, help="optional sound file that starts at 1.8 s")
    a = ap.parse_args(argv)
    t_text = a.text_at if a.text_at is not None else a.sec - 1.9
    if not 0 <= a.zs < t_text < a.sec: ap.error(f"need 0 <= --zoom-start ({a.zs}) < label time ({t_text}) < --sec ({a.sec})")
    return a


def main(argv=None):
    a = parse(argv)
    cv2.setNumThreads(max(1, (os.cpu_count() or 4) - 2))
    fps = a.fps; n = int(round(a.sec * fps)); t_text = a.text_at if a.text_at is not None else a.sec - 1.9
    f_text = int(round(t_text * fps)); onset = f_text / fps
    d = plates.fetch(a.lat, a.lon, os.path.join(a.cache_dir, f"{a.lat}_{a.lon}")); cred = json.load(open(os.path.join(d, "credits.json")))
    E = earth.Earth(d, a.lat, a.world); curve = alt_curve(a.zs, t_text, a.sec); stars = starfield()
    lay, _m = text_layer(a.country, a.region, a.font); pin = pin_sprite(); ph, pw = pin.shape[:2]
    out = os.path.abspath(a.out); os.makedirs(os.path.dirname(out), exist_ok=True)
    only = None if a.frames is None else {int(x) for x in a.frames.split(",")}
    enc = None if only else subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-crf", "13", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(n):
        if only is not None and i not in only: continue
        t = i / fps; alt = float(np.exp(curve(t)))
        img, hit = E.render(a.lon, a.lat, alt)
        img = img.astype(np.float32) + np.where(hit[..., None], 0, stars)   # stars outside the sphere
        img *= float(earth.smooth(t / 0.9))                                        # globe fades in
        # pin: fades in over ~0.3 s once the view is narrower than ~4000 km, fixed screen size (tip = screen centre)
        pa = float(earth.smooth((math.log(2.0e7) - math.log(alt)) / (math.log(2.0e7) - math.log(2.6e6))))
        if pa > 0.01:
            y0 = H // 2 - ph; x0 = W // 2 - pw // 2; pa4 = pin[..., 3:4] / 255 * pa
            img[y0:y0 + ph, x0:x0 + pw] = img[y0:y0 + ph, x0:x0 + pw] * (1 - pa4) + pin[..., :3] * pa4
        if i >= f_text:                                                            # label on in one frame + 3-frame scale settle 1.06 -> 1.00
            k = i - f_text; s = 1.06 - 0.02 * k if k < 3 else 1.0
            L = lay if s == 1.0 else cv2.warpAffine(lay, cv2.getRotationMatrix2D((W / 2, H / 2), 0, s), (W, H), flags=cv2.INTER_LINEAR)
            img = over(img, L)
        fr = np.clip(img, 0, 255).astype(np.uint8)
        if only is not None: cv2.imwrite(f"{os.path.splitext(out)[0]}_f{i}.png", fr)
        else: enc.stdin.write(fr.tobytes())
        if i % 12 == 0: print(f"frame {i}/{n}", flush=True)
    if only: return
    enc.stdin.close(); enc.wait()
    base = os.path.splitext(out)[0]; info = {}
    if a.drum or a.whoosh:
        sf.write(base + "_sfx.wav", sfx_stem(onset, a.sec, a.drum, a.whoosh), SR, subtype="PCM_24")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out, "-i", base + "_sfx.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", base + "_preview.mp4"], check=True)
        info["sfx"] = {"drum": os.path.basename(a.drum or ""), "whoosh": os.path.basename(a.whoosh or "")}
    json.dump({"fps": fps, "frames": n, "sec": a.sec, "text_onset_frame": f_text, "text_onset_sec": onset, "zoom_start_sec": a.zs,
               "pin_tip_px": [W // 2, H // 2], "imagery_credit_line": cred["credit_line"], "imagery": {"region": cred["region"], "mid": cred["mid"]},
               "scenes": cred["scenes"], "country": a.country, "region": a.region, "lat": a.lat, "lon": a.lon, **info}, open(base + ".json", "w"), ensure_ascii=False, indent=1)
    contact_sheet(out, base + "_sheet.jpg"); print("done", a.out)


if __name__ == "__main__":
    main()
