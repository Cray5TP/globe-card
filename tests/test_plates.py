import plates


class Resp:
    status_code = 200
    def __init__(self, feats): self.feats = feats
    def raise_for_status(self): pass
    def json(self): return {"features": self.feats}


def feat(day, grid, cloud): return {"id": f"{day}_{grid}", "properties": {"datetime": f"{day}T10:00:00Z", "grid:code": grid, "eo:cloud_cover": cloud}}


def test_pick_scenes_prefers_the_day_with_most_tiles(monkeypatch):
    feats = [feat("2026-06-01", "A", 5), feat("2026-06-01", "B", 6), feat("2026-06-09", "A", 1), feat("2026-05-01", "C", 2)]
    monkeypatch.setattr(plates.requests, "post", lambda *a, **k: Resp(feats))
    ids = [f["id"] for f in plates.pick_scenes([0, 0, 1e5, 1e5])]
    assert ids[:2] == ["2026-06-01_A", "2026-06-01_B"]       # same-day pair first, ordered by cloud
    assert ids[2] == "2026-05-01_C" and len(ids) == 3        # missing tile filled from another day, A not duplicated


def test_pick_scenes_raises_without_scenes(monkeypatch):
    import pytest
    monkeypatch.setattr(plates.requests, "post", lambda *a, **k: Resp([]))
    with pytest.raises(RuntimeError): plates.pick_scenes([0, 0, 1e5, 1e5])


def test_fetch_uses_cache_without_network(plate_dir, monkeypatch):
    def boom(*a, **k): raise AssertionError("network used")
    monkeypatch.setattr(plates.requests, "get", boom); monkeypatch.setattr(plates.requests, "post", boom)
    assert plates.fetch(64.1, -21.9, plate_dir) == plate_dir
