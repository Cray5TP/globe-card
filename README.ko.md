<p align="center"><img src="assets/hero.ko.png" alt="어디든 확대해서 내려가는 지구본. 6초 1080p 클립을 CPU로 84초에 렌더링 (실측)" width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.12_tested-338ced?style=flat-square" alt="Python 3.12 tested">
  <img src="https://img.shields.io/badge/tests-16_passing-00a888?style=flat-square" alt="16 tests passing">
  <img src="https://img.shields.io/badge/GPU-not_needed-e76624?style=flat-square" alt="no GPU">
</p>

<h1 align="center">🌍 6초짜리 지구본 → 도시 줌 영상을<br>CPU로 84초에 만들어요.</h1>

<h3 align="center">위도·경도 한 쌍이면 1080p "장소 카드"가 나와요. 작은 지구본, 위성 사진 줌, 핀, 두 줄 라벨이에요.<br>16코어 데스크톱에서 144프레임을 실측했고, numpy와 OpenCV만 써요.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>⏱️ 84초</h2><b>6초·144프레임 1080p 클립</b><br><sub>레이캬비크 기준, 나이로비는 67초</sub></td>
<td align="center" width="33%"><h2>🧮 295ms</h2><b>렌더러 프레임당 중앙값</b><br><sub>196~467ms, 순수 numpy + OpenCV</sub></td>
<td align="center" width="33%"><h2>📦 12MB</h2><b>x264 CRF 13 mp4 크기</b><br><sub>판(위성 사진) 9MB는 한 번만 받아요</sub></td>
</tr></table>

<p align="center"><a href="#-설치">🚀 설치</a> · <a href="#-결과">📊 결과</a> · <a href="#%EF%B8%8F-동작-방식">⚙️ 동작 방식</a> · <a href="CREDITS.md">📜 출처</a> · <a href="README.md">🇺🇸 English</a></p>

<p align="center"><img src="assets/results.ko.png" alt="클립의 다섯 장면: 지구 전체에서 레이캬비크 상공 65km까지, 그다음 라벨" width="100%"></p>

<p align="center"><img src="assets/demo.gif" alt="렌더링된 레이캬비크 클립 GIF" width="70%"></p>

## 전후 비교

<p align="center"><img src="assets/before-after.ko.png" alt="Before and after" width="100%"></p>

왼쪽은 레이캬비크를 점으로 찍은 평평한 Blue Marble 세계 지도, 처음에 가진 자료예요. 오른쪽은 같은 장소로 `globe_card.py`가 그린 클립의 마지막 프레임이에요(`assets/src/`에 저장된 것이고, 새로 렌더하면 위성 이미지를 먼저 내려받아요). `python analysis/before_after.py`로 만들었어요.

## 🤔 왜 만들었나요

다큐, 설명 영상, 지도형 쇼츠에는 늘 같은 장면이 필요해요. "우주에서 이 장소로 카메라가 내려오고, 핀이 꽂히고, 이름이 뜨는" 장면이에요. 3D 툴이나 게임 엔진으로 만들 수도 있지만, 스크립트 하나로 1분 남짓에 뽑을 수도 있어요. `globe-card`는 픽셀마다 실제 구에 광선을 쏘고, 고도에 따라 NASA Blue Marble과 Sentinel-2 사진을 샘플링한 뒤 세 해상도 단계를 섞어서 줌이 끊기지 않게 해요.

| 얻는 것 | 방법 |
|---|---|
| 지구본, 별, 대기 테두리 | float64 원근 광선-구 교차, 8192x4096 세계 지도 |
| 110,000km에서 65km까지 끊김 없는 줌 | 세 가지 판(세계, 3,200km 지역, 140km Sentinel-2)을 로그 지면 크기로 교차 블렌드 |
| 화면 크기가 고정된 핀 | 4배로 그려 줄인 스프라이트, 끝점은 화면 중앙 |
| 어떤 글자든 맞는 두 줄 라벨 | 높이 26% / 23%, 폭 최대 55% / 80%로 자동 크기 조절, 라틴·한글 확인 |
| 선택 사항인 소리 | `--drum` / `--whoosh`에 직접 고른 파일을 넣어요. 효과음은 동봉하지 않아요 |

## 🚀 설치

<p align="center"><img src="assets/terminal.gif" alt="python globe_card.py로 레이캬비크 렌더링, mp4 크기 확인, pytest 통과 (실제 출력)" width="88%"></p>

```sh
git clone https://github.com/Cray5TP/globe-card
cd globe-card
pip install -r requirements.txt        # ffmpeg가 PATH에 있어야 해요
python globe_card.py --lat 64.1466 --lon -21.9426 --country Iceland --region Reykjavik --out out/reykjavik.mp4
```

새 장소를 처음 돌리면 위성 판을 `cache/<lat>_<lon>/`에 받아요(약 3~4분, 그림 3 참고). 다음부터는 그대로 재사용해요. 주요 옵션이에요(`-h`로 전체 목록).

| 옵션 | 기본값 | 뜻 |
|---|---|---|
| `--sec`, `--fps` | 6, 24 | 클립 길이와 프레임 수 |
| `--zoom-start` | 2.0 | 위성 줌이 빨라지기 시작하는 시각(초) |
| `--text-at` | `sec - 1.9` | 라벨이 켜지는 시각(초) |
| `--frames 20,98` | 꺼짐 | 디버그: 그 프레임만 PNG로 저장 |
| `--cache-dir`, `--world`, `--font` | 스크립트 옆 | 판, 세계 지도, 라벨 글꼴 위치 |
| `--drum`, `--whoosh` | 없음 | 소리 스템과 미리듣기 mp4를 만들 선택 파일 |

산출물은 `out.mp4`(영상만), `out.json`(라벨 시각, 프레임 수, 위성 사진 표기 문구), `out_sheet.jpg`(컨택트 시트)예요. 세계 지도를 직접 다시 받으려면 `python fetch_world.py`, 테스트는 `python -m pytest -q`(네트워크 필요 없음)예요.

## 📊 결과

아래 숫자는 모두 2026-12-14에 한 대의 PC에서 쟀어요. AMD Ryzen 9 7950X3D(16코어·32스레드), Windows 11, Python 3.12.8, numpy 2.4.6, OpenCV 5.1.0이에요. `python analysis/measure.py`가 같은 측정을 다시 하고 `analysis/results.json`을 써요. 고도별 중앙값(호출 5번)을 빼면 각 숫자는 1회 실행값이에요.

- **84.4초**: 레이캬비크 6초 mp4를 `python globe_card.py`부터 완성까지(프레임당 586ms), 나이로비는 **66.9초**예요. 같은 명령을 터미널 녹화용으로 두 번 더 돌렸더니 77.7초와 78.9초였으니, 몇 퍼센트 오차는 예상해야 해요.
- **프레임 비용은 고도에 따라 달라요.** 세계 지도만 보일 때 1080p 프레임이 약 200ms, Sentinel-2 근접 사진이 섞이면 약 400ms예요(그림 1). 클립 144프레임 전체의 중앙값은 295ms, 합계 45초예요(그림 2).
- **뜻밖에 판 불러오기가 커요.** 6144x6144 판 두 장을 읽고 준비하는 데 26초가 걸려서 84초의 4분의 1이 넘어요. 프로세스당 한 번이라, 카드를 많이 만들 땐 한 프로세스에서 묶어서 돌리는 게 좋아요.
- **새 장소는 다운로드가 느려요.** 183.5초(레이캬비크, 9.1MB)와 251.5초(나이로비, 21.4MB), 각 1회, NASA GIBS와 AWS의 Sentinel-2에서 받았어요. 이후에는 캐시를 써요.

<table><tr>
<td width="50%"><img src="assets/fig1.ko.png" alt="그림 1 고도별 렌더 시간"><br><sub><b>그림 1</b> 카메라 고도별 1080p 프레임당 Earth.render() 시간: 세계 지도만 202ms, 근접 사진 포함 389~412ms.</sub></td>
<td width="50%"><img src="assets/fig2.ko.png" alt="그림 2 프레임별 렌더 시간"><br><sub><b>그림 2</b> 실제 카메라 곡선을 따라 144프레임 전체의 렌더 시간: 중앙값 295ms, 196~467ms.</sub></td>
</tr><tr>
<td><img src="assets/fig3.ko.png" alt="그림 3 걸린 시간"><br><sub><b>그림 3</b> 빈 캐시에서 시작한 실제 시간: 다운로드 183.5초 / 251.5초, 렌더 84.4초 / 66.9초. 나이로비 mp4는 19.6MB, 레이캬비크는 12.2MB예요.</sub></td>
<td><img src="assets/fig4.ko.png" alt="그림 4 다른 장소와 다른 글자"><br><sub><b>그림 4</b> 나이로비(영문 라벨)와 레이캬비크(한글 라벨)의 실제 출력 프레임.</sub></td>
</tr></table>

## ⚙️ 동작 방식

1. **판 받기** (`plates.py`): 목적지 기준으로 NASA GIBS에서 3,200km 폭 Blue Marble을, AWS Earth Search에서 140km 폭 Sentinel-2 실제 색 모자이크를 받아요(구름 30% 미만, 같은 날 타일이 가장 많은 날을 골라 이음매를 줄여요).
2. **카메라** (`earth.py`): 출력 픽셀마다 광선을 쏘아 구와 교차시키는데, 4분의 1 해상도 격자에서 계산하고 경도·위도의 "차이"만 전체 해상도로 보간해서 낮은 고도의 정밀도를 지켜요. 각 판은 픽셀 지면 크기에 맞춰 줄여서 모아레를 막고, 로그 지면 크기로 교차 블렌드해요.
3. **줌** (`globe_card.py`): 네 점(110,000km, 35,000km, 라벨 시점 약 157km, 65km)을 지나는 로그 고도 PCHIP라서 속도가 이어져요.
4. **카드**: 구 밖은 별, 고도 20,000km에서 2,600km 사이에 핀이 나타나고, 라벨은 한 프레임에 켜진 뒤 3프레임 동안 106%에서 100%로 안착해요.
5. **인코딩**: 프레임을 ffmpeg(libx264, CRF 13, yuv420p)로 바로 보내요.

## 🛠️ 바꿔 쓰기

- 모양은 `globe_card.py`에서 바꿔요: `pin_sprite`(색, 크기), `text_layer`(비율), `alt_curve`(핵심 고도).
- 다른 글꼴은 `--font 경로.ttf`예요. 동봉한 Black Han Sans는 라틴과 한글만 지원해요.
- `--drum`, `--whoosh`로 직접 고른 소리를 넣을 수 있고, 북소리의 가장 큰 지점이 라벨이 켜지는 순간에 맞아요.

## ⚠️ 한계

- 지구본이 회전하지는 않아요. 카메라가 내려가기만 해요. 조명은 균일해서 밤 쪽도 구름도 없어요.
- 1920x1080만 지원하고(`earth.py`에서 정해요), GPU 경로는 없어요.
- 한 대의 PC에서 각 1회 잰 값이라 환경에 따라 달라요. 다운로드는 네트워크와 NASA·AWS 서버 상태에 달려 있어요.
- Sentinel-2 모자이크에는 이음매나 구름 조각이 보일 수 있고, 구름 30% 미만 타일이 없는 곳은 오류로 멈춰요. 위도 65° 위쪽은 확인하지 않았고, 메르카토르 판은 극지방으로 갈수록 늘어나요.
- 판 불러오기가 느려요(여기선 6144x6144 두 장에 26초). 메모리 사용량은 재 보지 않았어요.
- Sentinel-2 사진은 출처 표기가 필요해요. 영상에 "Contains modified Copernicus Sentinel data 2026"(연도는 `out.json`에 있어요)을 넣어 주세요. [CREDITS.md](CREDITS.md)를 보세요.

## ⭐ 도움이 됐다면

저장소에 별을 눌러 주시고, 만든 카드를 공유해 주세요.

## 📄 라이선스

MIT예요. 동봉한 데이터와 글꼴의 라이선스는 [CREDITS.md](CREDITS.md)에 있어요.
