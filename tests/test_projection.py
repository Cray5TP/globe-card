import math, numpy as np, cv2
import earth, plates, globe_card


def test_mercator_roundtrip():
    for lon, lat in [(0, 0), (-21.94, 64.15), (36.82, -1.29), (139.4, 36.3)]:
        x, y = plates.merc(lon, lat); lo, la = plates.unmerc(x, y)
        assert abs(lo - lon) < 1e-9 and abs(la - lat) < 1e-9


def test_equirect_sample_left_right(tmp_path):
    im = np.zeros((32, 64, 3), np.uint8); im[:, :32] = (255, 0, 0); im[:, 32:] = (0, 0, 255)   # west half blue, east half red (BGR)
    p = tmp_path / "w.jpg"; cv2.imwrite(str(p), im, [cv2.IMWRITE_JPEG_QUALITY, 100])
    pl = earth.Plate(str(p), 0.0, equirect=True)
    west = pl.sample(np.array([[-1.0]]), np.array([[0.2]]), 1.0)[0][0, 0]; east = pl.sample(np.array([[1.0]]), np.array([[0.2]]), 1.0)[0][0, 0]
    assert west[0] > 200 > east[0] and east[2] > 200 > west[2]


def test_globe_hit_mask_and_center_color(world, plate_dir):
    E = earth.Earth(plate_dir, 64.1, world)
    img, hit = E.render(-21.9, 64.1, 1.1e8)                      # far away: small disc, corners are space
    assert hit[earth.H // 2, earth.W // 2] and not hit[0, 0] and not hit[-1, -1]
    assert hit.mean() < 0.2
    img, _ = E.render(-21.9, 64.1, 1e9)
    assert np.allclose(img[earth.H // 2, earth.W // 2], (30, 200, 10), atol=6)   # far out only the world plate is visible
    img, hit = E.render(-21.9, 64.1, 5e4)                        # low: everything is ground, close-up plate wins
    assert hit.all()
    assert img[earth.H // 2, earth.W // 2][2] > 150 and img[earth.H // 2, earth.W // 2][0] < 80


def test_fade_blends_by_footprint():
    assert earth.fade(1e6, 500.0) == 0.0          # footprint much larger than plate resolution: plate unused
    assert earth.fade(1.0, 500.0) == 1.0          # footprint much smaller: plate fully used
    mid = [earth.fade(f, 500.0) for f in np.geomspace(1e4, 1e2, 20)]
    assert all(b >= a for a, b in zip(mid, mid[1:]))


def test_altitude_curve_goes_down_and_hits_key_points():
    c = globe_card.alt_curve(2.0, 4.1, 6.0)
    alts = np.exp(c(np.linspace(0, 6, 200)))
    assert np.all(np.diff(alts) < 0)
    assert abs(np.exp(c(0)) - 1.1e8) < 1 and abs(np.exp(c(4.1)) - 1.57e5) < 1 and abs(np.exp(c(6)) - 6.5e4) < 1
