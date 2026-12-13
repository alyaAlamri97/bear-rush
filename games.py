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
