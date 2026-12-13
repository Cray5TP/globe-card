import os, shutil, json, numpy as np, cv2, pytest, soundfile as sf
import earth, globe_card


def run(argv): return globe_card.main(argv)


def test_required_args_and_defaults():
    with pytest.raises(SystemExit): globe_card.parse(["--lat", "1"])
    a = globe_card.parse(["--lat", "64.1", "--lon", "-21.9", "--country", "A", "--region", "B", "--out", "x.mp4"])
    assert a.sec == 6.0 and a.fps == 24 and a.zs == 2.0 and a.text_at is None and a.drum is None and a.frames is None


def test_rejects_label_time_outside_clip():
    with pytest.raises(SystemExit): globe_card.parse(["--lat", "1", "--lon", "1", "--country", "A", "--region", "B", "--out", "x.mp4", "--sec", "3", "--text-at", "3.5"])


def test_frames_mode_renders_pngs_with_label_after_onset(tmp_path, plate_dir, world):
    out = tmp_path / "o" / "t.mp4"
    # 2 s clip at 10 fps, label at 1.0 s = frame 10: frame 3 has no label, frame 15 does
    run(["--lat", "64.1", "--lon", "-21.9", "--country", "Iceland", "--region", "Reykjavik", "--out", str(out), "--sec", "2", "--fps", "10",
         "--text-at", "1.0", "--zoom-start", "0.5", "--frames", "3,15", "--cache-dir", os.path.dirname(plate_dir), "--world", world])
    f3 = cv2.imread(str(tmp_path / "o" / "t_f3.png")); f15 = cv2.imread(str(tmp_path / "o" / "t_f15.png"))
    assert f3.shape == (earth.H, earth.W, 3) and not out.exists()
    _, m = __import__("globe_card").text_layer("Iceland", "Reykjavik")
    white = lambda f: (f.min(2)[m > 0.99] > 240).mean()
    assert white(f15) > 0.95 and white(f3) < 0.05


def test_sfx_stem_puts_drum_peak_on_onset(tmp_path):
    if not shutil.which("ffmpeg"): pytest.skip("ffmpeg not installed")
    x = np.zeros(48000, np.float32); x[4800] = 1.0                       # click at 0.1 s
    p = tmp_path / "d.wav"; sf.write(str(p), x, 48000)
    st = globe_card.sfx_stem(2.0, 4.0, drum=str(p))
    assert st.shape == (4 * 48000, 2) and abs(int(np.argmax(np.abs(st[:, 0]))) - 2 * 48000) <= 2
    assert abs(np.abs(st).max() - 10 ** (-4 / 20)) < 1e-3                 # peak -4 dBFS
