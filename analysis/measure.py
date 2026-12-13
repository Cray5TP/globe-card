"""Measures globe-card on this machine and writes analysis/results.json.
usage: python analysis/measure.py [--places reykjavik,nairobi]
 - fetch_s: wall time of plates.fetch() into an empty cache (network: NASA GIBS + Sentinel-2 on AWS), one run
 - render run: full `python globe_card.py ...` subprocess, wall time, output size
 - by_altitude_ms: median of 5 Earth.render() calls (1920x1080) at log-spaced altitudes
 - frame_render_ms: per-frame Earth.render time along the real altitude curve of the 6 s clip (all 144 frames)"""
import argparse, json, os, platform, subprocess, sys, time, statistics as st
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
import plates, earth, globe_card

PLACES = {"reykjavik": (64.1466, -21.9426, "Iceland", "Reykjavik"), "nairobi": (-1.2921, 36.8219, "Kenya", "Nairobi")}


def cpu_name():
    try: return subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"], capture_output=True, text=True).stdout.strip()
    except Exception: return platform.processor()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--places", default="reykjavik,nairobi"); ap.add_argument("--out", default=os.path.join(ROOT, "out"))
    a = ap.parse_args(); cache = os.path.join(ROOT, "cache"); os.makedirs(a.out, exist_ok=True)
    res = {"date": time.strftime("%Y-%m-%d"), "cpu": cpu_name(), "cores": os.cpu_count(), "python": platform.python_version(), "numpy": np.__version__,
           "opencv": cv2.__version__, "os": platform.platform(), "places": {}}
    for key in a.places.split(","):
        lat, lon, c, r = PLACES[key]; d = os.path.join(cache, f"{lat}_{lon}"); p = {}
        t = time.perf_counter(); plates.fetch(lat, lon, d); p["fetch_s"] = round(time.perf_counter() - t, 1)
        p["plate_mb"] = {n: round(os.path.getsize(os.path.join(d, f"plate_{n}.jpg")) / 1e6, 2) for n in ("region", "mid")}
        p["credit_line"] = json.load(open(os.path.join(d, "credits.json")))["credit_line"]
        out = os.path.join(a.out, f"{key}.mp4")
        t = time.perf_counter()
        subprocess.run([sys.executable, os.path.join(ROOT, "globe_card.py"), "--lat", str(lat), "--lon", str(lon), "--country", c, "--region", r, "--out", out,
                        "--cache-dir", cache], check=True, capture_output=True)
        p["render_wall_s"] = round(time.perf_counter() - t, 1); j = json.load(open(os.path.join(a.out, f"{key}.json")))
        p["frames"] = j["frames"]; p["sec"] = j["sec"]; p["ms_per_frame_wall"] = round(p["render_wall_s"] * 1000 / j["frames"])
        p["mp4_mb"] = round(os.path.getsize(out) / 1e6, 2)
        if key == "reykjavik":
            t = time.perf_counter(); E = earth.Earth(d, lat); p["earth_init_s"] = round(time.perf_counter() - t, 2)
            E.render(lon, lat, 1e7)   # warm-up
            by = {}
            for alt in np.geomspace(1.1e8, 6.5e4, 12):
                ts = []
                for _ in range(5):
                    t = time.perf_counter(); E.render(lon, lat, float(alt)); ts.append((time.perf_counter() - t) * 1000)
                by[f"{alt:.3g}"] = round(st.median(ts))
            p["by_altitude_ms"] = by
            cur = globe_card.alt_curve(2.0, 6 - 1.9, 6.0); fr = []
            for i in range(144):
                alt = float(np.exp(cur(i / 24))); t = time.perf_counter(); E.render(lon, lat, alt); fr.append((time.perf_counter() - t) * 1000)
            p["frame_render_ms"] = {"median": round(st.median(fr)), "min": round(min(fr)), "max": round(max(fr)), "total_s": round(sum(fr) / 1000, 1)}
            p["frame_render_ms_series"] = [round(x) for x in fr]
        res["places"][key] = p; print(key, {k: v for k, v in p.items() if not isinstance(v, (dict, list))}, flush=True)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
