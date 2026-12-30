# -*- coding: utf-8 -*-
"""
2027 跨年粒子代码 · 告别过往，奔赴 2027
效果：粉紫数字雨 + 粉色粒子心形 + 3/2/1 粒子倒计时 + 祝福语粒子聚散

运行：
    pip install pygame pillow
    python 2027跨年粒子代码.py

按键：空格 暂停/继续 · R 重播 · ESC 退出
导出预览图与动图：
    python 2027跨年粒子代码.py --preview 预览目录
"""
import argparse
import colorsys
import math
import os
import random
import sys

if "--preview" in sys.argv:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ================= 可定制配置 =================
W, H = 1280, 720
FPS = 60
N_PARTICLES = 5600          # 白色文字粒子数量（越多字迹越清晰）
HEART_PARTICLES = 1800      # 彩色心形粒子数量
GRAVITY_PARTICLES = 220     # 中心向内收缩的引力粒子数量
HEART_SCALE = 14.5          # 爱心大小
RAIN_COLS = 96              # 数字雨列数
SEQUENCE = [                # 倒计时 + 祝福语，按出现顺序
    ("num",  "3"), ("num",  "2"), ("num",  "1"),
    ("text", "2026落幕"), ("text", "2027登场"),
    ("text", "愿我们"), ("text", "新的一年"),
    ("text", "平安喜乐"), ("text", "万事顺遂"), ("text", "财源广进"),
    ("text", "烦恼清零"), ("text", "不负韶华"),
    ("text", "凡是过往"), ("text", "皆为序章"),
]
HOLD_TIME, BURST_TIME, GATHER_TIME = 1.25, 0.45, 0.62
FINAL_HOLD = 3.5

PINK = (255, 64, 150)
PINK_LIGHT = (255, 168, 214)
HEART_TOP = (255, 182, 220)
HEART_MIDDLE = (255, 72, 164)
HEART_BOTTOM = (181, 48, 190)
WHITE = (255, 255, 255)
BLUE = (120, 190, 255)


def find_font_path():
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/simhei.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


FONT_PATH = find_font_path()


def load_font(size):
    if FONT_PATH:
        try:
            return ImageFont.truetype(FONT_PATH, size, index=2)  # Noto CJK SC
        except Exception:
            try:
                return ImageFont.truetype(FONT_PATH, size)
            except Exception:
                pass
    return ImageFont.load_default()


def heart(t, scale, cx, cy):
    """经典心形参数方程"""
    x = 16 * math.sin(t) ** 3
    y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
    return cx + x * scale, cy + y * scale


def sample_text(text, kind, count):
    """把文字/数字渲染成位图，采样白色像素作为粒子目标坐标"""
    size = 275 if kind == "num" else (208 if len(text) <= 4 else 188)
    # 2 倍超采样后缩小，文字边缘更平滑，粒子目标更贴合真实字形
    ss = 2
    img = Image.new("L", (W * ss, H * ss), 0)
    draw = ImageDraw.Draw(img)
    font = load_font(size * ss)
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    # 字号自动适配画面宽度，保证大字的长祝福也不会超出屏幕
    max_width = W * .86 * ss
    if tw > max_width:
        size = max(90, int(size * max_width / tw))
        font = load_font(size * ss)
        box = draw.textbbox((0, 0), text, font=font)
        tw, th = box[2] - box[0], box[3] - box[1]
    x, y = (W * ss - tw) / 2 - box[0], (H * ss - th) / 2 - box[1] - 10 * ss
    draw.text((x, y), text, font=font, fill=255)
    img = img.resize((W, H), Image.Resampling.LANCZOS)
    step = 2 if kind == "text" else 3
    pts = [(px, py) for py in range(0, H, step) for px in range(0, W, step)
           if img.getpixel((px, py)) > 105]
    if not pts:
        return [(W / 2, H / 2)] * count
    random.shuffle(pts)
    if len(pts) >= count:
        return pts[:count]
    out = list(pts)
    while len(out) < count:
        p = random.choice(pts)
        out.append((p[0] + random.uniform(-step, step), p[1] + random.uniform(-step, step)))
    return out


_HEART_ARC_SAMPLES = 1440
_heart_ts = [i / _HEART_ARC_SAMPLES * math.tau for i in range(_HEART_ARC_SAMPLES + 1)]
_heart_xy = [heart(t, 1, 0, 0) for t in _heart_ts]
_heart_cum = [0.0]
for _i in range(1, len(_heart_xy)):
    _dx = _heart_xy[_i][0] - _heart_xy[_i - 1][0]
    _dy = _heart_xy[_i][1] - _heart_xy[_i - 1][1]
    _heart_cum.append(_heart_cum[-1] + math.hypot(_dx, _dy))
_HEART_LENGTH = _heart_cum[-1]


def heart_t_at_arc(u):
    """按弧长均匀取参数 t，避免粒子在尖角处堆积。"""
    target = (u % 1.0) * _HEART_LENGTH
    lo, hi = 0, len(_heart_cum) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if _heart_cum[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    i = max(1, lo)
    seg = _heart_cum[i] - _heart_cum[i - 1]
    k = 0 if seg <= 0 else (target - _heart_cum[i - 1]) / seg
    return _heart_ts[i - 1] + (_heart_ts[i] - _heart_ts[i - 1]) * k


def sample_heart(count, scale=HEART_SCALE, filled=False, cx=W / 2, cy=H / 2):
    """沿心形边缘均匀采样，返回坐标与参数 t，供流动动画使用。"""
    pts = []
    for i in range(count):
        u = (i + random.uniform(-.35, .35)) / count
        t = heart_t_at_arc(u)
        radial = random.uniform(.96, 1.04)
        hx, hy = heart(t, scale * radial, cx, cy)
        pts.append((hx, hy, t))
    return pts


def heart_color(y):
    """按纵向位置混合出樱花粉到玫瑰紫的渐变。"""
    t = max(0.0, min(1.0, y))
    if t < .55:
        a, b, k = HEART_TOP, HEART_MIDDLE, t / .55
    else:
        a, b, k = HEART_MIDDLE, HEART_BOTTOM, (t - .55) / .45
    return tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3))


def rainbow_color(u, now, hue_shift=0.0):
    """粉紫、玫红与金橙的暖色粒子渐变，不含蓝绿。"""
    hue = (.80 + .24 * u + .025 * math.sin(now * .65 + u * 6.28)
           + hue_shift * .5) % 1.0
    r, g, b = colorsys.hsv_to_rgb(hue, .72, 1.0)
    return int(r * 255), int(g * 255), int(b * 255)


def make_glow(color, radius=9):
    """预渲染发光粒子贴图，blit 比逐点画圆更快也更柔和"""
    s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for r in range(radius, 0, -1):
        a = int(110 * (1 - r / radius) ** 1.6)
        pygame.draw.circle(s, (*color, a), (radius, radius), r)
    pygame.draw.circle(s, (*color, 220), (radius, radius), 1)
    return s


def make_nebula():
    """淡蓝/淡紫星云光晕（PIL 高斯模糊，中心柔和发亮）"""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for cx, cy, rad, col, alpha in [
        (W * .28, H * .38, 260, (110, 55, 175), 55),
        (W * .72, H * .45, 240, (55, 115, 200), 52),
        (W * .50, H * .88, 340, (110, 45, 130), 40),
    ]:
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(*col, alpha))
    img = img.filter(ImageFilter.GaussianBlur(radius=100))
    return pygame.image.fromstring(img.tobytes(), img.size, "RGBA")


def ease_out(t):
    return 1 - (1 - t) ** 3


class Rain:
    """粉紫数字雨（每列一条连续下落的字符流）"""
    chars = "0123456789ABCDEF#$%&*+<>"

    def __init__(self):
        self.cols = []
        gap = W / RAIN_COLS
        for i in range(RAIN_COLS):
            length = random.randint(12, 34)
            self.cols.append({
                "x": i * gap + random.uniform(-3, 3),
                "y": random.uniform(-H, H),
                "sp": random.uniform(2.5, 6.0),
                "chars": [random.choice(self.chars) for _ in range(length)],
                "pink": random.random() < .72,
                "alpha": random.randint(90, 190),
                "fs": 15,
            })
        import pygame

        font_path = r"C:\Windows\Fonts\msyh.ttc"
        self.fonts = {
            size: pygame.font.Font(font_path, size)
            for size in (13, 15, 17)
        }

    def update_draw(self, screen, dt):
        for c in self.cols:
            c["y"] += c["sp"] * dt * 20
            if c["y"] - len(c["chars"]) * 17 > H + 20:
                c["y"] = random.uniform(-300, -20)
                c["chars"] = [random.choice(self.chars) for _ in c["chars"]]
                c["pink"] = random.random() < .72
            elif random.random() < .05:
                c["chars"][random.randrange(len(c["chars"]))] = random.choice(self.chars)
            col = PINK_LIGHT if c["pink"] else BLUE
            font = self.fonts[c["fs"]]
            for i, ch in enumerate(c["chars"]):
                yy = c["y"] - i * 17
                if -20 < yy < H + 20:
                    a = int(c["alpha"] * (1 - i / len(c["chars"])) ** 1.35)
                    if a > 8:
                        surf = font.render(ch, True,
                                           (col[0] * a // 255, col[1] * a // 255, col[2] * a // 255))
                        screen.blit(surf, (c["x"], yy))


class Card:
    def __init__(self):
        self.particles = []
        for _ in range(N_PARTICLES):
            self.particles.append({
                "x": random.uniform(0, W), "y": random.uniform(0, H),
                "sx": 0, "sy": 0, "tx": 0, "ty": 0,
                "vx": 0, "vy": 0,
                "size": random.choice([2, 2, 2, 3, 3, 4]),
                "tint": random.random(),
            })
        # 彩色心形：粒子从中心喷泉般射出，沿弧线减速落位，形成后会周期性重生
        self.heart = []
        for i in range(HEART_PARTICLES):
            u0 = (i + random.uniform(-.45, .45)) / HEART_PARTICLES
            a = random.random() * math.tau
            r = random.uniform(0, 24)
            period = random.uniform(6.0, 10.0)
            depth = random.random()
            self.heart.append({
                "u": u0,
                "t": heart_t_at_arc(u0),
                "radial": random.uniform(.94, 1.08),
                "size": 4 if depth > .86 else (3 if depth > .55 else (2 if depth > .18 else 1)),
                "p0": (W / 2 + math.cos(a) * r, H / 2 + math.sin(a) * r),
                "curve": random.uniform(-.48, .48),
                "travel": random.uniform(1.05, 1.85),
                "launch": random.uniform(0, .55),
                "period": period,
                "first_recycle": 2.7 + random.uniform(0, period),
                "phase": random.random() * math.tau,
                "hue_shift": random.uniform(-.07, .07),
                "sparkle": random.random() < .11,
                "front": random.random() < .30,
            })
        # 中心引力流：由外向内螺旋收缩，制造被心心吸引的视觉错觉
        self.gravity = [{
            "angle": random.random() * math.tau,
            "radius": random.uniform(90, 235),
            "period": random.uniform(2.2, 4.2),
            "offset": random.random(),
            "spin": random.uniform(1.2, 2.6),
            "size": random.choice([1, 1, 2]),
            "hue_shift": random.uniform(-.05, .08),
        } for _ in range(GRAVITY_PARTICLES)]
        self.white_heart = [(x, y) for x, y, _ in
                            sample_heart(N_PARTICLES, scale=HEART_SCALE * 1.02)]
        self.rain = Rain()
        self.nebula = make_nebula()
        self.fade = pygame.Surface((W, H), pygame.SRCALPHA)
        self.glow_w = make_glow((255, 255, 255), 7)
        self.glow_p = make_glow(PINK, 8)
        self.glow_p2 = make_glow(PINK_LIGHT, 6)
        self.steps = [(k, v, sample_text(v, k, N_PARTICLES)) for k, v in SEQUENCE]
        self.reset()

    def reset(self):
        self.idx = 0
        self.mode = "gather"
        self.timer = 0.0
        self.set_target(self.steps[0][2])

    def set_target(self, target):
        for p, (tx, ty) in zip(self.particles, target):
            p["sx"], p["sy"] = p["x"], p["y"]
            p["tx"], p["ty"] = tx, ty

    def burst(self):
        for p in self.particles:
            ang = math.atan2(p["y"] - H / 2, p["x"] - W / 2) + random.uniform(-.7, .7)
            sp = random.uniform(7, 22)
            p["vx"], p["vy"] = math.cos(ang) * sp, math.sin(ang) * sp

    def update(self, dt):
        self.timer += dt
        dur = {"gather": GATHER_TIME, "hold": HOLD_TIME, "burst": BURST_TIME,
               "final_gather": GATHER_TIME, "final_hold": FINAL_HOLD}[self.mode]
        if self.timer >= dur:
            self.timer -= dur
            if self.mode == "gather":
                self.mode = "hold"
            elif self.mode == "hold":
                if self.idx < len(self.steps) - 1:
                    self.mode = "burst"
                    self.burst()
                else:
                    self.mode = "final_gather"
                    self.set_target(self.white_heart)
                    self.timer = 0
            elif self.mode == "burst":
                self.idx += 1
                self.set_target(self.steps[self.idx][2])
                self.mode = "gather"
            elif self.mode == "final_gather":
                self.mode = "final_hold"

        if self.mode == "gather":
            p = ease_out(min(self.timer / GATHER_TIME, 1))
            for q in self.particles:
                q["x"] = q["sx"] + (q["tx"] - q["sx"]) * p
                q["y"] = q["sy"] + (q["ty"] - q["sy"]) * p
        elif self.mode == "hold" or self.mode == "final_hold":
            t = pygame.time.get_ticks() * .001
            for q in self.particles:
                q["x"] = q["tx"] + math.sin(t * 2.2 + q["tint"] * 9) * .9
                q["y"] = q["ty"] + math.cos(t * 1.8 + q["tint"] * 7) * .9
        elif self.mode == "burst":
            for q in self.particles:
                q["x"] += q["vx"] * dt * 60
                q["y"] += q["vy"] * dt * 60
                q["vy"] += .14 * dt * 60
        elif self.mode == "final_gather":
            p = ease_out(min(self.timer / GATHER_TIME, 1))
            for q in self.particles:
                q["x"] = q["sx"] + (q["tx"] - q["sx"]) * p
                q["y"] = q["sy"] + (q["ty"] - q["sy"]) * p

    def draw_gravity(self, screen, now):
        """中心引力：粒子从外围螺旋向内收缩并淡出。"""
        cx, cy = W / 2, H / 2
        for g in self.gravity:
            u = (now / g["period"] + g["offset"]) % 1.0
            rad = g["radius"] * (1 - u * u)
            ang = g["angle"] + u * g["spin"] * math.tau
            x, y = int(cx + math.cos(ang) * rad), int(cy + math.sin(ang) * rad)
            if 0 <= x < W and 0 <= y < H:
                fade = min(1.0, u * 5) * (1 - u) * .62
                color = rainbow_color((ang % math.tau) / math.tau,
                                      now, g["hue_shift"])
                color = tuple(int(v * fade) for v in color)
                pygame.draw.circle(screen, color, (x, y), g["size"])

    def draw_heart_layer(self, screen, now, front):
        """喷泉散射 -> 弧线减速落位 -> 呼吸搏动 + 细微抖动 + 蒸发重生。"""
        cx, cy = W / 2, H / 2
        # 双频心跳：主搏动叠加一次轻快余震
        beat = 1 + .030 * math.sin(now * 2.4) + .010 * math.sin(now * 4.8 + .6)
        for p in self.heart:
            if p["front"] != front:
                continue
            t, phase = p["t"], p["phase"]
            # 呼吸、湍流和细微抖动，让定格后的爱心仍有生命力
            tremble = (1 + .016 * math.sin(now * 2.7 + phase)
                       + .010 * math.sin(t * 9 - now * 3.4 + phase))
            tx, ty = heart(t, HEART_SCALE * p["radial"] * beat * tremble, cx, cy)
            fade = 1.0
            moving = False
            if now < p["first_recycle"]:
                age = now - p["launch"]
                if age < 0:
                    continue
                prog = ease_out(min(age / p["travel"], 1.0))
                moving = prog < 1.0
            else:
                cyc = (now - p["first_recycle"]) % p["period"]
                if cyc < p["travel"]:
                    prog = ease_out(cyc / p["travel"])
                    moving = True
                else:
                    prog = 1.0
                    evap_at = p["period"] - .7
                    if cyc > evap_at:
                        fade = max(0.0, 1 - (cyc - evap_at) / .7)
                        dx, dy = tx - cx, ty - cy
                        d = max(1.0, math.hypot(dx, dy))
                        drift = (1 - fade) * 20
                        tx += dx / d * drift
                        ty += dy / d * drift
            # 二次贝塞尔曲线：从中心喷出、向外越过、再自然弯曲减速落到心形边缘
            p0x, p0y = p["p0"]
            dx, dy = tx - cx, ty - cy
            dist = max(1.0, math.hypot(dx, dy))
            nx, ny = -dy / dist, dx / dist
            p1x = cx + dx * 1.30 + nx * p["curve"] * dist * .62
            p1y = cy + dy * 1.30 + ny * p["curve"] * dist * .62
            if moving:
                inv = 1 - prog
                x = inv * inv * p0x + 2 * inv * prog * p1x + prog * prog * tx
                y = inv * inv * p0y + 2 * inv * prog * p1y + prog * prog * ty
            else:
                x = tx + math.sin(now * 4.2 + phase) * .8
                y = ty + math.cos(now * 3.7 + phase) * .8
            ix, iy = int(x), int(y)
            color = ((255, 245, 252) if p["sparkle"]
                     else rainbow_color(p["u"], now, p["hue_shift"]))
            col = tuple(int(v * fade) for v in color)
            sz = p["size"]
            if fade <= .02 or not (0 <= ix < W and 0 <= iy < H):
                continue
            # 飞行中留下渐暗弧线拖尾，呈喷泉/蒸发般的光晕
            if moving:
                for k, strength in ((2, .28), (1, .52)):
                    pk = max(0.0, prog - k * .075)
                    ik = 1 - pk
                    bx = int(ik * ik * p0x + 2 * ik * pk * p1x + pk * pk * tx)
                    by = int(ik * ik * p0y + 2 * ik * pk * p1y + pk * pk * ty)
                    if 0 <= bx < W and 0 <= by < H:
                        tail = tuple(int(v * strength * fade) for v in color)
                        pygame.draw.circle(screen, tail, (bx, by), max(1, sz - 1))
            if sz >= 3:
                glow = self.glow_w
                screen.blit(glow, (ix - glow.get_width() // 2,
                                   iy - glow.get_height() // 2))
            pygame.draw.circle(screen, col, (ix, iy), sz)
            if sz >= 3 and fade > .4:
                pygame.draw.circle(screen, (255, 244, 250), (ix - 1, iy - 1), 1)

    def draw(self, screen, now):
        # 展示文字时减少拖影，让边缘更实；粒子爆散时保留流动残影
        fade_alpha = 42 if self.mode == "burst" else 150
        self.fade.fill((0, 0, 5, fade_alpha))
        screen.blit(self.fade, (0, 0))
        screen.blit(self.nebula, (0, 0))
        self.rain.update_draw(screen, 1 / FPS)

        # 底部地面微光
        pygame.draw.rect(screen, (28, 18, 40), (0, H - 26, W, 26))
        pygame.draw.line(screen, (90, 55, 110), (0, H - 26), (W, H - 26), 1)

        # 中心引力螺旋流 + 彩色爱心主体，均位于文字后方
        self.draw_gravity(screen, now)
        self.draw_heart_layer(screen, now, False)

        # 白色粒子文字后画，保证字迹始终清晰
        alpha = 1.0 if self.mode != "burst" else max(0.0, 1 - self.timer / BURST_TIME)
        for q in self.particles:
            x, y = int(q["x"]), int(q["y"])
            if 0 <= x < W and 0 <= y < H:
                c = WHITE if q["tint"] < .92 else (255, 218, 239)
                if alpha < 1:
                    c = tuple(int(v * alpha) for v in c)
                if q["size"] >= 2:
                    screen.blit(self.glow_w, (x - 9, y - 9))
                pygame.draw.circle(screen, c, (x, y), q["size"])

        # 约三成彩色粒子浮在文字前方，形成光晕弥漫的穿插感
        self.draw_heart_layer(screen, now, True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="导出关键帧 PNG 与动图 GIF 到指定目录")
    args = ap.parse_args()
    random.seed(2027)
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("2027 跨年粒子代码 · 告别过往，奔赴 2027")
    clock = pygame.time.Clock()
    card = Card()
    paused = False
    frames = []
    saved = set()
    out_dir = args.preview
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    total = (len(SEQUENCE) * (HOLD_TIME + BURST_TIME + GATHER_TIME)
             + GATHER_TIME + FINAL_HOLD)
    elapsed = 0.0
    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, .05)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_SPACE:
                    paused = not paused
                elif e.key == pygame.K_r:
                    card.reset()
                    elapsed = 0
                    frames.clear()
                    saved.clear()
        if not paused:
            card.update(dt)
            elapsed += dt
        card.draw(screen, elapsed)
        pygame.display.flip()
        if out_dir:
            # 每 0.3 秒收一帧做 GIF，关键文案另存高清 PNG
            if not frames or elapsed - frames[-1][0] >= .3:
                small = pygame.transform.smoothscale(screen, (480, 270))
                frames.append((elapsed, Image.frombuffer("RGB", (480, 270),
                                    pygame.image.tostring(small, "RGB"), "raw", "RGB", 0, 1)))
            label = SEQUENCE[card.idx][1] if card.idx < len(SEQUENCE) else "尾声"
            if card.mode == "hold" and label not in saved:
                saved.add(label)
                pygame.image.save(screen, os.path.join(out_dir, f"效果_{label}.png"))
            if elapsed > total + 2:
                break
    if out_dir and frames:
        gif = os.path.join(out_dir, "2027跨年效果预览.gif")
        frames[0][1].save(gif, save_all=True,
                          append_images=[im for _, im in frames[1:]],
                          duration=300, loop=0, optimize=True)
        print("预览已导出：", out_dir)
    pygame.quit()


if __name__ == "__main__":
    main()