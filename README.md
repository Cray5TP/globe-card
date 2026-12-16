<p align="center"><img src="assets/hero.png" alt="A globe that zooms in on any place. 6 s 1080p clip rendered in 84 s on a CPU, measured." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.12_tested-338ced?style=flat-square" alt="Python 3.12 tested">
  <img src="https://img.shields.io/badge/tests-16_passing-00a888?style=flat-square" alt="16 tests passing">
  <img src="https://img.shields.io/badge/GPU-not_needed-e76624?style=flat-square" alt="no GPU">
</p>

<h1 align="center">🌍 A 6-second globe-to-city zoom,<br>rendered in 84 seconds on a CPU.</h1>

<h3 align="center">One command turns a latitude and longitude into a 1080p "location card": a small globe, a satellite zoom, a pin and a two-line label.<br>Measured on a 16-core desktop, 144 frames, numpy + OpenCV only.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>⏱️ 84 s</h2><b>for a 6 s, 144-frame 1080p clip</b><br><sub>Reykjavik; Nairobi took 67 s</sub></td>
<td align="center" width="33%"><h2>🧮 295 ms</h2><b>median per frame in the renderer</b><br><sub>196 to 467 ms, pure numpy + OpenCV</sub></td>
<td align="center" width="33%"><h2>📦 12 MB</h2><b>mp4 at x264 CRF 13</b><br><sub>plus 9 MB of plates, downloaded once</sub></td>
</tr></table>

<p align="center"><a href="#-install">🚀 Install</a> · <a href="#-results">📊 Results</a> · <a href="#%EF%B8%8F-how-it-works">⚙️ How it works</a> · <a href="CREDITS.md">📜 Credits</a> · <a href="README.ko.md">🇰🇷 한국어</a></p>

<p align="center"><img src="assets/results.png" alt="Five frames of the clip: whole globe to 65 km above Reykjavik, then the label" width="100%"></p>

<p align="center"><img src="assets/demo.gif" alt="The rendered Reykjavik clip as a GIF" width="70%"></p>

## 🌱 New here?

You have seen the opening shot in documentaries and map videos: the camera starts in space, swoops down onto the Earth, a pin drops on a city and its name appears. globe-card makes that shot for you from just a latitude and longitude, with one command and without a 3D program or a graphics card. It takes real NASA and European satellite pictures and blends them so the zoom looks smooth. It suits video makers, teachers and anyone making explainers. The headline **84 s** is how long your computer takes to produce a 6-second video clip of that shot: about 14 seconds of work for each second of video.

## Before → After

<p align="center"><img src="assets/before-after.png" alt="Before and after" width="100%"></p>

Left: a flat Blue Marble world map with Reykjavik marked, what you have to start with. Right: the last frame of the clip `globe_card.py` renders for the same place (saved in `assets/src/`; a fresh render downloads the satellite plates first). Made with `python analysis/before_after.py`.

## 🤔 Why

Documentaries, explainers and map-style shorts keep needing the same shot: "the camera drops from space onto this place, a pin lands, the name appears". You can build it in a 3D tool or a game engine, or you can render it in about a minute with a script. `globe-card` casts a ray per pixel at a real sphere, samples NASA Blue Marble and Sentinel-2 imagery by altitude, and cross-fades the three resolution levels so the zoom has no visible jumps.

| What you get | How |
|---|---|
| Globe, stars, atmosphere rim | perspective ray-sphere intersection in float64, 8192x4096 world map |
| Seamless zoom from 110,000 km to 65 km | three plates cross-faded by log-footprint (world, 3,200 km region, 140 km Sentinel-2) |
| Pin that keeps its screen size | sprite drawn at 4x, tip fixed at the screen centre |
| Two-line label that fits any text | auto-sized to 26% / 23% of the frame height, max 55% / 80% of the width, Latin and Hangul tested |
| Optional sound | `--drum` / `--whoosh` take your own files; none are bundled |

## 🚀 Install

<p align="center"><img src="assets/terminal.gif" alt="python globe_card.py rendering Reykjavik, du -h on the mp4, pytest passing, with real output" width="88%"></p>

```sh
git clone https://github.com/Cray5TP/globe-card
cd globe-card
pip install -r requirements.txt        # needs ffmpeg on your PATH
python globe_card.py --lat 64.1466 --lon -21.9426 --country Iceland --region Reykjavik --out out/reykjavik.mp4
```

The first run for a new place downloads the satellite plates into `cache/<lat>_<lon>/` (about 3 to 4 minutes, see Fig. 3); later runs reuse them. Useful options (`-h` lists all):

| Option | Default | Meaning |
|---|---|---|
| `--sec`, `--fps` | 6, 24 | clip length and frame rate |
| `--zoom-start` | 2.0 | second at which the satellite zoom starts to accelerate |
| `--text-at` | `sec - 1.9` | second at which the label switches on |
| `--frames 20,98` | off | debug: write only those frames as PNG |
| `--cache-dir`, `--world`, `--font` | next to the script | where plates, the world map and the label font live |
| `--drum`, `--whoosh` | none | optional sound files for the sound stem and a preview mp4 |

Outputs: `out.mp4` (video only), `out.json` (label onset, frame counts, imagery credit line), `out_sheet.jpg` (contact sheet). To rebuild the world map yourself: `python fetch_world.py`. Tests: `python -m pytest -q` (no network needed).

## 📊 Results

Everything below was measured on one PC on 2026-12-14: AMD Ryzen 9 7950X3D (16 cores, 32 threads), Windows 11, Python 3.12.8, numpy 2.4.6, OpenCV 5.1.0. `python analysis/measure.py` reproduces it and writes `analysis/results.json`. Each number is one run, except the per-altitude medians (5 calls each).

- **84.4 s** from `python globe_card.py` to a finished 6 s mp4 for Reykjavik (586 ms per frame all-in), **66.9 s** for Nairobi. Two more Reykjavik runs of the same command (made for the terminal recording) took 77.7 s and 78.9 s, so expect a few percent of run-to-run noise.
- **Frame cost depends on altitude.** A 1080p frame takes about 200 ms while only the world map is visible and about 400 ms once the Sentinel-2 close-up is blended in (Fig. 1). Across the 144 frames of the clip the median is 295 ms, the total 45 s (Fig. 2).
- **Loading the plates is the surprise.** Reading and preparing the two 6144x6144 plates takes 26 s, more than a quarter of the 84 s. It happens once per process, so batch several places in one process if you need many cards.
- **Downloads are the slow part of a new place:** 183.5 s (Reykjavik, 9.1 MB) and 251.5 s (Nairobi, 21.4 MB), one run each, from NASA GIBS and Sentinel-2 on AWS. Plates are cached afterwards.

<table><tr>
<td width="50%"><img src="assets/fig1.png" alt="Fig. 1 render time by altitude"><br><sub><b>Fig. 1</b> Earth.render() per 1080p frame by camera altitude: 202 ms with the world map only, 389 to 412 ms with the close-up.</sub></td>
<td width="50%"><img src="assets/fig2.png" alt="Fig. 2 per-frame render time"><br><sub><b>Fig. 2</b> Render time of all 144 frames along the real camera curve: median 295 ms, 196 to 467 ms.</sub></td>
</tr><tr>
<td><img src="assets/fig3.png" alt="Fig. 3 wall time"><br><sub><b>Fig. 3</b> Wall time from an empty cache: download 183.5 s / 251.5 s, then 84.4 s / 66.9 s to render. Nairobi's mp4 is 19.6 MB, Reykjavik's 12.2 MB.</sub></td>
<td><img src="assets/fig4.png" alt="Fig. 4 other place, other script"><br><sub><b>Fig. 4</b> Output frames for Nairobi (Latin label) and Reykjavik (Hangul label).</sub></td>
</tr></table>

**What good vs. bad looks like:** for every time here, lower is better. A video that renders in about a minute and a half is easy to redo; if it took an hour you would hesitate to tweak anything. The per-frame time (about 200 to 400 ms) tells you where the time goes: frames with close-up satellite pictures cost about twice as much. Download time depends mostly on your internet, and it happens once per place. For file size, 12 MB for 6 seconds is high quality; lower quality would be smaller.

## ⚙️ How it works

1. **Plates** (`plates.py`). For the target it downloads a 3,200 km wide Blue Marble tile from NASA GIBS and a 140 km wide Sentinel-2 true-colour mosaic from AWS Earth Search (cloud cover under 30%, the day with the most tiles wins to minimise seams).
2. **Camera** (`earth.py`). Every output pixel gets a ray, intersected with the sphere on a quarter-resolution grid; only the longitude/latitude differences are interpolated to full size, which keeps low-altitude precision. Each plate is resampled to the pixel footprint to avoid moire and cross-faded in by log-footprint.
3. **Zoom** (`globe_card.py`). Log-altitude PCHIP through four key points (110,000 km, 35,000 km, ~157 km at label time, 65 km) gives a continuous speed.
4. **Card.** Stars outside the sphere, a pin that fades in between 20,000 and 2,600 km altitude, then the label snaps on in one frame with a 3-frame settle from 106% to 100%.
5. **Encode.** Frames are piped to ffmpeg (libx264, CRF 13, yuv420p).

## 🛠️ Customize

- Change the look in `globe_card.py`: `pin_sprite` (colour, size), `text_layer` (proportions), `alt_curve` (key altitudes).
- Another font: `--font path/to/font.ttf`. The bundled Black Han Sans covers Latin and Hangul only.
- Add your own sounds with `--drum` and `--whoosh`; the drum's loudest sample lands on the label onset.

## ⚠️ Limits

- The globe does not spin; the camera only descends. The earth is lit flat, with no night side or clouds.
- 1920x1080 only (set in `earth.py`), and no GPU path.
- One machine, one run each for the wall times; expect a different number on yours. Downloads depend on your network and on the AWS and NASA servers.
- Sentinel-2 mosaics can show seams or cloud patches, and some places have no tile under 30% cloud (the run then stops with an error). Nothing above about 65° latitude was tested; the Mercator plates stretch towards the poles.
- Plate loading is slow (26 s here for two 6144x6144 images); I did not profile memory.
- The Sentinel-2 imagery needs attribution: put "Contains modified Copernicus Sentinel data 2026" (the year is in `out.json`) in your video. See [CREDITS.md](CREDITS.md).

## 📖 Words used here

- **Latitude / longitude**: the two numbers that name any spot on Earth, how far north-south and east-west it is.
- **Location card**: the short opening clip with a globe, a zoom, a pin and a place name.
- **1080p / 1920x1080 / 144 frames / fps**: video size in dots (pixels), and a frame is one still picture in the video. At 24 fps, 6 seconds is 144 frames.
- **mp4 / x264 / CRF 13 / yuv420p / ffmpeg**: mp4 is a common video file. x264 is the squeezing method, CRF is its quality dial (lower means better quality and a bigger file), yuv420p is a colour format nearly every player understands, and ffmpeg is the free program that does the encoding.
- **Encode / PATH**: turning pictures into a video file; PATH is the list of places the computer looks for programs.
- **CPU / GPU**: the computer's main processor and its graphics card. This tool needs only the CPU.
- **numpy / OpenCV**: Python libraries for fast number arrays and image handling.
- **Renderer / render**: the part that draws each frame, and the act of drawing.
- **Ray / ray-sphere intersection**: for each pixel the program shoots an imaginary straight line from the camera and works out where it hits the Earth, a perfect ball.
- **float64**: a very precise way of storing numbers, needed so a zoom down to 65 km stays accurate.
- **Blue Marble (NASA)**: a famous picture of the whole Earth in true colour, from NASA.
- **Sentinel-2 / Copernicus / AWS Earth Search**: a European satellite that photographs the land in detail, and the cloud service the pictures are downloaded from. Its pictures need an attribution line.
- **NASA GIBS**: NASA's online service for satellite map tiles.
- **Plate**: one of the satellite pictures at one level of detail (world, region, close-up).
- **Cross-fade / log-footprint**: gently blending one picture into the next as you zoom, timed by how big one pixel is on the ground, on a log scale.
- **Mosaic / seam / cloud cover**: a picture stitched from many photos; the lines where they join; and the share of the sky hidden by clouds.
- **Moire**: ugly wavy patterns that appear when a detailed picture is shrunk badly.
- **Mercator**: the common flat map style that stretches areas near the poles.
- **Sprite / pin**: a small image, here the map pin, drawn on top of each frame.
- **PCHIP**: a way of drawing a smooth curve through chosen points without overshooting; used for the zoom speed.
- **Median**: the middle value of the frames or runs.
- **Cache**: a folder where downloads are kept so they are not fetched again.
- **Latin / Hangul / CJK font**: scripts such as English and Korean, and the typeface used for the label.
- **Contact sheet**: one picture with small thumbnails of many frames.
- **pytest**: a Python testing tool.

## ⭐ If this helped

Star the repo and share a card you made.

## 📄 License

MIT. Bundled data and font licenses are in [CREDITS.md](CREDITS.md).
