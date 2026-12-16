# -*- coding: utf-8 -*-
"""ساحة القتال: لعبة قتال بالصوت ثلاثي الأبعاد.
تسمع كل واحد من مكانه: يمين، يسار، قدام، ورا (الصوت اللي ورا يكون مكتوم شوي).
وضعين: الساحة (آخر واحد يبقى) والملاكمة (واحد ضد واحد، ٣ جولات)."""
import math
import random
import time

import numpy as np
import pygame

TAU = math.tau

WEAPONS = {
    # الاسم، الضرر، المدى، زاوية الضربة، وقت الانتظار، صوت الضربة بالهوا، صوت الإصابة
    "fists": {"ar": "إيدك", "dmg": 5, "range": 1.6, "cone": 50, "cd": 0.5, "swing": "f_whoosh", "hit": "f_punch"},
    "knife": {"ar": "سكين", "dmg": 15, "range": 1.7, "cone": 45, "cd": 0.55, "swing": "f_knife_swing", "hit": "f_knife_hit"},
    "bat": {"ar": "عصا", "dmg": 13, "range": 2.2, "cone": 60, "cd": 0.85, "swing": "f_bat_swing", "hit": "f_bat_hit"},
    "pistol": {"ar": "مسدس", "dmg": 14, "range": 28.0, "cone": 9, "cd": 0.55, "swing": "f_gun", "hit": "f_bullet_hit"},
}
KICK = {"dmg": 9, "range": 1.9, "cone": 45, "cd": 0.9}
HOOK = {"dmg": 9, "range": 1.5, "cone": 40, "cd": 1.0}
ITEMS = {"knife": "سكين", "bat": "عصا", "pistol": "مسدس", "ammo": "رصاص", "medkit": "إسعافات"}
CLOCK = ["قدامك", "الساعة وحدة", "الساعة ثنتين", "يمينك", "الساعة أربع", "الساعة خمس",
         "وراك", "الساعة سبع", "الساعة ثمان", "يسارك", "الساعة عشر", "الساعة إحدى عشر"]


def wrap(a):
    return (a + math.pi) % TAU - math.pi


def meters(d):
    d = int(round(d))
    if d <= 1:
        return "لاصق فيك"
    if d == 2:
        return "مترين"
    return f"{d} متر" if d > 10 else f"{d} أمتار"


class Fighter:
    def __init__(self, fid, name, x, y, ang, bot=None, fem=False):
        self.id, self.name, self.bot, self.fem = fid, name, bot, fem
        self.x, self.y, self.ang = x, y, ang
        self.hp = 100
        self.max_hp = 100
        self.alive = True
        self.weapon = "fists"
        self.has = {"fists"}
        self.ammo = 0
        self.medkits = 0
        self.cd = 0.0
        self.block = False
        self.stamina = 100.0
        self.step_t = 0.0
        self.breath_t = random.uniform(1, 4)
        self.dodge = 0.0
        self.kills = 0
        self.dealt = 0
        # تحكم
        self.move = 0      # +1 قدام، -1 ورا
        self.turn = 0      # +1 يمين، -1 يسار
        self.run = False
        # ذكاء البوت
        self.think = 0.0
        self.target = None
        self.react = 0.0


class ArenaSim:
    def __init__(self, mode, players, level="medium", seed=None):
        """players: [(name, bot_level_or_None, fem)]"""
        self.rng = random.Random(seed)
        self.mode = mode
        self.level = level
        self.W, self.H = (7.0, 7.0) if mode == "boxing" else (32.0, 32.0)
        self.fighters = []
        self.items = []
        self.events = []        # (kind, data)
        self.time = 0.0
        self.over = False
        self.winner = None
        self.round = 1
        self.round_time = 60.0 if mode == "boxing" else 0
        self.break_t = 0.0
        self.item_t = 8.0
        n = len(players)
        for i, (name, bot, fem) in enumerate(players):
            if mode == "boxing":
                x, y = (self.W / 2, 1.5) if i == 0 else (self.W / 2, self.H - 1.5)
                ang = 0.0 if i == 0 else math.pi      # وجه لوجه
            else:
                a = i / n * TAU
                x = self.W / 2 + math.sin(a) * self.W * 0.38
                y = self.H / 2 - math.cos(a) * self.H * 0.38
                ang = wrap(a + math.pi)               # يطالعون الوسط
            f = Fighter(i, name, x, y, ang, bot, fem)
            f.max_hp = 100 if mode == "boxing" else 150
            f.hp = f.max_hp
            self.fighters.append(f)
        if mode == "arena":
            for _ in range(5):
                self.spawn_item()

    # ------------------------------------------------------------ أدوات
    def emit(self, kind, **kw):
        self.events.append((kind, kw))

    def sfx(self, name, x, y, vol=1.0):
        self.emit("sfx", name=name, x=x, y=y, vol=vol)

    def spawn_item(self):
        kind = self.rng.choice(["knife", "bat", "pistol", "pistol", "ammo", "medkit", "medkit"])
        for _ in range(20):
            x, y = self.rng.uniform(3, self.W - 3), self.rng.uniform(3, self.H - 3)
            if all(math.hypot(x - f.x, y - f.y) > 4 for f in self.fighters if f.alive):
                break
        self.items.append({"kind": kind, "x": x, "y": y, "beacon": self.rng.uniform(0, 1.5)})

    def alive(self):
        return [f for f in self.fighters if f.alive]

    def rel(self, a, b):
        """زاوية b بالنسبة لوجه a، والمسافة."""
        dx, dy = b.x - a.x, b.y - a.y
        d = math.hypot(dx, dy)
        bearing = math.atan2(dx, -dy)       # ٠ = فوق (شمال)، وتزيد مع عقارب الساعة
        return wrap(bearing - a.ang), d

    def clock_of(self, rel):
        return CLOCK[int(round(rel / (TAU / 12))) % 12]

    # ------------------------------------------------------------ القتال
    def attack(self, f, kind="main"):
        if not f.alive or f.cd > 0 or self.over or self.break_t > 0:
            return
        if kind == "kick":
            w = dict(KICK, swing="f_whoosh", hit="f_kick")
        elif kind == "hook":
            w = dict(HOOK, swing="f_whoosh", hit="f_punch_heavy")
        else:
            w = WEAPONS[f.weapon]
            if f.weapon == "pistol":
                if f.ammo <= 0:
                    f.cd = 0.4
                    self.sfx("f_gun_empty", f.x, f.y)
                    if not f.bot:
                        self.emit("say", who=f.id, text="خلص الرصاص. دوري رصاص، أو بدّلي لإيدك بحرف كيو.")
                    return
                f.ammo -= 1
        f.cd = w["cd"]
        f.block = False
        self.sfx(w["swing"], f.x, f.y, 1.0 if f.weapon == "pistol" and kind == "main" else 0.8)
        # أقرب واحد داخل المدى والزاوية
        best, bd = None, 1e9
        for o in self.fighters:
            if o is f or not o.alive:
                continue
            r, d = self.rel(f, o)
            if d <= w["range"] and abs(math.degrees(r)) <= w["cone"] and d < bd:
                best, bd = o, d
        if not best:
            return
        if best.dodge > 0:
            self.emit("say", who=f.id, text=f"{best.name} تفادى الضربة!" if not best.fem else f"{best.name} تفادت الضربة!")
            return
        dmg = w["dmg"] * self.rng.uniform(0.85, 1.15)
        if self.mode == "boxing":
            dmg *= 0.4          # الملاكمة أطول: ضربات أخف
        if f.weapon == "pistol" and kind == "main":
            dmg *= max(0.5, 1 - bd / 60)
        blocked = best.block and abs(math.degrees(self.rel(best, f)[0])) < 70
        if blocked:
            dmg *= 0.5 if (f.weapon == "pistol" and kind == "main") else 0.25
            self.sfx("f_block", best.x, best.y)
        else:
            self.sfx(w["hit"], best.x, best.y)
        self.damage(best, dmg, f)
        # دفة لورا
        if kind in ("kick", "hook") or f.weapon == "bat":
            r = math.atan2(best.x - f.x, -(best.y - f.y))
            self.push(best, math.sin(r) * 0.9, -math.cos(r) * 0.9)

    def damage(self, o, dmg, by):
        o.hp -= dmg
        by.dealt += dmg
        if o.hp <= 0 and o.alive:
            o.hp = 0
            o.alive = False
            by.kills += 1
            self.sfx("f_die", o.x, o.y)
            self.sfx("f_fall", o.x, o.y, 0.9)
            if self.mode == "boxing":
                self.emit("text", text=f"ضربة قاضية! {by.name} {'طرحت' if by.fem else 'طرح'} {o.name}!", sfx="f_ko")
            else:
                self.emit("text", text=f"{by.name} قتل {o.name}." if not by.fem else f"{by.name} قتلت {o.name}.")
                # يطيح سلاحه
                if o.weapon != "fists":
                    self.items.append({"kind": o.weapon, "x": o.x, "y": o.y, "beacon": 0.5})
            self.check_end()
        else:
            if self.rng.random() < 0.7:
                self.sfx("f_hurt", o.x, o.y, 0.9)
            self.emit("hurt", who=o.id, hp=o.hp)

    def push(self, f, dx, dy):
        f.x = min(self.W - 0.4, max(0.4, f.x + dx))
        f.y = min(self.H - 0.4, max(0.4, f.y + dy))

    def check_end(self):
        al = self.alive()
        if len(al) <= 1:
            self.over = True
            self.winner = al[0] if al else None
            self.emit("over", winner=self.winner.name if self.winner else None)

    def use_medkit(self, f):
        if f.medkits <= 0:
            if not f.bot:
                self.emit("say", who=f.id, text="ما عندك إسعافات.")
            return
        if f.hp >= f.max_hp:
            if not f.bot:
                self.emit("say", who=f.id, text="صحتك كاملة.")
            return
        f.medkits -= 1
        f.hp = min(f.max_hp, f.hp + 50)
        self.sfx("f_heal", f.x, f.y)
        if not f.bot:
            self.emit("say", who=f.id, text=f"تعالجت. صحتك {int(f.hp)}.")

    def reload(self, f):
        pass   # الرصاص يتعبى أول ما تلقطه

    def switch(self, f):
        order = [w for w in ("fists", "knife", "bat", "pistol") if w in f.has]
        f.weapon = order[(order.index(f.weapon) + 1) % len(order)]
        self.sfx("f_equip" if f.weapon != "fists" else "f_pickup", f.x, f.y, 0.7)
        if not f.bot:
            extra = f"، معك {f.ammo} رصاصة" if f.weapon == "pistol" else ""
            self.emit("say", who=f.id, text="رجعت تقاتل بإيدك." if f.weapon == "fists"
                      else f"صار بإيدك {WEAPONS[f.weapon]['ar']}{extra}.")

    # ------------------------------------------------------------ الحركة
    def step(self, dt):
        if self.over:
            return
        self.time += dt
        if self.mode == "boxing":
            if self.break_t > 0:
                self.break_t -= dt
                if self.break_t <= 0:
                    self.round += 1
                    self.round_time = 60.0
                    for i, f in enumerate(self.fighters):
                        f.x, f.y = (self.W / 2, 1.5) if i == 0 else (self.W / 2, self.H - 1.5)
                        f.ang = 0.0 if i == 0 else math.pi
                        f.hp = min(f.max_hp, f.hp + 20)
                    self.emit("text", text=f"الجولة {self.round}! قاتل!", sfx="f_bell")
                return
            self.round_time -= dt
            if self.round_time <= 0:
                self.emit("text", text=f"خلصت الجولة {self.round}.", sfx="f_bell")
                if self.round >= 3:
                    a, b = self.fighters
                    w = a if a.dealt >= b.dealt else b
                    self.over = True
                    self.winner = w
                    self.emit("over", winner=w.name, decision=True)
                    return
                self.break_t = 6.0
                return
        else:
            self.item_t -= dt
            if self.item_t <= 0 and len(self.items) < 7:
                self.item_t = 10.0
                self.spawn_item()
        for f in self.fighters:
            if not f.alive:
                continue
            f.cd = max(0.0, f.cd - dt)
            f.dodge = max(0.0, f.dodge - dt)
            if f.bot:
                self.bot_ai(f, dt)
            turn_speed = 2.6
            f.ang = wrap(f.ang + f.turn * turn_speed * dt)
            speed = 0.0
            if f.move:
                running = f.run and f.stamina > 5 and f.move > 0
                speed = (5.0 if running else 2.6) * (1 if f.move > 0 else -0.6)
                if f.block:
                    speed *= 0.4
                if running:
                    f.stamina = max(0.0, f.stamina - 28 * dt)
            if not (f.move and f.run):
                f.stamina = min(100.0, f.stamina + 14 * dt)
            if speed:
                nx = f.x + math.sin(f.ang) * speed * dt
                ny = f.y - math.cos(f.ang) * speed * dt
                hit_wall = not (0.4 <= nx <= self.W - 0.4 and 0.4 <= ny <= self.H - 0.4)
                nx = min(self.W - 0.4, max(0.4, nx))
                ny = min(self.H - 0.4, max(0.4, ny))
                # ما يدخلون في بعض
                for o in self.fighters:
                    if o is not f and o.alive and math.hypot(nx - o.x, ny - o.y) < 0.7:
                        nx, ny = f.x, f.y
                if hit_wall and not f.bot:
                    if f.step_t <= 0:
                        self.sfx("f_bump", nx, ny, 0.8)
                        self.emit("say", who=f.id, text="جدار." if self.mode == "arena" else "الحبال.")
                        f.step_t = 0.6
                f.x, f.y = nx, ny
                f.step_t -= dt
                if f.step_t <= 0:
                    f.step_t = 0.32 if abs(speed) > 3 else 0.48
                    self.sfx("f_step", f.x, f.y, 0.9 if abs(speed) > 3 else 0.6)
            else:
                f.step_t = min(f.step_t, 0.1)
            # نفَس البوتات: عشان تعرفين مكانهم لو واقفين
            if f.bot:
                f.breath_t -= dt
                if f.breath_t <= 0:
                    f.breath_t = random.uniform(2.5, 4.5)
                    self.sfx("f_breath", f.x, f.y, 0.5)
            # يلقط الأغراض
            for it in list(self.items):
                if math.hypot(it["x"] - f.x, it["y"] - f.y) < 0.9:
                    self.pickup(f, it)
        # منارات الأغراض
        for it in self.items:
            it["beacon"] -= dt
            if it["beacon"] <= 0:
                it["beacon"] = 1.6
                self.sfx("f_beacon_med" if it["kind"] == "medkit" else "f_beacon", it["x"], it["y"], 0.45)

    def pickup(self, f, it):
        self.items.remove(it)
        k = it["kind"]
        if k == "medkit":
            f.medkits += 1
            self.sfx("f_pickup", f.x, f.y)
            msg = f"لقطت إسعافات. عندك {f.medkits}، استخدمها بحرف إتش."
        elif k == "ammo":
            f.ammo += 12
            self.sfx("f_reload", f.x, f.y)
            msg = f"لقطت رصاص. صار عندك {f.ammo}."
        else:
            f.has.add(k)
            if k == "pistol":
                f.ammo += 8
            f.weapon = k
            self.sfx("f_reload" if k == "pistol" else "f_equip", f.x, f.y)
            msg = f"لقطت {ITEMS[k]}، وصار بإيدك" + (f". معك {f.ammo} رصاصة." if k == "pistol" else ".")
        if not f.bot:
            self.emit("say", who=f.id, text=msg)

    # ------------------------------------------------------------ البوت
    def bot_ai(self, f, dt):
        lvl = f.bot
        react = {"easy": 1.2, "medium": 0.75, "hard": 0.45}[lvl]
        f.think -= dt
        enemies = [o for o in self.fighters if o is not f and o.alive]
        if not enemies:
            f.move = f.turn = 0
            return
        if f.think <= 0:
            f.think = 0.25
            f.target = min(enemies, key=lambda o: math.hypot(o.x - f.x, o.y - f.y))
            # يدور سلاح لو ما معه وقريب منه
            f.goal = None
            if self.mode == "arena" and f.weapon == "fists" and self.items:
                it = min(self.items, key=lambda i: math.hypot(i["x"] - f.x, i["y"] - f.y))
                if math.hypot(it["x"] - f.x, it["y"] - f.y) < 10 and it["kind"] != "medkit":
                    tdist = math.hypot(f.target.x - f.x, f.target.y - f.y)
                    if tdist > 5:
                        f.goal = it
            if f.hp < 40 and f.medkits:
                self.use_medkit(f)
            if f.weapon == "pistol" and f.ammo <= 0:
                f.weapon = "knife" if "knife" in f.has else ("bat" if "bat" in f.has else "fists")
            elif f.weapon == "fists" and len(f.has) > 1:
                best = max((w for w in f.has if w != "pistol" or f.ammo > 0), key=lambda w: WEAPONS[w]["dmg"])
                f.weapon = best
            # بلوك لو العدو قريب ويضرب
            t = f.target
            f.block = (lvl != "easy" and math.hypot(t.x - f.x, t.y - f.y) < 2.2 and t.cd > 0.2
                       and self.rng.random() < (0.35 if lvl == "medium" else 0.6))
        t = f.target
        gx, gy = (f.goal["x"], f.goal["y"]) if getattr(f, "goal", None) in self.items else (t.x, t.y)
        bearing = math.atan2(gx - f.x, -(gy - f.y))
        diff = wrap(bearing - f.ang)
        f.turn = 0 if abs(diff) < 0.08 else (1 if diff > 0 else -1)
        d = math.hypot(t.x - f.x, t.y - f.y)
        rng_need = WEAPONS[f.weapon]["range"] * (0.55 if f.weapon == "pistol" else 0.8)
        if getattr(f, "goal", None) in self.items:
            f.move = 1
            f.run = d < 8
        elif f.hp < 30 and d < 3 and self.rng.random() < 0.02:
            f.move = -1          # يتراجع لو تعبان
            f.run = False
        elif d > rng_need:
            f.move = 1 if abs(diff) < 1.2 else 0
            f.run = d > 6 and f.hp > 30
        else:
            f.move = 0
            # يتحرك جنب شوي عشان ما يوقف مثل الحجر
            if lvl != "easy" and self.rng.random() < 0.015:
                a = f.ang + self.rng.choice([-1, 1]) * math.pi / 2
                self.push(f, math.sin(a) * 0.6, -math.cos(a) * 0.6)
                if self.mode == "boxing":
                    f.dodge = 0.3
        # الضربة بعد وقت تفكير
        r, _ = self.rel(f, t)
        if d <= WEAPONS[f.weapon]["range"] and abs(math.degrees(r)) < WEAPONS[f.weapon]["cone"] * 0.8:
            f.react += dt
            if f.react >= react and f.cd <= 0:
                f.react = 0.0
                miss = {"easy": 0.45, "medium": 0.25, "hard": 0.1}[lvl]
                if f.weapon == "pistol" and self.rng.random() < miss:
                    f.ang = wrap(f.ang + self.rng.choice([-0.4, 0.4]))   # يطيش
                if self.mode == "boxing" and self.rng.random() < 0.3:
                    self.attack(f, "hook")
                elif self.mode == "arena" and f.weapon == "fists" and self.rng.random() < 0.25:
                    self.attack(f, "kick")
                else:
                    self.attack(f)
        else:
            f.react = max(0.0, f.react - dt)


# ====================================================================== الصوت ثلاثي الأبعاد
class Spatial:
    """يشغل الأصوات من مكانها بالنسبة لك. اللي وراك يطلع مكتوم شوي."""

    def __init__(self, sounds):
        self.sounds = sounds
        self.back = {}       # نسخة مكتومة من كل صوت
        for name, lst in sounds.snd.items():      # نجهزها من البداية عشان ما يعلق اللعب
            if name.startswith("f_"):
                for i, snd in enumerate(lst):
                    self.muffled(name, i, snd)

    def muffled(self, name, idx, snd):
        key = (name, idx)
        if key not in self.back:
            try:
                a = pygame.sndarray.array(snd).astype(np.float32)
                # نشيل الحدة فوق ٢٫٥ كيلو تدريجياً — الأذن تحس إن الصوت ورا
                F = np.fft.rfft(a, axis=0)
                f = np.fft.rfftfreq(len(a), 1 / 44100)
                g = 1 / (1 + (f / 2500.0) ** 2)
                out = np.fft.irfft(F * (g[:, None] if a.ndim > 1 else g), n=len(a), axis=0)
                self.back[key] = pygame.sndarray.make_sound(np.clip(out * 1.2, -32768, 32767).astype(np.int16))
            except Exception:
                self.back[key] = snd
        return self.back[key]

    def play(self, name, rel, dist, vol=1.0):
        lst = self.sounds.snd.get(name)
        if not lst:
            return
        idx = random.randrange(len(lst))
        snd = lst[idx]
        front = math.cos(rel)
        if front < -0.3:
            snd = self.muffled(name, idx, snd)
        v = vol * self.sounds.volume * (1.0 / (1.0 + 0.09 * dist ** 1.25))
        if front < -0.3:
            v *= 0.8
        pan = math.sin(rel)
        # قانون القدرة المتساوية: الصوت ما يضعف في النص
        l = v * math.cos((pan + 1) * math.pi / 4) * 1.35
        r = v * math.sin((pan + 1) * math.pi / 4) * 1.35
        ch = snd.play()
        if ch:
            ch.set_volume(min(1.0, l), min(1.0, r))


# ====================================================================== المشهد (التحكم والرسم)
HELP_ARENA = ("ساحة القتال. آخر واحد يبقى عايش يفوز. الأسهم: فوق تمشي قدام، تحت ترجع، يمين ويسار تلف. "
              "شفت مع السهم يركض، والركض يتعب. المسافة تضرب، كيه رفسة، بي تدافع وأنت ماسكه. "
              "تاب يوجهك على أقرب عدو. إكس يقول لك وين الأعداء، زد وين أقرب غرض، سي صحتك وسلاحك. "
              "كيو يبدل السلاح، إتش تتعالج. الأصوات: اللي يمين تسمعه يمين، واللي وراك يطلع مكتوم. "
              "الأغراض تطلع صوت تنبيه كل شوي، روح لها تلقطها: سكين، عصا، مسدس، رصاص، إسعافات. إسكيب يوقف اللعبة.")
HELP_BOX = ("الملاكمة. واحد ضد واحد، ثلاث جولات كل وحدة دقيقة. تفوز بالضربة القاضية، "
            "أو باللي ضرب أكثر لو خلصت الجولات. المسافة لكمة سريعة، كيه لكمة قوية بطيئة، بي دفاع وأنت ماسكه. "
            "شفت مع يمين أو يسار تتفادى. فوق وتحت تتقدم وترجع، ويمين ويسار تلف. تاب يوجهك على خصمك. "
            "سي صحتك وصحة خصمك والوقت.")


class ArenaScene:
    def __init__(self, app, mode, bots, level):
        self.app = app
        self.mode = mode
        self.level = level
        import server
        picked = server.pick_bot_names(bots, [app.me])
        names = [n for n, _ in picked]
        players = [(app.me, None, False)] + [(n, level, fem) for n, fem in picked]
        self.sim = ArenaSim(mode, players, level)
        self.me = self.sim.fighters[0]
        self.audio = Spatial(app.sounds)
        self.keys = set()
        self.heart_t = 0.0
        self.over_said = False
        self.flash = 0.0
        self.hits = []      # للرسم
        app.sounds.ambience("f_crowd" if mode == "boxing" else "f_wind", 0.35)
        if mode == "boxing":
            app.say(f"الملاكمة ضد {names[0]}. هو قدامك. الجولة الأولى!", interrupt=True)
            app.sounds.play("f_bell")
        else:
            app.say(f"ساحة القتال. معك {len(names)} {'بوت' if len(names) == 1 else 'بوتات'}. "
                    "اسمع خطواتهم ونفَسهم. إف وَن للمساعدة.", interrupt=True)

    # ------------------------------------------------ كيبورد
    def keydown(self, ev):
        k = ev.key
        s, me = self.sim, self.me
        self.keys.add(k)
        if k == pygame.K_ESCAPE:
            return self.pause()
        if k == pygame.K_F1:
            return self.app.say(HELP_BOX if self.mode == "boxing" else HELP_ARENA, interrupt=True)
        if self.sim.over:
            if k in (pygame.K_RETURN, pygame.K_SPACE):
                self.end()
            return
        if not me.alive:
            return
        shift = pygame.key.get_mods() & pygame.KMOD_SHIFT
        if self.mode == "boxing" and shift and k in (pygame.K_LEFT, pygame.K_RIGHT):
            # تفادي: خطوة جانبية سريعة
            side = 1 if k == pygame.K_RIGHT else -1
            a = me.ang + side * math.pi / 2
            s.push(me, math.sin(a) * 0.9, -math.cos(a) * 0.9)
            me.dodge = 0.35
            self.app.sounds.play("f_whoosh", 0.6)
            return
        if k == pygame.K_SPACE:
            s.attack(me)
        elif k == pygame.K_k:
            s.attack(me, "hook" if self.mode == "boxing" else "kick")
        elif k == pygame.K_b:
            me.block = True
        elif k == pygame.K_TAB:
            self.lock_on()
        elif k == pygame.K_q and self.mode == "arena":
            s.switch(me)
        elif k == pygame.K_h and self.mode == "arena":
            s.use_medkit(me)
        elif k == pygame.K_x:
            self.scan()
        elif k == pygame.K_z and self.mode == "arena":
            self.nearest_item()
        elif k == pygame.K_c:
            self.status()
        elif k == pygame.K_PAGEUP:
            self.app.sounds.volume = min(1.0, self.app.sounds.volume + 0.1)
            self.app.say(f"الصوت {int(self.app.sounds.volume * 100)}", interrupt=True)
        elif k == pygame.K_PAGEDOWN:
            self.app.sounds.volume = max(0.1, self.app.sounds.volume - 0.1)
            self.app.say(f"الصوت {int(self.app.sounds.volume * 100)}", interrupt=True)
        elif k == pygame.K_m:
            self.app.key(ev)

    def keyup(self, ev):
        self.keys.discard(ev.key)
        if ev.key == pygame.K_b:
            self.me.block = False

    def apply_keys(self):
        me = self.me
        pressed = pygame.key.get_pressed()
        shift = pygame.key.get_mods() & pygame.KMOD_SHIFT
        me.move = (1 if pressed[pygame.K_UP] else 0) - (1 if pressed[pygame.K_DOWN] else 0)
        turning = 0 if (self.mode == "boxing" and shift) else \
            (1 if pressed[pygame.K_RIGHT] else 0) - (1 if pressed[pygame.K_LEFT] else 0)
        me.turn = turning
        me.run = bool(shift)

    def lock_on(self):
        s, me = self.sim, self.me
        en = [o for o in s.alive() if o is not me]
        if not en:
            return
        t = min(en, key=lambda o: math.hypot(o.x - me.x, o.y - me.y))
        me.ang = math.atan2(t.x - me.x, -(t.y - me.y))
        d = math.hypot(t.x - me.x, t.y - me.y)
        self.app.sounds.play("f_lock", 0.8)
        self.app.say(f"{t.name} قدامك، {meters(d)}.", interrupt=True)

    def scan(self):
        s, me = self.sim, self.me
        en = sorted([o for o in s.alive() if o is not me], key=lambda o: math.hypot(o.x - me.x, o.y - me.y))
        if not en:
            return self.app.say("ما فيه أحد.", interrupt=True)
        parts = []
        for o in en[:3]:
            r, d = s.rel(me, o)
            parts.append(f"{o.name} {s.clock_of(r)}، {meters(d)}")
        more = f". وفيه {len(en) - 3} ثانيين" if len(en) > 3 else ""
        self.app.say("، ".join(parts) + more, interrupt=True)

    def nearest_item(self):
        s, me = self.sim, self.me
        if not s.items:
            return self.app.say("ما فيه أغراض الحين.", interrupt=True)
        it = min(s.items, key=lambda i: math.hypot(i["x"] - me.x, i["y"] - me.y))
        dummy = Fighter(-1, "", it["x"], it["y"], 0)
        r, d = s.rel(me, dummy)
        self.app.say(f"{ITEMS[it['kind']]} {s.clock_of(r)}، {meters(d)}.", interrupt=True)

    def status(self):
        s, me = self.sim, self.me
        if self.mode == "boxing":
            o = s.fighters[1]
            t = max(0, int(s.round_time))
            self.app.say(f"صحتك {int(me.hp)}، و{o.name} {int(o.hp)}. الجولة {s.round}، باقي {t} ثانية.",
                         interrupt=True)
        else:
            w = WEAPONS[me.weapon]["ar"]
            ammo = f"، {me.ammo} رصاصة" if me.weapon == "pistol" else ""
            left = len(s.alive()) - 1
            self.app.say(f"صحتك {int(me.hp)}. بإيدك {w}{ammo}. إسعافات {me.medkits}. "
                         f"باقي {left} أعداء. قتلت {me.kills}.", interrupt=True)

    def pause(self):
        self.paused = True
        self.app.open_menu("وقفت اللعبة", [("كمّل", self.resume), ("اطلع من اللعبة", self.end),
                                          ("المساعدة", lambda: self.app.say(HELP_BOX if self.mode == "boxing" else HELP_ARENA, interrupt=True))])

    def resume(self):
        self.app.close_menu()
        self.paused = False

    def end(self):
        self.app.sounds.ambience(None)
        self.app.scene = None
        self.app.reset_menus()
        self.app.main_menu()

    # ------------------------------------------------ التحديث
    def update(self, dt):
        if getattr(self, "paused", False) or self.app.menus:
            for f in self.sim.fighters:
                if not f.bot:
                    f.move = f.turn = 0
            return
        dt = min(dt, 0.05)
        self.apply_keys()
        old_ang = self.me.ang
        self.sim.step(dt)
        me = self.me
        # تكة خفيفة كل ما تلف ٤٥ درجة، عشان تحس بالاتجاه
        if me.turn and int((old_ang + 10 * TAU) // (TAU / 8)) != int((me.ang + 10 * TAU) // (TAU / 8)):
            self.app.sounds.play("tick", 0.35)
        for kind, kw in self.sim.events:
            if kind == "sfx":
                dummy = Fighter(-1, "", kw["x"], kw["y"], 0)
                r, d = self.sim.rel(me, dummy)
                self.audio.play(kw["name"], r, d, kw.get("vol", 1.0))
                if kw["name"] in ("f_punch", "f_kick", "f_punch_heavy", "f_knife_hit", "f_bat_hit", "f_bullet_hit"):
                    self.hits.append([kw["x"], kw["y"], 0.3])
            elif kind == "say":
                if kw["who"] == me.id:
                    self.app.say(kw["text"], interrupt=True)
            elif kind == "text":
                self.app.say(kw["text"])
                if kw.get("sfx"):
                    self.app.sounds.play(kw["sfx"])
            elif kind == "hurt":
                if kw["who"] == me.id:
                    self.flash = 0.5
                    if kw["hp"] < 30:
                        self.app.say(f"صحتك {int(kw['hp'])}!", interrupt=True)
            elif kind == "over":
                self.finish(kw)
        self.sim.events.clear()
        # دقات القلب لو صحتك قليلة
        if me.alive and me.hp < 35 and not self.sim.over:
            self.heart_t -= dt
            if self.heart_t <= 0:
                self.heart_t = 0.9
                self.app.sounds.play("heartbeat", 0.7)
        if not me.alive and not self.sim.over and not getattr(self, "dead_said", False):
            self.dead_said = True
            self.app.say("انقتلت! تقدر تكمل تسمع، أو إسكيب تطلع.", interrupt=True)
            self.app.sounds.play("lose")
        self.flash = max(0.0, self.flash - dt)
        for h in self.hits:
            h[2] -= dt
        self.hits = [h for h in self.hits if h[2] > 0]

    def finish(self, kw):
        if self.over_said:
            return
        self.over_said = True
        win = kw.get("winner")
        mine = win == self.app.me
        if self.mode == "boxing" and kw.get("decision"):
            txt = f"خلصت الجولات الثلاث. الحكام قرروا: {win} الفائز!"
        elif win:
            wf = next((f for f in self.sim.fighters if f.name == win), None)
            txt = ("أنت آخر واحد باقي! فزت!" if mine else
                   f"{win} آخر واحد {'باقية، وهي الفائزة' if wf and wf.fem else 'باقي، وهو الفائز'}!")
        else:
            txt = "ما بقى أحد."
        self.app.say(txt + " اضغط إنتر عشان ترجع.", interrupt=True)
        self.app.delayed.append((time.time() + 0.8, "win" if mine else "lose", 1.0))

    # ------------------------------------------------ الرسم
    def draw(self, screen, view):
        from bear_view import W, H, HEADER, CARDS_BOTTOM, font, ar, circ, mixc, HUMAN_COLORS
        s = self.sim
        me = self.me
        screen.fill((14, 16, 22))
        area = pygame.Rect(0, HEADER, W, CARDS_BOTTOM - HEADER)
        screen.fill((20, 24, 20) if self.mode == "arena" else (34, 20, 20), area)
        scale = min(70.0, (area.h - 50) / s.H) if self.mode == "boxing" else 56.0
        # الكاميرا تتبعك
        cx = min(max(me.x, area.w / scale / 2 - 1), s.W - area.w / scale / 2 + 1) if s.W * scale > area.w else s.W / 2
        cy = min(max(me.y, area.h / scale / 2 - 1), s.H - area.h / scale / 2 + 1) if s.H * scale > area.h else s.H / 2

        def P(x, y):
            return area.centerx + (x - cx) * scale, area.centery + (y - cy) * scale
        clip = screen.get_clip()
        screen.set_clip(area)
        x0, y0 = P(0, 0)
        floor = pygame.Rect(x0, y0, s.W * scale, s.H * scale)
        if self.mode == "boxing":
            pygame.draw.rect(screen, (36, 84, 150), floor)
            for k in range(3):
                pygame.draw.rect(screen, (235, 235, 235), floor.inflate(16 + k * 12, 16 + k * 12), 3)
            for cxn, cyn in ((0, 0), (s.W, 0), (0, s.H), (s.W, s.H)):
                circ(screen, (200, 40, 40), P(cxn, cyn), 12)
        else:
            pygame.draw.rect(screen, (82, 74, 56), floor)
            for g in range(0, int(s.W) + 1, 2):
                pygame.draw.line(screen, (92, 84, 64), P(g, 0), P(g, s.H))
                pygame.draw.line(screen, (92, 84, 64), P(0, g), P(s.W, g))
            pygame.draw.rect(screen, (150, 140, 110), floor, 8)
        f_small = font(15)
        for it in s.items:
            x, y = P(it["x"], it["y"])
            col = {"medkit": (230, 60, 60), "ammo": (220, 190, 60), "pistol": (50, 50, 60),
                   "knife": (200, 200, 215), "bat": (150, 100, 50)}[it["kind"]]
            pulse = 3 * math.sin(time.time() * 5)
            pygame.draw.rect(screen, col, (x - 11 - pulse / 2, y - 11 - pulse / 2, 22 + pulse, 22 + pulse), border_radius=5)
            if it["kind"] == "medkit":
                pygame.draw.line(screen, (255, 255, 255), (x - 6, y), (x + 6, y), 3)
                pygame.draw.line(screen, (255, 255, 255), (x, y - 6), (x, y + 6), 3)
            lab = f_small.render(ar(ITEMS[it["kind"]]), True, (255, 245, 210))
            screen.blit(lab, lab.get_rect(midtop=(x, y + 14)))
        for i, f in enumerate(s.fighters):
            x, y = P(f.x, f.y)
            col = (80, 165, 255) if f is me else HUMAN_COLORS[(i + 1) % len(HUMAN_COLORS)]
            if self.mode == "boxing" and f is not me:
                col = (230, 70, 70)
            r = 0.36 * scale
            if not f.alive:
                circ(screen, (70, 60, 55), (x, y), r)
                pygame.draw.line(screen, (30, 20, 20), (x - 9, y - 9), (x + 9, y + 9), 4)
                pygame.draw.line(screen, (30, 20, 20), (x - 9, y + 9), (x + 9, y - 9), 4)
                continue
            fx, fy = math.sin(f.ang), -math.cos(f.ang)
            circ(screen, (0, 0, 0), (x + 3, y + 4), r)
            # الكتوف والجسم
            circ(screen, mixc(col, (0, 0, 0), 0.25), (x, y), r)
            circ(screen, col, (x, y), r * 0.8)
            # القبضات: وحدة تمتد لما يضرب
            punching = f.cd > 0.25
            for side in (-1, 1):
                a = f.ang + side * 0.55
                reach = r * (1.9 if punching and side == (1 if int(s.time * 4) % 2 else -1) else 1.15)
                hx, hy = x + math.sin(a) * reach, y - math.cos(a) * reach
                glove = (200, 30, 30) if self.mode == "boxing" else mixc(col, (255, 220, 190), 0.6)
                circ(screen, glove, (hx, hy), r * 0.32)
            if f.weapon != "fists":
                wx, wy = x + fx * r * 1.3 + fy * r * 0.6, y + fy * r * 1.3 - fx * r * 0.6
                wc = {"knife": (220, 220, 230), "bat": (150, 100, 50), "pistol": (40, 40, 45)}[f.weapon]
                pygame.draw.line(screen, wc, (wx, wy), (wx + fx * r * 0.9, wy + fy * r * 0.9), 6)
            # الراس
            circ(screen, mixc(col, (255, 225, 200), 0.55), (x + fx * r * 0.15, y + fy * r * 0.15), r * 0.45)
            if f.block:
                pygame.draw.arc(screen, (210, 230, 255), (x - r * 1.6, y - r * 1.6, r * 3.2, r * 3.2),
                                math.pi / 2 - f.ang - 0.9, math.pi / 2 - f.ang + 0.9, 4)
            nm = f_small.render(ar("أنت" if f is me else f.name), True, (255, 255, 255))
            screen.blit(nm, nm.get_rect(midbottom=(x, y - r - 12)))
            pygame.draw.rect(screen, (60, 10, 10), (x - 24, y - r - 9, 48, 5))
            pygame.draw.rect(screen, (60, 220, 80) if f.hp > f.max_hp * 0.3 else (230, 60, 40),
                             (x - 24, y - r - 9, 48 * f.hp / f.max_hp, 5))
        for hx, hy, t in self.hits:
            x, y = P(hx, hy)
            for k in range(8):
                a = k * TAU / 8
                ln = 26 * (1 - t / 0.3)
                pygame.draw.line(screen, (255, 230, 120), (x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln), 3)
        screen.set_clip(clip)
        # خريطة صغيرة
        if self.mode == "arena":
            mm = pygame.Rect(16, HEADER + 12, 150, 150)
            pygame.draw.rect(screen, (10, 12, 10), mm)
            pygame.draw.rect(screen, (150, 140, 110), mm, 2)
            for it in s.items:
                pygame.draw.rect(screen, (230, 200, 80), (mm.x + it["x"] / s.W * mm.w - 2, mm.y + it["y"] / s.H * mm.h - 2, 4, 4))
            for f in s.fighters:
                if f.alive:
                    circ(screen, (80, 165, 255) if f is me else (240, 90, 90), (mm.x + f.x / s.W * mm.w, mm.y + f.y / s.H * mm.h), 4)
        # العنوان
        pygame.draw.rect(screen, (24, 26, 34), (0, 0, W, HEADER))
        t = font(22, True).render(ar("الملاكمة" if self.mode == "boxing" else "ساحة القتال"), True, (255, 215, 140))
        screen.blit(t, t.get_rect(topright=(W - 16, 8)))
        me = self.me
        if self.mode == "boxing":
            info = f"الجولة {s.round}  •  باقي {max(0, int(s.round_time))} ثانية"
        else:
            info = f"باقي {len(s.alive())}  •  بإيدك {WEAPONS[me.weapon]['ar']}" + (f" ({me.ammo})" if me.weapon == "pistol" else "") + f"  •  إسعافات {me.medkits}"
        it2 = font(18).render(ar(info), True, (255, 255, 200))
        screen.blit(it2, it2.get_rect(topright=(W - 16, 36)))
        # صحتي والتعب
        pygame.draw.rect(screen, (60, 10, 10), (20, 14, 260, 14), border_radius=6)
        pygame.draw.rect(screen, (60, 220, 80) if me.hp > 35 else (230, 60, 40), (20, 14, 260 * me.hp / me.max_hp, 14), border_radius=6)
        pygame.draw.rect(screen, (30, 30, 60), (20, 36, 260, 8), border_radius=4)
        pygame.draw.rect(screen, (90, 150, 255), (20, 36, 260 * me.stamina / 100, 8), border_radius=4)
        if self.flash > 0:
            fl = pygame.Surface((W, H), pygame.SRCALPHA)
            fl.fill((220, 0, 0, int(120 * self.flash)))
            screen.blit(fl, (0, 0))
        view.draw_bottom(screen, self.app)


