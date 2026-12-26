"""Tileable surfaces + sign atlas for the station exit. Run with system python: python3 blender/exit_textures.py
Out: build/exit_tex/*.jpg|png, build/exit_tex/atlas.json. All names and signs are fictional."""
import numpy as np, os, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); O = R + "/build/exit_tex/"; os.makedirs(O, exist_ok=True)
rng = np.random.default_rng(7)
F = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
WT = dict(r=0, m=2, s=4, b=6, h=16)
font = lambda px, w="b": ImageFont.truetype(F, px, index=WT[w])


def fbm(n, beta=1.6, lo=1, hi=1e9):
    """periodic noise from a 1/f spectrum, 0 mean, unit std"""
    f = np.fft.fftfreq(n) * n; k = np.hypot(*np.meshgrid(f, f)); a = np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** beta, 0)
    x = np.fft.ifft2(a * np.exp(2j * np.pi * rng.random((n, n)))).real; return (x - x.mean()) / x.std()


def save(name, a, q=90): Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).save(O + name + ".jpg", quality=q)
def normal(name, h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save(name, n * .5 + .5, 93)
def orm(name, rough, metal=0): save(name, np.dstack([np.ones_like(rough), rough, np.full_like(rough, metal)]), 88)
def rgb(c, v): return np.array(c)[None, None] * v[..., None]
def blur(a, r): p = int(r * 4); im = Image.fromarray(np.pad(a, p, mode="wrap").astype(np.float32)); return np.asarray(im.filter(ImageFilter.BoxBlur(r)))[p:-p, p:-p]


N = 1024
yy, xx = np.mgrid[0:N, 0:N]
# granite: grains of three minerals, sawn panels 0.6 m wide (tile = 1.2 m)
g = fbm(N, .55, 60); big = fbm(N, 1.7, 2, 30)
v = .56 + .05 * np.clip(g, -2, 2) + .02 * big; v = np.where(fbm(N, .5, 90) > 1.55, v - .27, v); v = np.where(fbm(N, .5, 80) > 1.7, v + .17, v)
j = np.minimum(xx % 512, 512 - xx % 512); joint = np.clip(1 - j / 3.0, 0, 1); v2 = v * (1 - .62 * joint)
streak = fbm(N, 1.3, 3, 200)[:1].repeat(N, 0); v2 = v2 * (1 - .07 * np.clip(streak, 0, 2))
save("granite", rgb((1.0, .985, .955), v2)); orm("granite_orm", .52 + .10 * big * .3 + .07 * np.clip(g, -1, 1)); normal("granite_n", -joint * 1.0 + g * .02, 2.2)
# stair granite: same stone without joints
save("stone", rgb((.97, .96, .94), v * .92)); orm("stone_orm", .46 + .05 * big)
# clay pavers 200x100 running bond, tile = 1.2 m -> 6 x 12
bw, bh = N / 6, N / 12; row = (yy // bh).astype(int); xo = (xx + (row % 2) * bw / 2) % N; col = (xo // bw).astype(int)
dx = np.minimum(xo % bw, bw - xo % bw); dy = np.minimum(yy % bh, bh - yy % bh); e = np.minimum(dx, dy); gap = np.clip(1 - (e - 1.5) / 3.5, 0, 1)
tone = rng.normal(0, .055, (12, 6))[row % 12, col % 6]; kind = rng.random((12, 6))[row % 12, col % 6]; fine = fbm(N, .6, 40)
base = np.where((kind < .22)[..., None], np.array([.43, .27, .22]), np.where((kind < .5)[..., None], np.array([.37, .37, .37]), np.array([.47, .465, .45])))
stain = np.clip(fbm(N, 1.8, 2, 40), 0, 3); pv = base * (1 + tone + .10 * np.clip(fine, -2, 2) - .06 * stain)[..., None]
gum = np.ones((N, N))
for _ in range(16): cx, cy, r = rng.integers(0, N), rng.integers(0, N), rng.uniform(4, 10); d = np.hypot((xx - cx + N / 2) % N - N / 2, ((yy - cy + N / 2) % N - N / 2) * rng.uniform(.8, 1.3)); gum *= 1 - .5 * np.clip(1.5 - d / r, 0, 1) * (d < r * 1.5)
save("paver", pv * (1 - .72 * gap)[..., None] * gum[..., None])
wet = np.clip(fbm(N, 2.0, 1, 24) * .9 - .1, 0, 1); orm("paver_orm", np.clip(.66 - .44 * wet + .1 * gap + .04 * fine, .16, 1)); normal("paver_n", -gap * 1.0 + fine * .05 + tone * .6, 1.6)
# asphalt, tile = 2 m, damp patches
ag = fbm(N, .35, 100); a = .115 + .032 * np.clip(ag, -1.5, 2.5) + .012 * fbm(N, 1.6, 2, 40); save("asphalt", rgb((1, 1, 1.03), a)); wet = fbm(N, 2.1, 1, 60); wet = np.clip((wet + .5) / 2.2, 0, 1); wet = wet * wet * (3 - 2 * wet); orm("asphalt_orm", np.clip(.74 - .52 * wet + .05 * np.clip(ag, -1, 1) * (1 - wet), .14, 1)); normal("asphalt_n", ag * .35 * (1 - .8 * wet), .9)
# tactile paving 300 mm, 6 x 6 studs; and guiding bars
M = 256; Y, X = np.mgrid[0:M, 0:M]; c = M / 6; d = np.hypot(X % c - c / 2, Y % c - c / 2); stud = np.clip((c * .34 - d) / 4, 0, 1); edge = (np.minimum(np.minimum(X, M - X), np.minimum(Y, M - Y)) < 2) * 1.
w = 1 + .05 * fbm(M, .9, 3) - .05 * np.clip(fbm(M, 1.6, 1, 12), 0, 2); wear = 1 - .20 * stud * np.clip(fbm(M, 1, 2), 0, 1)
for nm, h in (("tactile", stud), ("tactbar", np.clip((M / 4 * .28 - np.abs(X % (M / 4) - M / 8)) / 4, 0, 1) * np.clip((np.minimum(Y, M - Y) - 14) / 4, 0, 1))):
    save(nm, rgb((.80, .55, .08), w * wear * (1 - .6 * edge) * (.86 + .14 * h))); normal(nm + "_n", h * 1.0 - edge, 2.4)
# brushed stainless with fingerprints and runs
b = rng.normal(0, 1, (N, 1)) @ np.ones((1, N)) * .5 + fbm(N, .9, 6) * .5; orm("steel_orm", np.clip(.33 + .045 * b + .03 * np.clip(fbm(N, 1.7, 2, 40), -1, 2), .15, .8), .92); save("steel", rgb((.74, .75, .765), 1 + .022 * b - .014 * np.clip(fbm(N, 1.7, 2, 40), 0, 2)))
# stairwell wall tile 300 x 200 (tile = 1.2 m)
tx, ty = np.minimum(xx % 256, 256 - xx % 256), np.minimum(yy % 170.667, 170.667 - yy % 170.667); gr = np.clip(1 - (np.minimum(tx, ty) - 1) / 2, 0, 1); tn = rng.normal(0, .018, (6, 4))[(yy // 170.667).astype(int) % 6, xx // 256]
save("tile", rgb((.80, .785, .735), (1 + tn + .012 * fbm(N, 1.4, 2)) * (1 - .42 * gr))); orm("tile_orm", np.clip(.20 + .5 * gr + .05 * np.clip(fbm(N, 1.6, 2, 40), 0, 2), 0, 1)); normal("tile_n", -gr, 1.2)
# polished concourse floor: 600 mm granite tiles (tile = 1.2 m)
tx, ty = np.minimum(xx % 512, 512 - xx % 512), np.minimum(yy % 512, 512 - yy % 512); gr = np.clip(1 - (np.minimum(tx, ty) - 1) / 2, 0, 1); tn = rng.normal(0, .03, (2, 2))[yy // 512, xx // 512]; sp = fbm(N, .5, 70)
save("ftile", rgb((.66, .64, .60), (1 + tn + .07 * np.clip(sp, -2, 2) - .035 * np.clip(fbm(N, 1.7, 2, 40), 0, 2)) * (1 - .5 * gr))); orm("ftile_orm", np.clip(.24 + .4 * gr + .06 * np.clip(fbm(N, 1.6, 2, 40), -1, 2), .1, 1))
# brick (tile = 1.2 m: 5.7 stretchers -> use 6 x 17 courses)
bw, bh = N / 6, N / 17; row = np.minimum((yy // bh).astype(int), 16); xo = (xx + (row % 2) * bw / 2) % N; col = (xo // bw).astype(int) % 6; e = np.minimum(np.minimum(xo % bw, bw - xo % bw), np.minimum(yy % bh, bh - yy % bh)); gap = np.clip(1 - (e - 2.5) / 2.5, 0, 1); tone = rng.normal(0, .13, (17, 6))[row, col]
save("brick", (np.array([.40, .17, .115]) * (1 + tone + .10 * fbm(N, .7, 20))[..., None]) * (1 - gap)[..., None] + np.array([.36, .34, .31]) * gap[..., None]); normal("brick_n", -gap + .05 * fbm(N, .6, 30), 2.0)

# ---------------------------------------------------------------- signs
AW, AH = 4096, 3464; A = Image.new("RGB", (AW, AH), (20, 22, 24)); cells = {}; cur = [0, 0, 0]
OR, YE, INK, WH = (222, 128, 70), (255, 205, 20), (24, 27, 31), (246, 247, 244)
def cell(name, w, h):
    if cur[0] + w > 4096: cur[0] = 0; cur[1] += cur[2] + 8; cur[2] = 0
    x, y = cur[0], cur[1]; assert y + h <= AH, name; cells[name] = [x / AW, 1 - (y + h) / AH, (x + w) / AW, 1 - y / AH]; cur[0] += w + 8; cur[2] = max(cur[2], h)
    im = Image.new("RGB", (w, h)); return im, ImageDraw.Draw(im), lambda: A.paste(im, (x, y))
def txt(d, xy, s, px, fill, w="b", an="lm"): d.text(xy, s, font=font(px, w), fill=fill, anchor=an)
def num(d, x, y, r, n="2"): d.ellipse((x - r, y - r, x + r, y + r), fill=YE); txt(d, (x, y + r * .03), n, int(r * 1.45), INK, "h", "mm")
def line(d, x, y, r): d.ellipse((x - r, y - r, x + r, y + r), fill=OR); txt(d, (x, y + r * .02), "한빛", int(r * .82), WH, "h", "mm")
NW, NH = 2400, 1664                                          # atlas of the "name" material, see demo/src/street.js
for n, (x, y, w, h) in dict(fascia=(0, 0, 2400, 360), pole=(0, 364, 520, 1300), side=(528, 364, 1600, 260), hall=(528, 632, 1600, 260), maptop=(528, 900, 1000, 92)).items(): cells[n] = [x / NW, 1 - (y + h) / NH, (x + w) / NW, 1 - y / NH]
im, d, ok = cell("map", 1000, 700); d.rectangle((0, 0, 1000, 700), fill=(236, 236, 228)); d.rectangle((0, 0, 1000, 92), fill=(30, 36, 44))
rr = np.random.default_rng(3)
for x in range(20, 980, 120):
    for y in range(112, 640, 92):
        if rr.random() < .9: x2, y2 = x + rr.integers(70, 106), y + rr.integers(50, 80); d.rectangle((x, y, x2, y2), fill=[(214, 208, 192), (222, 216, 202), (206, 214, 204), (225, 205, 196)][rr.integers(4)])
d.rectangle((0, 366, 1000, 404), fill=(255, 255, 255)); d.rectangle((470, 92, 512, 700), fill=(255, 255, 255)); d.line((0, 385, 1000, 385), fill=OR, width=9)
for i, (x, y) in enumerate(((400, 340), (590, 340), (400, 430), (590, 430))): d.ellipse((x - 24, y - 24, x + 24, y + 24), fill=YE); txt(d, (x, y), str(i + 1), 34, INK, "h", "mm")
for x, y, s in ((60, 160, "전통시장"), (640, 170, "공원"), (90, 560, "주민센터"), (640, 550, "노래방거리"), (240, 250, "약국"), (780, 280, "우체국")): txt(d, (x, y), s, 32, INK, "b")
txt(d, (676, 340), "현위치", 30, (200, 30, 20), "h", "mm"); ok()
im, d, ok = cell("nosmoke", 420, 420); d.rectangle((0, 0, 420, 420), fill=WH); d.rectangle((0, 0, 420, 84), fill=(200, 32, 24)); txt(d, (210, 42), "금연구역", 56, WH, "h", "mm"); d.ellipse((130, 106, 290, 266), outline=(200, 32, 24), width=20); d.rectangle((160, 178, 250, 194), fill=INK); d.line((156, 132, 264, 240), fill=(200, 32, 24), width=18); txt(d, (210, 312), "출입구 10m 이내", 40, INK, "b", "mm"); txt(d, (210, 368), "적발 시 과태료 부과", 32, (70, 70, 70), "s", "mm"); ok()
im, d, ok = cell("slip", 520, 260); d.rectangle((0, 0, 520, 260), fill=YE); d.polygon(((30, 200), (100, 60), (170, 200)), fill=INK); txt(d, (100, 156), "!", 110, YE, "h", "mm"); txt(d, (200, 96), "미끄럼 주의", 62, INK, "h"); txt(d, (202, 176), "손잡이를 잡으세요", 36, INK, "b"); ok()
im, d, ok = cell("closed", 900, 420); d.rectangle((0, 0, 900, 420), fill=WH); d.rectangle((0, 0, 900, 110), fill=OR); txt(d, (450, 55), "막차 운행 중", 74, WH, "h", "mm"); txt(d, (450, 196), "막차 이후 셔터가 닫힙니다", 62, INK, "b", "mm"); txt(d, (450, 292), "첫차 05:30", 72, (190, 60, 20), "h", "mm"); txt(d, (450, 368), "한빛도시철도", 36, (90, 90, 90), "s", "mm"); ok()
im, d, ok = cell("led", 1100, 150); d.rectangle((0, 0, 1100, 150), fill=(8, 9, 10)); txt(d, (550, 76), "오늘의 마지막 열차가 운행 중입니다", 66, (255, 120, 30), "b", "mm"); a = np.asarray(im).copy(); a[::5] = a[::5] // 4; a[:, ::5] = a[:, ::5] // 4; im.paste(Image.fromarray(a)); ok()
im, d, ok = cell("dabang", 700, 330); d.rectangle((0, 0, 700, 330), fill=(150, 26, 30)); txt(d, (350, 130), "초원다방", 150, (255, 236, 190), "h", "mm"); txt(d, (350, 262), "2F  커피 · 쌍화차", 56, (255, 214, 150), "b", "mm"); ok()
rr = np.random.default_rng(12)
PK = [(206, 44, 38), (240, 180, 30), (40, 120, 200), (46, 150, 84), (235, 235, 228), (225, 110, 40), (120, 60, 150), (250, 215, 200), (90, 60, 40), (180, 215, 235)]
def shelf(name, w, h, rows, top=(214, 220, 224)):
    im, d, ok = cell(name, w, h); d.rectangle((0, 0, w, h), fill=(58, 60, 62)); rh = h / rows
    for r in range(rows):
        y1 = int((r + 1) * rh) - 12; x = 4
        while x < w - 10:
            c = PK[rr.integers(len(PK))]; n = rr.integers(2, 6); pw = int(rr.integers(16, 40)); ph = int(rh * rr.uniform(.45, .78)); lab = PK[rr.integers(len(PK))]
            for _ in range(n):
                if x + pw > w - 4: break
                d.rectangle((x, y1 - ph, x + pw - 3, y1), fill=c); d.rectangle((x + 2, y1 - int(ph * .7), x + pw - 5, y1 - int(ph * .35)), fill=lab); d.line((x + 2, y1 - ph, x + 2, y1), fill=tuple(min(255, q + 45) for q in c)); x += pw
            x += int(rr.integers(1, 5))
        d.rectangle((0, y1, w, y1 + 12), fill=top)
        for q in range(8, w, 64): d.rectangle((q, y1 + 2, q + 26, y1 + 10), fill=(255, 238, 120) if rr.random() < .3 else (250, 250, 250))
    ok()
shelf("shelf", 1500, 600, 5); shelf("shelfb", 900, 420, 4)
im, d, ok = cell("fridge", 900, 600); d.rectangle((0, 0, 900, 600), fill=(226, 238, 244))
for k in range(3):
    for r in range(5):
        y = 24 + r * 114; x = k * 300 + 18
        while x < k * 300 + 268: c = PK[rr.integers(len(PK))]; n = rr.integers(2, 4); [d.rounded_rectangle((x + i * 26, y + 14, x + i * 26 + 21, y + 96), 6, fill=c) for i in range(n) if x + i * 26 + 21 < k * 300 + 284]; x += n * 26 + 2
        d.rectangle((k * 300 + 10, y + 97, k * 300 + 290, y + 103), fill=(150, 160, 166))
    d.rectangle((k * 300, 0, k * 300 + 299, 599), outline=(60, 66, 72), width=9)
ok()
im, d, ok = cell("mart", 1500, 190); d.rectangle((0, 0, 1500, 190), fill=(20, 62, 140)); d.rectangle((0, 142, 1500, 164), fill=(255, 205, 20)); d.rectangle((0, 164, 1500, 190), fill=(232, 240, 246)); txt(d, (60, 74), "별밤마트", 112, WH, "h"); txt(d, (560, 78), "24시", 88, YE, "h"); txt(d, (1450, 78), "생활이 가까운 편의점", 50, (205, 222, 245), "b", "rm"); ok()
im, d, ok = cell("karaoke", 700, 330); d.rectangle((0, 0, 700, 330), fill=(74, 22, 120)); txt(d, (350, 120), "은하수", 150, (255, 228, 92), "h", "mm"); txt(d, (350, 256), "B1 노래연습장", 70, (255, 160, 220), "h", "mm"); ok()
im, d, ok = cell("out", 1400, 220); d.rectangle((0, 0, 1400, 220), fill=YE); num2 = lambda x: (d.ellipse((x - 78, 32, x + 78, 188), fill=INK), txt(d, (x, 112), "2", 112, YE, "h", "mm")); num2(130); txt(d, (260, 88), "나가는 곳", 104, INK, "h"); txt(d, (264, 172), "Exit", 48, INK, "b"); d.polygon(((1230, 40), (1320, 130), (1262, 130), (1262, 186), (1198, 186), (1198, 130), (1140, 130)), fill=INK); ok()
im, d, ok = cell("ride", 1400, 220); d.rectangle((0, 0, 1400, 220), fill=(30, 36, 44)); line(d, 130, 110, 78); txt(d, (260, 88), "타는 곳", 104, WH, "h"); txt(d, (264, 172), "Platform", 48, (190, 198, 206), "b"); d.polygon(((1230, 40), (1320, 130), (1262, 130), (1262, 186), (1198, 186), (1198, 130), (1140, 130)), fill=WH); ok()
im, d, ok = cell("booth", 800, 140); d.rectangle((0, 0, 800, 140), fill=(0, 92, 150)); txt(d, (400, 70), "고객안내센터", 88, WH, "h", "mm"); ok()
im, d, ok = cell("vend", 480, 930); d.rectangle((0, 0, 480, 930), fill=(196, 30, 36)); d.rectangle((26, 90, 454, 640), fill=(232, 240, 244)); txt(d, (240, 46), "시원한 음료", 58, WH, "h", "mm")
for r in range(4):
    for q in range(6): c = PK[rr.integers(len(PK))]; x, y = 42 + q * 68, 104 + r * 134; d.rounded_rectangle((x, y, x + 44, y + 92), 8, fill=c); d.rectangle((x + 4, y + 30, x + 40, y + 58), fill=WH); d.rectangle((x, y + 100, x + 44, y + 116), fill=(40, 90, 200)); txt(d, (x + 22, y + 108), "1,200", 13, WH, "b", "mm")
d.rectangle((330, 670, 440, 800), fill=(30, 32, 36)); d.rectangle((60, 800, 300, 890), fill=(18, 18, 20)); ok()
im, d, ok = cell("ticket", 420, 560); d.rectangle((0, 0, 420, 560), fill=(12, 40, 84)); txt(d, (210, 50), "교통카드 발매 · 충전", 40, WH, "h", "mm")
for i, t in enumerate(("1회용 카드", "카드 충전", "정기권", "환불")): x, y = 24 + (i % 2) * 192, 100 + (i // 2) * 170; d.rounded_rectangle((x, y, x + 180, y + 150), 14, fill=[(240, 150, 40), (40, 150, 90), (60, 120, 210), (120, 128, 138)][i]); txt(d, (x + 90, y + 76), t, 34, WH, "h", "mm")
txt(d, (210, 490), "화면을 눌러 주세요", 34, YE, "b", "mm"); ok()
def ad(name, bg, fg, a, b, c):
    im, d, ok = cell(name, 600, 860); d.rectangle((0, 0, 600, 860), fill=bg); d.ellipse((250, 380, 760, 890), fill=tuple(int(x * .84 + y * .16) for x, y in zip(bg, fg))); d.ellipse((-120, 560, 260, 940), fill=tuple(int(x * .9 + y * .1) for x, y in zip(bg, fg)))
    for i, t in enumerate(a): txt(d, (44, 110 + i * 116), t, 98, fg, "h")
    txt(d, (46, 640), b, 46, fg, "b"); txt(d, (46, 790), c, 32, fg, "m"); ok()
ad("ad1", (18, 60, 105), (255, 209, 102), ("새벽까지", "달린다"), "막차 24시 해장국", "2번 출구 앞"); ad("ad2", (15, 81, 50), (255, 255, 255), ("합격은", "새치기", "없이"), "정도 공무원 학원", "개강 매월 1일"); ad("ad3", (58, 36, 22), (242, 217, 160), ("삑사리는", "이제 그만"), "한빛국악원 단소반", "일주일 완성")
im, d, ok = cell("hydrant", 300, 400); d.rectangle((0, 0, 300, 400), fill=(188, 28, 24)); txt(d, (150, 120), "소화전", 82, WH, "h", "mm"); txt(d, (150, 200), "FIRE HOSE", 34, WH, "b", "mm"); d.rectangle((40, 260, 260, 360), outline=WH, width=5); txt(d, (150, 310), "비상시 사용", 32, WH, "b", "mm"); ok()
im, d, ok = cell("ac", 480, 380); d.rectangle((0, 0, 480, 380), fill=(196, 194, 184)); d.ellipse((26, 26, 354, 354), fill=(40, 42, 44))
for r in range(20, 164, 12): d.ellipse((190 - r, 190 - r, 190 + r, 190 + r), outline=(168, 168, 160), width=3)
for k in range(8): t = k * np.pi / 4; d.line((190, 190, 190 + 160 * np.cos(t), 190 + 160 * np.sin(t)), fill=(168, 168, 160), width=4)
d.rectangle((372, 30, 460, 70), fill=(150, 150, 146)); g0 = np.asarray(im).astype(float) * (1 - .22 * np.clip(rr.normal(.4, .4, (1, 480, 1)), 0, 1) * np.linspace(.2, 1, 380)[:, None, None]) + rr.normal(0, 3, (380, 480, 1)); im.paste(Image.fromarray(np.clip(g0, 0, 255).astype(np.uint8))); ok()
im, d, ok = cell("util", 1000, 820); d.rectangle((0, 0, 1000, 820), fill=(142, 150, 142)); d.line((500, 20, 500, 800), fill=(86, 92, 88), width=6); d.rectangle((14, 14, 986, 806), outline=(98, 104, 100), width=6)
FL = [("대리운전", (252, 220, 40), INK), ("전세 급구", WH, (30, 70, 170)), ("피아노 배워요", (255, 226, 232), (170, 40, 90)), ("이삿짐", (40, 120, 70), WH), ("고양이를 찾습니다", WH, INK), ("과외", (255, 140, 40), WH), ("원룸", (190, 220, 250), (20, 50, 110)), ("단소 레슨", (90, 50, 24), (250, 225, 170))]
for i in range(26):
    t, bg, fg = FL[rr.integers(len(FL))]; w = int(len(t) * 34 + 40); h = int(rr.integers(66, 130)); q = Image.new("RGBA", (w, h), (*bg, 255)); e = ImageDraw.Draw(q); e.text((w / 2, h / 2), t, font=font(34, "h"), fill=(*fg, 255), anchor="mm")
    if rr.random() < .4: e.polygon(((w, 0), (w, h * .6), (w * .72, 0)), fill=(0, 0, 0, 0))
    q = q.rotate(float(rr.normal(0, 6)), expand=True, resample=Image.BICUBIC); im.paste(q, (int(rr.integers(10, 800)), int(rr.integers(40, 660))), q)
for k in range(7): x, y = rr.integers(60, 860), rr.integers(420, 740); P = [(x + i * 26 + rr.integers(-8, 8), y + rr.integers(-46, 46)) for i in range(6)]; d.line([tuple(map(int, v)) for v in P], fill=[(24, 24, 26), (180, 40, 34), (30, 70, 160)][k % 3], width=int(rr.integers(4, 9)), joint="curve")
g0 = np.asarray(im).astype(float) * (1 - .35 * np.linspace(0, 1, 820)[:, None, None] ** 4) + rr.normal(0, 5, (820, 1000, 1)); im.paste(Image.fromarray(np.clip(g0, 0, 255).astype(np.uint8))); ok()
im, d, ok = cell("go", 160, 160); d.rectangle((0, 0, 160, 160), fill=(8, 10, 10)); d.polygon(((80, 20), (138, 82), (102, 82), (102, 140), (58, 140), (58, 82), (22, 82)), fill=(60, 240, 110)); ok()
im, d, ok = cell("pad", 240, 160); d.rectangle((0, 0, 240, 160), fill=(16, 60, 130)); d.rounded_rectangle((60, 34, 180, 104), 12, outline=WH, width=7); txt(d, (120, 134), "카드를 대 주세요", 26, WH, "b", "mm"); ok()
A.save(O + "signs.png"); json.dump(cells, open(O + "atlas.json", "w"))
print("DONE", {f: os.path.getsize(O + f) // 1000 for f in sorted(os.listdir(O))})
