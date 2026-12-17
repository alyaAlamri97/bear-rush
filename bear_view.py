# -*- coding: utf-8 -*-
"""اندفاع الدب: الشكل البصري، عشان اللي يشوف يتابع اللعبة.
كل شي مرسوم بالكود (ما يحتاج صور). اللعبة تشتغل عادي حتى لو هالملف مو موجود."""
import math
import os
import random
import time

import pygame
import pygame.gfxdraw as gfx

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def ar(text):
        return get_display(arabic_reshaper.reshape(str(text)))
except Exception:          # بدون المكتبتين الحروف تطلع مقطعة، بس اللعبة تشتغل
    def ar(text):
        return str(text)

W, H = 1200, 720
HEADER, SCENE_BOTTOM, CARDS_BOTTOM = 64, 470, 548
GROUND_Y = 400

HUMAN_COLORS = [(70, 150, 255), (255, 120, 170), (120, 220, 120), (255, 190, 70), (190, 130, 255)]


def font(size, bold=False):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        if os.name != "nt" and os.path.exists(path):
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("tahoma,arial,segoeui", size, bold=bold)


def circ(s, col, pos, r):
    x, y, r = int(pos[0]), int(pos[1]), max(1, int(r))
    gfx.filled_circle(s, x, y, r, col)
    gfx.aacircle(s, x, y, r, col)


def ell(s, col, rect):
    x, y, w, h = [int(v) for v in rect]
    if w < 2 or h < 2:
        return
    gfx.filled_ellipse(s, x + w // 2, y + h // 2, w // 2, h // 2, col)
    gfx.aaellipse(s, x + w // 2, y + h // 2, w // 2, h // 2, col)


def poly(s, col, pts):
    pts = [(int(a), int(b)) for a, b in pts]
    gfx.filled_polygon(s, pts, col)
    gfx.aapolygon(s, pts, col)


def lerp(a, b, t):
    return a + (b - a) * t


def mixc(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def kind_of(name, bot):
    for key, k in (("البطريق", "penguin"), ("البطة", "duck"), ("البقرة", "cow"), ("الوردة", "flower"),
                   ("حرامي", "thief"), ("كرش", "belly"), ("الجوعان", "hungry"), ("الهوشة", "fighter"),
                   ("طفاشوه", "spiky"), ("غلوميه", "kid"), ("خطر", "danger"), ("مانع", "shield"),
                   ("دواس", "stomper"), ("زينبوه", "girl")):
        if key in name:
            return k
    return "human"


# ====================================================================== الشخصيات
def eyes(s, x, y, gap, r, look=1, dead=False, col=(25, 25, 30)):
    for ex in (x - gap, x + gap):
        if dead:
            pygame.draw.line(s, col, (ex - r, y - r), (ex + r, y + r), 2)
            pygame.draw.line(s, col, (ex - r, y + r), (ex + r, y - r), 2)
        else:
            circ(s, (255, 255, 255), (ex, y), r + 1)
            circ(s, col, (ex + look, y), max(1, r - 1))


def draw_avatar(s, kind, x, y, k, color, t, dead=False, scared=False):
    """x,y = النقطة اللي تحت الرجلين. k = الحجم."""
    bob = 0 if dead else math.sin(t * 6) * 1.5 * k
    y = y + bob
    lk = -1 if scared else 1   # يطالع ورا لما الدب قريب
    if kind == "penguin":
        ell(s, (30, 32, 40), (x - 15 * k, y - 46 * k, 30 * k, 44 * k))
        ell(s, (245, 245, 245), (x - 10 * k, y - 38 * k, 20 * k, 34 * k))
        poly(s, (255, 160, 30), [(x + 4 * k, y - 34 * k), (x + 16 * k, y - 31 * k), (x + 4 * k, y - 28 * k)])
        ell(s, (255, 160, 30), (x - 12 * k, y - 4 * k, 10 * k, 5 * k))
        ell(s, (255, 160, 30), (x + 2 * k, y - 4 * k, 10 * k, 5 * k))
        eyes(s, x, y - 38 * k, 5 * k, 2.5 * k, lk, dead)
    elif kind == "duck":
        circ(s, (255, 215, 40), (x, y - 16 * k), 15 * k)
        circ(s, (255, 215, 40), (x + 4 * k, y - 36 * k), 11 * k)
        ell(s, (255, 140, 20), (x + 10 * k, y - 36 * k, 14 * k, 7 * k))
        poly(s, (235, 190, 30), [(x - 14 * k, y - 20 * k), (x - 22 * k, y - 26 * k), (x - 8 * k, y - 14 * k)])
        eyes(s, x + 4 * k, y - 40 * k, 4 * k, 2.2 * k, lk, dead)
        if not dead:   # ابتسامة
            pygame.draw.arc(s, (120, 60, 0), (x + 6 * k, y - 36 * k, 10 * k, 6 * k), math.pi, 2 * math.pi, 1)
    elif kind == "cow":
        ell(s, (250, 250, 250), (x - 17 * k, y - 32 * k, 34 * k, 26 * k))
        for dx, dy, r in ((-8, -24, 5), (6, -16, 4), (-2, -12, 3)):
            circ(s, (40, 40, 40), (x + dx * k, y + dy * k), r * k)
        for lx in (-12, -4, 4, 12):
            pygame.draw.line(s, (230, 230, 230), (x + lx * k, y - 8 * k), (x + lx * k, y), max(2, int(3 * k)))
        circ(s, (250, 250, 250), (x + 12 * k, y - 38 * k), 10 * k)
        ell(s, (255, 170, 180), (x + 10 * k, y - 36 * k, 14 * k, 9 * k))
        poly(s, (220, 200, 150), [(x + 5 * k, y - 46 * k), (x + 2 * k, y - 54 * k), (x + 9 * k, y - 47 * k)])
        poly(s, (220, 200, 150), [(x + 16 * k, y - 46 * k), (x + 21 * k, y - 54 * k), (x + 20 * k, y - 45 * k)])
        eyes(s, x + 12 * k, y - 42 * k, 4 * k, 2 * k, lk, dead)
        if not dead:   # تضحك
            pygame.draw.arc(s, (150, 40, 60), (x + 11 * k, y - 35 * k, 9 * k, 6 * k), math.pi, 2 * math.pi, 2)
    elif kind == "flower":
        pygame.draw.line(s, (60, 160, 60), (x, y), (x, y - 26 * k), max(2, int(3 * k)))
        ell(s, (60, 170, 60), (x, y - 16 * k, 12 * k, 6 * k))
        for i in range(6):
            a = i * math.pi / 3 + t * 0.6
            circ(s, (255, 120, 170), (x + math.cos(a) * 9 * k, y - 36 * k + math.sin(a) * 9 * k), 6 * k)
        circ(s, (255, 220, 80), (x, y - 36 * k), 7 * k)
        eyes(s, x, y - 37 * k, 3 * k, 1.8 * k, lk, dead)
        if not dead:   # ضايعة: علامة استفهام
            q = font(int(14 * k), True).render("?", True, (255, 255, 255))
            s.blit(q, (x + 12 * k, y - 62 * k))
    else:
        # شخصية دائرية، كل نوع له لمسة
        body = {"thief": (90, 90, 110), "belly": (230, 160, 110), "hungry": (200, 170, 120),
                "fighter": (230, 80, 70), "spiky": (140, 200, 80), "kid": (120, 190, 255),
                "danger": (40, 40, 48), "shield": (90, 120, 200), "stomper": (150, 110, 80),
                "girl": (200, 110, 220)}.get(kind, color)
        if kind == "belly":
            circ(s, body, (x, y - 18 * k), 18 * k)
            circ(s, mixc(body, (255, 255, 255), 0.3), (x + 3 * k, y - 15 * k), 12 * k)
            circ(s, body, (x, y - 42 * k), 10 * k)
            eyes(s, x, y - 44 * k, 4 * k, 2 * k, lk, dead)
            pygame.draw.line(s, (90, 50, 30), (x - 9 * k, y - 50 * k), (x + 9 * k, y - 50 * k), 2)
        else:
            ell(s, body, (x - 11 * k, y - 32 * k, 22 * k, 30 * k))
            circ(s, mixc(body, (255, 230, 200), 0.5 if kind == "human" else 0.25), (x, y - 40 * k), 11 * k)
            eyes(s, x, y - 41 * k, 4 * k, 2.2 * k, lk, dead)
            if kind == "thief":
                pygame.draw.rect(s, (20, 20, 20), (x - 11 * k, y - 45 * k, 22 * k, 7 * k), border_radius=3)
                eyes(s, x, y - 41 * k, 4 * k, 1.8 * k, lk, dead, (255, 255, 255))
                ell(s, (200, 180, 140), (x - 18 * k, y - 26 * k, 12 * k, 14 * k))   # كيس
                txt = font(int(9 * k), True).render("$", True, (60, 50, 20))
                s.blit(txt, (x - 15 * k, y - 25 * k))
            elif kind == "hungry":
                ell(s, (120, 30, 30), (x - 4 * k, y - 36 * k, 8 * k, 6 * k))      # فم مفتوح
                pygame.draw.line(s, (90, 60, 30), (x + 14 * k, y - 30 * k), (x + 14 * k, y - 10 * k), 2)  # شوكة
            elif kind == "fighter":
                circ(s, (200, 30, 30), (x - 13 * k, y - 22 * k), 5 * k)
                circ(s, (200, 30, 30), (x + 13 * k, y - 22 * k), 5 * k)
                pygame.draw.line(s, (60, 20, 20), (x - 7 * k, y - 47 * k), (x - 2 * k, y - 45 * k), 2)
                pygame.draw.line(s, (60, 20, 20), (x + 7 * k, y - 47 * k), (x + 2 * k, y - 45 * k), 2)
            elif kind == "spiky":
                for i in range(5):
                    a = math.pi + i * math.pi / 4
                    poly(s, body, [(x + math.cos(a - 0.2) * 10 * k, y - 40 * k + math.sin(a - 0.2) * 10 * k),
                                   (x + math.cos(a) * 18 * k, y - 40 * k + math.sin(a) * 18 * k),
                                   (x + math.cos(a + 0.2) * 10 * k, y - 40 * k + math.sin(a + 0.2) * 10 * k)])
                eyes(s, x, y - 41 * k, 4 * k, 2.2 * k, lk, dead)
            elif kind == "kid":
                poly(s, (255, 90, 90), [(x - 10 * k, y - 47 * k), (x + 10 * k, y - 47 * k), (x + 2 * k, y - 60 * k)])
                circ(s, (255, 255, 120), (x + 2 * k, y - 61 * k), 2.5 * k)
            elif kind == "danger":   # خطر: أسود وفوقه علامة تحذير
                poly(s, (255, 200, 0), [(x, y - 72 * k), (x - 9 * k, y - 56 * k), (x + 9 * k, y - 56 * k)])
                ex = font(int(11 * k), True).render("!", True, (0, 0, 0))
                s.blit(ex, ex.get_rect(center=(x, y - 61 * k)))
                for ex2 in (x - 4 * k, x + 4 * k):
                    circ(s, (255, 40, 40), (ex2, y - 41 * k), 1.6 * k)
            elif kind == "shield":   # مانع: درع
                poly(s, (200, 200, 215), [(x - 17 * k, y - 30 * k), (x - 5 * k, y - 30 * k),
                                          (x - 5 * k, y - 18 * k), (x - 11 * k, y - 10 * k), (x - 17 * k, y - 18 * k)])
                pygame.draw.line(s, (200, 40, 40), (x - 11 * k, y - 28 * k), (x - 11 * k, y - 13 * k), 2)
            elif kind == "stomper":  # دواس: جزمات كبار
                for lx in (-8, 6):
                    ell(s, (60, 40, 30), (x + (lx - 3) * k, y - 7 * k, 14 * k, 9 * k))
            elif kind == "girl":     # زينبوه: فيونكة وشعر
                pygame.draw.arc(s, (60, 30, 20), (x - 12 * k, y - 53 * k, 24 * k, 20 * k), 0, math.pi, 4)
                poly(s, (255, 80, 150), [(x + 6 * k, y - 52 * k), (x + 16 * k, y - 58 * k), (x + 16 * k, y - 46 * k)])
                poly(s, (255, 80, 150), [(x + 6 * k, y - 52 * k), (x - 4 * k, y - 58 * k), (x - 4 * k, y - 46 * k)])
                circ(s, (255, 150, 190), (x - 6 * k, y - 37 * k), 2 * k)
                circ(s, (255, 150, 190), (x + 6 * k, y - 37 * k), 2 * k)
            elif kind == "human":
                pygame.draw.arc(s, mixc(body, (0, 0, 0), 0.4), (x - 12 * k, y - 53 * k, 24 * k, 16 * k), 0, math.pi, 3)
        for lx in (-5, 5):
            pygame.draw.line(s, (40, 40, 40), (x + lx * k, y - 4 * k), (x + lx * k, y), max(2, int(3 * k)))


def draw_bear(s, x, y, k, t, bear, roar, hurt, walk):
    """الدب. roar وhurt من ٠ لين ١ (قوة الحركة)."""
    energy = bear.get("energy", 1)
    fur = mixc((110, 70, 40), (70, 30, 20), min(1, (bear.get("no", 1) - 1) / 4))
    if hurt > 0:
        fur = mixc(fur, (255, 60, 60), hurt * 0.7)
    if bear.get("poison"):
        fur = mixc(fur, (90, 200, 70), 0.35 + 0.1 * math.sin(t * 5))
    dark = mixc(fur, (0, 0, 0), 0.35)
    light = mixc(fur, (255, 220, 170), 0.45)
    step = math.sin(t * 9) * walk
    y -= abs(step) * 3 * k
    # رجول
    for i, lx in enumerate((-30, -14, 12, 26)):
        off = step * 6 * k * (1 if i % 2 else -1)
        pygame.draw.rect(s, dark, (x + lx * k + off, y - 20 * k, 12 * k, 20 * k), border_radius=int(4 * k))
        for c in range(3):   # مخالب
            pygame.draw.line(s, (235, 230, 210), (x + (lx + 2 + c * 4) * k + off, y - 1),
                             (x + (lx + 3 + c * 4) * k + off, y + 3 * k), 1)
    # جسم
    ell(s, fur, (x - 42 * k, y - 62 * k, 80 * k, 50 * k))
    ell(s, light, (x - 10 * k, y - 40 * k, 36 * k, 22 * k))
    # راس (يطالع يمين، صوب اللاعبين)
    hx, hy = x + 38 * k, y - 62 * k + roar * -6 * k
    circ(s, dark, (hx - 10 * k, hy - 18 * k), 8 * k)
    circ(s, dark, (hx + 8 * k, hy - 20 * k), 8 * k)
    circ(s, (200, 140, 120), (hx + 8 * k, hy - 20 * k), 4 * k)
    circ(s, fur, (hx, hy), 22 * k)
    ell(s, light, (hx + 8 * k, hy - 2 * k, 24 * k, 18 * k))
    circ(s, (20, 15, 15), (hx + 28 * k, hy + 2 * k), 4 * k)   # خشم
    # عيون: تحمر كل ما عصّب
    ecol = mixc((250, 230, 120), (255, 30, 20), min(1, (energy - 1) / 2))
    for ex in (hx - 2 * k, hx + 10 * k):
        circ(s, ecol, (ex, hy - 8 * k), 3.5 * k)
        circ(s, (0, 0, 0), (ex + 1 * k, hy - 8 * k), 1.5 * k)
    pygame.draw.line(s, (20, 10, 10), (hx - 7 * k, hy - 15 * k), (hx + 3 * k, hy - 11 * k), max(2, int(2 * k)))
    pygame.draw.line(s, (20, 10, 10), (hx + 15 * k, hy - 14 * k), (hx + 6 * k, hy - 11 * k), max(2, int(2 * k)))
    # فم وأسنان
    mo = (4 + roar * 14) * k
    ell(s, (90, 10, 10), (hx + 8 * k, hy + 6 * k, 22 * k, mo))
    if mo > 6 * k:
        for i in range(4):
            tx = hx + (10 + i * 5) * k
            poly(s, (250, 250, 240), [(tx, hy + 6 * k), (tx + 3 * k, hy + 6 * k), (tx + 1.5 * k, hy + 11 * k)])
            poly(s, (250, 250, 240), [(tx, hy + 6 * k + mo), (tx + 3 * k, hy + 6 * k + mo),
                                      (tx + 1.5 * k, hy + 1 * k + mo)])
    if bear.get("honey"):
        ell(s, (230, 160, 30), (hx + 18 * k, hy + 10 * k, 18 * k, 16 * k))
        t2 = font(int(9 * k), True).render(ar("عسل"), True, (120, 60, 0))
        s.blit(t2, t2.get_rect(center=(hx + 27 * k, hy + 18 * k)))


def draw_ghost(s, x, y, k, t):
    g = pygame.Surface((int(40 * k), int(56 * k)), pygame.SRCALPHA)
    w, h = g.get_size()
    ell(g, (230, 235, 255, 150), (2, 2, w - 4, h * 0.7))
    pygame.draw.rect(g, (230, 235, 255, 150), (2, h * 0.35, w - 4, h * 0.5))
    for i in range(4):
        circ(g, (0, 0, 0, 0), (4 + i * (w - 8) / 3, h - 4), (w - 8) / 7)
    eyes(g, w // 2, int(h * 0.35), 6 * k, 2.5 * k, 0, True, (60, 60, 90))
    s.blit(g, (x - w // 2, y - h - 10 * k + math.sin(t * 2) * 4 * k))


def draw_box(s, x, y, k):
    pygame.draw.rect(s, (170, 110, 50), (x - 9 * k, y - 16 * k, 18 * k, 16 * k), border_radius=2)
    pygame.draw.rect(s, (110, 65, 25), (x - 9 * k, y - 16 * k, 18 * k, 16 * k), 2, border_radius=2)
    pygame.draw.line(s, (110, 65, 25), (x - 9 * k, y - 8 * k), (x + 9 * k, y - 8 * k), 2)
    q = font(int(10 * k), True).render("?", True, (255, 230, 120))
    s.blit(q, q.get_rect(center=(x, y - 8 * k)))


# ====================================================================== المشهد
class View:
    def __init__(self, screen):
        self.s = screen
        self.f_big = font(40, True)
        self.f_mid = font(22, True)
        self.f = font(18)
        self.f_small = font(14)
        self.t0 = time.time()
        self.log = []                 # آخر الرسايل
        self.disp = {}                # مكان كل لاعب على الشاشة (يتحرك بنعومة)
        self.bear_disp = None
        self.cam = None               # [lo, hi] بالمربعات
        self.shake = 0.0
        self.roar = 0.0
        self.hurt = 0.0
        self.flash = 0.0
        self.walk = 0.0
        self.particles = []
        self.dice = 0.0
        self.colors = {}
        self.photo = self.load_photo()
        rnd = random.Random(7)
        self.far = [(i * 2.3 + rnd.random() * 2, rnd.uniform(0.7, 1.3)) for i in range(-30, 600)]
        self.near = [(i * 4.1 + rnd.random() * 3, rnd.uniform(0.8, 1.4)) for i in range(-30, 300)]
        self.stars = [(rnd.randrange(W), rnd.randrange(HEADER, 250), rnd.random()) for _ in range(70)]
        self.sky = pygame.Surface((W, SCENE_BOTTOM - HEADER))
        for yy in range(self.sky.get_height()):
            self.sky.fill(mixc((12, 14, 40), (70, 45, 80), yy / self.sky.get_height()), (0, yy, W, 1))

    # ---------------------------------------------------- أحداث من اللعبة
    def text(self, txt):
        if txt:
            self.log.append(txt)
            self.log = self.log[-5:]

    def fx(self, sfx, state):
        if state and state.get("game", "bear") != "bear":
            for x in sfx:
                if x == "dice":
                    self.dice = 1.0
                elif x in ("capture", "own_hit", "sweep", "farkle"):
                    self.shake, self.flash = 0.4, 0.5
                elif x in ("safe", "hot", "bank"):
                    self.burst("center", (255, 220, 90), 22, up=True)
                elif x == "win":
                    self.fx(["win"], None)
            return
        for x in sfx:
            if x == "bear_roar":
                self.roar, self.shake = 1.0, 0.6
            elif x == "bear_growl":
                self.roar = max(self.roar, 0.5)
            elif x == "bear_step":
                self.walk = 1.0
            elif x in ("bear_hurt", "punch"):
                self.hurt = 1.0
                self.shake = max(self.shake, 0.25)
                self.burst("bear", (255, 240, 120), 14)
            elif x == "eat":
                self.flash, self.shake, self.roar = 1.0, 0.8, 1.0
                self.burst("bear", (200, 20, 20), 25)
            elif x == "poison":
                self.burst("bear", (110, 230, 80), 20, up=True)
            elif x == "box":
                self.burst("turn", (255, 220, 90), 16)
            elif x == "dice":
                self.dice = 1.0
            elif x == "win":
                for _ in range(160):
                    self.particles.append([random.uniform(0, W), random.uniform(HEADER - 200, HEADER), random.uniform(-40, 40),
                                           random.uniform(40, 160), random.choice(HUMAN_COLORS), 4.0, "c"])
            elif x == "bear_die":
                self.burst("bear", (255, 255, 255), 30)

    def burst(self, who, col, n, up=False):
        self.pending_burst = getattr(self, "pending_burst", []) + [(who, col, n, up)]

    # ---------------------------------------------------- رسم
    def sx(self, pos):
        lo, hi = self.cam
        return 90 + (pos - lo) / (hi - lo) * (W - 180)

    def draw(self, app, dt):
        s = self.s
        t = time.time() - self.t0
        st = app.state if (app.state and "players" in app.state) else None
        if st and st.get("game") in ("farkle", "jackaroo", "uno", "domino"):
            return self.draw_table_game(app, st, dt, t)
        # تبريد المؤثرات
        for a in ("shake", "roar", "hurt", "flash", "dice"):
            setattr(self, a, max(0.0, getattr(self, a) - dt * (1.6 if a != "roar" else 1.2)))
        self.walk = max(0.0, self.walk - dt * 0.7)

        if st:
            self.update_positions(st, dt)
        ox = random.uniform(-1, 1) * 10 * self.shake
        oy = random.uniform(-1, 1) * 6 * self.shake
        scene = pygame.Surface((W, SCENE_BOTTOM - HEADER))
        self.draw_scene(scene, st, app, t, (ox, oy))
        s.fill((14, 16, 22))
        s.blit(scene, (0, HEADER))
        self.draw_header(s, st, app)
        self.draw_cards(s, st, app, t)
        self.draw_bottom(s, app)
        # فلاش أحمر لما الدب ياكل أحد
        if self.flash > 0:
            fl = pygame.Surface((W, H), pygame.SRCALPHA)
            fl.fill((200, 0, 0, int(110 * self.flash)))
            s.blit(fl, (0, 0))
        # جزيئات
        keep = []
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            if p[6] == "c":
                p[3] += 30 * dt
            else:
                p[3] += 220 * dt
            p[5] -= dt
            if p[5] > 0 and p[1] < H:
                r = 3 if p[6] == "c" else 2 + p[5] * 3
                if p[6] == "c":
                    pygame.draw.rect(s, p[4], (p[0], p[1], 6, 4))
                else:
                    circ(s, p[4], (p[0], p[1]), r)
                keep.append(p)
        self.particles = keep

    def update_positions(self, st, dt):
        k = min(1.0, dt * 3.5)
        for p in st["players"]:
            d = self.disp.get(p["name"])
            if d is None:
                self.disp[p["name"]] = float(p["pos"])
            else:
                self.disp[p["name"]] = d + (p["pos"] - d) * k
        bp = st["bear"]["pos"]
        self.bear_disp = float(bp) if self.bear_disp is None or abs(self.bear_disp - bp) > 60 else \
            self.bear_disp + (bp - self.bear_disp) * min(1.0, dt * 2.5)
        alive = [self.disp[p["name"]] for p in st["players"] if p["alive"]] or \
                [self.disp[p["name"]] for p in st["players"]]
        lo = min(self.bear_disp, min(alive)) - 8
        hi = max(max(alive), self.bear_disp) + 10
        if hi - lo < 34:
            mid = (hi + lo) / 2
            lo, hi = mid - 17, mid + 17
        if hi - lo > 90:
            hi = lo + 90
        if self.cam is None:
            self.cam = [lo, hi]
        else:
            self.cam[0] += (lo - self.cam[0]) * min(1, dt * 2)
            self.cam[1] += (hi - self.cam[1]) * min(1, dt * 2)

    def load_photo(self):
        """صورة المقدمة: صور حقيقية لكل لعبة، محفوظة داخل bear_sounds.zip."""
        import io, sys, zipfile
        here = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
        for d in (here, getattr(sys, "_MEIPASS", here)):
            z = os.path.join(d, "bear_sounds.zip")
            if os.path.exists(z):
                try:
                    with zipfile.ZipFile(z) as zf:
                        return pygame.image.load(io.BytesIO(zf.read("images/title.jpg")), "title.jpg").convert()
                except Exception:
                    return None
        return None

    def draw_photo_title(self, s, t):
        sw, sh = s.get_size()
        # تكبير بطيء جداً يعطي حياة للصورة
        k = round(1.0 + 0.025 * (0.5 + 0.5 * math.sin(t * 0.15)), 3)
        if getattr(self, "_photo_k", None) != (k, sw, sh):
            self._photo_k = (k, sw, sh)
            self._photo_img = pygame.transform.smoothscale(self.photo, (int(sw * k), int(sh * k)))
        img = self._photo_img
        s.blit(img, (-(img.get_width() - sw) // 2, -(img.get_height() - sh) // 2))
        # تعتيم خفيف في النص عشان العنوان يبان
        band = pygame.Surface((sw, 150), pygame.SRCALPHA)
        for yy in range(150):
            a = int(170 * (1 - abs(yy - 75) / 75) ** 0.6)
            band.fill((10, 8, 6, a), (0, yy, sw, 1))
        s.blit(band, (0, sh // 2 - 95))
        title = self.f_big.render(ar("ألعاب الطاولة"), True, (255, 228, 160))
        shadow = self.f_big.render(ar("ألعاب الطاولة"), True, (0, 0, 0))
        s.blit(shadow, shadow.get_rect(center=(sw / 2 + 3, sh / 2 - 37)))
        s.blit(title, title.get_rect(center=(sw / 2, sh / 2 - 40)))
        sub = self.f.render(ar("العب مع أصحابك أو مع البوتات"), True, (235, 230, 220))
        s.blit(sub, sub.get_rect(center=(sw / 2, sh / 2 + 5)))
        # اسم كل لعبة تحت صورتها، من اليمين لليسار
        names = ["اندفاع الدب", "فاركل", "أونو", "دومينو", "جاكارو", "العناية بالأطفال"]
        cw = sw / len(names)
        for i, n in enumerate(names):
            cx = sw - cw * (i + 0.5)
            lab = self.f_small.render(ar(n), True, (255, 255, 255))
            r = lab.get_rect(center=(cx, sh - 18))
            bg = pygame.Surface((r.width + 16, r.height + 6), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 150))
            s.blit(bg, (r.x - 8, r.y - 3))
            s.blit(lab, r)

    def draw_scene(self, s, st, app, t, off):
        if not st and self.photo:
            return self.draw_photo_title(s, t)
        h = s.get_height()
        gy = GROUND_Y - HEADER
        s.blit(self.sky, (0, 0))
        for x, y, b in self.stars:
            c = int(120 + 100 * (0.5 + 0.5 * math.sin(t * 2 + b * 9)))
            s.set_at((x, y - HEADER), (c, c, c))
        circ(s, (240, 235, 200), (W - 140, 60), 34)
        circ(s, mixc((12, 14, 40), (70, 45, 80), 0.25), (W - 126, 52), 30)
        center = (self.cam[0] + self.cam[1]) / 2 if self.cam else t * 2
        scale = (W - 180) / ((self.cam[1] - self.cam[0]) if self.cam else 40)
        # أشجار بعيدة
        for tx, sz in self.far:
            x = W / 2 + (tx - center * 0.4) * 14 + off[0] * 0.3
            if -60 < x < W + 60:
                hh = 120 * sz
                poly(s, (22, 40, 45), [(x, gy - 30 - hh), (x - 26 * sz, gy - 30), (x + 26 * sz, gy - 30)])
        pygame.draw.rect(s, (24, 44, 36), (0, gy - 34, W, 40))
        # الأرض والدرب
        pygame.draw.rect(s, (30, 58, 34), (0, gy - 8, W, h - gy + 8))
        pygame.draw.rect(s, (92, 70, 48), (0, gy + 4 + off[1], W, 56))
        pygame.draw.rect(s, (70, 52, 36), (0, gy + 56 + off[1], W, 6))
        if self.cam:
            lo, hi = self.cam
            step = 1 if hi - lo < 45 else 5
            for sq in range(int(lo) - 1, int(hi) + 2):
                if sq < 0 or sq % step:
                    continue
                x = self.sx(sq) + off[0]
                big = sq % 10 == 0
                pygame.draw.line(s, (120, 95, 66), (x, gy + 8 + off[1]), (x, gy + (20 if big else 13) + off[1]), 2 if big else 1)
                if big:
                    n = self.f_small.render(str(sq), True, (200, 180, 140))
                    s.blit(n, n.get_rect(midbottom=(x, gy + 2 + off[1])))
        if st:
            fin = st["finish"]
            if self.cam and self.cam[0] - 2 < fin < self.cam[1] + 2:
                x = self.sx(fin) + off[0]
                pygame.draw.line(s, (230, 230, 230), (x, gy + 50), (x, gy - 120), 4)
                for r in range(4):
                    for c in range(5):
                        col = (240, 240, 240) if (r + c) % 2 else (20, 20, 20)
                        pygame.draw.rect(s, col, (x + 2 + c * 12, gy - 120 + r * 10, 12, 10))
                lab = self.f_small.render(ar("خط النهاية"), True, (255, 255, 255))
                s.blit(lab, lab.get_rect(midbottom=(x + 30, gy - 124)))
            for b in st.get("boxes", []):
                if self.cam[0] - 1 < b < self.cam[1] + 1:
                    draw_box(s, self.sx(b) + off[0], gy + 22 + off[1], 0.9)
        # أشجار قريبة (ورا الدرب)
        for tx, sz in self.near:
            x = W / 2 + (tx - center * 0.75) * 22 + off[0] * 0.7
            if -80 < x < W + 80:
                pygame.draw.rect(s, (50, 34, 24), (x - 5 * sz, gy - 50 * sz, 10 * sz, 46 * sz))
                for j in range(3):
                    ww = (46 - j * 10) * sz
                    poly(s, mixc((20, 60, 40), (30, 85, 50), j / 3),
                         [(x, gy - 150 * sz + j * 30 * sz), (x - ww, gy - 50 * sz - (2 - j) * 22 * sz),
                          (x + ww, gy - 50 * sz - (2 - j) * 22 * sz)])
        if not st:
            self.draw_title(s, t, gy)
            return
        # الدب
        b = st["bear"]
        bk = 1.25 + 0.12 * min(4, b.get("no", 1) - 1)
        bx = self.sx(self.bear_disp) + off[0]
        by = gy + 26 + off[1]
        bear_pos = (bx + 30 * bk, by - 60 * bk)
        draw_bear(s, bx - 20 * bk, by, bk, t, b, self.roar, self.hurt, max(self.walk, 0.15))
        # صحة الدب
        bw = 110
        hpw = bw * max(0, b["hp"]) / max(1, b.get("max_hp", b["hp"]))
        pygame.draw.rect(s, (40, 10, 10), (bx - bw / 2, by - 125 * bk, bw, 9), border_radius=4)
        pygame.draw.rect(s, (220, 40, 40), (bx - bw / 2, by - 125 * bk, hpw, 9), border_radius=4)
        lab = self.f_small.render(ar(f"الدب {b.get('no', 1)}  صحته {max(0, b['hp'])}"), True, (255, 220, 220))
        s.blit(lab, lab.get_rect(midbottom=(bx, by - 128 * bk)))
        if b.get("poison"):
            for i in range(4):
                yy = (t * 40 + i * 25) % 90
                circ(s, (120, 240, 90), (bx - 20 + i * 14, by - 70 * bk - yy), 3 + i % 2)
        if self.roar > 0.3:
            r = self.f_big.render("!!", True, (255, 80, 60))
            s.blit(r, (bx + 50 * bk, by - 140 * bk))
        # اللاعبين
        players = st["players"]
        turn = st.get("turn") or st.get("chooser")
        turn_pos = None
        lanes = len(players)
        for i, p in enumerate(players):
            if p["name"] not in self.colors:
                self.colors[p["name"]] = HUMAN_COLORS[len(self.colors) % len(HUMAN_COLORS)]
        # صفوف الأسماء: لو اثنين قريبين من بعض، اسم فوق اسم عشان ما يركبون
        xs = sorted(range(lanes), key=lambda i: self.disp.get(players[i]["name"], players[i]["pos"]))
        row, prev = {}, None
        for i in xs:
            x = self.sx(self.disp.get(players[i]["name"], players[i]["pos"]))
            w = self.f_small.size(ar(players[i]["name"]))[0] + 16
            row[i] = (row[prev] + 1) % 5 if prev is not None and x - px < (w + pw) / 2 else 0
            prev, px, pw = i, x, w
        for i in range(lanes):
            p = players[i]
            d = self.disp.get(p["name"], p["pos"])
            moving = abs(p["pos"] - d)
            x = self.sx(d) + off[0] + (i - (lanes - 1) / 2) * 6
            y = gy + 14 + i * (40 / max(1, lanes - 1) if lanes > 1 else 0) + off[1]
            y -= min(22, moving * 8) * abs(math.sin(t * 13))
            kind = kind_of(p["name"], p["bot"])
            if not p["alive"]:
                draw_ghost(s, x, y, 0.9, t + i)
            else:
                scared = (p["pos"] - b["pos"]) <= 6
                draw_avatar(s, kind, x, y, 0.95, self.colors[p["name"]], t + i * 0.7, scared=scared)
            # الاسم
            nm = ar(p["name"]) + ("" if p["alive"] else "  ✝")
            col = (255, 255, 160) if p["name"] == turn else ((255, 255, 255) if p["alive"] else (150, 150, 170))
            lab = self.f_small.render(nm, True, col)
            bg = pygame.Surface((lab.get_width() + 8, lab.get_height() + 2), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 120))
            ly = gy - 50 - row[i] * 18 + off[1]
            pygame.draw.line(s, (*mixc(col, (0, 0, 0), 0.5),), (x, ly + 8), (x, y - 58), 1)
            s.blit(bg, bg.get_rect(center=(x, ly)))
            s.blit(lab, lab.get_rect(center=(x, ly)))
            if p["name"] == turn:
                turn_pos = (x, y)
                ay = ly - 20 + math.sin(t * 6) * 4
                poly(s, (255, 230, 60), [(x - 8, ay - 10), (x + 8, ay - 10), (x, ay)])
            if p["name"] == app.me:
                pygame.draw.ellipse(s, (255, 255, 255), (x - 16, y - 3, 32, 8), 1)
        # المتصدر برا الشاشة
        if self.cam and players:
            lead = max(players, key=lambda p: p["pos"])
            if self.sx(self.disp.get(lead["name"], lead["pos"])) > W - 30:
                a = self.f_small.render(ar(f"{lead['name']} عند {lead['pos']}") + "  >>", True, (255, 255, 200))
                s.blit(a, a.get_rect(midright=(W - 10, gy - 60)))
        # النرد
        if self.dice > 0 and turn_pos:
            dx, dy = turn_pos[0] + 24, turn_pos[1] - 60 - (1 - self.dice) * 20
            sz = 22
            rr = pygame.Rect(0, 0, sz, sz)
            rr.center = (dx, dy)
            pygame.draw.rect(s, (250, 250, 250), rr, border_radius=4)
            face = int(t * 20) % 6 + 1
            for px, py in {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)],
                           4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
                           6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}[face]:
                circ(s, (20, 20, 20), (dx + px * 6, dy + py * 6), 2)
        # جزيئات معلّقة
        for who, col, n, up in getattr(self, "pending_burst", []):
            cx, cy = (bear_pos if who == "bear" else (turn_pos or bear_pos))
            for _ in range(n):
                a = random.uniform(0, math.tau)
                sp = random.uniform(60, 220)
                self.particles.append([cx, cy + HEADER, math.cos(a) * sp, (-abs(math.sin(a)) * sp) if up else math.sin(a) * sp - 80,
                                       col, random.uniform(0.4, 0.9), "p"])
        self.pending_burst = []

    def draw_title(self, s, t, gy):
        k = 1.5
        x = (t * 40) % (W + 300) - 150
        draw_bear(s, x, gy + 26, k, t, {"energy": 3, "no": 2}, 0.5 + 0.5 * max(0, math.sin(t * 1.3)), 0, 1)
        for i, kind in enumerate(("penguin", "duck", "cow", "flower")):
            px = x + 200 + i * 60
            if px > W + 40:
                px -= W + 300
            draw_avatar(s, kind, px, gy + 30 + (i % 2) * 10 - abs(math.sin(t * 12 + i)) * 12, 0.9,
                        HUMAN_COLORS[i], t + i, scared=True)
        title = self.f_big.render(ar("ألعاب الطاولة"), True, (255, 225, 150))
        sh = self.f_big.render(ar("ألعاب الطاولة"), True, (0, 0, 0))
        s.blit(sh, sh.get_rect(center=(W / 2 + 3, 113)))
        s.blit(title, title.get_rect(center=(W / 2, 110)))
        sub = self.f.render(ar("اندفاع الدب  •  فاركل  •  جاكارو"), True, (220, 220, 230))
        s.blit(sub, sub.get_rect(center=(W / 2, 155)))

    def draw_header(self, s, st, app):
        pygame.draw.rect(s, (24, 26, 34), (0, 0, W, HEADER))
        name = self.f_mid.render(ar("اندفاع الدب" if st else "ألعاب الطاولة"), True, (255, 215, 140))
        s.blit(name, name.get_rect(topright=(W - 16, 8)))
        if not st:
            sub = self.f_small.render(ar(f"اللاعب: {app.me}"), True, (200, 200, 210))
            s.blit(sub, sub.get_rect(topright=(W - 16, 38)))
            return
        b = st["bear"]
        turn = st.get("turn")
        if st.get("phase") == "bear":
            info = "دور الدب…"
        elif st.get("phase") == "last_push":
            info = f"آخر دفعة: {st.get('chooser')}"
        elif st.get("phase") == "over":
            info = f"الفائز: {st['winner']}" if st.get("winner") else "الدب أكل الكل"
        else:
            info = f"دور: {turn}" + ("  (أنت)" if turn == app.me else "")
        it = self.f.render(ar(info), True, (255, 255, 200))
        s.blit(it, it.get_rect(topright=(W - 16, 36)))
        # خريطة صغيرة للسباق كله
        x0, x1, yy = 20, W - 260, 34
        pygame.draw.line(s, (80, 80, 95), (x0, yy), (x1, yy), 4)
        fin = st["finish"]

        def mx(pos):
            return x0 + max(0, min(1, pos / fin)) * (x1 - x0)
        for bx in st.get("boxes", []):
            pygame.draw.line(s, (170, 120, 60), (mx(bx), yy - 3), (mx(bx), yy + 3), 1)
        pygame.draw.rect(s, (240, 240, 240), (x1 - 2, yy - 10, 4, 20))
        circ(s, (150, 90, 40), (mx(b["pos"]), yy), 8)
        circ(s, (255, 60, 40), (mx(b["pos"]) + 3, yy - 2), 2)
        for p in st["players"]:
            col = self.colors.get(p["name"], (200, 200, 200)) if p["alive"] else (110, 110, 120)
            circ(s, col, (mx(p["pos"]), yy - 12 if p["name"] == app.me else yy), 6 if p["name"] == app.me else 5)
        lab = self.f_small.render(f"0", True, (150, 150, 160))
        s.blit(lab, (x0 - 4, yy + 8))
        lab = self.f_small.render(str(fin), True, (150, 150, 160))
        s.blit(lab, (x1 - 14, yy + 8))

    def draw_cards(self, s, st, app, t):
        pygame.draw.rect(s, (20, 22, 30), (0, SCENE_BOTTOM, W, CARDS_BOTTOM - SCENE_BOTTOM))
        if not st:
            return
        players = sorted(st["players"], key=lambda p: -p["pos"])
        n = max(1, len(players))
        cw = min(230, (W - 20) // n)
        turn = st.get("turn") or st.get("chooser")
        for i, p in enumerate(players):
            x = W - 10 - (i + 1) * cw   # من اليمين لليسار
            r = pygame.Rect(x + 4, SCENE_BOTTOM + 6, cw - 8, CARDS_BOTTOM - SCENE_BOTTOM - 12)
            col = (48, 44, 26) if p["name"] == turn else (34, 36, 46)
            pygame.draw.rect(s, col, r, border_radius=10)
            if p["name"] == app.me:
                pygame.draw.rect(s, (230, 230, 240), r, 2, border_radius=10)
            surf = pygame.Surface((50, 66), pygame.SRCALPHA)
            if p["alive"]:
                draw_avatar(surf, kind_of(p["name"], p["bot"]), 25, 62, 0.75, self.colors.get(p["name"], (200, 200, 200)), t)
            else:
                draw_ghost(surf, 25, 66, 0.7, t)
            s.blit(surf, (r.right - 54, r.y + 2))
            nm = self.f_small.render(ar(p["name"]), True, (255, 255, 255) if p["alive"] else (150, 150, 160))
            s.blit(nm, nm.get_rect(topright=(r.right - 58, r.y + 6)))
            if p["alive"]:
                d = p["pos"] - st["bear"]["pos"]
                l2 = ar(f"عند {p['pos']}")
                c2 = (190, 200, 210)
                # راس دب صغير + المسافة بينه وبين الدب (يسار الكرت)
                dc = (255, 110, 90) if d <= 6 else (200, 160, 120)
                circ(s, (130, 85, 50), (r.x + 16, r.y + 36), 7)
                circ(s, (130, 85, 50), (r.x + 11, r.y + 30), 3)
                circ(s, (130, 85, 50), (r.x + 21, r.y + 30), 3)
                circ(s, (255, 60, 40), (r.x + 13, r.y + 35), 1.5)
                circ(s, (255, 60, 40), (r.x + 19, r.y + 35), 1.5)
                ds = self.f.render(str(d), True, dc)
                s.blit(ds, ds.get_rect(midleft=(r.x + 27, r.y + 36)))
            else:
                l2, c2 = ar("أكله الدب" if not p.get("fem") else "أكلها الدب"), (200, 120, 120)
            l2s = self.f_small.render(l2, True, c2)
            s.blit(l2s, l2s.get_rect(topright=(r.right - 58, r.y + 26)))
            # أغراض: حجر، سم، عسل
            ix = r.right - 60
            for icon, cnt in (("stone", p["stones"]), ("poison", p["poison"]), ("honey", p["honey"])):
                tx = self.f_small.render(str(cnt), True, (230, 230, 230))
                s.blit(tx, tx.get_rect(midright=(ix, r.y + 56)))
                ix -= tx.get_width() + 4
                cy = r.y + 56
                if icon == "stone":
                    circ(s, (150, 150, 155), (ix - 6, cy), 6)
                elif icon == "poison":
                    pygame.draw.rect(s, (90, 200, 80), (ix - 11, cy - 6, 10, 12), border_radius=3)
                else:
                    circ(s, (235, 170, 40), (ix - 6, cy), 6)
                ix -= 22

    def draw_bottom(self, s, app):
        top = CARDS_BOTTOM
        pygame.draw.rect(s, (16, 17, 23), (0, top, W, H - top))
        half = W // 2
        # الرسايل (يسار)
        y = top + 12
        for i, line in enumerate(self.log[-5:]):
            col = (255, 255, 255) if i == len(self.log[-5:]) - 1 else (150, 155, 170)
            for part in self.wrap(line, half - 40):
                ts = self.f.render(ar(part), True, col)
                s.blit(ts, ts.get_rect(topright=(half - 16, y)))
                y += 24
                if y > H - 24:
                    break
        pygame.draw.line(s, (50, 52, 64), (half, top + 10), (half, H - 10))
        # القائمة (يمين)
        y = top + 12
        if app.input is not None:
            ts = self.f_mid.render(ar(app.input["prompt"]), True, (255, 215, 140))
            s.blit(ts, ts.get_rect(topright=(W - 20, y)))
            box = pygame.Rect(half + 20, y + 40, half - 40, 36)
            pygame.draw.rect(s, (40, 42, 54), box, border_radius=6)
            cur = "|" if int(time.time() * 2) % 2 else ""
            ts = self.f.render(ar(app.input["text"]) + cur, True, (255, 255, 255))
            s.blit(ts, ts.get_rect(midright=(box.right - 10, box.centery)))
            return
        if not app.menus:
            return
        m = app.menus[-1]
        ts = self.f_mid.render(ar(m["title"])[:90], True, (255, 215, 140))
        if ts.get_width() > half - 30:
            ts = self.f.render(ar(self.wrap(m["title"], half - 40)[0]), True, (255, 215, 140))
        s.blit(ts, ts.get_rect(topright=(W - 20, y)))
        y += 34
        items = m["items"]
        sel = m["i"]
        rows = (H - y - 8) // 26
        first = max(0, min(sel - rows // 2, len(items) - rows))
        for j in range(first, min(len(items), first + rows)):
            label = items[j][0]
            if j == sel:
                pygame.draw.rect(s, (60, 70, 110), (half + 14, y - 2, half - 28, 25), border_radius=6)
            txt = self.wrap(label, half - 50)[0]
            ts = self.f.render(ar(txt), True, (255, 255, 255) if j == sel else (175, 180, 195))
            s.blit(ts, ts.get_rect(topright=(W - 26, y)))
            y += 26

    def wrap(self, text, width):
        words = str(text).split()
        lines, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if self.f.size(ar(test))[0] > width and cur:
                lines.append(cur)
                cur = w
            else:
                cur = test
        if cur:
            lines.append(cur)
        return lines or [""]


# ====================================================================== فاركل وجاكارو
JCOL = {"أحمر": (225, 60, 60), "أزرق": (60, 125, 235), "أخضر": (60, 185, 95), "أصفر": (240, 205, 50)}
PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)],
        4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
        6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}


def draw_die(s, cx, cy, size, face, col=(250, 250, 245), pip=(25, 25, 30), tilt=0):
    r = pygame.Rect(0, 0, size, size)
    r.center = (cx, cy)
    sh = r.move(4, 5)
    pygame.draw.rect(s, (0, 0, 0, 90) if s.get_flags() & pygame.SRCALPHA else (20, 40, 25), sh, border_radius=size // 6)
    pygame.draw.rect(s, col, r, border_radius=size // 6)
    pygame.draw.rect(s, mixc(col, (0, 0, 0), 0.25), r, 2, border_radius=size // 6)
    for px, py in PIPS[face]:
        circ(s, pip, (cx + px * size * 0.27, cy + py * size * 0.27), size * 0.085)


def draw_card(s, x, y, w, h, rank, hi=False):
    r = pygame.Rect(x, y, w, h)
    pygame.draw.rect(s, (250, 250, 248), r, border_radius=8)
    pygame.draw.rect(s, (255, 210, 80) if hi else (90, 90, 100), r, 3 if hi else 1, border_radius=8)
    red = rank in ("A", "Q", "4", "7", "10")
    col = (200, 30, 40) if red else (25, 25, 30)
    f = font(int(h * 0.36), True)
    t = f.render(rank, True, col)
    s.blit(t, t.get_rect(center=r.center))
    sm = font(int(h * 0.16), True).render(rank, True, col)
    s.blit(sm, (x + 5, y + 3))


def _table_game(self, app, st, dt, t):
    s = self.s
    ox = random.uniform(-1, 1) * 8 * self.shake
    oy = random.uniform(-1, 1) * 5 * self.shake
    for a in ("shake", "flash", "dice"):
        setattr(self, a, max(0.0, getattr(self, a) - dt * 1.6))
    s.fill((14, 16, 22))
    scene = pygame.Surface((W, SCENE_BOTTOM - HEADER))
    # طاولة خضرا
    sh = scene.get_height()
    for yy in range(sh):
        scene.fill(mixc((20, 70, 45), (10, 40, 28), abs(yy - sh / 2) / (sh / 2)), (0, yy, W, 1))
    center = (W // 2 + ox, sh // 2 + oy)
    if st["game"] == "farkle":
        self.draw_farkle(scene, st, app, t, center)
    elif st["game"] == "uno":
        self.draw_uno(scene, st, app, t, center)
    elif st["game"] == "domino":
        self.draw_domino(scene, st, app, t, center)
    else:
        self.draw_jackaroo(scene, st, app, t, center)
    s.blit(scene, (0, HEADER))
    # العنوان
    pygame.draw.rect(s, (24, 26, 34), (0, 0, W, HEADER))
    title = {"farkle": "فاركل", "uno": "أونو", "domino": "دومينو"}.get(
        st["game"], "جاكارو المعقدة" if st.get("complex") else "جاكارو")
    name = self.f_mid.render(ar(title), True, (255, 215, 140))
    s.blit(name, name.get_rect(topright=(W - 16, 8)))
    if st.get("phase") == "over":
        info = "خلصت الجولة" + (f"، الفائز: {st['winner']}" if st.get("winner") else "")
    else:
        info = ("بين الجولات…" if not st.get("turn") else
                ("دورك" if st.get("turn") == app.me else f"دور: {st.get('turn')}"))
    it = self.f.render(ar(info), True, (255, 255, 200))
    s.blit(it, it.get_rect(topright=(W - 16, 36)))
    if st["game"] == "farkle":
        sub = self.f.render(ar(f"الهدف {st['target']} نقطة"), True, (190, 200, 210))
    elif st["game"] == "uno":
        sub = self.f.render(ar(f"الهدف {st['target']}  •  الكومة {st['deck']}  •  الاتجاه {'←' if st['dir'] < 0 else '→'}"), True, (190, 200, 210))
    elif st["game"] == "domino":
        sub = self.f.render(ar(f"الحد {st['limit']}  •  الكومة {st['boneyard']}"), True, (190, 200, 210))
    else:
        sub = self.f.render(ar(f"الأوراق الباقية في الكومة: {st.get('deck', 0)}"), True, (190, 200, 210))
    s.blit(sub, (20, 20))
    # كروت اللاعبين
    pygame.draw.rect(s, (20, 22, 30), (0, SCENE_BOTTOM, W, CARDS_BOTTOM - SCENE_BOTTOM))
    players = st["players"]
    cw = min(260, (W - 20) // max(1, len(players)))
    for i, p in enumerate(players):
        x = W - 10 - (i + 1) * cw
        r = pygame.Rect(x + 4, SCENE_BOTTOM + 6, cw - 8, CARDS_BOTTOM - SCENE_BOTTOM - 12)
        pygame.draw.rect(s, (48, 44, 26) if p["name"] == st.get("turn") else (34, 36, 46), r, border_radius=10)
        if p["name"] == app.me:
            pygame.draw.rect(s, (230, 230, 240), r, 2, border_radius=10)
        if st["game"] in ("uno", "domino"):
            col = HUMAN_COLORS[i % len(HUMAN_COLORS)]
            nm = self.f.render(ar(p["name"]), True, (255, 255, 255) if not p.get("out") else (130, 130, 140))
            s.blit(nm, nm.get_rect(topright=(r.right - 10, r.y + 6)))
            sc = self.f_mid.render(str(p["score"]), True, col)
            s.blit(sc, (r.x + 10, r.y + 6))
            what = "أوراق" if st["game"] == "uno" else "قطع"
            l2 = self.f_small.render(ar(f"{what} {p['cards']}" + ("  •  طالع" if p.get("out") else "")), True, (190, 200, 210))
            s.blit(l2, l2.get_rect(topright=(r.right - 12, r.y + 40)))
            # ظهر الأوراق الصغيرة
            for k in range(min(p["cards"], 12)):
                pygame.draw.rect(s, (200, 40, 40) if st["game"] == "uno" else (240, 236, 225),
                                 (r.x + 10 + k * 7, r.y + 40, 10, 16), border_radius=2)
        elif st["game"] == "farkle":
            col = HUMAN_COLORS[i % len(HUMAN_COLORS)]
            nm = self.f.render(ar(p["name"]), True, (255, 255, 255))
            s.blit(nm, nm.get_rect(topright=(r.right - 10, r.y + 6)))
            sc = self.f_mid.render(str(p["score"]), True, col)
            s.blit(sc, (r.x + 10, r.y + 6))
            frac = min(1, p["score"] / st["target"])
            pygame.draw.rect(s, (60, 62, 74), (r.x + 10, r.bottom - 16, r.w - 20, 8), border_radius=4)
            pygame.draw.rect(s, col, (r.x + 10, r.bottom - 16, (r.w - 20) * frac, 8), border_radius=4)
        else:
            col = JCOL.get(p["color"], (200, 200, 200))
            circ(s, col, (r.right - 18, r.y + 20), 9)
            nm = self.f.render(ar(p["name"]), True, (255, 255, 255))
            s.blit(nm, nm.get_rect(topright=(r.right - 34, r.y + 8)))
            safe = sum(1 for m in p["marbles"] if m and m[0] == "s")
            home = sum(1 for m in p["marbles"] if m is None)
            l2 = self.f_small.render(ar(f"أمان {safe}  •  بيت {home}  •  أوراق {p['cards']}"), True, (190, 200, 210))
            s.blit(l2, l2.get_rect(topright=(r.right - 12, r.y + 40)))
    self.draw_bottom(s, app)
    if self.flash > 0:
        fl = pygame.Surface((W, H), pygame.SRCALPHA)
        fl.fill((200, 0, 0, int(80 * self.flash)))
        s.blit(fl, (0, 0))
    for who, col, n, up in getattr(self, "pending_burst", []):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            sp = random.uniform(60, 220)
            self.particles.append([W / 2, HEADER + 200, math.cos(a) * sp, -abs(math.sin(a)) * sp, col,
                                   random.uniform(0.4, 0.9), "p"])
    self.pending_burst = []
    keep = []
    for p in self.particles:
        p[0] += p[2] * dt
        p[1] += p[3] * dt
        p[3] += (30 if p[6] == "c" else 220) * dt
        p[5] -= dt
        if p[5] > 0 and p[1] < H:
            if p[6] == "c":
                pygame.draw.rect(s, p[4], (p[0], p[1], 6, 4))
            else:
                circ(s, p[4], (p[0], p[1]), 2 + p[5] * 3)
            keep.append(p)
    self.particles = keep


def _draw_farkle(self, s, st, app, t, center):
    cx, cy = center
    roll = st["roll"]
    n = len(roll)
    size = 74
    gap = 22
    if n:
        total = n * size + (n - 1) * gap
        for i, d in enumerate(roll):
            face = d if self.dice <= 0.05 else random.randint(1, 6)
            jitter = (random.uniform(-6, 6) * self.dice, random.uniform(-6, 6) * self.dice)
            draw_die(s, cx - total / 2 + size / 2 + i * (size + gap) + jitter[0], cy - 40 + jitter[1], size, face)
    else:
        msg = self.f_mid.render(ar("الزهر بالكاسة… ينتظر الرمية"), True, (210, 230, 210))
        s.blit(msg, msg.get_rect(center=(cx, cy - 40)))
    # المأخوذ
    kept = "، ".join(st["kept"]) if st["kept"] else ""
    if kept:
        k = self.f.render(ar("مأخوذ: " + kept), True, (255, 240, 190))
        s.blit(k, k.get_rect(center=(cx, cy + 40)))
    tp = self.f_big.render(ar(f"نقاط الدور {st['turn_pts']}"), True, (255, 255, 255))
    s.blit(tp, tp.get_rect(center=(cx, cy + 100)))
    left = self.f.render(ar(f"زهر باقي يترمى: {st['left']}"), True, (190, 210, 195))
    s.blit(left, left.get_rect(center=(cx, cy + 145)))


def _draw_jackaroo(self, s, st, app, t, center):
    cx, cy = center
    R = 150
    me = next((p for p in st["players"] if p["name"] == app.me), None)

    def cell_pos(c, rr=R):
        a = c / 76 * math.tau - math.pi / 2
        return cx + math.cos(a) * rr, cy + math.sin(a) * rr
    circ(s, (12, 50, 32), (cx, cy), R + 14)
    circ(s, (30, 90, 58), (cx, cy), R - 14)
    bases = {0: "أحمر", 19: "أزرق", 38: "أخضر", 57: "أصفر"}
    for c in range(76):
        x, y = cell_pos(c)
        if c in bases:
            circ(s, mixc(JCOL[bases[c]], (0, 0, 0), 0.35), (x, y), 11)
            pygame.draw.circle(s, JCOL[bases[c]], (int(x), int(y)), 11, 2)
        else:
            circ(s, (205, 190, 150), (x, y), 5)
        if c % 5 == 0 and c not in bases:
            n = self.f_small.render(str(c), True, (150, 190, 160))
            nx, ny = cell_pos(c, R + 22)
            s.blit(n, n.get_rect(center=(nx, ny)))
    # مناطق الأمان (من الخانة اللي قبل القاعدة لجوّا)
    for b, cname in bases.items():
        col = JCOL[cname]
        for k in range(1, 5):
            a = ((b - 1) % 76) / 76 * math.tau - math.pi / 2
            x, y = cx + math.cos(a) * (R - 22 * k), cy + math.sin(a) * (R - 22 * k)
            pygame.draw.circle(s, mixc(col, (255, 255, 255), 0.3), (int(x), int(y)), 9, 2)
    # الكرات
    for p in st["players"]:
        col = JCOL.get(p["color"], (200, 200, 200))
        base = {"أحمر": 0, "أزرق": 19, "أخضر": 38, "أصفر": 57}[p["color"]]
        homes = 0
        for m in p["marbles"]:
            if m is None:
                a = base / 76 * math.tau - math.pi / 2 + (homes - 1.5) * 0.09
                x, y = cx + math.cos(a) * (R + 34), cy + math.sin(a) * (R + 34)
                homes += 1
            elif m[0] == "t":
                x, y = cell_pos(m[1])
            else:
                a = ((base - 1) % 76) / 76 * math.tau - math.pi / 2
                x, y = cx + math.cos(a) * (R - 22 * m[1]), cy + math.sin(a) * (R - 22 * m[1])
            circ(s, (0, 0, 0), (x + 2, y + 2), 9)
            circ(s, col, (x, y), 9)
            circ(s, mixc(col, (255, 255, 255), 0.6), (x - 3, y - 3), 3)
        if p["name"] == st.get("turn"):
            a = base / 76 * math.tau - math.pi / 2
            x, y = cx + math.cos(a) * (R + 64), cy + math.sin(a) * (R + 64)
            circ(s, (255, 230, 60), (x, y + math.sin(t * 6) * 3), 6)
    # أوراقي (يمين)
    if me and me.get("hand"):
        hand = me["hand"]
        cw2, ch2 = 62, 88
        x0 = W - 30 - len(hand) * (cw2 + 8)
        lab = self.f.render(ar("أوراقك"), True, (255, 240, 190))
        s.blit(lab, lab.get_rect(topright=(W - 30, 24)))
        for i, rnk in enumerate(hand):
            draw_card(s, x0 + i * (cw2 + 8), 54, cw2, ch2, rnk, hi=st.get("turn") == app.me)
    # آخر ورقة (يسار)
    if st.get("last_card"):
        lab = self.f.render(ar("آخر حركة:"), True, (255, 240, 190))
        s.blit(lab, (24, 24))
        y = 52
        for part in self.wrap(st["last_card"], 300):
            ts = self.f_small.render(ar(part), True, (230, 235, 240))
            s.blit(ts, (24, y))
            y += 20


View.draw_table_game = _table_game
View.draw_farkle = _draw_farkle
View.draw_jackaroo = _draw_jackaroo


# ====================================================================== أونو والدومينو
UCOL = {"Y": (245, 200, 30), "R": (220, 45, 45), "G": (40, 165, 75), "B": (35, 110, 220), "W": (25, 25, 30)}
USYM = {"S": "⦸", "V": "⇄", "D2": "+2", "W": "W", "W4": "+4"}


def draw_uno_card(s, x, y, w, h, card, hi=False, chosen=None):
    col, val = card
    r = pygame.Rect(x, y, w, h)
    pygame.draw.rect(s, (255, 255, 255), r, border_radius=10)
    inner = r.inflate(-8, -8)
    pygame.draw.rect(s, UCOL[col], inner, border_radius=8)
    if col == "W":       # الجوكر: أربع ألوان
        for k, c in enumerate("RYGB"):
            q = pygame.Rect(0, 0, inner.w // 2 - 4, inner.h // 2 - 4)
            q.topleft = (inner.x + 3 + (k % 2) * inner.w // 2, inner.y + 3 + (k // 2) * inner.h // 2)
            pygame.draw.rect(s, UCOL[c] if not chosen or chosen == c else mixc(UCOL[c], (0, 0, 0), 0.6), q, border_radius=6)
    ell(s, (255, 255, 255), (inner.centerx - inner.w * 0.38, inner.centery - inner.h * 0.3, inner.w * 0.76, inner.h * 0.6))
    txt = USYM.get(val, val)
    f = font(int(h * (0.34 if len(txt) < 2 else 0.26)), True)
    t = f.render(txt, True, UCOL[col] if col != "W" else (20, 20, 20))
    s.blit(t, t.get_rect(center=inner.center))
    sm = font(int(h * 0.14), True).render(txt, True, (255, 255, 255))
    s.blit(sm, (inner.x + 3, inner.y + 2))
    if hi:
        pygame.draw.rect(s, (255, 230, 90), r, 3, border_radius=10)


def _draw_uno(self, s, st, app, t, center):
    cx, cy = center
    # الكومة
    for k in range(4):
        pygame.draw.rect(s, (255, 255, 255), (cx - 170 + k * 2, cy - 110 - k * 2, 96, 140), border_radius=10)
        pygame.draw.rect(s, (25, 25, 30), (cx - 166 + k * 2, cy - 106 - k * 2, 88, 132), border_radius=8)
    lab = font(22, True).render("UNO", True, (230, 40, 40))
    s.blit(lab, lab.get_rect(center=(cx - 120, cy - 45)))
    # الورقة اللي فوق
    top = tuple(st["top"])
    draw_uno_card(s, cx - 20, cy - 115, 110, 155, top, chosen=st["color"] if top[0] == "W" else None)
    if top[0] == "W":
        circ(s, UCOL[st["color"]], (cx + 125, cy - 40), 18)
        pygame.draw.circle(s, (255, 255, 255), (int(cx + 125), int(cy - 40)), 18, 2)
    # اتجاه اللعب
    arr = self.f_mid.render("↻" if st["dir"] > 0 else "↺", True, (230, 240, 230))
    s.blit(arr, arr.get_rect(center=(cx + 125, cy + 10)))
    # أوراقي: مرتبة بالألوان
    me = next((p for p in st["players"] if p["name"] == app.me), None)
    if me and me.get("hand"):
        hand = me["hand"]
        n = len(hand)
        cw, ch = 64, 92
        step = min(cw + 6, (W - 80) / max(1, n))
        x0 = W / 2 - (step * (n - 1) + cw) / 2
        my_turn = st.get("turn") == app.me
        for k, c in enumerate(hand):
            c = tuple(c)
            playable = c[0] == "W" or c[0] == st["color"] or (c[1] == top[1] and top[0] != "W")
            y = s.get_height() - ch - 12 - (10 if (my_turn and playable) else 0)
            draw_uno_card(s, x0 + k * step, y, cw, ch, c, hi=my_turn and playable)


def draw_tile(s, x, y, a, b, size=26, vertical=False, hi=False):
    """قطعة دومينو. size = طول المربع الواحد."""
    w, h = (size, size * 2) if vertical else (size * 2, size)
    r = pygame.Rect(0, 0, w, h)
    r.center = (x, y)
    pygame.draw.rect(s, (0, 0, 0), r.move(2, 3), border_radius=5)
    pygame.draw.rect(s, (246, 242, 230), r, border_radius=5)
    pygame.draw.rect(s, (255, 220, 90) if hi else (120, 110, 95), r, 2 if not hi else 3, border_radius=5)
    if vertical:
        pygame.draw.line(s, (120, 110, 95), (r.x + 4, r.centery), (r.right - 4, r.centery), 2)
        halves = ((r.centerx, r.y + size / 2, a), (r.centerx, r.bottom - size / 2, b))
    else:
        pygame.draw.line(s, (120, 110, 95), (r.centerx, r.y + 4), (r.centerx, r.bottom - 4), 2)
        halves = ((r.x + size / 2, r.centery, a), (r.right - size / 2, r.centery, b))
    pos = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
           5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)], 0: []}
    for hx, hy, v in halves:
        for px, py in pos[v]:
            circ(s, (25, 25, 30), (hx + px * size * 0.26, hy + py * size * 0.26), max(2, size * 0.09))


def _draw_domino(self, s, st, app, t, center):
    cx, cy = center
    chain = st["chain"]
    size = 24
    if chain:
        # السلسلة في سطرين لو طويلة، الدبل عمودي
        widths = [size if a == b else size * 2 for a, b in chain]
        gap = 4
        total = sum(widths) + gap * (len(chain) - 1)
        max_w = W - 120
        scale = min(1.0, max_w / total)
        sz = size * scale
        widths = [w * scale for w in widths]
        total = sum(widths) + gap * (len(chain) - 1)
        x = W / 2 - total / 2
        y = cy - 50
        for (a, b), wdt in zip(chain, widths):
            draw_tile(s, x + wdt / 2, y, a, b, sz, vertical=(a == b))
            x += wdt + gap
        l = self.f_small.render(ar(f"يسار {chain[0][0]}"), True, (230, 240, 220))
        r_ = self.f_small.render(ar(f"يمين {chain[-1][1]}"), True, (230, 240, 220))
        s.blit(l, l.get_rect(midtop=(W / 2 - total / 2 + 20, y + sz + 8)))
        s.blit(r_, r_.get_rect(midtop=(W / 2 + total / 2 - 20, y + sz + 8)))
    else:
        msg = self.f_mid.render(ar("الطاولة فاضية… ينتظر أكبر دبل"), True, (210, 230, 210))
        s.blit(msg, msg.get_rect(center=(cx, cy - 50)))
    # الكومة
    for k in range(min(st["boneyard"], 14)):
        pygame.draw.rect(s, (40, 40, 45), (30 + (k % 7) * 18, 30 + (k // 7) * 34, 15, 30), border_radius=3)
    me = next((p for p in st["players"] if p["name"] == app.me), None)
    if me and me.get("hand"):
        hand = me["hand"]
        my_turn = st.get("turn") == app.me
        ends = (chain[0][0], chain[-1][1]) if chain else None
        step = 70
        x0 = W / 2 - step * (len(hand) - 1) / 2
        for k, (a, b) in enumerate(hand):
            ok = my_turn and (ends is None or a in ends or b in ends)
            draw_tile(s, x0 + k * step, s.get_height() - 60 - (8 if ok else 0), a, b, 26, vertical=True, hi=ok)


View.draw_uno = _draw_uno
View.draw_domino = _draw_domino
