"""Download the satellite plates for one location -> <dir>/plate_{region,mid}.jpg + .json (Mercator bbox in metres) + credits.json
 region: NASA GIBS Blue Marble Next Generation (public domain, ~500 m/px, 3200 km wide)
 mid   : Copernicus Sentinel-2 L2A true-colour 10 m (AWS Earth Search COGs, free incl. commercial use, attribution required), 140 km wide,
         a mosaic that prefers tiles from the same day"""
import time, math, json, os, collections, datetime, numpy as np, cv2, requests, rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as tb
HERE = os.path.dirname(os.path.abspath(__file__))
R = 6378137.0
STAC = "https://earth-search.aws.element84.com/v1/search"
CREDIT_S2 = "Contains modified Copernicus Sentinel data"


def merc(lon, lat): return R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
def unmerc(x, y): return math.degrees(x / R), math.degrees(2 * math.atan(math.exp(y / R)) - math.pi / 2)


def _save(d, name, img, bb):
    cv2.imwrite(os.path.join(d, f"plate_{name}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 93])
    json.dump({"bbox": bb, "size": img.shape[:2]}, open(os.path.join(d, f"plate_{name}.json"), "w"))


def pick_scenes(bb):
    (x0, y0), (x1, y1) = unmerc(bb[0], bb[1]), unmerc(bb[2], bb[3])
    now = datetime.date.today(); t0 = (now - datetime.timedelta(days=540)).isoformat()
    for _try in range(4):  # the STAC API sometimes answers 502 -> retry
        r = requests.post(STAC, timeout=60, json={"collections": ["sentinel-2-l2a"], "bbox": [x0, y0, x1, y1], "limit": 200,
        "datetime": f"{t0}T00:00:00Z/{now.isoformat()}T00:00:00Z", "query": {"eo:cloud_cover": {"lt": 30}}})
        if r.status_code == 200: break
        time.sleep(5)
    r.raise_for_status(); items = r.json()["features"]
    if not items: raise RuntimeError("no Sentinel-2 scene with < 30% cloud cover in the last 540 days")
    byday = collections.defaultdict(list)
    for f in items: byday[f["properties"]["datetime"][:10]].append(f)
    # prefer the day with the most tiles and least cloud (fewest seams between dates); fill missing tiles by lowest cloud
    best = max(byday.values(), key=lambda g: (len({f["properties"]["grid:code"] for f in g}), -np.mean([f["properties"]["eo:cloud_cover"] for f in g])))
    chosen = sorted(best, key=lambda f: f["properties"]["eo:cloud_cover"]); have = {f["properties"]["grid:code"] for f in chosen}
    for f in sorted(items, key=lambda f: f["properties"]["eo:cloud_cover"]):
        g = f["properties"]["grid:code"]
        if g not in have: chosen.append(f); have.add(g)
    return chosen


def fetch(lat, lon, d, px_mid=6144, px_reg=6144):
    os.makedirs(d, exist_ok=True)
    if os.path.exists(os.path.join(d, "credits.json")): return d
    cx, cy = merc(lon, lat); k = 1 / math.cos(math.radians(lat))
    h = 1600000 * k; bb = [cx - h, cy - h, cx + h, cy + h]
    u = ("https://gibs.earthdata.nasa.gov/wms/epsg3857/best/wms.cgi?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=BlueMarble_NextGeneration&STYLES=&SRS=EPSG:3857"
         f"&BBOX={bb[0]},{bb[1]},{bb[2]},{bb[3]}&WIDTH={px_reg}&HEIGHT={px_reg}&FORMAT=image/jpeg")
    img = cv2.imdecode(np.frombuffer(requests.get(u, timeout=180).content, np.uint8), 1)
    if img is None or img.shape[0] != px_reg: raise RuntimeError("GIBS Blue Marble download failed")
    _save(d, "region", img, bb)
    h = 70000 * k; bb = [cx - h, cy - h, cx + h, cy + h]; sc = pick_scenes(bb)
    out = np.zeros((px_mid, px_mid, 3), np.uint8)
    for f in sc:  # fill only empty pixels, least cloud first
        with rasterio.open(f["assets"]["visual"]["href"]) as src, WarpedVRT(src, crs="EPSG:3857", transform=tb(*bb, px_mid, px_mid), width=px_mid, height=px_mid,
                                                                            resampling=Resampling.bilinear, nodata=0) as v:
            a = v.read([1, 2, 3]).transpose(1, 2, 0)[:, :, ::-1]
        m = (a.sum(2) > 0) & (out.sum(2) == 0); out[m] = a[m]
    _save(d, "mid", out, bb)
    json.dump({"region": "NASA GIBS Blue Marble Next Generation (public domain)", "mid": CREDIT_S2,
               "credit_line": CREDIT_S2 + " " + sorted({f["properties"]["datetime"][:4] for f in sc})[-1],
               "scenes": [(f["id"], f["properties"]["eo:cloud_cover"]) for f in sc]}, open(os.path.join(d, "credits.json"), "w"), ensure_ascii=False)
    return d
