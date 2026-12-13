"""Synthetic plates so every test runs offline."""
import json, os, numpy as np, cv2, pytest
import plates


@pytest.fixture
def world(tmp_path):
    p = tmp_path / "world.jpg"; cv2.imwrite(str(p), np.full((64, 128, 3), (30, 200, 10), np.uint8)); return str(p)  # BGR green


@pytest.fixture
def plate_dir(tmp_path):
    d = tmp_path / "cache" / "64.1_-21.9"; d.mkdir(parents=True)
    cx, cy = plates.merc(-21.9, 64.1)
    for name, half, col in (("region", 1.6e6 * 2.3, (200, 40, 40)), ("mid", 7e4 * 2.3, (40, 40, 200))):
        cv2.imwrite(str(d / f"plate_{name}.jpg"), np.full((1024, 1024, 3), col, np.uint8))
        json.dump({"bbox": [cx - half, cy - half, cx + half, cy + half]}, open(d / f"plate_{name}.json", "w"))
    json.dump({"region": "r", "mid": "m", "credit_line": "Contains modified Copernicus Sentinel data 2026", "scenes": [["S2_x", 1.0]]},
              open(d / "credits.json", "w"))
    return str(d)
