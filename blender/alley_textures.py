"""Surfaces, signs and wall dirt for the alley. System python: python3 blender/alley_textures.py
Out: build/alley/tex/*.jpg|png + atlas.json. Every shop, villa and street name is made up."""
import numpy as np, os, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); O = R + "/build/alley/tex/"; os.makedirs(O, exist_ok=True)
rng = np.random.default_rng(21); F = "/System/Library/Fonts/AppleSDGothicNeo.ttc"; WT = dict(r=0, m=2, s=4, b=6, h=16)
font = lambda px, w="b": ImageFont.truetype(F, px, index=WT[w])
def fbm(n, beta=1.6, lo=1, hi=1e9):
    f = np.fft.fftfreq(n) * n; k = np.hypot(*np.meshgrid(f, f)); a = np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** beta, 0)
    x = np.fft.ifft2(a * np.exp(2j * np.pi * rng.random((n, n)))).real; return (x - x.mean()) / x.std()
def save(name, a, q=90): Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).save(O + name + ".jpg", quality=q)
def normal(name, h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save(name, n * .5 + .5, 92)
def orm(name, r): save(name, np.dstack([np.ones_like(r), np.clip(r, .05, 1), np.zeros_like(r)]), 88)
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
N = 1024; yy, xx = np.mgrid[0:N, 0:N]

# cast concrete, tile 2.4 m: pour lines, form-tie holes, stains
c = .52 + .035 * fbm(N, 1.5, 2) + .02 * fbm(N, .5, 90) - .05 * np.clip(fbm(N, 1.9, 1, 20), 0, 2); seam = np.minimum(yy % 512, 512 - yy % 512); c -= .10 * np.clip(1 - seam / 2.5, 0, 1); hole = np.zeros((N, N))
for i in range(4):
    for j in range(4): hole = np.maximum(hole, np.clip(1 - (np.hypot(xx - 128 - i * 256, yy - 128 - j * 256) - 4) / 3, 0, 1))
save("conc", np.array([1, .985, .95])[None, None] * (c * (1 - .55 * hole))[..., None]); normal("conc_n", .25 * fbm(N, 1.2, 12) * .3 - hole - np.clip(1 - seam / 3, 0, 1) * .5 + .05 * fbm(N, .4, 100), 1.5)
# sprayed render ("dryvit"), tile 2.4 m
g = fbm(N, .75, 60, 300); c = .74 + .03 * np.clip(g, -2, 2) - .035 * np.clip(fbm(N, 1.7, 1, 30), 0, 3); save("stucco", np.array([1, .975, .92])[None, None] * c[..., None]); normal("stucco_n", g * .5, 1.3)
# red villa brick, tile 1.14 m: 6 x 16, thin grey joints, a few burnt ones
bw, bh = N / 6, N / 16; row = (yy // bh).astype(int); xo = (xx + (row % 2) * bw / 2) % N; col = (xo // bw).astype(int) % 6
e = np.minimum(np.minimum(xo % bw, bw - xo % bw), np.minimum(yy % bh, bh - yy % bh)); gap = np.clip(1 - (e - 2.2) / 2.2, 0, 1); T = rng.normal(0, .10, (16, 6)); K = rng.random((16, 6)); tone = T[row, col]; k = K[row, col]
base = np.where((k < .12)[..., None], np.array([.27, .13, .10]), np.where((k < .4)[..., None], np.array([.52, .235, .15]), np.array([.46, .195, .125])))
b = base * (1 + tone + .09 * np.clip(fbm(N, .7, 25), -2, 2) - .05 * np.clip(fbm(N, 1.8, 1, 20), 0, 3))[..., None]; save("brick2", b * (1 - gap[..., None]) + np.array([.43, .41, .385]) * (gap * (1 + .1 * fbm(N, .8, 30)))[..., None]); normal("brick2_n", -gap + .07 * fbm(N, .6, 30) + tone * .5, 2.0)
# alley asphalt, tile 4 m: patched trenches, cracks, damp
ag = fbm(N, .4, 110); a = .205 + .036 * np.clip(ag, -1.5, 2.5) + .016 * fbm(N, 1.6, 2, 40); patch = np.zeros((N, N))
patch[:, 610:760] = 1; patch[200:420, 120:430] = 1; ed = np.abs(patch - np.asarray(Image.fromarray((patch * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))) / 255.) * 2
a = a * (1 - .30 * patch) - .05 * ed; crack = np.zeros((N, N)); im = Image.new("L", (N, N)); d = ImageDraw.Draw(im)
for _ in range(9):
    x, y, th = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(0, 6.28)
    for _ in range(70):
        th += rng.normal(0, .35); x2, y2 = x + 9 * np.cos(th), y + 9 * np.sin(th)
        for ox in (-N, 0, N):
            for oy in (-N, 0, N): d.line((x + ox, y + oy, x2 + ox, y2 + oy), fill=255, width=2)
        x, y = x2 % N, y2 % N
crack = np.asarray(im) / 255.; a = np.clip(a - .06 * crack, .02, 1); wet = smooth(fbm(N, 2.2, 1, 40), .15, 1.3)
save("alley", np.array([1, .99, .97])[None, None] * (a * (1 - .28 * wet))[..., None]); orm("alley_orm", .80 - .64 * wet + .04 * np.clip(ag, -1, 1) * (1 - wet)); normal("alley_n", (ag * .32 - crack) * (1 - .9 * wet), 1.0)

# ---------------------------------------------------------------- atlas: everything printed or glowing
AW, AH = 4096, 4608; A = Image.new("RGB", (AW, AH), (20, 22, 24)); cells = {}; cur = [0, 0, 0]
INK, WH, YE, RED = (24, 27, 31), (246, 247, 244), (255, 205, 20), (200, 40, 30)
def cell(name, w, h, bg=(0, 0, 0)):
    if cur[0] + w > AW: cur[0] = 0; cur[1] += cur[2] + 8; cur[2] = 0
    x, y = cur[0], cur[1]; assert y + h <= AH, (name, y + h); cells[name] = [x / AW, 1 - (y + h) / AH, (x + w) / AW, 1 - y / AH]; cur[0] += w + 8; cur[2] = max(cur[2], h)
    im = Image.new("RGB", (w, h), bg); return im, ImageDraw.Draw(im), lambda: A.paste(im, (x, y))
def txt(d, xy, s, px, fill, w="b", an="lm"): d.text(xy, s, font=font(px, w), fill=fill, anchor=an)
def noise(im, s=4): a = np.asarray(im).astype(float) + rng.normal(0, s, (im.height, im.width, 1)); im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
PK = [(206, 44, 38), (240, 180, 30), (40, 120, 200), (46, 150, 84), (235, 235, 228), (225, 110, 40), (120, 60, 150), (250, 215, 200), (90, 60, 40), (180, 215, 235)]
# shop signs
im, d, ok = cell("bunsik", 1500, 230, (222, 56, 30)); d.rectangle((0, 196, 1500, 230), fill=YE); txt(d, (70, 100), "엄마손 분식", 142, WH, "h"); txt(d, (1440, 64), "떡볶이 · 순대 · 튀김", 56, (255, 232, 150), "h", "rm"); txt(d, (1440, 142), "라면 · 김밥 포장됩니다", 46, WH, "b", "rm"); ok()
im, d, ok = cell("laundry", 1500, 230, (24, 82, 160)); d.rectangle((0, 0, 1500, 18), fill=WH); d.ellipse((50, 44, 210, 204), fill=WH); txt(d, (130, 126), "白", 100, (24, 82, 160), "h", "mm"); txt(d, (250, 122), "백조세탁소", 142, WH, "h"); txt(d, (1440, 84), "드라이 · 수선", 58, (190, 220, 255), "h", "rm"); txt(d, (1440, 160), "운동화 빨래", 50, YE, "b", "rm"); ok()
im, d, ok = cell("super", 1500, 230, (14, 116, 70)); d.rectangle((0, 190, 1500, 230), fill=WH); txt(d, (70, 98), "한빛편의점", 150, WH, "h"); txt(d, (880, 100), "24", 130, YE, "h"); txt(d, (1440, 70), "도시락 · 커피 · 음료", 52, WH, "b", "rm"); txt(d, (1440, 138), "교통카드 충전", 50, (210, 245, 220), "b", "rm"); txt(d, (750, 211), "연중무휴 24시간 영업합니다", 30, (14, 116, 70), "h", "mm"); ok()
im, d, ok = cell("hof", 1200, 230, (232, 168, 20)); txt(d, (60, 112), "꼬꼬댁 치킨호프", 138, (66, 22, 6), "h"); txt(d, (1150, 196), "배달 전문", 40, RED, "h", "rm"); ok()
def blade(name, chars, bg, fg, sub=""):
    im, d, ok = cell(name, 240, 900, bg); n = len(chars); s = min(200, 760 // n)
    for i, ch in enumerate(chars): txt(d, (120, 70 + s * (i + .5)), ch, int(s * .86), fg, "h", "mm")
    if sub: txt(d, (120, 852), sub, 44, fg, "b", "mm")
    d.rectangle((0, 0, 239, 899), outline=fg, width=8); ok()
blade("b_hair", "미용실", (250, 240, 246), (214, 40, 120), "2F"); blade("b_song", "노래방", (70, 20, 130), (255, 226, 80), "B1"); blade("b_pc", "PC방", (12, 18, 34), (90, 226, 255), "3F"); blade("b_inn", "여인숙", (150, 22, 26), (255, 238, 210)); blade("b_tarot", "사주타로", (28, 14, 60), (255, 120, 210))
im, d, ok = cell("motel", 520, 200, (12, 12, 16)); txt(d, (260, 104), "OPEN", 150, (255, 70, 90), "h", "mm"); im.paste(Image.blend(im.filter(ImageFilter.GaussianBlur(9)), im, .6)); ok()
# street furniture
im, d, ok = cell("road1", 640, 200, (22, 74, 160)); d.rounded_rectangle((8, 8, 632, 192), 26, outline=WH, width=6); txt(d, (320, 82), "한빛로12길", 100, WH, "h", "mm"); txt(d, (320, 156), "Hanbit-ro 12-gil", 38, WH, "b", "mm"); ok()
for n in ("3", "7", "11", "18"): im, d, ok = cell("no" + n, 200, 200, (22, 74, 160)); d.rectangle((6, 6, 193, 193), outline=WH, width=5); txt(d, (100, 60), "한빛로12길", 32, WH, "b", "mm"); txt(d, (100, 128), n, 92, WH, "h", "mm"); ok()
im, d, ok = cell("cctv", 420, 560, YE); d.rectangle((0, 0, 420, 130), fill=INK); txt(d, (210, 66), "방범용 CCTV", 62, YE, "h", "mm"); d.rounded_rectangle((110, 180, 270, 260), 14, fill=INK); d.polygon(((270, 200), (330, 172), (330, 268), (270, 240)), fill=INK); txt(d, (210, 330), "24시간 작동 중", 52, INK, "h", "mm"); txt(d, (210, 420), "비상벨을 누르면", 40, INK, "b", "mm"); txt(d, (210, 474), "관제센터와 연결됩니다", 38, INK, "b", "mm"); ok()
im, d, ok = cell("trash", 420, 560, WH); d.rectangle((0, 0, 420, 110), fill=(30, 110, 60)); txt(d, (210, 56), "쓰레기 배출 안내", 50, WH, "h", "mm")
for i, t in enumerate(("일 · 화 · 목", "저녁 8시 ~ 밤 12시", "종량제 봉투 사용", "무단투기 단속 중")): txt(d, (210, 170 + i * 82), t, 42, RED if i == 3 else INK, "h" if i == 3 else "b", "mm")
txt(d, (210, 520), "과태료 부과", 40, RED, "h", "mm"); noise(im); ok()
im, d, ok = cell("nopark", 420, 300, WH); d.ellipse((24, 50, 224, 250), fill=(24, 70, 170), outline=RED, width=24); d.line((62, 90, 186, 212), fill=RED, width=22); txt(d, (248, 120), "주차", 78, INK, "h"); txt(d, (248, 206), "금지", 78, RED, "h"); noise(im); ok()
im, d, ok = cell("menu", 560, 760, (250, 236, 190)); txt(d, (280, 60), "메  뉴", 72, RED, "h", "mm")
for i, (a_, b_) in enumerate((("떡볶이", "4,000"), ("순대", "4,500"), ("모둠튀김", "5,000"), ("라볶이", "5,500"), ("치즈라면", "4,500"), ("참치김밥", "4,000"), ("어묵 (3개)", "2,500"))): txt(d, (40, 160 + i * 84), a_, 56, INK, "h"); txt(d, (520, 160 + i * 84), b_, 52, RED, "h", "rm")
ok()
for n, t, bg, fg in (("v1", "은하빌라", (196, 190, 176), (60, 40, 24)), ("v2", "햇살주택", (70, 66, 60), (240, 220, 160)), ("v3", "한빛맨션", (40, 30, 26), (246, 214, 130))): im, d, ok = cell(n, 640, 170, bg); txt(d, (320, 88), t, 116, fg, "h", "mm"); d.rectangle((6, 6, 633, 163), outline=fg, width=5); ok()
# interiors, seen through glass
def shelf(im, d, x0, y0, w, h, rows):
    rh = h / rows
    for r in range(rows):
        y1 = int(y0 + (r + 1) * rh) - 9; x = x0 + 4
        while x < x0 + w - 10:
            c = PK[rng.integers(len(PK))]; pw = int(rng.integers(16, 38)); ph = int(rh * rng.uniform(.45, .8)); lab = PK[rng.integers(len(PK))]
            for _ in range(rng.integers(2, 6)):
                if x + pw > x0 + w - 4: break
                d.rectangle((x, y1 - ph, x + pw - 3, y1), fill=c); d.rectangle((x + 2, y1 - int(ph * .7), x + pw - 5, y1 - int(ph * .35)), fill=lab); x += pw
            x += int(rng.integers(1, 5))
        d.rectangle((x0, y1, x0 + w, y1 + 9), fill=(214, 220, 224))
im, d, ok = cell("in_super", 1500, 800, (196, 190, 172)); shelf(im, d, 0, 150, 960, 650, 5); d.rectangle((980, 120, 1500, 800), fill=(232, 240, 246))
for q in range(2):
    d.rectangle((990 + q * 256, 130, 1236 + q * 256, 790), fill=(206, 226, 238), outline=(60, 66, 72), width=8)
    for r in range(5):
        for i in range(8): d.rounded_rectangle((1006 + q * 256 + i * 27, 160 + r * 124, 1028 + q * 256 + i * 27, 250 + r * 124), 6, fill=PK[(i // 2 + r * 3 + q) % len(PK)])
        d.rectangle((1000 + q * 256, 252 + r * 124, 1226 + q * 256, 258 + r * 124), fill=(140, 150, 156))
txt(d, (480, 74), "오늘도 좋은 하루 되세요", 62, (120, 70, 30), "h", "mm"); ok()
im, d, ok = cell("in_bunsik", 1300, 800, (240, 214, 160))
for x in range(0, 1300, 65): d.line((x, 330, x, 800), fill=(214, 190, 140), width=3)
for y in range(330, 800, 65): d.line((0, y, 1300, y), fill=(214, 190, 140), width=3)
for i, t in enumerate(("떡볶이 4,000", "순대 4,500", "모둠튀김 5,000", "치즈라면 4,500", "참치김밥 4,000")): x = 40 + i * 250; d.rectangle((x, 60, x + 226, 270), fill=[WH, YE][i % 2], outline=RED, width=7); txt(d, (x + 113, 130), t.split()[0], 50, INK, "h", "mm"); txt(d, (x + 113, 210), t.split()[1], 54, RED, "h", "mm")
d.rectangle((0, 560, 820, 800), fill=(170, 176, 180)); d.rectangle((0, 548, 820, 572), fill=(220, 224, 228))
for x, c in ((60, (190, 40, 20)), (320, (206, 160, 90)), (580, (120, 90, 60))): d.rectangle((x, 500, x + 200, 552), fill=(150, 156, 160)); d.ellipse((x + 6, 484, x + 194, 520), fill=c)
d.rectangle((900, 380, 1130, 800), fill=(226, 236, 240), outline=(90, 96, 100), width=8); shelf(im, d, 912, 400, 206, 380, 4); ok()
im, d, ok = cell("in_laundry", 1500, 800, (206, 216, 222)); d.rectangle((0, 90, 1500, 104), fill=(120, 126, 130))
for x in range(20, 1490, 46):
    c = [(40, 46, 60), (90, 96, 108), (200, 196, 186), (120, 40, 44), (60, 80, 120), (226, 226, 220), (70, 60, 50)][rng.integers(7)]; h = int(rng.integers(250, 420)); d.polygon(((x + 22, 104), (x - 6, 150), (x - 4, 104 + h), (x + 48, 104 + h), (x + 50, 150)), fill=c); d.polygon(((x + 30, 120), (x + 38, 150), (x + 36, 90 + h), (x + 30, 90 + h)), fill=tuple(min(255, v + 46) for v in c))
d.rectangle((0, 600, 900, 800), fill=(150, 110, 70)); d.rectangle((0, 586, 900, 606), fill=(196, 160, 110)); d.ellipse((1060, 470, 1330, 740), fill=(70, 76, 82)); d.ellipse((1090, 500, 1300, 710), fill=(160, 190, 206)); d.rectangle((1020, 420, 1370, 470), fill=(120, 126, 130)); ok()
im, d, ok = cell("hall", 560, 800, (214, 200, 166)); d.rectangle((0, 0, 560, 90), fill=(236, 226, 200)); d.ellipse((230, 20, 330, 70), fill=(255, 250, 226))
for i in range(9): y = 800 - i * 52; d.rectangle((210 + i * 6, y - 52, 560, y), fill=tuple(int(v * (1 - i * .055)) for v in (176, 168, 150))); d.line((210 + i * 6, y - 52, 560, y - 52), fill=(120, 112, 98), width=5)
d.line((214, 640, 330, 170), fill=(110, 70, 40), width=14); d.rectangle((26, 330, 170, 520), fill=(150, 156, 160))
for r in range(3):
    for q in range(2): d.rectangle((34 + q * 68, 340 + r * 60, 94 + q * 68, 390 + r * 60), outline=(80, 86, 90), width=4)
ok()
# lit windows: curtains, blinds, a plant, a TV glow
def win(n, c0, c1, kind):
    im, d, ok = cell(n, 300, 330); a = np.linspace(0, 1, 330)[:, None, None]; im.paste(Image.fromarray((np.array(c0) * (1 - a) + np.array(c1) * a).repeat(300, 1).astype(np.uint8))); d = ImageDraw.Draw(im)
    if kind == "curtain":
        for s in (0, 1):
            for i in range(9): x = i * 11 if s == 0 else 300 - i * 11; f = .72 + .22 * (i % 2); d.rectangle((min(x, x + 11), 0, max(x, x + 11), 330), fill=tuple(int(v * f) for v in c1))
    if kind == "blind":
        for y in range(0, 330, 12): d.rectangle((0, y, 300, y + 4), fill=tuple(int(v * .55) for v in c1))
    if kind == "plant":
        d.rectangle((40, 270, 110, 330), fill=(60, 40, 30))
        for _ in range(26): t = rng.uniform(-2.6, -.5); q = rng.uniform(40, 120); d.line((75, 272, 75 + q * np.cos(t), 272 + q * np.sin(t)), fill=(26, 50, 28), width=6)
        d.rectangle((190, 0, 300, 330), fill=tuple(int(v * .8) for v in c1))
    if kind == "goods": d.rectangle((0, 210, 300, 218), fill=(70, 50, 36)); [d.rectangle((20 + i * 44, 210 - h, 52 + i * 44, 210), fill=(60, 46, 40)) for i, h in enumerate((60, 90, 40, 74, 52, 84))]
    noise(im, 2); ok()
win("w1", (250, 214, 150), (214, 160, 92), "curtain"); win("w2", (226, 236, 244), (170, 190, 206), "blind"); win("w3", (252, 224, 170), (220, 176, 110), "plant"); win("w4", (120, 150, 210), (60, 80, 140), "curtain"); win("w5", (244, 226, 190), (200, 170, 120), "goods"); win("w6", (255, 200, 170), (206, 120, 90), "curtain")
# printed bits
im, d, ok = cell("mail", 560, 420, (150, 156, 158))
for r in range(3):
    for q in range(4): x, y = 14 + q * 136, 14 + r * 134; d.rectangle((x, y, x + 124, y + 122), fill=(176, 182, 184), outline=(90, 96, 98), width=5); d.rectangle((x + 16, y + 16, x + 108, y + 28), fill=(30, 32, 34)); txt(d, (x + 62, y + 72), f"{(3 - r)}0{q + 1}", 40, INK, "b", "mm"); (rng.random() < .5) and d.polygon(((x + 24, y + 10), (x + 100, y + 4), (x + 98, y + 24), (x + 24, y + 26)), fill=WH)
noise(im); ok()
im, d, ok = cell("meter", 260, 330, (196, 196, 188)); d.rectangle((20, 20, 240, 310), outline=(120, 120, 114), width=6); d.ellipse((50, 40, 210, 200), fill=(30, 34, 38)); d.rectangle((80, 96, 180, 130), fill=(220, 226, 220)); txt(d, (130, 113), "04821", 32, INK, "b", "mm"); txt(d, (130, 250), "저압", 48, RED, "h", "mm"); noise(im); ok()
im, d, ok = cell("crate", 420, 260, (20, 120, 66)); [d.rectangle((16 + i * 80, 100, 72 + i * 80, 236), fill=(10, 62, 36)) for i in range(5)]; d.rectangle((90, 20, 330, 84), fill=WH); txt(d, (210, 52), "이슬샘", 54, (20, 120, 66), "h", "mm"); noise(im, 6); ok()
im, d, ok = cell("carton", 420, 320, (176, 134, 88)); d.rectangle((0, 146, 420, 172), fill=(206, 176, 130)); txt(d, (210, 80), "한빛 귤 10kg", 50, (110, 50, 20), "h", "mm"); txt(d, (210, 246), "취급주의 ↑↑", 46, (90, 50, 26), "b", "mm"); noise(im, 7); ok()
def stripes(n, a_, b_): im, d, ok = cell(n, 800, 200, a_); [d.rectangle((i * 100, 0, i * 100 + 50, 200), fill=b_) for i in range(8)]; noise(im, 5); ok()
stripes("awn_r", (196, 40, 34), (240, 234, 220)); stripes("awn_g", (24, 110, 70), (240, 234, 220))
im, d, ok = cell("band", 400, 400, YE); [d.polygon(((0, y), (400, y - 200), (400, y - 100), (0, y + 100)), fill=INK) for y in range(0, 800, 200)]; noise(im, 6); ok()
FL = [("대리운전", "1577", YE, INK), ("원룸 급매", "보증금 300", WH, RED), ("영어 과외", "주 2회", (255, 226, 232), (30, 70, 170)), ("고양이를 찾습니다", "이름: 순대", WH, INK), ("이삿짐센터", "당일 견적", (40, 120, 70), WH), ("단소 레슨", "일주일 완성", (90, 50, 24), (250, 225, 170))]
for i, (t, s, bg, fg) in enumerate(FL):
    im, d, ok = cell(f"fl{i}", 300, 400, bg); q = min(74, int(280 / len(t) * 1.05)); txt(d, (150, 90), t, q, fg, "h", "mm"); txt(d, (150, 180), s, 40, fg, "b", "mm"); d.rectangle((40, 226, 260, 300), outline=fg, width=4)
    for k in range(6): d.line((k * 50, 330, k * 50, 400), fill=tuple(int(v * .7) for v in bg), width=3)
    noise(im, 6); ok()
im, d, ok = cell("buttons", 200, 300, (60, 64, 68)); d.rounded_rectangle((30, 30, 170, 110), 8, fill=(16, 18, 20)); [d.ellipse((44 + q * 42, 134 + r * 38, 70 + q * 42, 160 + r * 38), fill=(190, 194, 198)) for r in range(4) for q in range(3)]; ok()
A.save(O + "signs.png")

# ---------------------------------------------------------------- dirt and paint with transparency
DW = 2048; Dm = np.zeros((DW, DW, 4), np.float32); dc = {}
def put(n, x, y, a): h, w = a.shape[:2]; Dm[y:y + h, x:x + w] = a; dc[n] = [x / DW, 1 - (y + h) / DW, (x + w) / DW, 1 - y / DW]
def rgba(c, al): return np.dstack([np.full_like(al, v) for v in c] + [np.clip(al, 0, 1)])
def lowpass(n, s): q = Image.fromarray((rng.random((max(2, n[0] // s[0]), max(2, n[1] // s[1]))) * 255).astype(np.uint8)).resize((n[1], n[0]), Image.BICUBIC); return np.asarray(q) / 255.
Y = np.linspace(0, 1, 512)[:, None]; X = np.linspace(0, 1, 512)[None]; edge = smooth(X, 0, .10) * smooth(1 - X, 0, .10)
for i in range(2): v = lowpass((512, 512), (400, 14)); put(f"leak{i}", i * 516, 0, rgba((.035, .03, .025), smooth(v, .42, .95) * (1 - Y) ** 1.3 * smooth(Y, 0, .02) * edge * .85))
v = lowpass((512, 512), (60, 40)) * .6 + lowpass((512, 512), (16, 12)) * .4; put("grime", 1032, 0, rgba((.04, .036, .03), smooth(v + (Y - .62) * 1.3, .30, .95) * edge * .9))
r = np.hypot(X - .5, (Y - .5)) * 2; v = lowpass((512, 512), (90, 90)) * .6 + lowpass((512, 512), (24, 24)) * .4; put("oil", 1536, 0, rgba((.012, .012, .014), smooth(1 - r + (v - .5) * .9, .15, .75) * .72))
def paint(n, x, y, w, h, fn, col, wear=.55):
    im = Image.new("L", (w, h)); fn(ImageDraw.Draw(im)); a = np.asarray(im) / 255.; v = lowpass((h, w), (7, 7)) * .5 + lowpass((h, w), (40, 40)) * .5; put(n, x, y, rgba(col, a * (1 - smooth(v, wear, wear + .22) * .85)))
paint("slow", 0, 520, 700, 700, lambda d: [d.text((350, 116 + i * 232), ch, font=font(230, "h"), fill=255, anchor="mm") for i, ch in enumerate("천천히")], (.80, .79, .74))
paint("arrow", 710, 520, 320, 700, lambda d: (d.rectangle((130, 230, 190, 690), fill=255), d.polygon(((160, 10), (300, 250), (20, 250)), fill=255)), (.80, .79, .74))
paint("tag1", 1040, 520, 1000, 330, lambda d: d.text((500, 165), "막차 놓침", font=font(210, "h"), fill=255, anchor="mm"), (.62, .66, .74), .68)
paint("tag2", 1040, 860, 700, 300, lambda d: d.text((350, 150), "빌런 출몰", font=font(160, "h"), fill=255, anchor="mm"), (.55, .05, .05), .68)
paint("nosm", 0, 1230, 900, 200, lambda d: d.text((450, 100), "소변금지  CCTV 촬영중", font=font(86, "h"), fill=255, anchor="mm"), (.60, .06, .05), .66)
im = Image.fromarray((np.clip(Dm, 0, 1) * 255).astype(np.uint8), "RGBA"); im.save(O + "decals.png")
json.dump(dict(signs=cells, decals=dc), open(O + "atlas.json", "w")); print("DONE", cur, {f: os.path.getsize(O + f) // 1000 for f in sorted(os.listdir(O))})
