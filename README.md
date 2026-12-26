# 막차 빌런 — 집으로 가는 골목

서울 지하철역에서 나와 골목을 지나 집까지 가는 브라우저 FPS입니다. 모델은 Blender 스크립트로 만들고, 게임은 three.js로 돌립니다.

구간: 한빛역 개찰구 → 2번 출구 계단 → 역 앞 거리 → 한빛로12길 골목 → 계단 위 집

역 이름, 가게 이름, 길 이름은 모두 지어낸 것입니다.

## 실행

Node.js가 필요합니다.

```bash
cd demo && npm install && npm run dev
```

| 페이지 | 주소 | 용도 |
|---|---|---|
| 플레이 | http://localhost:5190/index.html | 게임만 있는 페이지 |
| 개발 | http://localhost:5190/dev.html | 같은 게임에 개발 도구를 붙인 페이지. 소스를 저장하면 다시 불러옵니다 |

`npm run build`는 `demo/dist/alley/`에 정적 파일을 만듭니다. 아무 웹 서버에나 올릴 수 있습니다. 파일을 더블클릭해서는 열리지 않습니다.

## 조작

WASD 이동, 좌클릭 발사, 우클릭 조준, R 재장전, C 숙이기, V 1인칭/3인칭, F 슬로 모션, Tab 반동 조절

개발 페이지: G 벽 통과 비행(Space 위로, Shift 아래로), H 적 멈추기, J 무적, K 충돌 상자, L 조명만 보기, N 와이어프레임, P 위치 복사, ` 패널 숨기기

## 고칠 곳

- 적의 수와 위치, 체력, 명중률, 보급품: `demo/src/alley.js`의 `TUNE`
- 골목 건물과 소품 배치: `blender/build_alley.py`
- 간판과 벽·바닥 그림: `blender/alley_textures.py`

모델을 고친 뒤에는 `./blender/alley_all.sh`를 실행하면 텍스처, 모델, 조명 굽기, 페이지까지 한 번에 다시 만듭니다. macOS의 Blender 5와 Python(numpy, Pillow)이 필요합니다. 인물은 MPFB 애드온도 있어야 다시 만들 수 있습니다.

## 출처

- 실외기, 셔터, 공중전화, 소화기, 의자, 쓰레기봉투, 배전함, 맨홀: [Poly Haven](https://polyhaven.com) (CC0). 원본은 `assets/polyhaven/`에 있습니다.
- 인물의 몸과 옷: MakeHuman / MPFB 에셋 (CC0)
- 나머지 모델, 텍스처, 소리: 이 저장소의 스크립트로 직접 만들었습니다.
