"""
اندفاع الدب — السيرفر وقلب اللعبة.

هذا الملف فيه شيئين:
  1) BearGame: قوانين اللعبة كاملة (تستخدمه اللعبة نفسها للعب مع البوتات بدون نت).
  2) السيرفر: يجمع الأصحاب، الدعوات، الطاولات، ويمرر صوت المايك.

تشغيل السيرفر على جهازك للتجربة:   py -3.13 server.py
على Render: أمر التشغيل  python server.py  (يقرأ المنفذ من PORT تلقائياً)
"""
import asyncio
import json
import os
import games
import random
import time

# ============================================================== إعدادات القوانين
START_POS = 30
MIN_FINISH, MAX_FINISH, DEFAULT_FINISH = 150, 1000, 300
BOX_EVERY = 10
ATTACK_RANGE = 6
ITEM_RANGE = 12
PUSH_STEPS = 4
LAST_PUSH_STEPS = 5
BEAR_BASE_HP, BEAR_HP_STEP = 12, 6
ENERGY_MAX = 3
ENERGY_GAIN_CHANCE = 0.7   # لما يطلع للدب ٣، كم احتمال تزيد طاقته
ENERGY_TIRE_CHANCE = 0.25  # لما يطلع للدب ١، كم احتمال يتعب وتنقص طاقته
KNOCKBACK = 3              # الضربة ترجّع الدب كم مربع
KILL_REWARD = {"stones": 2, "honey": 1}
POISON_TURNS, POISON_DMG = 3, 2
HUMAN_TURN_SECONDS = 60
LAST_PUSH_SECONDS = 20
PACE = 2.2          # ثواني بين حركات البوتات والدب، عشان تلحقون تسمعون
START_ITEMS = {"stones": 2, "poison": 0, "honey": 1}

ITEM_NAMES = {"stones": "حجر", "poison": "سم", "honey": "عسل"}


def plural_squares(n):
    if n == 1:
        return "مربع واحد"
    if n == 2:
        return "مربعين"
    if 3 <= n <= 10:
        return f"{n} مربعات"
    return f"{n} مربع"


# أسماء البوتات (اقتراح صاحبة اللعبة). True = مؤنث، عشان الكلام يطلع صح
BOT_NAMES = [("سلوم البطريق", False), ("طفاشوه", False), ("غلوميه", False), ("عمو حرامي", False),
             ("البطة السعيدة", True), ("أبو كرش", False), ("الوردة الضائعة", True),
             ("البقرة الضاحكة", True), ("الهوشة السعيدة", True), ("الجوعان", False),
             ("خطر", False), ("مانع", False), ("دواس", False), ("زينبوه", True)]


def pick_bot_names(n, taken=()):
    """أسماء عشوائية للبوتات بدون تكرار، وما تطابق اسم لاعب."""
    pool = [b for b in BOT_NAMES if b[0] not in taken]
    random.shuffle(pool)
    out = pool[:n]
    while len(out) < n:   # احتياط لو صاروا أكثر من الأسماء
        out.append((f"{BOT_NAMES[len(out) % len(BOT_NAMES)][0]} {len(out) + 1}", False))
    return out


def g(p, m, f):
    """كلمة مذكر أو مؤنث على حسب اللاعب."""
    return f if p.get("fem") else m


class BearGame:
    """قوانين اللعبة. ما تعرف شي عن النت: ترسل رسائل عن طريق emit."""

    def __init__(self, players, finish=DEFAULT_FINISH, emit=None, timed=True, seed=None):
        # players: [{"name": str, "bot": None | "easy" | "medium" | "hard"}]
        self.rng = random.Random(seed)
        self.emit = emit or (lambda to, msg: None)  # to=None يعني للكل
        self.timed = timed
        self.finish = max(MIN_FINISH, min(MAX_FINISH, int(finish)))
        self.players = []
        for p in players:
            d = {"name": p["name"], "bot": p.get("bot"), "fem": bool(p.get("fem")),
                 "pos": START_POS, "alive": True, "won": False}
            d.update(START_ITEMS)
            self.players.append(d)
        self.bear = None
        self.bear_no = 0
        self.spawn_bear(0, announce=False)
        self.boxes = set(range(START_POS + BOX_EVERY, self.finish, BOX_EVERY))
        self.turn = 0
        self.item_used = False
        self.phase = "turn"
        self.next_time = time.time() + PACE
        self.deadline = None
        self.pending_push = []  # ناس أكلهم الدب وباقي لهم دفعة أخيرة
        self.winner = None
        self.round = 1
        self.say(f"بدأ السباق! خط النهاية عند المربع {self.finish}. كلكم عند المربع {START_POS}، والدب وراكم عند الصفر.",
                 sfx=["bear_roar"])
        self.begin_turn()

    # ------------------------------------------------------------------ أدوات
    def say(self, text, sfx=None, to=None):
        self.emit(to, {"t": "ev", "text": text, "sfx": sfx or []})
        self.emit(None, {"t": "state", "state": self.state()})

    def player(self, name):
        return next((p for p in self.players if p["name"] == name), None)

    def alive(self):
        return [p for p in self.players if p["alive"]]

    def current(self):
        return self.players[self.turn] if self.phase == "turn" else None

    def dist(self, p):
        return p["pos"] - self.bear["pos"]

    def spawn_bear(self, at, announce=True):
        self.bear_no += 1
        hp = BEAR_BASE_HP + BEAR_HP_STEP * (self.bear_no - 1)
        self.bear = {"no": self.bear_no, "pos": max(0, at), "hp": hp, "max_hp": hp,
                     "energy": min(ENERGY_MAX, self.bear_no), "poison": 0, "honey": False}
        if announce:
            self.say(f"زمجرة من بعيد… دب جديد! الدب رقم {self.bear_no} طلع عند المربع {self.bear['pos']}. "
                     f"صحته {hp}، وأقوى من اللي قبله.", sfx=["bear_roar"])

    def state(self):
        return {"finish": self.finish, "phase": self.phase, "round": self.round,
                "turn": self.players[self.turn]["name"] if self.phase in ("turn",) else None,
                "bear": dict(self.bear), "winner": self.winner,
                "players": [{k: p[k] for k in ("name", "bot", "fem", "pos", "alive", "stones", "poison", "honey")}
                            for p in self.players],
                "boxes": sorted(self.boxes),
                "chooser": self.pending_push[0] if self.phase == "last_push" and self.pending_push else None}

    # ------------------------------------------------------------------ الأدوار
    def begin_turn(self):
        if self.phase == "over":
            return
        p = self.players[self.turn]
        self.item_used = False
        self.next_time = time.time() + (PACE if p["bot"] else 0.3)
        self.deadline = time.time() + HUMAN_TURN_SECONDS if (self.timed and not p["bot"]) else None
        if not p["bot"]:
            self.emit(p["name"], {"t": "your_turn", "options": self.options(p),
                                  "seconds": HUMAN_TURN_SECONDS if self.timed else 0})
            self.emit(None, {"t": "turn_of", "name": p["name"]})

    def options(self, p):
        d = self.dist(p)
        opts = [("roll", "ارمِ النرد")]
        if p["stones"] > 0:
            opts.append(("stone", f"اسحب حجر، يقفزك من ٤ لين ٦. عندك {p['stones']}"))
        if 0 < d <= ATTACK_RANGE:
            opts.append(("attack", f"ارجع واضرب الدب من الخلف. صحته {self.bear['hp']}"))
        if not self.item_used:
            if p["poison"] > 0 and d <= ITEM_RANGE and not self.bear["poison"]:
                opts.append(("poison", f"سمّم الدب، وبعدها تكمل دورك. عندك {p['poison']}"))
            if p["honey"] > 0 and d <= ITEM_RANGE and not self.bear["honey"]:
                opts.append(("honey", f"ارمِ العسل للدب عشان يوقف ياكله، وبعدها تكمل دورك. عندك {p['honey']}"))
        for o in self.alive():
            if o is not p:
                opts.append((f"push:{o['name']}",
                             f"ادفع {o['name']} لقدّام. الدب {g(o, 'وراه', 'وراها')} بـ {plural_squares(max(0, self.dist(o)))}"))
        return [{"id": i, "label": l} for i, l in opts]

    def end_turn(self):
        if self.phase == "over":
            return
        self.deadline = None
        # اللاعب اللي بعده (الأحياء بس)، ولو خلصوا: دور الدب
        n = len(self.players)
        i = self.turn + 1
        while i < n and not self.players[i]["alive"]:
            i += 1
        if i >= n:
            self.phase = "bear"
            self.next_time = time.time() + PACE
            self.emit(None, {"t": "turn_of", "name": None})
        else:
            self.turn = i
            self.begin_turn()

    def first_alive_index(self):
        for i, p in enumerate(self.players):
            if p["alive"]:
                return i
        return None

    # ------------------------------------------------------------------ الحركة
    def move(self, p, steps, why=""):
        p["pos"] += steps
        txt = f"{p['name']} {why} {g(p, 'وصار', 'وصارت')} عند المربع {p['pos']}."
        sfx = ["run"]
        if p["pos"] >= self.finish:
            self.say(txt, sfx=sfx)
            return self.win(p)
        if p["pos"] in self.boxes:
            self.boxes.discard(p["pos"])
            item = self.rng.choices(["stones", "honey", "poison"], weights=[45, 30, 25])[0]
            p[item] += 1
            txt += f" {g(p, 'ولقى', 'ولقت')} صندوق، فيه {ITEM_NAMES[item]}!"
            sfx = ["run", "box"]
        d = self.dist(p)
        if d <= 6:
            txt += f" انتبه، الدب {g(p, 'وراه', 'وراها')} بـ {plural_squares(d)} بس!"
        self.say(txt, sfx=sfx)

    def win(self, p):
        p["won"] = True
        self.winner = p["name"]
        self.phase = "over"
        self.say(f"{p['name']} {g(p, 'عدّى', 'عدّت')} خط النهاية! {p['name']} {g(p, 'هو الفائز والناجي', 'هي الفائزة والناجية')} من الدب!",
                 sfx=["win"])
        self.emit(None, {"t": "game_over", "winner": p["name"], "state": self.state()})
        return True

    # ------------------------------------------------------------------ تنفيذ الحركات
    def act(self, name, action):
        """حركة من لاعب. ترجع رسالة خطأ أو None."""
        if self.phase == "last_push":
            return self.do_last_push(name, action)
        p = self.current()
        if not p or p["name"] != name:
            return "مو دورك."
        valid = {o["id"] for o in self.options(p)}
        if action not in valid:
            return "هذي الحركة مو متاحة الحين."
        self.do(p, action)
        if action in ("poison", "honey"):
            self.item_used = True
            if self.phase == "turn":
                self.emit(p["name"], {"t": "your_turn", "options": self.options(p), "again": True,
                                      "seconds": int(self.deadline - time.time()) if self.deadline else 0})
            return None
        if self.phase not in ("over", "last_push"):
            self.end_turn()
        return None

    def do(self, p, action):
        b = self.bear
        if action == "roll":
            n = self.rng.randint(1, 6)
            self.emit(None, {"t": "ev", "text": "", "sfx": ["dice"]})
            self.move(p, n, f"{g(p, 'رمى', 'رمت')} النرد وطلع {n}،")
        elif action == "stone":
            p["stones"] -= 1
            n = self.rng.randint(4, 6)
            self.emit(None, {"t": "ev", "text": "", "sfx": ["stone"]})
            self.move(p, n, f"{g(p, 'سحب حجر وقفز', 'سحبت حجر وقفزت')} {plural_squares(n)}،")
        elif action == "attack":
            close = self.dist(p) <= 3
            dmg = self.rng.randint(1, 3) + (1 if close else 0)
            b["hp"] -= dmg
            b["pos"] = max(0, b["pos"] - KNOCKBACK)
            txt = (f"{p['name']} {g(p, 'رجع وضرب', 'رجعت وضربت')} الدب من الخلف! نقصت صحته {dmg}، وباقي له {max(0, b['hp'])}. "
                   f"والدب ترنّح ورجع لورا للمربع {b['pos']}.")
            sfx = ["punch", "bear_hurt"]
            if b["hp"] > 0 and self.rng.random() < 0.3:
                b["energy"] = min(ENERGY_MAX, b["energy"] + 1)
                txt += " بس الدب عصّب، وصار أسرع!"
                sfx.append("bear_growl")
            self.say(txt, sfx=sfx)
            self.check_bear_dead(p)
        elif action == "poison":
            p["poison"] -= 1
            b["poison"] = POISON_TURNS
            self.say(f"{p['name']} {g(p, 'سمّم', 'سمّمت')} الدب! بيتعب ويبطّئ {POISON_TURNS} أدوار، وصحته تنقص كل دور.",
                     sfx=["poison", "bear_hurt"])
        elif action == "honey":
            p["honey"] -= 1
            b["honey"] = True
            self.say(f"{p['name']} {g(p, 'رمى', 'رمت')} عسل للدب. الدب شمّه، وبيوقف ياكله الدور الجاي!", sfx=["honey"])
        elif action.startswith("push:"):
            o = self.player(action.split(":", 1)[1])
            if o and o["alive"]:
                self.emit(None, {"t": "ev", "text": "", "sfx": ["push"]})
                self.move(o, PUSH_STEPS, f"{g(o, 'انطاح', 'انطاحت')} لقدّام بدفعة من {p['name']}، {g(o, 'تقدم', 'تقدمت')} {plural_squares(PUSH_STEPS)}")

    def check_bear_dead(self, killer=None):
        b = self.bear
        if b["hp"] <= 0:
            who = f" على يد {killer['name']}" if killer else " من السم"
            self.say(f"الدب رقم {b['no']} طاح ومات{who}!", sfx=["bear_die"])
            if killer and killer["alive"]:
                for k, v in KILL_REWARD.items():
                    killer[k] += v
                self.say(f"{killer['name']} {g(killer, 'أخذ', 'أخذت')} مكافأة: حجرين وعسل.", sfx=["box"])
            alive = self.alive()
            at = min(p["pos"] for p in alive) - 25 if alive else 0
            self.spawn_bear(at)

    # ------------------------------------------------------------------ دور الدب
    def bear_turn(self):
        b = self.bear
        self.round += 1
        if b["honey"]:
            b["honey"] = False
            self.say("الدب مشغول ياكل العسل… ما تحرك هالدور.", sfx=["honey"])
            return self.after_bear()
        roll = self.rng.randint(1, 3)
        steps = roll + b["energy"] - (1 if b["poison"] else 0)
        steps = max(1, steps)
        b["pos"] += steps
        txt = f"دور الدب. رمى {roll}، ومع طاقته {b['energy']} تقدّم {plural_squares(steps)}، وصار عند المربع {b['pos']}."
        # الدب يزأر وهو يمشي: زئير كامل لو قرّب من أحد أو تحرك كثير، وزمجرة غير كذا
        alive = self.alive()
        nearest = min((p["pos"] - b["pos"] for p in alive), default=99)
        sfx = ["bear_step", "bear_roar" if (nearest <= 8 or steps >= 5) else "bear_growl"]
        if roll == 3 and b["energy"] < ENERGY_MAX and self.rng.random() < getattr(self, "_gain", ENERGY_GAIN_CHANCE):
            b["energy"] += 1
            txt += " وجاع أكثر، وزادت طاقته."
            if "bear_roar" not in sfx:
                sfx[-1] = "bear_roar"
        elif roll == 1 and b["energy"] > 1 and self.rng.random() < getattr(self, "_tire", ENERGY_TIRE_CHANCE):
            b["energy"] -= 1
            txt += " وبان عليه التعب، ونقصت طاقته."
        self.say(txt, sfx=sfx)
        # السم
        if b["poison"]:
            b["poison"] -= 1
            b["hp"] -= POISON_DMG
            self.say(f"السم يحرق الدب. نقصت صحته {POISON_DMG}، وباقي له {max(0, b['hp'])}.", sfx=["bear_hurt"])
            if b["hp"] <= 0:
                self.check_bear_dead()
                return self.after_bear()
        # الأكل
        eaten = [p for p in self.alive() if p["pos"] <= b["pos"]]
        for p in eaten:
            p["alive"] = False
            self.say(f"الدب لحق {p['name']} {g(p, 'وأكله', 'وأكلها')}!", sfx=["eat", "scream"])
        if eaten:
            b["energy"] = max(1, b["energy"] - 2)
            if not self.alive():
                self.phase = "over"
                self.say("الدب أكل الكل… ما فيه فائز هالمرة.", sfx=["bear_roar"])
                self.emit(None, {"t": "game_over", "winner": None, "state": self.state()})
                return
            self.pending_push = [p["name"] for p in eaten]
            self.phase = "last_push"
            return self.ask_last_push()
        self.after_bear()

    def after_bear(self):
        if self.phase == "over":
            return
        self.phase = "turn"
        i = self.first_alive_index()
        if i is None:
            return
        self.turn = i
        self.begin_turn()

    # ------------------------------------------------------------------ الدفعة الأخيرة
    def ask_last_push(self):
        name = self.pending_push[0]
        p = self.player(name)
        targets = [o for o in self.alive()]
        if not targets:
            self.pending_push.pop(0)
            return self.next_last_push()
        self.next_time = time.time() + PACE
        self.deadline = time.time() + LAST_PUSH_SECONDS if (self.timed and not p["bot"]) else None
        if not p["bot"]:
            opts = [{"id": f"push:{o['name']}", "label": f"ادفع {o['name']}، الدب {g(o, 'وراه', 'وراها')} بـ {plural_squares(max(0, self.dist(o)))}"}
                    for o in targets] + [{"id": "none", "label": "لا تدف أحد"}]
            self.emit(name, {"t": "last_push", "options": opts})

    def do_last_push(self, name, action):
        if not self.pending_push or self.pending_push[0] != name:
            return "مو دورك."
        self.pending_push.pop(0)
        if action.startswith("push:"):
            o = self.player(action.split(":", 1)[1])
            if o and o["alive"]:
                self.emit(None, {"t": "ev", "text": "", "sfx": ["push"]})
                self.move(o, LAST_PUSH_STEPS,
                          f"انطاح لقدّام بآخر دفعة من {name} قبل ما ياكله الدب، تقدم {plural_squares(LAST_PUSH_STEPS)}")
        if self.phase != "over":
            self.next_last_push()
        return None

    def next_last_push(self):
        if self.pending_push:
            self.ask_last_push()
        else:
            self.after_bear()

    # ------------------------------------------------------------------ الوقت والبوتات
    def tick(self, now=None):
        """تنادى باستمرار. تحرك البوتات والدب بهدوء، وتنهي الدور لو تأخر اللاعب."""
        now = now or time.time()
        if self.phase == "over" or now < self.next_time:
            return
        if self.phase == "bear":
            self.bear_turn()
            return
        if self.phase == "last_push":
            name = self.pending_push[0]
            p = self.player(name)
            if p["bot"]:
                self.do_last_push(name, self.bot_last_push(p))
            elif self.deadline and now >= self.deadline:
                self.do_last_push(name, "none")
            return
        p = self.current()
        if p is None:
            return
        if p["bot"]:
            item = self.bot_item(p)
            if item:
                self.do(p, item)
                self.item_used = True
                self.next_time = now + PACE * 0.7
                return
            self.do(p, self.bot_choice(p))
            if self.phase not in ("over", "last_push"):
                self.end_turn()
        elif self.deadline and now >= self.deadline:
            self.emit(p["name"], {"t": "ev", "text": "خلص وقتك، ورميت النرد تلقائي.", "sfx": []})
            self.do(p, "roll")
            if self.phase not in ("over", "last_push"):
                self.end_turn()

    def bot_item(self, p):
        if self.item_used or p["bot"] == "easy":
            return None
        ids = {o["id"] for o in self.options(p)}
        d, b = self.dist(p), self.bear
        expect = 2 + b["energy"]
        if "honey" in ids and d <= expect + 1:
            return "honey"
        if "poison" in ids and b["hp"] > POISON_DMG:
            return "poison"
        return None

    def bot_choice(self, p):
        lvl = p["bot"]
        d = self.dist(p)
        b = self.bear
        r = self.rng.random()
        ids = {o["id"] for o in self.options(p)}
        if lvl == "easy":
            if "stone" in ids and d <= 4 and r < 0.5:
                return "stone"
            return "roll"
        # متوسط وصعب
        expect = 2 + b["energy"]  # متوسط حركة الدب
        danger = d <= expect + 2
        if "attack" in ids and b["hp"] <= 4 and d > expect + 1 and (lvl == "hard" or r < 0.4):
            return "attack"   # الدب ضعيف: نخلص عليه وناخذ المكافأة
        if "stone" in ids and danger:
            return "stone"
        if lvl == "hard" and "attack" in ids and d > expect + 2 and b["hp"] <= 8:
            return "attack"
        if "stone" in ids and self.finish - p["pos"] <= 6:
            return "stone"
        return "roll"

    def bot_last_push(self, p):
        alive = self.alive()
        if not alive:
            return "none"
        # ندف أقرب واحد للدب
        o = min(alive, key=lambda x: self.dist(x))
        return f"push:{o['name']}"


# ============================================================== السيرفر
GAME_NAMES = {"bear": "اندفاع الدب", "farkle": "فاركل", "jackaroo": "جاكارو", "uno": "أونو", "domino": "دومينو"}
MAX_SEATS = {"bear": 6, "farkle": 6, "jackaroo": 4, "uno": 8, "domino": 4}


def check_players(game, n):
    """ترجع رسالة لو العدد ما يناسب اللعبة."""
    if n < 2:
        return "تحتاج لاعبين على الأقل. ادعُ صاحبك أو ضيف بوت."
    if n > MAX_SEATS[game]:
        return f"{GAME_NAMES[game]} أكثر شي {MAX_SEATS[game]} لاعبين."
    if game == "jackaroo" and n not in (2, 4):
        return "جاكارو لازم لاعبين اثنين أو أربعة."
    return None


def make_game(game, players, opts, emit, timed):
    if game == "farkle":
        return games.FarkleGame(players, opts.get("target", 1000), emit=emit, timed=timed)
    if game == "uno":
        return games.UnoGame(players, opts.get("uno_target", 500), emit=emit, timed=timed)
    if game == "domino":
        return games.DominoGame(players, opts.get("limit", 100), opts.get("dteams", False), emit=emit, timed=timed)
    if game == "jackaroo":
        return games.JackarooGame(players, opts.get("mode", "regular"), opts.get("teams", True),
                                  emit=emit, timed=timed)
    return BearGame(players, opts.get("finish", DEFAULT_FINISH), emit=emit, timed=timed)


class Table:
    def __init__(self, tid, host):
        self.id = tid
        self.host = host
        self.members = [host]   # البشر
        self.bots = []          # ["medium", ...]
        self.game_type = "bear"
        self.opts = {"finish": DEFAULT_FINISH, "target": 1000, "mode": "regular", "teams": True,
                     "uno_target": 500, "limit": 100, "dteams": False}
        self.game = None

    @property
    def finish(self):
        return self.opts["finish"]

    def info(self):
        return {"id": self.id, "host": self.host, "members": self.members, "bots": self.bots,
                "game": self.game_type, "opts": self.opts, "finish": self.opts["finish"],
                "playing": bool(self.game and self.game.phase != "over")}


class Server:
    def __init__(self):
        self.users = {}     # name -> websocket
        self.watch = {}     # name -> قائمة أصدقائه (عشان نخبره لما أحد منهم يدخل أو يطلع)
        self.where = {}     # name -> table id
        self.tables = {}
        self.next_id = 1

    async def send(self, name, msg):
        ws = self.users.get(name)
        if ws:
            try:
                await ws.send(json.dumps(msg, ensure_ascii=False))
            except Exception:
                pass

    def send_soon(self, name, msg):
        asyncio.get_event_loop().create_task(self.send(name, msg))

    async def presence(self, name, online):
        for other, friends in list(self.watch.items()):
            if other != name and name in friends:
                await self.send(other, {"t": "presence", "name": name, "online": online})

    async def table_update(self, t):
        for m in t.members:
            await self.send(m, {"t": "table", "table": t.info()})

    def table_of(self, name):
        tid = self.where.get(name)
        return self.tables.get(tid)

    async def leave_table(self, name):
        t = self.table_of(name)
        self.where.pop(name, None)
        if not t:
            return
        if name in t.members:
            t.members.remove(name)
        if t.game and t.game.phase != "over":
            p = t.game.player(name)
            if p and p["alive"]:
                p["bot"] = "medium"   # يكمل عنه بوت عشان اللعبة ما توقف
                t.game.say(f"{name} طلع من اللعبة، وبوت بيكمل عنه.")
        if not t.members:
            self.tables.pop(t.id, None)
            return
        if t.host == name:
            t.host = t.members[0]
        for m in t.members:
            await self.send(m, {"t": "note", "text": f"{name} طلع من الطاولة."})
        await self.table_update(t)

    async def handle(self, ws):
        name = None
        try:
            async for raw in ws:
                if isinstance(raw, (bytes, bytearray)):
                    # صوت المايك: نمرره لباقي الطاولة
                    t = self.table_of(name) if name else None
                    if t and name in t.members:
                        slot = t.members.index(name)
                        pkt = bytes([slot]) + bytes(raw)
                        for m in t.members:
                            if m != name and m in self.users:
                                try:
                                    await self.users[m].send(pkt)
                                except Exception:
                                    pass
                    continue
                try:
                    msg = json.loads(raw)
                except ValueError:
                    continue
                kind = msg.get("t")
                if kind == "hello":
                    want = str(msg.get("name", "")).strip()[:20]
                    if not want:
                        await ws.send(json.dumps({"t": "error", "text": "الاسم فاضي."}, ensure_ascii=False))
                        continue
                    if want in self.users and self.users[want] is not ws:
                        await ws.send(json.dumps({"t": "error", "text": "هذا الاسم مستخدم الحين في جهاز ثاني."},
                                                 ensure_ascii=False))
                        continue
                    name = want
                    self.users[name] = ws
                    self.watch[name] = set(msg.get("friends", []))
                    await self.send(name, {"t": "welcome", "name": name})
                    await self.send(name, {"t": "online", "names": [n for n in self.watch[name] if n in self.users]})
                    await self.presence(name, True)
                    continue
                if not name:
                    continue
                await self.on_message(name, kind, msg)
        except Exception:
            pass
        finally:
            if name and self.users.get(name) is ws:
                await self.leave_table(name)
                self.users.pop(name, None)
                self.watch.pop(name, None)
                await self.presence(name, False)

    async def on_message(self, name, kind, msg):
        t = self.table_of(name)
        if kind == "ping":
            await self.send(name, {"t": "pong"})
        elif kind == "who":
            self.watch[name] = set(msg.get("names", []))
            names = [n for n in msg.get("names", []) if n in self.users]
            await self.send(name, {"t": "online", "names": names})
        elif kind == "create":
            await self.leave_table(name)
            t = Table(self.next_id, name)
            self.next_id += 1
            self.tables[t.id] = t
            self.where[name] = t.id
            await self.table_update(t)
        elif kind == "invite":
            to = msg.get("to")
            if not t:
                await self.send(name, {"t": "note", "text": "سوّ طاولة أول."})
            elif to not in self.users:
                await self.send(name, {"t": "note", "text": f"{to} أوفلاين الحين."})
            else:
                await self.send(to, {"t": "invite", "from": name, "table": t.id})
                await self.send(name, {"t": "note", "text": f"أرسلت دعوة لـ {to}."})
        elif kind == "join":
            nt = self.tables.get(msg.get("table"))
            if not nt:
                await self.send(name, {"t": "note", "text": "الطاولة ما عادت موجودة."})
            elif nt.game and nt.game.phase != "over":
                await self.send(name, {"t": "note", "text": "اللعبة بادية في هالطاولة. انتظر لين تخلص الجولة."})
            elif len(nt.members) + len(nt.bots) >= MAX_SEATS[nt.game_type]:
                await self.send(name, {"t": "note", "text": "الطاولة مليانة."})
            else:
                await self.leave_table(name)
                nt.members.append(name)
                self.where[name] = nt.id
                for m in nt.members:
                    if m != name:
                        await self.send(m, {"t": "note", "text": f"{name} دخل الطاولة.", "sfx": ["join"]})
                await self.table_update(nt)
        elif kind == "leave":
            await self.leave_table(name)
            await self.send(name, {"t": "left"})
        elif t and kind in ("finish", "add_bot", "remove_bot", "start", "game", "opt"):
            if name != t.host:
                await self.send(name, {"t": "note", "text": "بس منشئ الطاولة يقدر يغير هذا."})
                return
            if t.game and t.game.phase != "over":
                return
            if kind == "finish":
                t.opts["finish"] = max(MIN_FINISH, min(MAX_FINISH, int(msg.get("value", DEFAULT_FINISH))))
                for m in t.members:
                    await self.send(m, {"t": "note", "text": f"خط النهاية صار {t.finish}."})
            elif kind == "game":
                gt = msg.get("value")
                if gt in GAME_NAMES:
                    t.game_type = gt
                    while len(t.bots) and len(t.members) + len(t.bots) > MAX_SEATS[gt]:
                        t.bots.pop()
                    for m in t.members:
                        await self.send(m, {"t": "note", "text": f"اللعبة صارت {GAME_NAMES[gt]}."})
            elif kind == "opt":
                key, val = msg.get("key"), msg.get("value")
                if key == "target" and val in games.FARKLE_TARGETS:
                    t.opts["target"] = val
                elif key == "mode" and val in ("regular", "complex"):
                    t.opts["mode"] = val
                elif key == "teams" and isinstance(val, bool):
                    t.opts["teams"] = val
                elif key == "uno_target" and val in games.UNO_TARGETS:
                    t.opts["uno_target"] = val
                elif key == "limit" and val in games.DOM_LIMITS:
                    t.opts["limit"] = val
                elif key == "dteams" and isinstance(val, bool):
                    t.opts["dteams"] = val
            elif kind == "add_bot":
                if len(t.members) + len(t.bots) < MAX_SEATS[t.game_type]:
                    t.bots.append(msg.get("level", "medium"))
            elif kind == "remove_bot":
                if t.bots:
                    t.bots.pop()
            elif kind == "start":
                err = check_players(t.game_type, len(t.members) + len(t.bots))
                if err:
                    await self.send(name, {"t": "note", "text": err})
                    return
                self.start_game(t)
            await self.table_update(t)
        elif t and kind == "act" and t.game:
            err = t.game.act(name, msg.get("action", ""))
            if err:
                await self.send(name, {"t": "note", "text": err})

    def start_game(self, t):
        names = list(t.members)
        players = [{"name": n} for n in names]
        for (bn, fem), lvl in zip(pick_bot_names(len(t.bots), names), t.bots):
            players.append({"name": bn, "bot": lvl, "fem": fem})
        random.shuffle(players)

        def emit(to, msg):
            if to is not None and to not in t.members:
                return
            targets = t.members if to is None else [to]
            for m in targets:
                self.send_soon(m, msg)

        t.game = make_game(t.game_type, players, t.opts, emit, True)

    async def ticker(self):
        while True:
            await asyncio.sleep(0.1)
            for t in list(self.tables.values()):
                if t.game:
                    try:
                        t.game.tick()
                    except Exception as ex:
                        print("tick error", ex)


async def main():
    from websockets.asyncio.server import serve
    from websockets.http11 import Response
    from websockets.datastructures import Headers

    srv = Server()

    def health(connection, request):
        # Render يفحص السيرفر برابط عادي؛ نرد عليه "ok"
        if request.headers.get("Upgrade", "").lower() != "websocket":
            return Response(200, "OK", Headers([("Content-Type", "text/plain")]), b"bear rush server ok\n")
        return None

    port = int(os.environ.get("PORT", "8765"))
    if os.environ.get("GAME_PACE"):          # للتجربة بس
        global PACE
        PACE = games.PACE = float(os.environ["GAME_PACE"])
    asyncio.get_event_loop().create_task(srv.ticker())
    async with serve(srv.handle, "0.0.0.0", port, process_request=health, max_size=2 ** 20,
                     ping_interval=20, ping_timeout=40):
        print(f"سيرفر اندفاع الدب شغال على المنفذ {port}", flush=True)
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
