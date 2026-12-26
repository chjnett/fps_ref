"""Facade surfaces + sign atlas for the street around the station exit. System python: python3 blender/street_textures.py
Out: build/street_tex/*, demo/street_atlas.webp, demo/facade_*.webp. Every shop name is made up."""
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); src = open(R + "/blender/exit_textures.py").read().split("N = 1024\n")[0]
exec(compile(src.replace("build/exit_tex/", "build/street_tex/"), "exit_textures", "exec")); rng = np.random.default_rng(21)
N = 1024; yy, xx = np.mgrid[0:N, 0:N]
def webp(name, a, q=88): Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).save(R + "/demo/" + name + ".webp", quality=q, method=6)
def nrm(name, h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); webp(name, n * .5 + .5, 90)
# small glazed tiles, the look of 1990s shop buildings: 24 x 12 tiles on 1.2 m, grey so the material colour can tint it
bw, bh = N / 12, N / 24; row = (yy // bh).astype(int); xo = (xx + (row % 2) * bw / 2) % N; col = (xo // bw).astype(int); e = np.minimum(np.minimum(xo % bw, bw - xo % bw), np.minimum(yy % bh, bh - yy % bh)); gap = np.clip(1 - (e - 1.5) / 2, 0, 1)
run = fbm(N, 1.2, 3, 160)[:1].repeat(N, 0); dirt = np.clip(fbm(N, 1.8, 1, 30), 0, 3); tone = rng.normal(0, .06, (24, 12))[row, col]
webp("facade_tile", rgb((1, 1, 1), (.80 * (1 + tone) - .05 * dirt - .05 * np.clip(run, 0, 2)) * (1 - .45 * gap))); nrm("facade_tile_n", -gap + .02 * tone, 1.6)
# painted render with rain streaks and hairline cracks, tile = 2.4 m
fine = fbm(N, .5, 60); crack = np.clip(1 - np.abs(fbm(N, 1.5, 2, 60)) * 26, 0, 1) * (fbm(N, 1.6, 1, 8) > .7)
webp("facade_render", rgb((1, 1, 1), .78 + .025 * fine - .055 * dirt - .06 * np.clip(run, 0, 2.5) - .22 * crack)); nrm("facade_render_n", fine * .22 - crack * .8, 1.1)

# ---------------------------------------------------------------- atlas
INK, WH = (24, 27, 31), (246, 247, 244); AW, AH = 4096, 3488; A = Image.new("RGB", (AW, AH), (12, 13, 15)); cells = {}; cur = [0, 0, 0]; rr = np.random.default_rng(5); r01 = lambda a=1., b=0.: b + rr.random() * (a - b)
def cell(name, w, h):
    if cur[0] + w > AW: cur[0] = 0; cur[1] += cur[2] + 8; cur[2] = 0
    x, y = cur[0], cur[1]; assert y + h <= AH, (name, y + h); cells[name] = [x / AW, 1 - (y + h) / AH, (x + w) / AW, 1 - y / AH]; cur[0] += w + 8; cur[2] = max(cur[2], h); im = Image.new("RGB", (w, h)); return im, ImageDraw.Draw(im), lambda: A.paste(im, (x, y))
def fit(d, xy, t, px, col, w="h", al="mm", mx=1e9):
    f = font(int(px), w); m = d.textlength(t, font=f)
    if m > mx: f = font(int(px * mx / m), w)
    d.text(xy, t, font=f, fill=col, anchor=al)
SHOPS = [("엄마손 분식", "떡볶이 · 순대 · 튀김", (200, 50, 30), (255, 244, 216)), ("한빛약국", "처방 · 일반의약품", (15, 122, 68), (255, 255, 255)), ("백조세탁소", "당일 세탁 · 수선", (29, 79, 156), (255, 255, 255)), ("꼬꼬댁 호프", "치킨 · 생맥주", (224, 161, 13), (58, 20, 6)), ("쓰리쿠션 당구장", "2F", (13, 92, 76), (243, 243, 228)), ("막차 24시 해장국", "새벽까지 달린다", (18, 60, 105), (255, 209, 102)), ("정도 공무원 학원", "3F · 4F", (15, 81, 50), (255, 255, 255)), ("PC방 제트", "24시간", (18, 22, 31), (87, 224, 255)),
    ("한빛부동산", "전세 · 월세 · 매매", (242, 242, 234), (179, 38, 30)), ("바르게 치과", "2F · 야간진료", (233, 243, 247), (23, 97, 138)), ("제일철물", "공구 · 열쇠 · 방수", (217, 210, 189), (40, 50, 58)), ("둥지 노래연습장", "B1", (90, 31, 138), (255, 228, 92)), ("골목 족발", "포장 됩니다", (126, 26, 22), (255, 232, 196)), ("별밤 문구", "복사 · 코팅", (250, 210, 60), (30, 60, 140)), ("참새 방앗간", "떡 · 고춧가루", (236, 226, 204), (120, 50, 20)), ("온누리 안경", "시력검사", (24, 28, 34), (255, 255, 255)), ("행복 미용실", "커트 · 펌", (236, 92, 130), (255, 255, 255)), ("청춘 포차", "소주 · 안주", (30, 30, 32), (255, 120, 60)), ("늘푸른 한의원", "3F", (236, 240, 226), (30, 90, 50)), ("태권도 한빛체육관", "4F", (240, 240, 240), (190, 30, 30))]
for i, (t, s, bg, fg) in enumerate(SHOPS):
    im, d, ok = cell(f"s{i}", 806, 158); d.rectangle((0, 0, 806, 158), fill=bg); k = i % 4
    if k == 1: d.rectangle((0, 136, 806, 158), fill=fg)
    if k == 2: d.rectangle((0, 0, 14, 158), fill=fg); d.rectangle((792, 0, 806, 158), fill=fg)
    if k == 3: d.ellipse((24, 24, 134, 134), fill=fg); fit(d, (79, 82), t[0], 76, bg)
    x0 = 160 if k == 3 else 40; fit(d, (x0, 80), t, 100, fg, "h", "lm", 500); fit(d, (776, 96), s, 38, fg, "b", "rm", 780 - x0 - 525); ok()
for i, j in enumerate((3, 4, 6, 7, 9, 11, 17, 18, 19, 15, 16, 12)):                        # projecting signs
    t, s, bg, fg = SHOPS[j]; im, d, ok = cell(f"p{i}", 300, 380); d.rectangle((0, 0, 300, 380), fill=bg); w = t.split(" "); w = w if len(w) > 1 else [t[:len(t) // 2 + len(t) % 2], t[len(t) // 2 + len(t) % 2:]]
    for q, u in enumerate(w[:3]): fit(d, (150, 70 + q * 96), u, 92, fg, "h", "mm", 270)
    d.rectangle((0, 306, 300, 380), fill=fg); fit(d, (150, 344), s.split(" ")[0], 52, bg, "h", "mm", 270); ok()
def window(name, base, kind):
    im, d, ok = cell(name, 330, 330); g = np.linspace(1.1, .62, 330)[:, None, None] * np.array(base)[None, None]; im.paste(Image.fromarray(np.clip(np.broadcast_to(g, (330, 330, 3)), 0, 255).astype(np.uint8))); d = ImageDraw.Draw(im)
    if kind == "office":
        for y in (22, 60): d.rectangle((30, y, 300, y + 9), fill=(255, 255, 250))
        for x in (24, 120, 220): h = int(r01(130, 70)); d.rectangle((x, 330 - h, x + 78, 330), fill=tuple(int(c * .42) for c in base))
    if kind == "blind":
        for y in range(0, int(r01(330, 170)), 11): d.rectangle((0, y, 330, y + 7), fill=tuple(int(c * .86) for c in base))
    if kind == "curtain":
        for x in range(0, 330, 15):
            if x < 120 or x > 205: d.rectangle((x, 0, x + 8, 330), fill=tuple(int(c * .74) for c in base))
    if kind == "plant":
        for _ in range(60): x, y = 60 + rr.normal(0, 24), 250 + rr.normal(0, 30); d.ellipse((x - 9, y - 6, x + 9, y + 6), fill=(40, 60, 30))
        d.rectangle((40, 280, 84, 330), fill=(70, 50, 40)); d.rectangle((190, 120, 300, 200), fill=tuple(int(c * .6) for c in base))
    if kind == "neon":
        for y, c in ((60, (255, 60, 160)), (74, (70, 200, 255))): d.rectangle((0, y, 330, y + 5), fill=c)
        for x in range(20, 320, 64): d.rectangle((x, 210, x + 46, 250), fill=(90, 170, 255)); d.rectangle((x - 4, 262, x + 50, 330), fill=(14, 14, 20))
    ok()
for n_, b_, k_ in (("w0", (214, 226, 238), "office"), ("w1", (238, 206, 150), "curtain"), ("w2", (226, 224, 206), "blind"), ("w3", (244, 196, 128), "plant"), ("w4", (52, 40, 86), "neon"), ("w5", (206, 214, 196), "office"), ("w6", (250, 216, 164), "blind")): window(n_, b_, k_)
def room(name, wall, items):
    im, d, ok = cell(name, 860, 500); g = np.linspace(1.05, .7, 500)[:, None, None] * np.array(wall)[None, None]; im.paste(Image.fromarray(np.clip(np.broadcast_to(g, (500, 860, 3)), 0, 255).astype(np.uint8))); d = ImageDraw.Draw(im); items(d); ok()
dk = lambda c, k: tuple(int(q * k) for q in c)
def eat(d):
    for i, t in enumerate(("해장국 9,000", "순대국 9,000", "수육 24,000", "막걸리 4,000")): d.rectangle((40 + i * 200, 40, 220 + i * 200, 120), fill=(250, 246, 230)); fit(d, (130 + i * 200, 80), t, 30, (150, 30, 20), "h")
    for x in (60, 330, 600): d.rectangle((x, 330, x + 200, 346), fill=(120, 74, 40)); d.rectangle((x + 20, 346, x + 34, 500), fill=(60, 40, 26)); d.rectangle((x + 166, 346, x + 180, 500), fill=(60, 40, 26)); [d.rectangle((x + q, 300, x + q + 16, 330), fill=c) for q, c in ((30, (60, 130, 70)), (54, (230, 230, 220)), (140, (200, 60, 40)))]; d.rectangle((x + 70, 260, x + 130, 330), fill=(70, 74, 80))
    d.rectangle((0, 190, 860, 200), fill=(150, 90, 50))
def med(d):
    for r in range(5):
        x = 20
        while x < 830: w = int(rr.integers(16, 52)); c = ((240, 240, 240), (60, 140, 200), (230, 80, 70), (90, 180, 110), (245, 200, 80))[rr.integers(5)]; h = int(rr.integers(34, 58)); d.rectangle((x, 90 + r * 66 - h, x + w, 90 + r * 66), fill=c); d.rectangle((x + 3, 90 + r * 66 - h // 2, x + w - 3, 90 + r * 66 - h // 2 + 8), fill=dk(c, .6)); x += w + 3
        d.rectangle((10, 90 + r * 66, 850, 98 + r * 66), fill=(210, 216, 218))
    d.rectangle((180, 380, 700, 500), fill=(236, 240, 240)); d.rectangle((180, 380, 700, 392), fill=(60, 160, 100))
def wash(d):
    d.rectangle((0, 70, 860, 78), fill=(130, 134, 138)); cs = ((40, 50, 80), (230, 230, 226), (120, 40, 50), (70, 74, 78), (200, 180, 140), (50, 90, 70))
    for x in range(20, 840, 34): c = cs[rr.integers(6)]; h = int(rr.integers(150, 260)); d.polygon(((x, 100), (x + 15, 82), (x + 30, 100), (x + 32, 82 + h), (x - 2, 82 + h)), fill=c); d.line((x + 15, 100, x + 15, 82 + h), fill=dk(c, .7), width=2)
    for x in (80, 260, 440): d.rounded_rectangle((x, 366, x + 150, 500), 8, fill=(224, 228, 230)); d.ellipse((x + 32, 390, x + 118, 476), fill=(40, 50, 62)); d.ellipse((x + 46, 404, x + 104, 462), fill=(90, 120, 150))
def bar(d):
    for x in range(30, 840, 90): d.line((x, 0, x, 60), fill=(30, 20, 16), width=3); d.ellipse((x - 20, 56, x + 20, 96), fill=(255, 224, 150))
    for r in range(2):
        for x in range(60, 800, 22): c = ((40, 110, 60), (150, 90, 30), (200, 200, 190))[rr.integers(3)]; d.rectangle((x, 160 + r * 90, x + 13, 216 + r * 90), fill=c); d.rectangle((x + 4, 144 + r * 90, x + 9, 160 + r * 90), fill=c)
        d.rectangle((40, 217 + r * 90, 820, 226 + r * 90), fill=(90, 56, 30))
    d.rectangle((0, 370, 860, 500), fill=(86, 46, 24)); d.rectangle((0, 362, 860, 376), fill=(150, 90, 46))
room("r0", (226, 190, 140), eat); room("r1", (232, 238, 238), med); room("r2", (214, 220, 214), wash); room("r3", (120, 66, 34), bar)
def paper(d):
    for i in range(24): x, y = 30 + (i % 8) * 102, 40 + (i // 8) * 130; d.rectangle((x, y, x + 90, y + 116), fill=(250, 250, 244)); d.rectangle((x, y, x + 90, y + 26), fill=((190, 30, 30), (30, 80, 170))[i % 2]); fit(d, (x + 45, y + 13), ("전세", "월세", "매매")[i % 3], 20, WH); [d.rectangle((x + 8, y + 38 + q * 14, x + int(r01(84, 40)), y + 43 + q * 14), fill=(110, 110, 110)) for q in range(5)]
room("r4", (220, 214, 196), paper)
im, d, ok = cell("man_r", 200, 200); d.rectangle((0, 0, 200, 200), fill=(8, 6, 6)); c = (255, 60, 40); d.ellipse((84, 24, 116, 56), fill=c); d.rounded_rectangle((72, 62, 128, 122), 10, fill=c); d.rectangle((80, 118, 97, 180), fill=c); d.rectangle((103, 118, 120, 180), fill=c); ok()
im, d, ok = cell("man_g", 200, 200); d.rectangle((0, 0, 200, 200), fill=(6, 8, 6)); c = (60, 255, 130); d.ellipse((90, 20, 122, 52), fill=c); d.polygon(((84, 58), (122, 58), (120, 118), (90, 118)), fill=c); d.line((96, 112, 66, 178), fill=c, width=17); d.line((110, 112, 144, 176), fill=c, width=17); d.line((92, 66, 60, 108), fill=c, width=13); d.line((116, 66, 146, 100), fill=c, width=13); ok()
im, d, ok = cell("taxi", 300, 120); d.rectangle((0, 0, 300, 120), fill=(250, 236, 170)); fit(d, (150, 62), "택시", 92, (30, 30, 30)); ok()
im, d, ok = cell("free", 220, 100); d.rectangle((0, 0, 220, 100), fill=(20, 4, 4)); fit(d, (110, 52), "빈차", 76, (255, 60, 40)); ok()
im, d, ok = cell("plate", 300, 70); d.rectangle((0, 0, 300, 70), fill=(240, 240, 236)); fit(d, (150, 37), "00하 0000", 54, INK, "b"); ok()
im, d, ok = cell("fence", 1200, 700); d.rectangle((0, 0, 1200, 700), fill=(226, 230, 226)); d.rectangle((0, 0, 1200, 90), fill=(24, 104, 70)); d.rectangle((0, 610, 1200, 700), fill=(24, 104, 70)); fit(d, (600, 230), "공사 중 · 돌아가세요", 116, (24, 104, 70)); fit(d, (600, 360), "한빛로 하수관 정비공사", 58, INK, "b"); fit(d, (600, 450), "통행에 불편을 드려 죄송합니다", 46, (90, 96, 92), "b")
for x in range(0, 1200, 100): d.line((x, 90, x, 610), fill=(206, 210, 206), width=3)
ok()
im, d, ok = cell("banner", 1500, 210); d.rectangle((0, 0, 1500, 210), fill=(250, 248, 236)); d.rectangle((0, 0, 1500, 16), fill=(200, 40, 36)); d.rectangle((0, 194, 1500, 210), fill=(200, 40, 36)); fit(d, (750, 84), "축 · 단소 전국대회 은상 · 삑사리 0회", 92, (180, 30, 30), "h", "mm", 1420); fit(d, (750, 160), "한빛국악원 학부모 일동", 44, INK, "b"); ok()
im, d, ok = cell("bus", 620, 900); g = np.linspace(0, 1, 900)[:, None, None]; im.paste(Image.fromarray(((1 - g) * np.array([255, 170, 90]) + g * np.array([120, 40, 110])).astype(np.uint8).repeat(620, 1))); d = ImageDraw.Draw(im); fit(d, (310, 190), "막차는", 130, WH); fit(d, (310, 330), "떠났어도", 130, WH); fit(d, (310, 560), "택시는 있다", 76, (255, 230, 150)); fit(d, (310, 820), "한빛콜 000-0000", 52, WH, "b"); ok()
im, d, ok = cell("busno", 620, 300); d.rectangle((0, 0, 620, 300), fill=(20, 60, 150)); fit(d, (310, 60), "한빛역 2번 출구", 58, WH); [(d.rounded_rectangle((40 + (i % 2) * 280, 120 + (i // 2) * 84, 290 + (i % 2) * 280, 190 + (i // 2) * 84), 10, fill=c), fit(d, (165 + (i % 2) * 280, 156 + (i // 2) * 84), t, 48, WH)) for i, (t, c) in enumerate((("한빛01", (60, 150, 70)), ("702", (30, 110, 200)), ("심야 N7", (30, 34, 60)), ("한빛03", (60, 150, 70))))]; ok()
im, d, ok = cell("door", 260, 500); d.rectangle((0, 0, 260, 500), fill=(196, 176, 130)); [d.rectangle((20, 500 - (q + 1) * 34, 240, 500 - q * 34 - 5), fill=dk((150, 146, 138), 1 - q * .07)) for q in range(9)]; d.rectangle((90, 30, 170, 60), fill=(255, 252, 232)); fit(d, (130, 110), "2F ~ 4F", 36, INK); ok()
im, d, ok = cell("graf", 860, 480); d.rectangle((0, 0, 860, 480), fill=(120, 124, 126))
for y in range(0, 480, 10): d.rectangle((0, y, 860, y + 3), fill=(92, 96, 98))
for i, c in enumerate(((220, 60, 60), (60, 110, 210), (240, 200, 60))): P = [(80 + q * 78 + r01(20, -20), 250 + i * 26 + 90 * np.sin(q * 1.3 + i) + r01(20, -20)) for q in range(10)]; d.line(P, fill=c, width=22 - i * 5, joint="curve")
d.rectangle((560, 60, 800, 170), fill=(250, 248, 236)); fit(d, (680, 98), "임대 문의", 54, (190, 30, 30)); fit(d, (680, 146), "한빛부동산", 32, INK, "b"); ok()
A.save(R + "/build/street_tex/atlas.png"); A.save(R + "/demo/street_atlas.webp", quality=86, method=6); json.dump(cells, open(R + "/build/street_tex/atlas.json", "w")); print("DONE", cur, [(f, os.path.getsize(R + "/demo/" + f) // 1000) for f in ("street_atlas.webp", "facade_tile.webp", "facade_tile_n.webp", "facade_render.webp", "facade_render_n.webp")])
