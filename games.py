# -*- coding: utf-8 -*-
"""قوانين فاركل وجاكارو (نفس TableEx). ما تعرف شي عن النت، ترسل كل شي عن طريق emit."""
import random
import time
from collections import Counter

PACE = 1.6                 # ثواني بين حركات البوتات
HUMAN_TURN_SECONDS = 90


def g(p, m, f):
    return f if p.get("fem") else m


class BaseGame:
    game = ""

    def __init__(self, players, emit, timed, seed):
        self.rng = random.Random(seed)
        self.emit = emit or (lambda to, msg: None)
        self.timed = timed
        self.players = [{"name": p["name"], "bot": p.get("bot"), "fem": bool(p.get("fem")), "alive": True}
                        for p in players]
        self.phase = "turn"
        self.turn = 0
        self.winner = None
        self.next_time = time.time() + PACE
        self.deadline = None

    def player(self, name):
        return next((p for p in self.players if p["name"] == name), None)

    def say(self, text, sfx=None, to=None):
        self.emit(to, {"t": "ev", "text": text, "sfx": sfx or []})

    def push_state(self):
        self.emit(None, {"t": "state", "state": self.state()})

    def current(self):
        return self.players[self.turn] if self.phase == "turn" else None

    def ask(self, p, title, options, again=False):
        """يرسل للاعب (لو إنسان) قائمة حركاته."""
        self.push_state()
        if p["bot"]:
            self.next_time = time.time() + PACE
            return
        self.deadline = time.time() + HUMAN_TURN_SECONDS if self.timed else None
        self.emit(p["name"], {"t": "your_turn", "title": title, "options": options, "again": again,
                              "seconds": HUMAN_TURN_SECONDS if self.timed else 0})

    def finish_game(self, winner_names, text):
        self.phase = "over"
        self.winner = winner_names[0] if winner_names else None
        self.say(text, sfx=["win"])
        st = self.state()
        self.emit(None, {"t": "state", "state": st})
        self.emit(None, {"t": "game_over", "winner": self.winner, "winners": winner_names, "state": st})


# ============================================================================ فاركل
FARKLE_TARGETS = (1000, 1500, 2000)
FARKLE_MIN = 30          # أقل من ٣٠ ما ينحسب ولا ينحفظ
FARKLE_FIRST = 50        # أول حفظ لازم ٥٠ وفوق
DIE_AR = {1: "واحد", 2: "اثنين", 3: "ثلاثة", 4: "أربعة", 5: "خمسة", 6: "ستة"}
DIE_PL = {1: "وحايد", 2: "اثنينات", 3: "ثلاثات", 4: "أربعات", 5: "خمسات", 6: "ستات"}
# قيمة الأرقام في المجموعات: من ٢ لين ٦ بالترتيب، والواحد أعلاها
THREE = {1: 75, 2: 20, 3: 30, 4: 40, 5: 50, 6: 60}
FOUR = {2: 110, 3: 120, 4: 130, 5: 140, 6: 150, 1: 160}
FIVE = {2: 320, 3: 340, 4: 360, 5: 380, 6: 400, 1: 420}
SIX = {2: 625, 3: 650, 4: 675, 5: 700, 6: 725, 1: 750}


def farkle_combos(dice):
    """كل المجموعات اللي تنحسب من هالرمية. ترجع [(id, label, points, Counter المستخدم)]."""
    c = Counter(dice)
    out = []
    n = len(dice)
    if n == 6 and len(c) == 6:
        out.append(("large", "ستريت كبير، من واحد لين ستة", 200, Counter({i: 1 for i in range(1, 7)})))
    for lo in (1, 2):
        need = Counter({i: 1 for i in range(lo, lo + 5)})
        if all(c[k] >= 1 for k in need):
            out.append((f"small{lo}", f"ستريت صغير، من {DIE_AR[lo]} لين {DIE_AR[lo + 4]}", 100, need))
    if n == 6:
        counts = sorted(c.values())
        if counts == [2, 2, 2]:
            out.append(("pairs", "ثلاث أزواج", 150, Counter(c)))
        if counts == [3, 3]:
            out.append(("triplets", "مجموعتين ثلاثية", 250, Counter(c)))
        if counts == [2, 4]:
            out.append(("fullhouse", "فل هاوس، أربعة متشابهة وزوج", 250, Counter(c)))
    for face, k in c.items():
        for size, table, word in ((6, SIX, "ستة"), (5, FIVE, "خمسة"), (4, FOUR, "أربعة"), (3, THREE, "ثلاثة")):
            if k >= size:
                out.append((f"{size}x{face}", f"{word} {DIE_PL[face]}", table[face], Counter({face: size})))
    if c[1]:
        out.append(("1", "واحد بس", 10, Counter({1: 1})))
    if c[5]:
        out.append(("5", "خمسة بس", 5, Counter({5: 1})))
    out.sort(key=lambda x: x[2])        # الصغير أول والكبير آخر، مثل TableEx
    return out


def dice_text(dice):
    return "، ".join(DIE_AR[d] for d in sorted(dice)) if dice else "ما فيه"


class FarkleGame(BaseGame):
    game = "farkle"

    def __init__(self, players, target=1000, emit=None, timed=True, seed=None):
        super().__init__(players, emit, timed, seed)
        self.target = int(target) if int(target) in FARKLE_TARGETS else 1000
        for p in self.players:
            p["score"] = 0
            p["banked_once"] = False
        self.reset_turn()
        self.say(f"بدت فاركل! أول واحد يوصل {self.target} نقطة يفوز. أول حفظ لازم يكون {FARKLE_FIRST} وفوق.",
                 sfx=["shuffle"])
        self.begin_turn()

    def reset_turn(self):
        self.turn_pts = 0
        self.roll = []         # الزهر اللي باقي من الرمية الحالية
        self.kept = []         # المجموعات اللي اخترتها من الرمية الحالية
        self.left = 6          # كم زهر باقي ترميه
        self.rolled = False
        self.took = False      # اخترت شي من هالرمية؟

    def state(self):
        return {"game": "farkle", "phase": self.phase, "target": self.target,
                "turn": self.players[self.turn]["name"] if self.phase == "turn" else None,
                "winner": self.winner, "turn_pts": self.turn_pts, "roll": sorted(self.roll),
                "kept": self.kept, "left": self.left, "rolled": self.rolled,
                "players": [{k: p[k] for k in ("name", "bot", "fem", "score", "alive")} for p in self.players]}

    def min_bank(self, p):
        return FARKLE_MIN if p["banked_once"] else FARKLE_FIRST

    def options(self, p):
        opts = []
        if not self.rolled:
            opts.append(("roll", f"ارمِ {self.left} زهر" if self.left < 6 else "ارمِ الزهر الستة"))
            return opts
        for cid, label, pts, _ in farkle_combos(self.roll):
            opts.append((f"take:{cid}", f"خذ {label}، {pts} نقطة"))
        if self.took:
            n = self.left if self.left else 6
            opts.append(("roll", f"ارمِ الباقي، {n} زهر" if self.left else "زهر حار! ارمِ الستة من جديد"))
            if self.turn_pts >= self.min_bank(p):
                opts.append(("bank", f"احفظ {self.turn_pts} نقطة وخلّص دورك"))
        return opts

    def title(self, p):
        if not self.rolled:
            return f"دورك. عندك {p['score']} نقطة"
        t = f"طلع لك: {dice_text(self.roll)}." if self.roll else ""
        return t + f" نقاط الدور {self.turn_pts}"

    def begin_turn(self):
        if self.phase == "over":
            return
        p = self.players[self.turn]
        self.reset_turn()
        self.emit(None, {"t": "turn_of", "name": p["name"]})
        self.ask(p, self.title(p), [{"id": i, "label": l} for i, l in self.options(p)])

    def end_turn(self):
        self.turn = (self.turn + 1) % len(self.players)
        self.begin_turn()

    def act(self, name, action):
        p = self.current()
        if not p or p["name"] != name:
            return "مو دورك."
        if action not in {o for o, _ in self.options(p)}:
            return "هذي الحركة مو متاحة الحين."
        self.do(p, action)
        return None

    def do(self, p, action):
        if action == "roll":
            n = self.left if self.left else 6
            self.left = n
            self.roll = [self.rng.randint(1, 6) for _ in range(n)]
            self.kept = []
            self.rolled = True
            self.took = False
            combos = farkle_combos(self.roll)
            if not combos:
                lost = self.turn_pts
                self.turn_pts = 0
                self.say(f"{p['name']} {g(p, 'رمى', 'رمت')}: {dice_text(self.roll)}. فاركل! "
                         + (f"راحت {lost} نقطة." if lost else "ما فيه شي ينحسب."), sfx=["dice", "farkle"])
                self.push_state()
                self.next_time = time.time() + PACE
                return self.end_turn()
            self.say(f"{p['name']} {g(p, 'رمى', 'رمت')}: {dice_text(self.roll)}.", sfx=["dice"])
        elif action.startswith("take:"):
            cid = action[5:]
            combo = next(c for c in farkle_combos(self.roll) if c[0] == cid)
            _, label, pts, used = combo
            rest = Counter(self.roll) - used
            self.roll = sorted(rest.elements())
            self.kept.append(label)
            self.turn_pts += pts
            self.left -= sum(used.values())
            self.took = True
            hot = self.left == 0
            self.say(f"{p['name']} {g(p, 'أخذ', 'أخذت')} {label}، {pts} نقطة. نقاط الدور {self.turn_pts}."
                     + (" زهر حار! يرمي الستة من جديد." if hot else ""), sfx=["take"] + (["hot"] if hot else []))
            if hot:
                self.roll = []
                self.rolled = False
                self.left = 6
                self.took = False
        elif action == "bank":
            p["score"] += self.turn_pts
            p["banked_once"] = True
            self.say(f"{p['name']} {g(p, 'حفظ', 'حفظت')} {self.turn_pts} نقطة، وصار عنده {p['score']}."
                     if not p.get("fem") else
                     f"{p['name']} حفظت {self.turn_pts} نقطة، وصار عندها {p['score']}.", sfx=["bank"])
            if p["score"] >= self.target:
                return self.finish_game([p["name"]], f"{p['name']} {g(p, 'وصل', 'وصلت')} {p['score']}! "
                                        f"{p['name']} {g(p, 'هو الفائز', 'هي الفائزة')}!")
            return self.end_turn()
        if self.phase == "turn":
            self.ask(p, self.title(p), [{"id": i, "label": l} for i, l in self.options(p)], again=True)

    # -------------------------------------------------------------- البوت
    def bot_choice(self, p):
        opts = [o for o, _ in self.options(p)]
        if opts == ["roll"]:
            return "roll"
        takes = [o for o in opts if o.startswith("take:")]
        lvl = p["bot"]
        if takes:
            combos = {c[0]: c for c in farkle_combos(self.roll)}
            # ياخذ أكبر شي، وإذا كل الزهر ينحسب ياخذه كله (عشان الزهر الحار)
            best = max(takes, key=lambda o: combos[o[5:]][2])
            if lvl == "easy" or not self.took:
                return best
            if lvl in ("medium", "hard"):
                scoring_left = sum(1 for d in self.roll if d in (1, 5))
                if len(self.roll) <= 2 and scoring_left == len(self.roll):
                    return best      # يكمل للزهر الحار
                if combos[best[5:]][2] >= 20:
                    return best
        if "bank" in opts:
            left = self.left
            if lvl == "easy":
                return "bank" if self.rng.random() < 0.6 else "roll"
            need = {1: 30, 2: 30, 3: 45, 4: 90, 5: 200, 6: 9999}[max(1, left)]
            if lvl == "medium":
                need = {1: 30, 2: 40, 3: 60, 4: 100, 5: 200, 6: 9999}[max(1, left)]
            if lvl == "hard":
                leader = max(o["score"] for o in self.players if o is not p)
                if leader >= self.target * 0.8:
                    need *= 1.5          # يخاطر أكثر لو أحد قريب يفوز
                if p["score"] + self.turn_pts >= self.target:
                    return "bank"
            return "bank" if self.turn_pts >= need else "roll"
        return takes[-1] if takes else opts[0]

    def tick(self, now=None):
        now = now or time.time()
        if self.phase == "over" or now < self.next_time:
            return
        p = self.current()
        if not p:
            return
        if p["bot"]:
            self.next_time = now + PACE
            self.do(p, self.bot_choice(p))
        elif self.deadline and now >= self.deadline:
            self.say(f"خلص وقت {p['name']}.")
            opts = [o for o, _ in self.options(p)]
            if "bank" in opts:
                self.do(p, "bank")
            else:
                self.turn_pts = 0
                self.end_turn()


# ============================================================================ جاكارو
TRACK = 76
BASES = [0, 19, 38, 57]
COLORS = ["أحمر", "أزرق", "أخضر", "أصفر"]
COLORS_F = ["الحمر", "الزرق", "الخضر", "الصفر"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
CARD_AR = {"A": "إكّة", "J": "ولد", "Q": "بنت", "K": "شايب"}
NUM_AR = {1: "وحدة", 2: "ثنتين", 3: "ثلاث", 4: "أربع", 5: "خمس", 6: "ست", 7: "سبع", 8: "ثمان", 9: "تسع",
          10: "عشر", 11: "إحدى عشر", 12: "اثنعش", 13: "ثلاثطعش"}


def card_name(r):
    return CARD_AR.get(r, r)


def steps_word(n):
    if n == 1:
        return "خطوة"
    if n == 2:
        return "خطوتين"
    return f"{n} خطوات" if n <= 10 else f"{n} خطوة"


class JackarooGame(BaseGame):
    game = "jackaroo"

    def __init__(self, players, mode="regular", teams=True, emit=None, timed=True, seed=None):
        super().__init__(players, emit, timed, seed)
        n = len(self.players)
        if n not in (2, 4):
            raise ValueError("جاكارو لازم لاعبين اثنين أو أربعة.")
        self.complex = mode == "complex"
        self.teams = teams and n == 4
        seats = [0, 2] if n == 2 else [0, 1, 2, 3]
        for p, s in zip(self.players, seats):
            p["seat"] = s
            p["base"] = BASES[s]
            p["color"] = COLORS[s]
            p["hand"] = []
            p["marbles"] = [None, None, None, None]     # None = بالبيت، ("t", خانة)، ("s", مكان ١-٤)
            p["out_of_deal"] = False
        self.deck = []
        self.discard = []
        self.deal_round = 0
        self.dealer = 0          # أول لاعب في التوزيعة
        self.last_card = None    # آخر ورقة انلعبت أو انحرقت (نص)
        self.force_burn = None   # اسم اللاعب اللي لازم يحرق ورقة (الـ١٠ في المعقد)
        self.pending = None      # خطوة ثانية: {"card": i, "kind": ...}
        self.split_first = None
        self.say(f"بدت جاكارو{' المعقدة' if self.complex else ''}! "
                 + ("فريقين: " + self.team_text() + "." if self.teams else "كل واحد لحاله.")
                 + " " + "، ".join(f"{p['name']} {p['color']}" for p in self.players) + ".", sfx=["shuffle"])
        self.new_deck()
        self.deal()
        self.turn = self.dealer
        self.begin_turn()

    # ---------------------------------------------------------------- أدوات
    def team_text(self):
        a = [p["name"] for p in self.players if p["seat"] in (0, 2)]
        b = [p["name"] for p in self.players if p["seat"] in (1, 3)]
        return " و".join(a) + " ضد " + " و".join(b)

    def partner(self, p):
        if not self.teams:
            return None
        return next(o for o in self.players if o["seat"] == (p["seat"] + 2) % 4)

    def same_team(self, a, b):
        return a is b or (self.teams and a["seat"] % 2 == b["seat"] % 2)

    def finished(self, p):
        return all(m and m[0] == "s" for m in p["marbles"])

    def controlled(self, p):
        """اللاعب اللي كراته يلعب فيها: هو، أو شريكه لو خلّص."""
        if self.finished(p) and self.teams:
            return self.partner(p)
        return p

    def new_deck(self):
        self.deck = [r for r in RANKS for _ in range(4)]
        self.rng.shuffle(self.deck)

    def deal(self):
        n = len(self.players)
        if n == 4:
            k = [4, 4, 5][self.deal_round % 3]
        else:
            k = 4
        if len(self.deck) < k * n:
            self.deck += self.discard
            self.discard = []
            self.rng.shuffle(self.deck)
            self.say("خلصت الأوراق، انخلطت من جديد.", sfx=["shuffle"])
        for p in self.players:
            p["hand"] = [self.deck.pop() for _ in range(k)]
            p["out_of_deal"] = False
        self.deal_round += 1
        self.say(f"توزيعة جديدة، كل واحد أخذ {k} أوراق.", sfx=["deal"])

    def occupant(self, cell):
        for p in self.players:
            for i, m in enumerate(p["marbles"]):
                if m and m[0] == "t" and m[1] == cell:
                    return p, i
        return None

    def rel(self, owner, cell):
        return (cell - owner["base"]) % TRACK

    def on_own_base(self, owner, i):
        m = owner["marbles"][i]
        return bool(m and m[0] == "t" and m[1] == owner["base"])

    def protected(self, cell):
        """ما ينضرب: على قاعدته، أو قدام جدار."""
        occ = self.occupant(cell)
        if not occ:
            return False
        o, i = occ
        if self.on_own_base(o, i):
            return True
        # جدار: اللي وراه (الخانة اللي قبله) فيها كرة → هذا محمي
        return self.occupant((cell - 1) % TRACK) is not None

    def base_block(self, cell):
        occ = self.occupant(cell)
        return bool(occ and self.on_own_base(*occ))

    def describe(self, owner, i, viewer=None):
        m = owner["marbles"][i]
        who = "كرتك" if viewer is owner else f"كرة {owner['name']}"
        if m is None:
            return f"{who} اللي بالبيت"
        if m[0] == "s":
            return f"{who} اللي بالأمان {m[1]}"
        r = self.rel(owner, m[1])
        return f"{who} عند الخانة {m[1]}" + (f"، باقي لها {75 - r} على الأمان" if viewer is owner or viewer is None else "")

    # ---------------------------------------------------------------- الحركة
    def path(self, owner, i, n, sweep=False):
        """يمشي كرة n خطوة لقدّام. يرجع (الوجهة، قائمة اللي ينضربون) أو None لو ما يصير."""
        m = owner["marbles"][i]
        if m is None:
            return None
        if m[0] == "s":
            dest = m[1] + n
            if dest > 4:
                return None
            for k in range(m[1] + 1, dest + 1):
                if any(x == ("s", k) for x in owner["marbles"]):
                    return None
            return ("s", dest), []
        cell = m[1]
        r = self.rel(owner, cell)
        hits = []
        for step in range(1, n + 1):
            if r + step <= 75:
                c = (cell + step) % TRACK
                last = step == n
                occ = self.occupant(c)
                if occ:
                    o, j = occ
                    if self.on_own_base(o, j):
                        return None        # ما أحد يعدي أو ينزل على كرة على قاعدتها
                    if sweep:
                        hits.append(occ)
                    elif last:
                        if self.protected(c):
                            return None
                        hits.append(occ)
                    elif o is owner:
                        return None        # ما تعدي كرتك
                if last:
                    return ("t", c), hits
            else:
                place = r + step - 75
                if place > 4 or any(x == ("s", place) for x in owner["marbles"]):
                    return None
                if step == n:
                    return ("s", place), hits
        return None

    def back_path(self, owner, i, n):
        m = owner["marbles"][i]
        if not m or m[0] != "t":
            return None
        cell = m[1]
        for step in range(1, n + 1):
            c = (cell - step) % TRACK
            occ = self.occupant(c)
            if occ:
                o, j = occ
                if self.on_own_base(o, j):
                    return None
                if step == n:
                    if self.protected(c):
                        return None
                    return ("t", c), [occ]
                if o is owner:
                    return None
        return ("t", (cell - n) % TRACK), []

    def out_ok(self, owner):
        if None not in owner["marbles"]:
            return None
        if any(self.on_own_base(owner, i) for i in range(4)):
            return None
        occ = self.occupant(owner["base"])
        if occ and self.protected(owner["base"]):
            return None
        return [occ] if occ else []

    def apply(self, owner, i, dest, hits, mover, how):
        """ينفذ الحركة ويرجع وصف."""
        texts, sfx = [], []
        for o, j in hits:
            o["marbles"][j] = None
            if o is owner and j == i:
                continue
            if self.same_team(o, mover):
                texts.append(f"ورجعت كرة {o['name']} للبيت")
                sfx.append("own_hit")
            else:
                texts.append(f"وأكلت كرة {o['name']}")
                sfx.append("capture")
        owner["marbles"][i] = dest
        if dest[0] == "s":
            texts.append(f"ودخلت الأمان {dest[1]}")
            sfx.append("safe")
        return how + (("، " + "، ".join(texts)) if texts else "") + ".", sfx

    # ---------------------------------------------------------------- الخيارات
    def moves_for(self, p, ci, card):
        """كل الحركات لورقة. ترجع [(id, label)]."""
        out = []
        own = self.controlled(p)
        idx = [i for i in range(4)]
        tag = f"{ci}"

        def lbl(owner, i):
            return self.describe(owner, i, p)

        def fwd(n, extra=""):
            for i in idx:
                if own["marbles"][i] is None:
                    continue
                res = self.path(own, i, n)
                if res:
                    dest, hits = res
                    tail = self.dest_text(own, dest, hits, p)
                    out.append((f"{tag}:f:{i}:{n}", f"{lbl(own, i)}، تمشي {steps_word(n)}{extra}{tail}"))
        if card in ("A", "K"):
            hits = self.out_ok(own)
            if hits is not None:
                t = " وتاكل " + self.who(hits[0][0], p) if hits else ""
                out.append((f"{tag}:out", f"طلّع كرة على قاعدتك{t}"))
        if card == "A":
            fwd(1)
            fwd(11)
        elif card in ("2", "3", "6", "8", "9"):
            fwd(int(card))
        elif card == "Q":
            fwd(12)
        elif card == "10":
            fwd(10)
            if self.complex:
                nxt = self.next_with_cards(p)
                if nxt:
                    out.append((f"{tag}:burn10", f"خلّ {nxt['name']} يحرق ورقة ويضيع دوره"))
        elif card == "5":
            if not self.complex:
                fwd(5)
            else:
                for o in self.players:
                    for i in range(4):
                        m = o["marbles"][i]
                        if not m or m[0] != "t" or self.on_own_base(o, i):
                            continue
                        res = self.path(o, i, 5)
                        if not res:
                            continue
                        dest, hits = res
                        if dest[0] == "s" and not self.same_team(o, p):
                            continue
                        tail = self.dest_text(o, dest, hits, p)
                        out.append((f"{tag}:five:{o['seat']}:{i}", f"{self.describe(o, i, p)}، تمشي خمس{tail}"))
        elif card == "4":
            for i in idx:
                res = self.back_path(own, i, 4)
                if res:
                    dest, hits = res
                    tail = f" وتاكل {self.who(hits[0][0], p)}" if hits else ""
                    out.append((f"{tag}:b:{i}", f"{lbl(own, i)}، ترجع أربع لورا للخانة {dest[1]}{tail}"))
        elif card == "7":
            fwd(7)
            for a in idx:
                for b in idx:
                    if a == b or own["marbles"][a] is None or own["marbles"][b] is None:
                        continue
                    for k in range(1, 7):
                        if self.split_legal(own, a, k, b, 7 - k):
                            out.append((f"{tag}:s:{a}:{k}:{b}",
                                        f"قسّم السبع: {lbl(own, a)} {steps_word(k)}، وبعدها {lbl(own, b)} {steps_word(7 - k)}"))
        elif card == "J":
            for i in idx:
                m = own["marbles"][i]
                if not m or m[0] != "t" or self.on_own_base(own, i) or self.protected(m[1]):
                    continue
                for o in self.players:
                    if o is own:
                        continue
                    for j in range(4):
                        x = o["marbles"][j]
                        if not x or x[0] != "t" or self.protected(x[1]):
                            continue
                        out.append((f"{tag}:j:{i}:{o['seat']}:{j}",
                                    f"بدّل {lbl(own, i)} مع {self.describe(o, j, p)}"))
        elif card == "K":
            if self.complex:
                for i in idx:
                    if own["marbles"][i] is None:
                        continue
                    res = self.path(own, i, 13, sweep=True)
                    if res:
                        dest, hits = res
                        names = "، ".join(self.who(o, p) for o, _ in hits)
                        out.append((f"{tag}:k:{i}", f"{lbl(own, i)}، تمشي ثلاثطعش وتكنس "
                                    + (f"كل اللي في طريقها: {names}" if hits else "الطريق، ما فيه أحد")))
        return out

    def who(self, o, viewer):
        return "كرتك" if o is viewer else f"كرة {o['name']}"

    def dest_text(self, owner, dest, hits, viewer):
        t = f"، توصل الأمان {dest[1]}" if dest[0] == "s" else f" للخانة {dest[1]}"
        if hits:
            t += " وتاكل " + "، ".join(self.who(o, viewer) for o, _ in hits)
        return t

    def split_legal(self, own, a, k, b, k2):
        res = self.path(own, a, k)
        if not res:
            return False
        saved = [list(x["marbles"]) for x in self.players]
        dest, hits = res
        for o, j in hits:
            o["marbles"][j] = None
        own["marbles"][a] = dest
        ok = own["marbles"][b] is not None and self.path(own, b, k2) is not None
        for x, s in zip(self.players, saved):
            x["marbles"] = s
        return ok

    def next_with_cards(self, p):
        n = len(self.players)
        for k in range(1, n):
            o = self.players[(self.players.index(p) + k) % n]
            if o["hand"]:
                return o
        return None

    def all_moves(self, p):
        """{رقم الورقة: [(id, label)]}"""
        res = {}
        seen = set()
        for ci, card in enumerate(p["hand"]):
            if card in seen:
                continue          # ورقتين نفس الرقم: نفس الحركات
            seen.add(card)
            mv = self.moves_for(p, ci, card)
            if mv:
                res[ci] = mv
        return res

    def options(self, p):
        if self.force_burn == p["name"]:
            return [{"id": f"burn:{ci}", "label": f"احرق {card_name(c)}", "group": "لازم تحرق ورقة"}
                    for ci, c in enumerate(p["hand"])]
        moves = self.all_moves(p)
        if moves:
            opts = []
            for ci, mv in moves.items():
                grp = f"{card_name(p['hand'][ci])}"
                for mid, label in mv:
                    opts.append({"id": mid, "label": label, "group": grp, "card": ci})
            return opts
        has_out = any(m is not None for m in self.controlled(p)["marbles"])
        if has_out:
            return [{"id": f"burn:{ci}", "label": f"احرق {card_name(c)}", "group": "ما عندك حركة، احرق ورقة"}
                    for ci, c in enumerate(p["hand"])]
        return [{"id": "burnall", "label": "ما عندك إكّة ولا شايب. تنحرق كل أوراقك وتطلع لين التوزيعة الجاية"}]

    def hand_text(self, p):
        return "، ".join(card_name(c) for c in p["hand"]) or "ما عندك أوراق"

    def title(self, p):
        if self.force_burn == p["name"]:
            return "انلعب عليك عشرة! لازم تحرق ورقة وتضيع دورك"
        return f"دورك. أوراقك: {self.hand_text(p)}"

    # ---------------------------------------------------------------- الأدوار
    def push_state(self):
        # كل واحد يشوف أوراقه بس
        for p in self.players:
            self.emit(p["name"], {"t": "state", "state": self.state(p["name"])})

    def state(self, viewer=None):
        return {"game": "jackaroo", "phase": self.phase, "complex": self.complex, "teams": self.teams,
                "turn": self.players[self.turn]["name"] if self.phase == "turn" else None,
                "winner": self.winner, "last_card": self.last_card, "deck": len(self.deck),
                "players": [{"name": p["name"], "bot": p["bot"], "fem": p["fem"], "alive": True, "seat": p["seat"],
                             "color": p["color"], "cards": len(p["hand"]),
                             "hand": p["hand"] if (viewer is None or viewer == p["name"]) else [],
                             "marbles": p["marbles"], "finished": self.finished(p)} for p in self.players]}

    def begin_turn(self):
        if self.phase == "over":
            return
        # لو كل الأيادي فاضية: توزيعة جديدة، ويبدأ اللي بعد الموزع السابق
        if all(not p["hand"] for p in self.players):
            self.dealer = (self.dealer + 1) % len(self.players)
            self.deal()
            self.turn = self.dealer
        p = self.players[self.turn]
        if not p["hand"]:
            return self.end_turn()
        self.emit(None, {"t": "turn_of", "name": p["name"]})
        self.ask(p, self.title(p), self.options(p))

    def end_turn(self):
        if self.phase == "over":
            return
        self.deadline = None
        if self.force_burn:
            self.turn = self.players.index(self.player(self.force_burn))
            p = self.players[self.turn]
            self.emit(None, {"t": "turn_of", "name": p["name"]})
            return self.ask(p, self.title(p), self.options(p))
        self.turn = (self.turn + 1) % len(self.players)
        self.begin_turn()

    def act(self, name, action):
        p = self.current()
        if not p or p["name"] != name:
            return "مو دورك."
        if action not in {o["id"] for o in self.options(p)}:
            return "هذي الحركة مو متاحة الحين."
        self.do(p, action)
        return None

    def play_card(self, p, ci):
        c = p["hand"].pop(ci)
        self.discard.append(c)
        return c

    def do(self, p, action):
        own = self.controlled(p)
        parts = action.split(":")
        if action == "burnall":
            burned = "، ".join(card_name(c) for c in p["hand"])
            self.discard += p["hand"]
            p["hand"] = []
            self.last_card = f"{p['name']} {g(p, 'حرق كل أوراقه', 'حرقت كل أوراقها')}: {burned}"
            self.say(f"{p['name']} ما عنده إكّة ولا شايب، {g(p, 'انحرقت أوراقه', 'انحرقت أوراقها')}: {burned}.",
                     sfx=["burn"])
            return self.after_move(p)
        if parts[0] == "burn":
            c = self.play_card(p, int(parts[1]))
            forced = self.force_burn == p["name"]
            self.force_burn = None
            self.last_card = f"{p['name']} {g(p, 'حرق', 'حرقت')} {card_name(c)}"
            self.say(f"{p['name']} {g(p, 'حرق', 'حرقت')} {card_name(c)}" + (f"، {g(p, 'وضاع دوره', 'وضاع دورها')}." if forced else "."),
                     sfx=["burn"])
            return self.after_move(p)
        ci = int(parts[0])
        card = p["hand"][ci]
        kind = parts[1]
        sfx = ["card"]
        name = card_name(card)
        if kind == "out":
            hits = self.out_ok(own)
            self.play_card(p, ci)
            i = own["marbles"].index(None)
            txt, s2 = self.apply(own, i, ("t", own["base"]), hits or [], p,
                                 f"{p['name']} {g(p, 'لعب', 'لعبت')} {name} {g(p, 'وطلّع', 'وطلّعت')} كرة {own['color']}")
            sfx += ["out"] + s2
        elif kind == "f":
            i, n = int(parts[2]), int(parts[3])
            dest, hits = self.path(own, i, n)
            self.play_card(p, ci)
            txt, s2 = self.apply(own, i, dest, hits, p, f"{p['name']} {g(p, 'لعب', 'لعبت')} {name}، "
                                 f"{g(p, 'ومشّى', 'ومشّت')} كرة {own['color']} {steps_word(n)}" + (f" للخانة {dest[1]}" if dest[0] == "t" else ""))
            sfx += [self.step_sfx(p)] + s2
        elif kind == "b":
            i = int(parts[2])
            dest, hits = self.back_path(own, i, 4)
            self.play_card(p, ci)
            txt, s2 = self.apply(own, i, dest, hits, p, f"{p['name']} {g(p, 'لعب', 'لعبت')} أربع، "
                                 f"{g(p, 'ورجّع', 'ورجّعت')} كرة {own['color']} لورا للخانة {dest[1]}")
            sfx += ["back"] + s2
        elif kind == "five":
            o = next(x for x in self.players if x["seat"] == int(parts[2]))
            j = int(parts[3])
            dest, hits = self.path(o, j, 5)
            self.play_card(p, ci)
            txt, s2 = self.apply(o, j, dest, hits, p, f"{p['name']} {g(p, 'لعب', 'لعبت')} خمس على كرة {o['name']}"
                                 + (f"، ووصلت الخانة {dest[1]}" if dest[0] == "t" else ""))
            sfx += [self.step_sfx(p)] + s2
        elif kind == "s":
            a, k, b = int(parts[2]), int(parts[3]), int(parts[4])
            self.play_card(p, ci)
            d1, h1 = self.path(own, a, k)
            t1, s1 = self.apply(own, a, d1, h1, p, f"{p['name']} {g(p, 'قسّم', 'قسّمت')} السبع: كرة {steps_word(k)}")
            d2, h2 = self.path(own, b, 7 - k)
            t2, s2b = self.apply(own, b, d2, h2, p, f"وكرة ثانية {steps_word(7 - k)}")
            txt = t1[:-1] + "، " + t2
            sfx += [self.step_sfx(p)] + s1 + s2b
        elif kind == "j":
            i, seat, j = int(parts[2]), int(parts[3]), int(parts[4])
            o = next(x for x in self.players if x["seat"] == seat)
            self.play_card(p, ci)
            a, b = own["marbles"][i], o["marbles"][j]
            own["marbles"][i], o["marbles"][j] = b, a
            txt = f"{p['name']} {g(p, 'لعب', 'لعبت')} ولد، {g(p, 'وبدّل', 'وبدّلت')} كرة {own['color']} مع كرة {o['name']}."
            sfx += ["swap"]
        elif kind == "k":
            i = int(parts[2])
            dest, hits = self.path(own, i, 13, sweep=True)
            self.play_card(p, ci)
            txt, s2 = self.apply(own, i, dest, hits, p, f"{p['name']} {g(p, 'لعب', 'لعبت')} شايب {g(p, 'ومشى', 'ومشت')} ثلاثطعش {g(p, 'يكنس', 'تكنس')}")
            sfx += ["sweep"] + s2
        elif kind == "burn10":
            self.play_card(p, ci)
            nxt = self.next_with_cards(p)
            self.force_burn = nxt["name"]
            txt = f"{p['name']} {g(p, 'لعب', 'لعبت')} عشرة على {nxt['name']}! لازم {g(nxt, 'يحرق', 'تحرق')} ورقة."
            sfx += ["burn10"]
        self.last_card = txt
        self.say(txt, sfx=sfx)
        self.after_move(p)

    def step_sfx(self, p):
        return "step_b" if p["seat"] % 2 else "step_a"

    def after_move(self, p):
        # فوز؟
        if self.teams:
            for team in ((0, 2), (1, 3)):
                mem = [x for x in self.players if x["seat"] in team]
                if all(self.finished(x) for x in mem):
                    names = [x["name"] for x in mem]
                    return self.finish_game(names, f"{' و'.join(names)} دخّلوا كل كراتهم! هم الفايزين!")
        else:
            for x in self.players:
                if self.finished(x):
                    return self.finish_game([x["name"]], f"{x['name']} {g(x, 'دخّل', 'دخّلت')} كل كراته الأربع! "
                                            f"{x['name']} {g(x, 'هو الفائز', 'هي الفائزة')}!")
        self.push_state()
        self.next_time = time.time() + PACE
        self.end_turn()

    # ---------------------------------------------------------------- البوت
    def progress(self, owner, m):
        if m is None:
            return -10
        if m[0] == "s":
            return 80 + m[1]
        return self.rel(owner, m[1])

    def score_option(self, p, oid):
        """تقييم بسيط: يجرب الحركة على نسخة ويقيس."""
        snap = [(x, list(x["marbles"]), list(x["hand"])) for x in self.players]
        saved = (self.force_burn, self.last_card, list(self.discard))
        emit = self.emit
        self.emit = lambda to, msg: None
        before = self.evaluate(p)
        orig_after = self.after_move
        self.after_move = lambda q: None
        try:
            self.do(p, oid)
            val = self.evaluate(p) - before
        except Exception:
            val = -999
        self.after_move = orig_after
        for x, m, h in snap:
            x["marbles"], x["hand"] = m, h
        self.force_burn, self.last_card, self.discard = saved
        self.emit = emit
        return val

    def evaluate(self, p):
        v = 0
        for o in self.players:
            sign = 1 if self.same_team(o, p) else -1
            for i, m in enumerate(o["marbles"]):
                v += sign * (self.progress(o, m) + (25 if m is not None else 0) + (40 if m and m[0] == "s" else 0))
        return v

    def bot_choice(self, p):
        opts = [o["id"] for o in self.options(p)]
        if len(opts) == 1:
            return opts[0]
        lvl = p["bot"]
        if opts[0].startswith("burn"):
            # يحرق أقل ورقة فايدة: يخلي الإكّة والشايب
            keep = {"A": 5, "K": 5, "7": 3, "J": 3, "4": 2, "Q": 1}
            return min(opts, key=lambda o: keep.get(p["hand"][int(o.split(":")[1])], 0))
        if lvl == "easy" and self.rng.random() < 0.5:
            return self.rng.choice(opts)
        scored = [(self.score_option(p, o), o) for o in opts]
        if lvl == "hard":
            # ما يحرق إكّة أو شايب على حركة بسيطة لو فيه ورقة ثانية تسوي نفسها
            def pen(o):
                c = p["hand"][int(o.split(":")[0])] if o[0].isdigit() else ""
                return 6 if c in ("A", "K") and not o.endswith(":out") else 0
            scored = [(s - pen(o), o) for s, o in scored]
        scored.sort(key=lambda x: -x[0])
        return scored[0][1]

    def tick(self, now=None):
        now = now or time.time()
        if self.phase == "over" or now < self.next_time:
            return
        p = self.current()
        if not p:
            return
        if p["bot"]:
            self.next_time = now + PACE
            self.do(p, self.bot_choice(p))
        elif self.deadline and now >= self.deadline:
            self.say(f"خلص وقت {p['name']}، وانلعبت عنه حركة.")
            self.do(p, self.bot_choice(p))


# ============================================================================ أونو (مثل RS Games)
UNO_COLORS = ["Y", "R", "G", "B"]                 # الترتيب: أصفر، أحمر، أخضر، أزرق
UNO_COL_AR = {"Y": "أصفر", "R": "أحمر", "G": "أخضر", "B": "أزرق", "W": ""}
UNO_VAL_AR = {"S": "منع", "V": "عكس", "D2": "اسحب ٢", "W": "جوكر", "W4": "جوكر اسحب ٤"}
UNO_ORDER = {v: i for i, v in enumerate([str(n) for n in range(10)] + ["S", "V", "D2", "W", "W4"])}
UNO_TARGETS = (200, 300, 500)
UNO_CALL_SECONDS = 3.0


def uno_name(c, chosen=None):
    col, val = c
    if col == "W":
        return UNO_VAL_AR[val] + (f" ({UNO_COL_AR[chosen]})" if chosen else "")
    return f"{UNO_VAL_AR.get(val, val)} {UNO_COL_AR[col]}"


def uno_points(c):
    col, val = c
    if col == "W":
        return 50
    return 20 if val in ("S", "V", "D2") else int(val)


class UnoGame(BaseGame):
    game = "uno"

    def __init__(self, players, target=500, emit=None, timed=True, seed=None):
        super().__init__(players, emit, timed, seed)
        self.target = int(target) if int(target) in UNO_TARGETS else 500
        for p in self.players:
            p["score"] = 0
            p["hand"] = []
        self.dir = 1
        self.dealer = self.rng.randrange(len(self.players))
        self.say(f"بدت أونو! أول واحد يوصل {self.target} نقطة يفوز.", sfx=["shuffle"])
        self.new_round()

    # ---------------------------------------------------------------- أدوات
    def sort_hand(self, p):
        p["hand"].sort(key=lambda c: (UNO_COLORS.index(c[0]) if c[0] in UNO_COLORS else 9, UNO_ORDER[c[1]]))

    def new_deck(self):
        d = []
        for col in UNO_COLORS:
            d.append((col, "0"))
            for v in [str(n) for n in range(1, 10)] + ["S", "V", "D2"]:
                d += [(col, v), (col, v)]
        d += [("W", "W")] * 4 + [("W", "W4")] * 4
        self.rng.shuffle(d)
        return d

    def draw_cards(self, p, n):
        got = []
        for _ in range(n):
            if not self.deck:
                top = self.discard.pop()
                self.deck = self.discard
                self.discard = [top]
                self.rng.shuffle(self.deck)
                if not self.deck:
                    break
            got.append(self.deck.pop())
        p["hand"] += got
        self.sort_hand(p)
        if got and not p["bot"]:
            self.emit(p["name"], {"t": "ev", "text": "سحبت: " + "، ".join(uno_name(c) for c in got) + ".", "sfx": []})
        return got

    def top(self):
        return self.discard[-1]

    def playable(self, c):
        col, val = c
        tcol, tval = self.top()
        if col == "W":
            return True
        return col == self.color or val == tval and tcol != "W"

    def nxt(self, k=1):
        return (self.turn + self.dir * k) % len(self.players)

    # ---------------------------------------------------------------- الجولة
    def new_round(self):
        self.deck = self.new_deck()
        self.discard = []
        self.dir = 1
        self.uno_pending = None      # (اسم، وقت) لاعب عنده ورقة وحدة وما قال أونو
        self.uno_said = set()
        self.drawn = None            # الورقة اللي سحبتها هالدور
        self.challenge = None        # {"from", "victim", "prev_color"}
        self.phase = "turn"
        for p in self.players:
            p["hand"] = [self.deck.pop() for _ in range(7)]
            self.sort_hand(p)
        while True:
            c = self.deck.pop()
            if c[0] != "W" and c[1] not in ("S", "V", "D2"):
                break
            self.deck.insert(0, c)
        self.discard.append(c)
        self.color = c[0]
        self.dealer = (self.dealer + 1) % len(self.players)
        self.turn = (self.dealer + 1) % len(self.players)
        self.say(f"توزيعة جديدة، كل واحد ٧ أوراق. أول ورقة على الطاولة: {uno_name(c)}.", sfx=["deal"])
        for p in self.players:
            if not p["bot"]:
                self.emit(p["name"], {"t": "ev", "text": "أوراقك: " + self.hand_text(p), "sfx": []})
        self.begin_turn()

    def hand_text(self, p):
        return "، ".join(uno_name(c) for c in p["hand"])

    def state(self, viewer=None):
        return {"game": "uno", "phase": self.phase, "target": self.target, "dir": self.dir,
                "turn": self.players[self.turn]["name"] if self.phase in ("turn", "challenge") else None,
                "winner": self.winner, "top": self.top(), "color": self.color, "deck": len(self.deck),
                "players": [{"name": p["name"], "bot": p["bot"], "fem": p["fem"], "alive": True, "score": p["score"],
                             "cards": len(p["hand"]),
                             "hand": p["hand"] if (viewer is None or viewer == p["name"]) else []}
                            for p in self.players]}

    def push_state(self):
        for p in self.players:
            self.emit(p["name"], {"t": "state", "state": self.state(p["name"])})

    def options(self, p):
        if self.phase == "challenge" and self.challenge and self.challenge["victim"] == p["name"]:
            return [{"id": "challenge", "label": f"تحدّى {self.challenge['from']}: يمكن عنده لون يناسب"},
                    {"id": "accept", "label": "اسحب ٤ أوراق بدون تحدي"}]
        opts = []
        if self.drawn is not None:
            c = p["hand"][self.drawn]
            if c[0] == "W":
                for col in UNO_COLORS:
                    opts.append({"id": f"play:{self.drawn}:{col}", "label": f"العبها واختار {UNO_COL_AR[col]}"})
            else:
                opts.append({"id": f"play:{self.drawn}", "label": f"العب {uno_name(c)} اللي سحبتها"})
            opts.append({"id": "keep", "label": "خلّها عندك وخلّص دورك"})
            return opts
        for i, c in enumerate(p["hand"]):
            name = uno_name(c)
            if not self.playable(c):
                continue
            if c[0] == "W":
                for col in UNO_COLORS:
                    opts.append({"id": f"play:{i}:{col}", "label": f"اختار {UNO_COL_AR[col]}", "group": name, "card": i})
            else:
                opts.append({"id": f"play:{i}", "label": name, "group": name, "card": i})
        # ورقتين نفس الشي: وحدة تكفي
        seen, uniq = set(), []
        for o in opts:
            key = (o["group"], o["label"])
            if key in seen:
                continue
            seen.add(key)
            uniq.append(o)
        uniq.append({"id": "draw", "label": "اسحب ورقة", "group": "اسحب ورقة", "card": -1})
        return uniq

    def title(self, p):
        if self.phase == "challenge":
            return f"{self.challenge['from']} لعب عليك جوكر اسحب ٤! تبي تتحداه؟"
        if self.drawn is not None:
            return f"سحبت {uno_name(p['hand'][self.drawn])}، وتنلعب."
        col = f"، واللون المطلوب {UNO_COL_AR[self.color]}" if self.top()[0] == "W" else ""
        return f"دورك. على الطاولة {uno_name(self.top())}{col}. عندك {len(p['hand'])} أوراق"

    def begin_turn(self):
        if self.phase == "over":
            return
        p = self.players[self.turn]
        self.drawn = None
        # فرصة مسك اللي نسى أونو: لين يخلص دور اللي بعده
        if self.uno_pending:
            name, t0, left = self.uno_pending
            self.uno_pending = (name, t0, left - 1) if left > 1 else None
        self.emit(None, {"t": "turn_of", "name": p["name"]})
        self.ask(p, self.title(p), self.options(p))

    def advance(self, skip=0):
        self.turn = self.nxt(1 + skip)
        self.next_time = time.time() + PACE
        self.begin_turn()

    def act(self, name, action):
        p = self.player(name)
        if not p:
            return "مو لاعب."
        if action == "uno":
            return self.call_uno(p)
        cur = self.players[self.turn]
        if self.phase == "over" or cur["name"] != name:
            return "مو دورك."
        if action not in {o["id"] for o in self.options(p)}:
            return "هالورقة ما تنلعب الحين."
        self.do(p, action)
        return None

    def call_uno(self, p):
        """زر يو: تقول أونو، أو تمسك واحد نسى يقولها."""
        if len(p["hand"]) == 1 and p["name"] not in self.uno_said:
            self.uno_said.add(p["name"])
            if self.uno_pending and self.uno_pending[0] == p["name"]:
                self.uno_pending = None
            self.say(f"{p['name']}: أونو!", sfx=["uno"])
            return None
        if self.uno_pending and self.uno_pending[0] != p["name"]:
            victim = self.player(self.uno_pending[0])
            self.uno_pending = None
            self.say(f"{p['name']} {g(p, 'مسك', 'مسكت')} {victim['name']} ما قال أونو! "
                     f"{g(victim, 'يسحب', 'تسحب')} ٣ أوراق.", sfx=["catch"])
            self.draw_cards(victim, 3)
            self.push_state()
            return None
        return "ما فيه أحد تمسكه."

    def do(self, p, action):
        parts = action.split(":")
        if action == "challenge" or action == "accept":
            ch = self.challenge
            self.challenge = None
            self.phase = "turn"
            src = self.player(ch["from"])
            if action == "accept":
                self.say(f"{p['name']} {g(p, 'سحب', 'سحبت')} ٤ أوراق.", sfx=["draw"])
                self.draw_cards(p, 4)
                return self.advance()
            guilty = any(c[0] == ch["prev_color"] for c in src["hand"])
            if guilty:
                self.say(f"{p['name']} {g(p, 'تحدى', 'تحدت')} وطلع صح! {src['name']} كان عنده {UNO_COL_AR[ch['prev_color']]}، "
                         f"{g(src, 'يسحب', 'تسحب')} هو ٤.", sfx=["challenge", "catch"])
                self.draw_cards(src, 4)
                self.begin_turn()            # الضحية تلعب دورها عادي
            else:
                self.say(f"{p['name']} {g(p, 'تحدى', 'تحدت')} وطلع غلط! {g(p, 'يسحب', 'تسحب')} ٦ ويضيع دوره.",
                         sfx=["challenge", "buzz"])
                self.draw_cards(p, 6)
                self.advance()
            return
        if action == "draw":
            got = self.draw_cards(p, 1)
            self.say(f"{p['name']} {g(p, 'سحب', 'سحبت')} ورقة.", sfx=["draw"])
            if got and self.playable(got[0]):
                self.drawn = p["hand"].index(got[0])
                self.ask(p, self.title(p), self.options(p), again=True)
            else:
                self.push_state()
                self.advance()
            return
        if action == "keep":
            self.say(f"{p['name']} {g(p, 'خلّى', 'خلّت')} الورقة عنده." if not p.get("fem") else f"{p['name']} خلّت الورقة عندها.")
            return self.advance()
        i = int(parts[1])
        c = p["hand"].pop(i)
        prev_color = self.color
        self.discard.append(c)
        self.color = parts[2] if c[0] == "W" else c[0]
        self.drawn = None
        sfx = {"S": ["skip"], "V": ["reverse"], "D2": ["draw2"], "W": ["wild"], "W4": ["wild4"]}.get(c[1], ["card"])
        extra = f" واختار {UNO_COL_AR[self.color]}" if c[0] == "W" else ""
        self.say(f"{p['name']} {g(p, 'لعب', 'لعبت')} {uno_name(c)}{extra}.", sfx=sfx)
        # أونو
        if len(p["hand"]) == 1:
            if p["bot"]:
                if self.rng.random() < {"easy": 0.75, "medium": 0.92, "hard": 1.0}.get(p["bot"], 1):
                    self.uno_said.add(p["name"])
                    self.say(f"{p['name']}: أونو!", sfx=["uno"])
                else:
                    self.uno_pending = (p["name"], time.time(), 2)
            elif p["name"] not in self.uno_said:
                self.uno_pending = (p["name"], time.time(), 2)
        else:
            self.uno_said.discard(p["name"])
            if self.uno_pending and self.uno_pending[0] == p["name"]:
                self.uno_pending = None
        if not p["hand"]:
            return self.end_round(p)
        n = len(self.players)
        if c[1] == "S":
            nx = self.players[self.nxt()]
            self.say(f"{nx['name']} {g(nx, 'انمنع', 'انمنعت')} من دوره." if not nx.get("fem") else f"{nx['name']} انمنعت من دورها.")
            return self.advance(skip=1)
        if c[1] == "V":
            self.dir *= -1
            if n == 2:
                return self.advance(skip=1)
            self.say("انعكس اتجاه اللعب.")
            return self.advance()
        if c[1] == "D2":
            nx = self.players[self.nxt()]
            self.say(f"{nx['name']} {g(nx, 'يسحب', 'تسحب')} ورقتين و{g(nx, 'يضيع دوره', 'يضيع دورها')}.")
            self.draw_cards(nx, 2)
            return self.advance(skip=1)
        if c[1] == "W4":
            vic = self.players[self.nxt()]
            self.turn = self.nxt()
            self.phase = "challenge"
            self.challenge = {"from": p["name"], "victim": vic["name"], "prev_color": prev_color}
            self.emit(None, {"t": "turn_of", "name": vic["name"]})
            self.ask(vic, self.title(vic), self.options(vic))
            return
        self.advance()

    def end_round(self, p):
        pts = sum(uno_points(c) for o in self.players for c in o["hand"])
        p["score"] += pts
        self.say(f"{p['name']} {g(p, 'خلّص', 'خلّصت')} أوراقه!" if not p.get("fem") else f"{p['name']} خلّصت أوراقها!",
                 sfx=["round_win"])
        self.say(f"{g(p, 'أخذ', 'أخذت')} {pts} نقطة من أوراق الباقين. " + "، ".join(
            f"{o['name']} {o['score']}" for o in sorted(self.players, key=lambda x: -x["score"])) + ".")
        if p["score"] >= self.target:
            return self.finish_game([p["name"]], f"{p['name']} {g(p, 'وصل', 'وصلت')} {p['score']} نقطة! "
                                    f"{p['name']} {g(p, 'هو الفائز', 'هي الفائزة')}!")
        self.phase = "between"
        self.push_state()
        self.next_time = time.time() + 6
        self.say("الجولة الجاية بعد ٦ ثواني.")

    # ---------------------------------------------------------------- البوت
    def bot_choice(self, p):
        opts = [o["id"] for o in self.options(p)]
        if "challenge" in opts:
            return "challenge" if (p["bot"] == "hard" and self.rng.random() < 0.4) or self.rng.random() < 0.15 else "accept"
        if self.drawn is not None:
            plays = [o for o in opts if o.startswith("play")]
            return self.best_color(p, plays) if len(plays) > 1 else plays[0]
        plays = [o for o in opts if o.startswith("play")]
        if not plays:
            return "draw"
        lvl = p["bot"]
        nx = self.players[self.nxt()]

        def value(o):
            c = p["hand"][int(o.split(":")[1])]
            v = 0
            if c[0] == "W":
                v -= 30 if lvl != "easy" else 0          # يخلي الجوكر للآخر
            if c[1] in ("S", "D2", "V") and len(nx["hand"]) <= 3:
                v += 25                                    # يهاجم اللي قرب يخلص
            if c[1] == "W4" and len(nx["hand"]) <= 2:
                v += 60
            v += uno_points(c) * 0.3                       # يتخلص من الأوراق الغالية
            # يكمل على لون عنده منه كثير
            v += sum(1 for x in p["hand"] if x[0] == c[0]) * 2
            return v
        if lvl == "easy":
            choice = self.rng.choice(plays)
        else:
            choice = max(plays, key=value)
        if p["hand"][int(choice.split(":")[1])][0] == "W":
            same = [o for o in plays if o.split(":")[1] == choice.split(":")[1]]
            return self.best_color(p, same)
        return choice

    def best_color(self, p, opts):
        cnt = Counter(c[0] for c in p["hand"] if c[0] != "W")
        if not any(o.count(":") == 2 for o in opts):
            return opts[0]
        return max(opts, key=lambda o: cnt.get(o.split(":")[2], 0) if o.count(":") == 2 else -1)

    def tick(self, now=None):
        now = now or time.time()
        if self.phase == "over":
            return
        # بوت يمسك اللي نسى أونو
        if self.uno_pending and now - self.uno_pending[1] > UNO_CALL_SECONDS:
            catchers = [o for o in self.players if o["bot"] and o["name"] != self.uno_pending[0]]
            if catchers and self.rng.random() < 0.02:
                self.call_uno(self.rng.choice(catchers))
        if now < self.next_time:
            return
        if self.phase == "between":
            return self.new_round()
        p = self.players[self.turn]
        if p["bot"]:
            self.next_time = now + PACE
            self.do(p, self.bot_choice(p))
        elif self.deadline and now >= self.deadline:
            self.say(f"خلص وقت {p['name']}.")
            if self.phase == "challenge":
                self.do(p, "accept")
            elif self.drawn is not None:
                self.do(p, "keep")
            else:
                self.do(p, "draw")


# ============================================================================ دومينو (مثل QuentinC)
DOM_LIMITS = (50, 100, 150)


def dom_name(t):
    a, b = t
    if a == b:
        return f"دبل {a}" if a else "دبل صفر"
    return f"{a} و {b}"


class DominoGame(BaseGame):
    game = "domino"

    def __init__(self, players, limit=100, teams=False, emit=None, timed=True, seed=None):
        super().__init__(players, emit, timed, seed)
        n = len(self.players)
        if not 2 <= n <= 4:
            raise ValueError("الدومينو من ٢ لين ٤ لاعبين.")
        self.limit = int(limit) if int(limit) in DOM_LIMITS else 100
        self.teams = bool(teams) and n == 4
        for i, p in enumerate(self.players):
            p["score"] = 0
            p["out"] = False
            p["team"] = i % 2 if self.teams else i
            p["hand"] = []
        self.first_round = True
        self.say(f"بدت الدومينو! اللي يوصل {self.limit} نقطة يطلع، وآخر واحد يبقى يفوز."
                 + (" فريقين: الأول والثالث ضد الثاني والرابع." if self.teams else ""), sfx=["dshuffle"])
        self.new_round()

    def active(self):
        return [p for p in self.players if not p["out"]]

    def hand_text(self, p):
        return "، ".join(dom_name(t) for t in p["hand"]) or "ما عندك قطع"

    def sort_hand(self, p):
        p["hand"].sort(key=lambda t: (t[0] + t[1], t))

    def new_round(self):
        tiles = [(a, b) for a in range(7) for b in range(a, 7)]
        self.rng.shuffle(tiles)
        act = self.active()
        for p in self.players:
            p["hand"] = []
        for p in act:
            p["hand"] = [tiles.pop() for _ in range(7)]
            self.sort_hand(p)
        self.boneyard = tiles
        self.chain = []            # القطع بالترتيب من اليسار لليمين، كل وحدة (يسار، يمين)
        self.passes = 0
        self.phase = "turn"
        self.say(f"توزيعة جديدة، كل واحد ٧ قطع، وباقي في الكومة {len(self.boneyard)}.", sfx=["dshuffle"])
        # يبدأ اللي عنده أكبر دبل
        best = None
        for p in act:
            for t in p["hand"]:
                if t[0] == t[1] and (best is None or t[0] > best[1][0]):
                    best = (p, t)
        if best is None:      # ما أحد عنده دبل: أثقل قطعة
            best = max(((p, t) for p in act for t in p["hand"]), key=lambda x: x[1][0] + x[1][1])
        self.opener = best
        self.turn = self.players.index(best[0])
        for p in act:
            if not p["bot"]:
                self.emit(p["name"], {"t": "ev", "text": "قطعك: " + self.hand_text(p), "sfx": []})
        self.begin_turn()

    def ends(self):
        if not self.chain:
            return None
        return self.chain[0][0], self.chain[-1][1]

    def fits(self, t):
        """وين تركب القطعة: قائمة من 'L' و 'R'."""
        if not self.chain:
            return ["C"]
        l, r = self.ends()
        out = []
        if l in t:
            out.append("L")
        if r in t:
            out.append("R")
        if out == ["L", "R"] and l == r:
            out = ["R"]
        return out

    def state(self, viewer=None):
        return {"game": "domino", "phase": self.phase, "limit": self.limit, "teams": self.teams,
                "turn": self.players[self.turn]["name"] if self.phase == "turn" else None,
                "winner": self.winner, "chain": self.chain, "boneyard": len(self.boneyard),
                "players": [{"name": p["name"], "bot": p["bot"], "fem": p["fem"], "alive": not p["out"],
                             "score": p["score"], "out": p["out"], "cards": len(p["hand"]),
                             "hand": p["hand"] if (viewer is None or viewer == p["name"]) else []}
                            for p in self.players]}

    def push_state(self):
        for p in self.players:
            self.emit(p["name"], {"t": "state", "state": self.state(p["name"])})

    def options(self, p):
        opts = []
        if not self.chain and self.opener and self.opener[0] is p:
            t = self.opener[1]
            return [{"id": f"play:{p['hand'].index(t)}:C", "label": f"ابدأ بـ {dom_name(t)}"}]
        for i, t in enumerate(p["hand"]):
            for side in self.fits(t):
                where = {"L": "على اليسار", "R": "على اليمين", "C": "بالنص"}[side]
                opts.append({"id": f"play:{i}:{side}", "label": where, "group": dom_name(t), "card": i})
        if not opts:
            if self.boneyard:
                opts.append({"id": "draw", "label": f"ما عندك قطعة تركب. اسحب من الكومة، باقي {len(self.boneyard)}"})
            else:
                opts.append({"id": "pass", "label": "ما عندك قطعة تركب والكومة فاضية. باص"})
        return opts

    def title(self, p):
        if not self.chain:
            return "دورك. أنت تبدأ"
        l, r = self.ends()
        return f"دورك. الطرفين: يسار {l}، يمين {r}. عندك {len(p['hand'])} قطع"

    def begin_turn(self):
        if self.phase != "turn":
            return
        p = self.players[self.turn]
        if p["out"]:
            return self.advance()
        self.emit(None, {"t": "turn_of", "name": p["name"]})
        self.ask(p, self.title(p), self.options(p))

    def advance(self):
        n = len(self.players)
        for k in range(1, n + 1):
            q = self.players[(self.turn + k) % n]
            if not q["out"]:
                self.turn = (self.turn + k) % n
                break
        self.next_time = time.time() + PACE
        self.begin_turn()

    def act(self, name, action):
        p = self.current()
        if not p or p["name"] != name:
            return "مو دورك."
        if action not in {o["id"] for o in self.options(p)}:
            return "هالقطعة ما تركب هني."
        self.do(p, action)
        return None

    def place(self, t, side):
        a, b = t
        if side == "C":
            self.chain = [(a, b)]
        elif side == "L":
            l = self.chain[0][0]
            self.chain.insert(0, (a, b) if b == l else (b, a))
        else:
            r = self.chain[-1][1]
            self.chain.append((a, b) if a == r else (b, a))

    def do(self, p, action):
        if action == "draw":
            t = self.boneyard.pop()
            p["hand"].append(t)
            self.sort_hand(p)
            self.say(f"{p['name']} {g(p, 'سحب', 'سحبت')} من الكومة.", sfx=["ddraw"])
            if not p["bot"]:
                self.emit(p["name"], {"t": "ev", "text": f"سحبت {dom_name(t)}.", "sfx": []})
            if self.fits(t):
                self.ask(p, f"سحبت {dom_name(t)}، وتركب!", self.options(p), again=True)
                return
            self.push_state()
            return self.advance()
        if action == "pass":
            self.passes += 1
            self.say(f"{p['name']} {g(p, 'باص', 'باصت')}، ما عنده شي يركب." if not p.get("fem")
                     else f"{p['name']} باصت، ما عندها شي يركب.", sfx=["knock"])
            if self.passes >= len(self.active()):
                return self.end_round(None)
            self.push_state()
            return self.advance()
        _, i, side = action.split(":")
        t = p["hand"].pop(int(i))
        self.place(t, side)
        self.passes = 0
        self.opener = None
        where = {"L": " على اليسار", "R": " على اليمين", "C": ""}[side]
        dbl = t[0] == t[1]
        self.say(f"{p['name']} {g(p, 'حط', 'حطت')} {dom_name(t)}{where}. الطرفين: {self.ends()[0]} و {self.ends()[1]}.",
                 sfx=["dplace_double" if dbl else "dplace"])
        if not p["hand"]:
            return self.end_round(p)
        self.push_state()
        self.advance()

    def pips(self, p):
        if len(p["hand"]) == 1 and p["hand"][0] == (0, 0):
            return 10
        return sum(a + b for a, b in p["hand"])

    def end_round(self, winner):
        act = self.active()
        if winner:
            self.say(f"{winner['name']} {g(winner, 'خلّص', 'خلّصت')} قطعه!" if not winner.get("fem")
                     else f"{winner['name']} خلّصت قطعها!", sfx=["round_win"])
        else:
            self.say("الدومينو انقفل! ما أحد يقدر يلعب.", sfx=["blocked"])
        parts = []
        if self.teams and winner:
            wt = winner["team"]
            for p in act:
                if p["team"] != wt:
                    p["score"] += self.pips(p)
        else:
            for p in act:
                if p is not winner:
                    p["score"] += self.pips(p)
        for p in act:
            parts.append(f"{p['name']} {p['score']}")
        self.say("النقاط: " + "، ".join(parts) + ". الأقل أحسن.")
        for p in act:
            if p["score"] >= self.limit and not p["out"]:
                p["out"] = True
                self.say(f"{p['name']} {g(p, 'وصل', 'وصلت')} {self.limit} و{g(p, 'طلع', 'طلعت')} من اللعبة.", sfx=["out_game"])
        left = self.active()
        if self.teams:
            teams_left = {p["team"] for p in left}
            if len(teams_left) <= 1:
                names = [p["name"] for p in self.players if p["team"] in teams_left]
                return self.finish_game(names, f"{' و'.join(names)} فازوا!")
        elif len(left) <= 1:
            names = [p["name"] for p in left] or [min(self.players, key=lambda x: x["score"])["name"]]
            w = self.player(names[0])
            return self.finish_game(names, f"{w['name']} {g(w, 'هو الفائز', 'هي الفائزة')}!")
        self.phase = "between"
        self.push_state()
        self.next_time = time.time() + 6
        self.say("الجولة الجاية بعد ٦ ثواني.")

    def bot_choice(self, p):
        opts = [o["id"] for o in self.options(p)]
        if len(opts) == 1:
            return opts[0]
        if p["bot"] == "easy":
            return self.rng.choice(opts)

        def value(o):
            _, i, side = o.split(":")
            t = p["hand"][int(i)]
            v = t[0] + t[1] + (4 if t[0] == t[1] else 0)       # يتخلص من الثقيل والدبل
            # يخلي الطرف الجديد رقم عنده منه كثير
            ends = self.ends() or (None, None)
            new_end = (t[1] if (t[0] == (ends[0] if side == "L" else ends[1])) else t[0]) if side != "C" else t[0]
            v += 2 * sum(1 for x in p["hand"] if x != t and new_end in x)
            return v
        return max(opts, key=value)

    def tick(self, now=None):
        now = now or time.time()
        if self.phase == "over" or now < self.next_time:
            return
        if self.phase == "between":
            self.first_round = False
            return self.new_round()
        p = self.current()
        if not p:
            return
        if p["bot"]:
            self.next_time = now + PACE
            self.do(p, self.bot_choice(p))
        elif self.deadline and now >= self.deadline:
            self.say(f"خلص وقت {p['name']}.")
            self.do(p, self.bot_choice(dict(p, bot="medium")))
