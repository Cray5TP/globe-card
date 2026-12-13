"""Globe -> satellite continuous-zoom renderer (CPU, numpy + OpenCV).
For every pixel of a perspective camera a ray is cast at the sphere (float64); the hit longitude/latitude is used to sample
world (Blue Marble 8k) -> region (Blue Marble, 3200 km wide) -> mid (Sentinel-2, 140 km wide) plates, blended by altitude (m).
    e = Earth(plates_dir, lat); img, hit = e.render(lon, lat, alt)   # BGR uint8, no color grading"""
import os, json, math, numpy as np, cv2
np.seterr(invalid="ignore")
W, H = 1920, 1080
R = 6378137.0
TANH = math.tan(math.radians(30.0) / 2)
FOOT = 2 * TANH / H                      # ground size of one screen pixel per metre of altitude (nadir approximation)
HERE = os.path.dirname(os.path.abspath(__file__))


def smooth(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


class Plate:
    def __init__(self, path, latc, equirect=False, feather=0):
        img = cv2.imread(path)
        if equirect:
            self.bbox = None; self.mpp = 2 * math.pi * R / img.shape[1]
        else:
            self.bbox = json.load(open(path[:-4] + ".json"))["bbox"]
            self.mpp = (self.bbox[2] - self.bbox[0]) / img.shape[1] * math.cos(math.radians(latc))
        self.equirect = equirect
        valid = (img.sum(2) > 0).astype(np.uint8)
        if not equirect:  # fill holes: only empty regions touching the border count as 'no data' (black pixels inside shadows are data)
            n, lab, st, _ = cv2.connectedComponentsWithStats(1 - valid, connectivity=4)
            for j in range(1, n):
                x, y, w_, h_, _a = st[j]
                if not (x == 0 or y == 0 or x + w_ >= valid.shape[1] or y + h_ >= valid.shape[0]): valid[lab == j] = 1
            v = cv2.copyMakeBorder(valid, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)  # feathered edge
            dt = cv2.distanceTransform(v, cv2.DIST_L2, 3)[1:-1, 1:-1]
            valid = (smooth(dt / feather) * 255).astype(np.uint8)
        else:
            valid = valid * 255
        self.img = np.dstack([img, valid]); self.cache = {}

    def level(self, foot):
        """Plate downscaled to the footprint (avoids moire), cached in 0.5% steps."""
        s = min(1.0, self.mpp / max(foot, 1e-6)); k = round(s * 200) / 200 if s < 1 else 1.0
        if k not in self.cache:
            if len(self.cache) > 6: self.cache.clear()
            self.cache[k] = self.img if k >= 1 else cv2.resize(self.img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        return self.cache[k]

    def sample(self, lon, lat, foot):
        im = self.level(foot); h, w = im.shape[:2]
        if self.equirect:
            u = (lon / (2 * np.pi) + 0.5) * w - 0.5; v = (0.5 - lat / np.pi) * h - 0.5
        else:
            mx = R * lon; my = R * np.log(np.tan(np.pi / 4 + lat / 2)); b = self.bbox
            u = (mx - b[0]) / (b[2] - b[0]) * w - 0.5; v = (b[3] - my) / (b[3] - b[1]) * h - 0.5
        out = cv2.remap(im, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        return out[..., :3].astype(np.float32), out[..., 3].astype(np.float32) / 255.0


def fade(foot, mpp, hi=12.0, lo=4.0):
    """0 -> 1 while the footprint shrinks from hi x to lo x the plate resolution (log interpolation = cross-fade between plates)."""
    return float(smooth((math.log(hi * mpp) - math.log(foot)) / (math.log(hi) - math.log(lo))))


class Earth:
    S = 4   # rays are computed on a 1/4 grid; only the lon/lat *differences* are interpolated to full size

    def __init__(self, pdir, latc, world=None):
        self.world = Plate(world or os.path.join(HERE, "data", "bm_world.jpg"), latc, True)
        self.layers = [Plate(os.path.join(pdir, "plate_region.jpg"), latc, feather=200),
                       Plate(os.path.join(pdir, "plate_mid.jpg"), latc, feather=400)]
        S = self.S; yy, xx = np.mgrid[0:H // S, 0:W // S].astype(np.float64)
        xx = (xx + 0.5) * S - 0.5; yy = (yy + 0.5) * S - 0.5
        self.sx = (xx - (W - 1) / 2) / (H / 2 / TANH); self.sy = ((H - 1) / 2 - yy) / (H / 2 / TANH)

    def render(self, lon_deg, lat_deg, alt):
        lon0, lat0 = math.radians(lon_deg), math.radians(lat_deg)
        up = np.array([math.cos(lat0) * math.cos(lon0), math.cos(lat0) * math.sin(lon0), math.sin(lat0)])
        east = np.array([-math.sin(lon0), math.cos(lon0), 0.0]); north = np.cross(up, east)
        C = up * (R + alt)
        d = -up[None, None, :] + self.sx[..., None] * east + self.sy[..., None] * north
        d /= np.linalg.norm(d, axis=2, keepdims=True)
        b = d @ C; cc = alt * (2 * R + alt)                       # |C|^2-R^2 without subtraction (precision at low altitude)
        disc = b * b - cc; sq = np.sqrt(np.maximum(disc, 0)); t = cc / (-b + sq)
        t = np.where(disc > 0, t, -b)
        P = C[None, None, :] + d * t[..., None]
        lon = np.arctan2(P[..., 1], P[..., 0]); lat = np.arcsin(np.clip(P[..., 2] / R, -1, 1))
        n = P / np.linalg.norm(P, axis=2, keepdims=True); limb = np.clip(-(d * n).sum(2), 0, 1)
        up_ = lambda a: cv2.resize(a.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        dlon = up_(np.angle(np.exp(1j * (lon - lon0)))); dlat = up_(lat - lat0)
        lon = lon0 + dlon.astype(np.float64); lat = lat0 + dlat.astype(np.float64)
        discf = up_(disc / R ** 2); hit = discf > 0; limb = up_(limb)
        foot = alt * FOOT
        img = self.world.sample((lon + np.pi) % (2 * np.pi) - np.pi, lat, foot)[0]
        for pl in self.layers:
            w = fade(foot, pl.mpp)
            if w > 0.002:
                c, m = pl.sample(lon, lat, foot); img = img * (1 - m[..., None] * w) + c * (m[..., None] * w)
        orbit = float(smooth((math.log(alt) - math.log(4e6)) / (math.log(2.5e7) - math.log(4e6))))
        light = 0.80 + 0.20 * limb ** 0.5                         # flat light, no night side
        out = np.where(hit[..., None], img * light[..., None], 0).astype(np.float32)
        if orbit > 0.01:                                          # atmosphere rim
            hh = (np.sqrt(np.maximum(1 - discf, 0)) - 1) * R / 1.1e5
            glow = np.where(hit, 0.0, np.exp(-np.maximum(hh, 0)) * (hh < 12)) * orbit
            out += glow[..., None] * np.array([205, 175, 130], np.float32) * 0.55
        return np.clip(out, 0, 255).astype(np.uint8), hit
