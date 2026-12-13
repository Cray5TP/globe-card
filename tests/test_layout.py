import numpy as np
import earth, globe_card

W, H = earth.W, earth.H


def rows(m):
    r = np.where(m.max(1) > 0.5)[0]; return r.min(), r.max()


def test_two_lines_leave_a_gap_for_the_pin():
    lay, m = globe_card.text_layer("Iceland", "Reykjavik")
    ys = np.where(m.max(1) > 0.5)[0]
    gap = np.diff(ys).argmax(); top_end, bottom_start = ys[gap], ys[gap + 1]
    assert top_end <= 0.445 * H + 2 and bottom_start >= 0.555 * H - 2   # the pin tip at H/2 sits in between


def test_lines_fit_width_limits_and_are_centered():
    for c, r in [("Iceland", "Reykjavik"), ("Kenya", "A very long region name that must shrink to fit"), ("아이슬란드", "레이캬비크")]:
        lay, m = globe_card.text_layer(c, r)
        cols = np.where(m.max(0) > 0.5)[0]
        assert cols.max() - cols.min() <= 0.80 * W + 2
        assert abs((cols.min() + cols.max()) / 2 - W / 2) < 6
        y0, y1 = rows(m); assert 0 <= y0 and y1 < H


def test_layer_is_white_text_on_dark_shadow():
    lay, m = globe_card.text_layer("Iceland", "Reykjavik")
    assert lay.shape == (H, W, 4)
    assert lay[..., 3].max() >= 254 and lay[..., :3][m > 0.99].min() >= 250      # solid white where the glyphs are
    over = globe_card.over(np.full((H, W, 3), 128, np.float32), lay)
    assert over[H // 2, 5].max() <= 128                                          # shadow only darkens


def test_pin_sprite_tip_is_bottom_centre():
    p = globe_card.pin_sprite(58); h, w = p.shape[:2]
    assert h == 58 and p[-3:, :, 3].max() > 0
    cols = np.where(p[-6:, :, 3].max(0) > 0)[0]; assert abs((cols.min() + cols.max()) / 2 - w / 2) <= 2
