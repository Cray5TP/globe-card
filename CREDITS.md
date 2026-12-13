# Credits and licenses

Files shipped in this repository:

| File | What | Source | License |
|---|---|---|---|
| `data/bm_world.jpg` | World base map, 8192x4096 equirectangular | NASA Blue Marble Next Generation, layer `BlueMarble_NextGeneration` from [NASA GIBS](https://gibs.earthdata.nasa.gov/) (downloaded with `fetch_world.py`) | Public domain (NASA imagery, see [NASA media usage guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/)) |
| `font/BlackHanSans-Regular.ttf` | Label font (Latin + Hangul) | [Black Han Sans](https://github.com/zesstype/Black-Han-Sans) by The Black Han Sans Project Authors | SIL Open Font License 1.1 (`font/OFL_blackhansans.txt`) |

Downloaded at run time, NOT shipped:

| Data | Source | License |
|---|---|---|
| Regional plate (3200 km wide) | NASA GIBS WMS, layer `BlueMarble_NextGeneration` | Public domain |
| Close-up plate (140 km wide) | Copernicus Sentinel-2 L2A true-colour, via [Earth Search on AWS](https://earth-search.aws.element84.com/v1) | Copernicus open data licence: free, including commercial use, attribution required. Put "Contains modified Copernicus Sentinel data <year>" in your video; the year is written to `<out>.json` as `imagery_credit_line`. |

Sound effects: none are included. The optional `--drum` and `--whoosh` options take your own files.
