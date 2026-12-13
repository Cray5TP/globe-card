"""Download the world base map (NASA Blue Marble Next Generation, public domain) from NASA GIBS.
usage: python fetch_world.py [--width 8192] [--out data/bm_world.jpg]"""
import argparse, os, requests

HERE = os.path.dirname(os.path.abspath(__file__))
URL = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap"
       "&LAYERS=BlueMarble_NextGeneration&STYLES=&SRS=EPSG:4326&BBOX=-180,-90,180,90&WIDTH={w}&HEIGHT={h}&FORMAT=image/jpeg")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--width", type=int, default=8192); ap.add_argument("--out", default=os.path.join(HERE, "data", "bm_world.jpg"))
    a = ap.parse_args()
    r = requests.get(URL.format(w=a.width, h=a.width // 2), timeout=300); r.raise_for_status()
    if not r.headers.get("content-type", "").startswith("image/"): raise SystemExit("GIBS did not return an image: " + r.text[:200])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); open(a.out, "wb").write(r.content)
    print("wrote", a.out, len(r.content) // 1024, "KB")


if __name__ == "__main__":
    main()
