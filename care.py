# -*- coding: utf-8 -*-
"""حياة نور وفهد: تربين الطفل من عمر ستة شهور لين خمس سنين.
بيت فيه غرف ومطبخ وحمام، سيارة، سوبرماركت، محل ملابس وألعاب، وحديقة.
كل شي تسوينه يعطيك عملات، وبالعملات تشترين حليب وحفاضات وأكل وملابس وألعاب.
كل شي له صوت حقيقي، وقارئ الشاشة يقول لك وش يصير. أصوات الأطفال بدون كلام."""
import math
import random
import time

import pygame

# ====================================================================== البيانات
KIDS = {
    "nour": {"name": "نور", "fem": True, "color": (255, 140, 180), "love_food": "موز مهروس",
             "hate_food": "خضار مسلوقة"},
    "fahd": {"name": "فهد", "fem": False, "color": (90, 160, 255), "love_food": "رز بالحليب",
             "hate_food": "بيض مقلي"},
}

# العمر: كم نقطة نمو تحتاج كل مرحلة عشان تكبر
STAGES = [
    {"age": "ستة شهور", "grow": 120},
    {"age": "سنة", "grow": 150},
    {"age": "سنتين", "grow": 180},
    {"age": "ثلاث سنين", "grow": 210},
    {"age": "أربع سنين", "grow": 240},
    {"age": "خمس سنين", "grow": None},
]

NEEDS = [("hunger", "الشبع"), ("energy", "النشاط"), ("clean", "النظافة"), ("fun", "المرح"), ("love", "الحنان")]
DECAY = {"hunger": 3.5, "energy": 2.6, "clean": 1.4, "fun": 4.0, "love": 3.0}

ROOMS = {
    "nursery": "غرفة {n}",
    "kitchen": "المطبخ",
    "bathroom": "الحمام",
    "living": "الصالة",
    "door": "باب البيت",
}
HOME_ORDER = ["nursery", "kitchen", "bathroom", "living", "door"]
PLACES = {
    "market": "السوبرماركت",
    "shop": "محل الملابس والألعاب",
    "park": "الحديقة",
    "car": "السيارة",
}
PLACE_AMB = {"market": ("c_amb_market", 0.45), "shop": ("c_amb_mall", 0.35), "park": ("c_amb_park", 0.45),
             "car": ("c_amb_drive", 0.0)}
PHOTO = {"nursery": "nursery", "kitchen": "kitchen", "bathroom": "bathroom", "living": "living",
         "door": "frontdoor", "market": "market", "shop": "clothes", "park": "park", "car": "car"}

# السوبرماركت: (المعرّف، الاسم، السعر، الوصف، أقل عمر، أكبر عمر، وش يضيف)
MARKET = [
    ("milk", "علبة حليب أطفال", 25, "علبة معدنية بيضا وغطاها أزرق، فيها ٣٠ ملعقة حليب، ومعها ملعقة قياس صغيرة.", 0, 2, {"milk": 30}),
    ("diapers", "كيس حفاضات", 20, "كيس فيه ٢٠ حفاض، مقاسها على عمر الطفل، ناعمة وفيها رسمات نجوم.", 0, 2, {"diapers": 20}),
    ("banana", "موز", 5, "أربع حبات موز صفرا ناضجة.", 1, 5, {"banana": 4}),
    ("rice", "رز", 6, "كيس رز أبيض صغير، يكفي خمس طبخات.", 1, 5, {"rice": 5}),
    ("carrots", "جزر", 5, "حزمة جزر برتقالي طازج، تكفي أربع طبخات.", 1, 5, {"carrots": 4}),
    ("eggs", "بيض", 8, "كرتون فيه ست بيضات بنية.", 2, 5, {"eggs": 6}),
    ("apples", "تفاح", 6, "أربع تفاحات حمرا مقرمشة.", 2, 5, {"apples": 4}),
]

# الملابس: (المعرّف، الاسم، السعر، الوصف، أقل عمر، أكبر عمر، لمين: f بنت، m ولد، a الكل)
CLOTHES = [
    ("onesie_pink", "بدلة قطن وردية", 15, "بدلة قطعة وحدة وردية فاتحة، ناعمة، وعلى صدرها أرنب أبيض صغير، وأزرارها من تحت.", 0, 1, "f"),
    ("onesie_blue", "بدلة قطن زرقا", 15, "بدلة قطعة وحدة زرقا فاتحة، فيها نجوم صفرا صغيرة، وأزرارها من تحت.", 0, 1, "m"),
    ("hat_bear", "طاقية دبدوب", 10, "طاقية صوف بنية لها أذنين دبدوب مدورة.", 0, 2, "a"),
    ("socks", "جوارب ملونة", 6, "ثلاث جوز جوارب صغيرة: أحمر وأصفر وأخضر، وتحتها نقاط تمنع التزحلق.", 0, 5, "a"),
    ("dress_yellow", "فستان أصفر", 25, "فستان أصفر مثل الشمس، فيه ورود بيضا صغيرة وشريطة على الخصر.", 1, 3, "f"),
    ("overall_jeans", "سالوبيت جينز", 25, "سالوبيت جينز أزرق بحمالات، وجيب قدام عليه رسمة سيارة حمرا.", 1, 3, "m"),
    ("pajama_stars", "بيجامة النجوم", 20, "بيجامة كحلية فيها قمر ونجوم فضية تلمع في الظلام.", 1, 5, "a"),
    ("dress_princess", "فستان الأميرة", 40, "فستان بنفسجي طويل، تنورته منفوشة وفيها لمعة، وأكمامه قصيرة.", 3, 5, "f"),
    ("tshirt_dino", "تيشيرت الديناصور", 18, "تيشيرت أخضر عليه ديناصور يضحك، وتحته شورت بني.", 3, 5, "m"),
    ("sneakers_light", "جوتي يضوي", 35, "جوتي أبيض، أول ما يمشي فيه تضوي أنوار ملونة في الكعب.", 2, 5, "a"),
    ("jacket", "جاكيت شتوي", 30, "جاكيت أحمر دافي بسحاب، وله كابوس فيه فرو أبيض.", 2, 5, "a"),
]

# الألعاب: (المعرّف، الاسم، السعر، الوصف، أقل عمر)
TOYS_SHOP = [
    ("rattle", "خشخيشة", 8, "خشخيشة بلاستيك مدورة، نصها أحمر ونصها أصفر، وداخلها خرز يخشخش.", 0),
    ("duck", "بطة مطاط", 8, "بطة صفرا صغيرة، منقارها برتقالي، تصفر لما تنعصر، وتطفو في البانيو.", 0),
    ("teddy", "دبدوب", 20, "دبدوب بني ناعم، حجمه نص الطفل، على رقبته شريطة حمرا.", 0),
    ("ball", "كورة", 12, "كورة مطاط ملونة: أزرق وأحمر وأصفر، خفيفة وتنط.", 1),
    ("blocks", "مكعبات", 15, "عشر مكعبات خشب ملونة، على كل وجه حرف أو رسمة حيوان.", 1),
    ("book_animals", "كتاب الحيوانات", 10, "كتاب صفحاته من كرتون سميك، فيه صور حيوانات المزرعة.", 0),
    ("book_sea", "كتاب البحر", 12, "كتاب فيه سمك ملون وأخطبوط وحوت كبير.", 1),
    ("book_space", "كتاب الفضاء", 14, "كتاب فيه صواريخ وكواكب ونجوم.", 3),
]
BOOK_PAGES = {"book_animals": 6, "book_sea": 8, "book_space": 8, "book_rabbit": 6}
BOOK_NAMES = {"book_rabbit": "الأرنب النعسان"}
for _t in TOYS_SHOP:
    if _t[0].startswith("book"):
        BOOK_NAMES[_t[0]] = _t[1]

# الطبخ: (الاسم، أقل عمر، المكون، عدد)
RECIPES = [
    ("موز مهروس", 1, "banana", 1),
    ("رز بالحليب", 1, "rice", 1),
    ("خضار مسلوقة", 1, "carrots", 1),
    ("بيض مقلي", 2, "eggs", 1),
    ("تفاح مقطع", 2, "apples", 1),
]

SONGS = [("نجمة صغيرة", "c_song_twinkle"), ("الأخ جاك", "c_song_jacques"), ("تهويدة برامز", "c_song_brahms")]

HELP = ("حياة الطفل. فوق وتحت تتنقلين بين اللي تقدرين تسوينه في المكان اللي أنتِ فيه، وإنتر تختارين. "
        "داخل أي نشاط: مسافة تسوين الخطوة، يمين ويسار تختارين، إنتر توافقين، وإسكيب توقفين النشاط. "
        "سي يقول حال الطفل وعمره وعملاتك. آي يقول أغراضك في البيت. آر يعيد آخر كلام. "
        "في السوق: مسافة على أي غرض تسمعين وصفه، وإنتر تحطينه في العربة. "
        "كل شي تسوينه للطفل يعطيك عملات، ولما تهتمين فيه زين يكبر. بيج أب وبيج داون للصوت، وإسكيب يوقف اللعبة.")


def ar_num(n):
    return str(n)


# ====================================================================== الأنشطة
class Activity:
    name = ""
    choices = None

    def __init__(self, scene):
        self.s = scene
        self.app = scene.app
        self.kid = scene.kid
        self.step = 0
        self.count = 0
        self.ci = 0
        self.busy = 0.0
        self.done = False

    def say(self, t, interrupt=True):
        self.app.say(t, interrupt=interrupt)

    def snd(self, name, vol=1.0, pan=0.0):
        self.app.sounds.play(name, vol, pan)

    cancelled = False

    def later(self, sec, fn):
        # لو وقفتي النشاط بإسكيب، ما يكمل يتكلم بعدها
        self.s.later(sec, lambda: None if self.cancelled else fn())

    def t(self, fem, masc):
        return fem if self.kid["fem"] else masc

    @property
    def n(self):
        return self.kid["name"]

    @property
    def age(self):
        return self.s.stage

    def start(self):
        pass

    def space(self):
        pass

    def space_up(self):
        pass

    def choose(self, d):
        if not self.choices:
            return
        self.ci = (self.ci + d) % len(self.choices)
        self.snd("tick", 0.5)
        self.say(self.choice_label())

    def choice_label(self):
        return str(self.choices[self.ci])

    def enter(self):
        self.space()

    def number(self, k):
        pass

    def stop(self):
        self.done = True

    def finish(self, coins=0, grow=0, msg=None):
        if msg:
            self.say(msg, interrupt=False)
        self.s.reward(coins, grow)
        self.done = True

    def update(self, dt):
        self.busy = max(0.0, self.busy - dt)


class Steps(Activity):
    """نشاط بخطوات: كل خطوة (كلام، صوت، كم ضغطة، انتظار بعد آخر ضغطة)."""
    STEPS = []

    def steps(self):
        return self.STEPS

    def start(self):
        self.plan = self.steps()
        self.say(self.intro() + self.instr())

    def intro(self):
        return ""

    def instr(self):
        txt, _, n, _ = self.plan[self.step]
        more = {1: " اضغطي مسافة.", 2: " اضغطي مسافة مرتين.", 3: " اضغطي مسافة ثلاث مرات.",
                4: " اضغطي مسافة أربع مرات."}.get(n, f" اضغطي مسافة {n} مرات.")
        return txt.format(n=self.n) + more

    def space(self):
        if self.busy:
            return
        txt, sound, n, wait = self.plan[self.step]
        if sound:
            self.snd(sound, 0.9)
        self.busy = 0.7
        self.count += 1
        self.on_press(self.step, self.count)
        if self.count < n:
            return
        self.count = 0
        self.busy = max(self.busy, wait)
        self.step += 1
        if self.step >= len(self.plan):
            self.later(wait, self.complete)
            return
        self.later(max(0.6, wait), lambda: self.say(self.instr()))

    def on_press(self, step, count):
        pass

    def complete(self):
        self.done = True


# ---------------------------------------------------------------- الحفاض
class Diaper(Steps):
    name = "تغيير الحفاض"
    STEPS = [("نومي {n} على الفرشة.", "c_cloth", 1, 0.5),
             ("افتحي لزقات الحفاض.", "c_velcro", 2, 0.5),
             ("شيلي الحفاض القديم.", "c_diaper", 1, 0.5),
             ("امسحي بالمناديل.", "c_wipe", 3, 0.5),
             ("حطي حفاض جديد.", "c_diaper", 1, 0.5),
             ("سكري اللزقات.", "c_velcro", 2, 0.8)]

    def start(self):
        if self.s.inv.get("diapers", 0) <= 0:
            self.say("خلصت الحفاضات! لازم تشترين كيس من السوبرماركت.")
            self.done = True
            return
        super().start()

    def intro(self):
        return "الحفاض وسخ، وقت التغيير! " if self.s.diaper > 0 else "الحفاض نظيف، بس عادي نغيره. "

    def on_press(self, step, count):
        if step == 1 and count == 2 and random.random() < 0.35:
            self.later(0.3, lambda: self.s.voice("fuss", 0.6))
            self.later(0.4, lambda: self.say(f"{self.n} {self.t('تتلوى', 'يتلوى')}! بشويش.", interrupt=False))

    def complete(self):
        was = self.s.diaper
        self.s.inv["diapers"] -= 1
        self.s.diaper = 0
        self.s.diaper_at = time.time() + random.uniform(150, 260)
        self.s.st["clean"] = min(100, self.s.st["clean"] + 30)
        self.s.st["love"] = min(100, self.s.st["love"] + 4)
        self.later(0.5, lambda: self.s.voice("happy", 0.6))
        left = self.s.inv["diapers"]
        self.finish(8 if was else 2, 6 if was else 1,
                    f"خلصنا! {self.n} {self.t('مرتاحة', 'مرتاح')}. باقي عندك {left} حفاض.")


# ---------------------------------------------------------------- النونية
class Potty(Steps):
    name = "النونية"
    STEPS = [("ساعدي {n} {sit}.", "c_cloth", 1, 2.5),
             ("اسحبي السيفون.", "c_flush", 1, 3.0),
             ("غسّلي اليدين بالمويه والصابون.", "c_pourw", 2, 1.0)]

    def instr(self):
        txt, _, n, _ = self.plan[self.step]
        more = {1: " اضغطي مسافة.", 2: " اضغطي مسافة مرتين."}[n]
        return txt.format(n=self.n, sit=self.t("تقعد على النونية", "يقعد على النونية")) + more

    def complete(self):
        was = self.s.potty
        self.s.potty = 0
        self.s.st["clean"] = min(100, self.s.st["clean"] + 10)
        self.later(0.4, lambda: self.s.voice("happy", 0.7))
        self.finish(8 if was > 50 else 2, 6 if was > 50 else 1,
                    f"شاطر{self.t('ة', '')} يا {self.n}! راحت الحمام لحال{self.t('ها', 'ه')}.")


# ---------------------------------------------------------------- تفريش الأسنان
class Teeth(Steps):
    name = "تفريش الأسنان"
    STEPS = [("حطي معجون على الفرشة.", "c_diaper", 1, 0.5),
             ("فرشي أسنان {n}.", "c_teeth", 4, 0.5),
             ("خلي{t} {n} {rinse}.", "c_pourw", 1, 2.0)]

    def instr(self):
        txt, _, n, _ = self.plan[self.step]
        more = {1: " اضغطي مسافة.", 4: " اضغطي مسافة أربع مرات."}[n]
        return txt.format(n=self.n, t="", rinse=self.t("تمضمض", "يمضمض")) + more

    def complete(self):
        self.s.st["clean"] = min(100, self.s.st["clean"] + 12)
        self.later(0.3, lambda: self.s.voice("happy", 0.5))
        self.finish(5, 3, f"أسنان {self.n} تلمع!")


# ---------------------------------------------------------------- الرضاعة (من المطبخ)
class Bottle(Activity):
    name = "سوي رضاعة"
    AMOUNTS = [60, 90, 120, 150, 180, 210, 240]

    def right_ml(self):
        return {0: 150, 1: 180, 2: 210}.get(self.age, 210)

    def start(self):
        if self.s.inv.get("milk", 0) <= 0:
            self.say("خلص حليب الأطفال! لازم تشترين علبة من السوبرماركت.")
            self.done = True
            return
        self.phase = "fill"
        self.scoops = 0
        self.shaken = 0
        self.drinking = False
        self.drunk = 0.0
        self.quality = 1.0
        self.say(f"بنسوي رضاعة ل{self.n}. أول شي اضغطي مسافة عشان تعبين الغلاية مويه.")

    def space(self):
        if self.busy:
            return
        ph = self.phase
        if ph == "fill":
            self.snd("c_kettle_fill", 0.85)
            self.busy = 6.5
            self.phase = "boil"
            self.later(6.3, lambda: self.say("الغلاية مليانة. اضغطي مسافة عشان تشغلينها."))
        elif ph == "boil":
            self.snd("c_kettle_boil", 0.85)
            self.busy = 12
            self.phase = "cool"
            self.say("الغلاية شغالة... انتظري لين تغلي.")
            self.later(11.5, lambda: self.say("غلت المويه. خليناها تبرد شوي لين تصير دافية."))
            self.later(14.5, self.ask_amount)
        elif ph == "scoop":
            if self.s.inv.get("milk", 0) <= 0:
                return self.say("خلصت ملاعق الحليب في العلبة!")
            self.snd("c_scoop", 0.85)
            self.busy = 0.6
            self.scoops += 1
            self.s.inv["milk"] -= 1
            self.say(f"{self.scoops}", interrupt=True)
        elif ph == "shake":
            self.snd("c_bshake", 0.85)
            self.busy = 1.2
            self.shaken += 1
            if self.shaken >= 2:
                self.phase = "test"
                self.later(1.3, lambda: self.say("جربي حرارة الحليب على معصمك: اضغطي مسافة."))
        elif ph == "test":
            self.snd("c_pourw", 0.3)
            self.busy = 1.0
            self.phase = "feed"
            self.later(0.8, lambda: self.say(f"دافي ومضبوط. امسكي مسافة وخلي {self.n} {self.t('تشرب', 'يشرب')}، "
                                             "وفكي مسافة لو تبين توقفين."))
        elif ph == "feed":
            if not self.drinking:
                self.drinking = True
                self.next_sip = 0.0
        elif ph == "pat":
            self.snd("c_hug", 0.7)
            self.busy = 0.5
            self.count += 1
            if self.count >= 3:
                self.phase = "end"
                self.later(0.5, lambda: self.s.voice("coo", 0.6))
                good = self.quality >= 1.0
                self.finish(10 if good else 4, 10 if good else 4,
                            f"{self.t('ارتاحت', 'ارتاح')} {self.n}. " + ("رضاعة مضبوطة!" if good else ""))

    def ask_amount(self):
        self.phase = "amount"
        self.choices = [f"{a} مل" for a in self.AMOUNTS]
        self.ci = 3
        self.say(f"كم مل مويه تحطين في الرضاعة؟ يمين ويسار تختارين، وإنتر تصبين. {self.choice_label()}")

    def enter(self):
        if self.busy:
            return
        if self.phase == "amount":
            self.ml = self.AMOUNTS[self.ci]
            self.choices = None
            self.snd("c_pourw", 0.85)
            self.busy = 3.0
            self.phase = "scoop"
            self.later(3.0, lambda: self.say(
                f"صبيتي {self.ml} مل. حطي ملاعق الحليب: كل ملعقة لكل ٣٠ مل. "
                "مسافة تحطين ملعقة، وإنتر لما تخلصين."))
        elif self.phase == "scoop":
            need = self.ml // 30
            right = self.right_ml()
            msgs = []
            if self.scoops != need:
                self.quality -= 0.4
                msgs.append(f"حطيتي {self.scoops} ملاعق، والمفروض {need} عشان {self.ml} مل.")
            if abs(self.ml - right) > 30:
                self.quality -= 0.3
                msgs.append(f"وعلى عمر {self.n} الأحسن تقريباً {right} مل.")
            if not msgs:
                msgs.append("المقادير مضبوطة.")
            self.phase = "shake"
            self.say(" ".join(msgs) + " سكري الرضاعة ورجيها: اضغطي مسافة مرتين.")
        else:
            self.space()

    def space_up(self):
        self.drinking = False

    def update(self, dt):
        super().update(dt)
        if self.phase != "feed" or not self.drinking:
            return
        st = self.s.st
        if self.quality < 1.0 and self.drunk > 0.4 and random.random() < dt * 0.3:
            self.drinking = False
            self.s.voice("fuss", 0.7)
            self.say(f"{self.n} ما {self.t('عجبتها', 'عجبته')} الرضاعة، {self.t('تدفها', 'يدفها')}.")
            self.drunk = 1.0
        self.next_sip -= dt
        if self.next_sip <= 0 and self.drunk < 1.0:
            self.snd("c_drink", 0.75)
            self.next_sip = 2.6
        st["hunger"] = min(100, st["hunger"] + 7 * dt * self.quality)
        st["love"] = min(100, st["love"] + 2 * dt)
        self.s.after_food(dt * 0.3)
        self.drunk = min(1.0, self.drunk + dt / 9)
        if self.drunk >= 1.0 or st["hunger"] >= 99:
            self.drinking = False
            self.phase = "pat"
            self.count = 0
            self.say(f"خلصت الرضاعة. طبطبي على ظهر{self.t('ها', 'ه')}: اضغطي مسافة ثلاث مرات.")


# ---------------------------------------------------------------- الطبخ والأكل
class Cook(Activity):
    name = "اطبخ"

    def start(self):
        self.recipes = [r for r in RECIPES if r[1] <= self.age]
        if not self.recipes:
            self.say(f"{self.n} للحين صغير{self.t('ة', '')}، أكله رضاعة بس.")
            self.done = True
            return
        self.choices = [self.rlabel(r) for r in self.recipes]
        self.phase = "pick"
        self.say(f"وش تطبخين ل{self.n}؟ يمين ويسار تختارين، وإنتر تبدين. {self.choice_label()}")

    def rlabel(self, r):
        have = self.s.inv.get(r[2], 0)
        return f"{r[0]}، {'عندك منه ' + str(have) if have else 'ما عندك مكوناته'}"

    def enter(self):
        if self.busy:
            return
        if self.phase == "pick":
            r = self.recipes[self.ci]
            if self.s.inv.get(r[2], 0) < r[3]:
                return self.say(f"ما عندك مكونات {r[0]}. اشتريها من السوبرماركت.")
            self.dish = r[0]
            self.s.inv[r[2]] -= r[3]
            self.choices = None
            self.plan = self.cook_plan(r[0])
            self.step = 0
            self.count = 0
            self.phase = "cook"
            self.snd("c_fridge", 0.8)
            self.busy = 1.5
            self.later(1.4, lambda: self.say(self.instr()))
        elif self.phase == "feed":
            self.space()
        else:
            self.space()

    def cook_plan(self, dish):
        if dish == "موز مهروس":
            return [("قشري الموزة وقطعيها.", "c_chop", 2, 0.4), ("اهرسيها بالشوكة.", "c_stir", 3, 0.4)]
        if dish == "رز بالحليب":
            return [("ولعي النار.", "c_stove", 1, 1.0), ("صبي الحليب والرز في القدر.", "c_pourw", 1, 2.0),
                    ("حركي القدر وهو يغلي.", "c_stir", 4, 0.6), ("انتظري يبرد شوي، وبعدين اضغطي.", "c_kettle_boil", 1, 3.0)]
        if dish == "خضار مسلوقة":
            return [("قطعي الجزر.", "c_chop", 3, 0.4), ("ولعي النار.", "c_stove", 1, 1.0),
                    ("حطيه في المويه المغلية.", "c_pourw", 1, 2.0), ("حركي، وخليه يستوي.", "c_stir", 2, 2.0)]
        if dish == "بيض مقلي":
            return [("ولعي النار.", "c_stove", 1, 1.0), ("اكسري البيضة في المقلاة.", "c_fry", 1, 3.0),
                    ("قلبيها.", "c_stir", 1, 2.0)]
        return [("قطعي التفاحة قطع صغيرة.", "c_chop", 3, 0.5)]

    def instr(self):
        txt, _, n, _ = self.plan[self.step]
        more = {1: " اضغطي مسافة.", 2: " اضغطي مسافة مرتين.", 3: " اضغطي مسافة ثلاث مرات.",
                4: " اضغطي مسافة أربع مرات."}[n]
        return txt + more

    def space(self):
        if self.busy:
            return
        if self.phase == "cook":
            txt, sound, n, wait = self.plan[self.step]
            self.snd(sound, 0.85)
            self.busy = 0.8
            self.count += 1
            if self.count < n:
                return
            self.count = 0
            self.busy = max(self.busy, wait)
            self.step += 1
            if self.step >= len(self.plan):
                self.later(wait, self.ready)
            else:
                self.later(max(0.7, wait), lambda: self.say(self.instr()))
        elif self.phase == "feed":
            self.bite()

    def ready(self):
        self.phase = "feed"
        self.bites = 0
        self.snd("c_spoon", 0.8)
        self.say(f"{self.dish} جاهز! حطيتيه في الصحن. اضغطي مسافة عشان {'تأكلين' if self.age < 3 else 'تعطين'} {self.n} لقمة.")

    def bite(self):
        st = self.s.st
        self.busy = 1.2
        if st["hunger"] >= 98:
            self.later(0.4, lambda: self.s.voice("fuss", 0.6))
            return self.finish(6, 6, f"{self.n} {self.t('شبعت', 'شبع')}! {self.t('أكلت', 'أكل')} {self.bites} لقمات.")
        if self.dish == self.kid["hate_food"] and random.random() < 0.5:
            self.snd("c_spoon", 0.7)
            self.later(0.4, lambda: self.s.voice("fuss", 0.8))
            st["clean"] = max(0, st["clean"] - 3)
            return self.say(f"{self.n} {self.t('ما تحب', 'ما يحب')} {self.dish}! {self.t('تفته', 'يفته')}. جربي مرة ثانية.")
        self.bites += 1
        self.snd("c_spoon", 0.7)
        crunchy = self.dish in ("تفاح مقطع",)
        self.later(0.45, lambda: self.snd("c_apple" if crunchy else ("c_eat" if random.random() < 0.5 else "c_gulp"), 0.85))
        gain = 14 if self.dish == self.kid["love_food"] else 10
        st["hunger"] = min(100, st["hunger"] + gain)
        st["clean"] = max(0, st["clean"] - 1.5)
        self.s.after_food()
        if self.dish == self.kid["love_food"] and random.random() < 0.45:
            self.later(0.9, lambda: self.s.voice("laugh", 0.6))
        if self.bites % 3 == 0:
            self.say(f"{self.bites} لقمات.", interrupt=False)

    def stop(self):
        if getattr(self, "bites", 0) >= 3:
            self.s.reward(4, 4)
        self.done = True


# ---------------------------------------------------------------- الحمام
class Bath(Activity):
    name = "الاستحمام"

    def start(self):
        self.step = 0
        self.scrubs = 0
        tub = "البانيو الصغير" if self.age < 2 else "البانيو"
        self.say(f"وقت الحمام! اضغطي مسافة عشان تعبين {tub} مويه دافية.")

    def space(self):
        if self.busy:
            return
        st = self.s.st
        if self.step == 0:
            self.busy = 6.5
            self.snd("c_fill", 0.8)
            self.step = 1
            self.later(6.3, lambda: self.say(f"المويه جاهزة. اضغطي مسافة عشان تحطين {self.n} في البانيو."))
        elif self.step == 1:
            self.busy = 2.5
            self.snd("c_getin", 0.9)
            self.step = 2
            self.later(1.8, lambda: self.s.voice("laugh", 0.7))
            self.later(2.4, lambda: self.say(f"{self.t('صوبنيها', 'صوبنيه')}: اضغطي مسافة أربع مرات."))
        elif self.step == 2:
            self.busy = 0.9
            self.snd("c_scrub" if self.scrubs % 2 == 0 else "c_bubble", 0.8)
            self.scrubs += 1
            st["clean"] = min(100, st["clean"] + 9)
            if random.random() < 0.3:
                self.later(0.5, lambda: self.s.voice("happy", 0.5))
            if self.scrubs >= 4:
                self.step = 3
                duck = " وعندك البطة المطاط، اضغطي دي عشان تلعبون فيها." if "duck" in self.s.toys else ""
                self.later(0.9, lambda: self.say(
                    f"مسافة تلعبين {self.t('معها', 'معه')} بالمويه، وإنتر {self.t('تشطفينها', 'تشطفينه')}.{duck}"))
        elif self.step == 3:
            self.busy = 0.8
            self.snd("c_splash", 0.9, random.uniform(-0.4, 0.4))
            st["fun"] = min(100, st["fun"] + 6)
            if random.random() < 0.6:
                self.later(0.4, lambda: self.s.voice("laugh", 0.75))
        elif self.step == 4:
            self.busy = 2.0
            self.snd("c_cloth", 0.9)
            self.later(0.8, lambda: self.snd("c_hug", 0.7))
            st["clean"] = 100
            st["love"] = min(100, st["love"] + 6)
            self.later(1.6, lambda: self.finish(12, 10, f"{self.n} {self.t('نظيفة وريحتها حلوة', 'نظيف وريحته حلوة')}!"))
            self.step = 5

    def number(self, k):
        pass

    def letter(self, k):
        if k == pygame.K_d and self.step == 3 and "duck" in self.s.toys and not self.busy:
            self.busy = 0.6
            self.snd("c_squeak", 0.85)
            self.s.st["fun"] = min(100, self.s.st["fun"] + 4)
            if random.random() < 0.6:
                self.later(0.4, lambda: self.s.voice("laugh", 0.7))
            return True
        return False

    def enter(self):
        if self.step == 3 and not self.busy:
            self.busy = 3.0
            self.snd("c_pour", 0.9)
            self.step = 4
            self.later(2.8, lambda: self.say(f"{self.t('شطفتيها', 'شطفتيه')}. اضغطي مسافة عشان تنشفين بالفوطة."))
        else:
            self.space()


# ---------------------------------------------------------------- النوم
class Sleep(Activity):
    name = "النوم"

    def start(self):
        self.step = 0
        self.rocks = 0
        self.say("وقت النوم. اضغطي مسافة عشان تطفين الليت.")

    def space(self):
        if self.busy:
            return
        st = self.s.st
        if self.step == 0:
            self.snd("c_lightoff", 0.9)
            self.step = 1
            self.busy = 0.5
            where = "المهد" if self.age < 2 else "السرير"
            self.later(0.6, lambda: self.say(f"حطي {self.n} في {where} وغطي{self.t('ها', 'ه')}: مسافة."))
        elif self.step == 1:
            self.snd("c_blanket", 0.8)
            self.busy = 1.8
            self.step = 2
            if self.age < 3:
                self.s.music("c_lullaby", 0.5)
                self.later(1.6, lambda: self.say("صندوق الموسيقى شغال. هزي السرير: اضغطي مسافة على مهلك."))
            else:
                self.later(1.6, lambda: self.say(f"اقعدي جنب{self.t('ها', 'ه')} وطبطبي: اضغطي مسافة على مهلك."))
        elif self.step == 2:
            self.snd("c_creak" if self.age < 3 else "c_hug", 0.5, random.choice((-0.25, 0.25)))
            self.busy = 0.9
            self.rocks += 1
            need = 4 if st["energy"] < 40 else 8 if st["energy"] < 75 else 99
            if st["energy"] >= 75 and self.rocks == 5:
                self.later(0.4, lambda: self.s.voice("laugh", 0.45))
                self.say(f"{self.n} {self.t('مو نعسانة', 'مو نعسان')}، {self.t('تبي', 'يبي')} تلعب! إسكيب ترجعين.")
            elif self.rocks >= need:
                self.step = 3
                self.s.fall_asleep()
                self.s.reward(6, 6)
                self.done = True

    def stop(self):
        if not self.s.asleep:
            self.s.music(None)
            if self.step >= 1:
                self.app.sounds.play("c_lighton", 0.8)
        self.done = True


# ---------------------------------------------------------------- اللبس
class Dress(Activity):
    name = "تلبيس"

    def start(self):
        own = [c for c in CLOTHES if c[0] in self.s.clothes and c[4] <= self.age <= c[5]]
        if not own:
            self.say(f"ما عندك ملابس تناسب عمر {self.n}. روحي محل الملابس والألعاب واشتري.")
            self.done = True
            return
        self.own = own
        self.choices = [c[1] for c in own]
        self.say(f"وش تلبسين {self.n}؟ يمين ويسار تختارين، ومسافة تسمعين الوصف، وإنتر تلبسين. {self.choice_label()}")

    def space(self):
        self.say(self.own[self.ci][3])

    def enter(self):
        if self.busy:
            return
        c = self.own[self.ci]
        self.busy = 2.5
        self.snd("c_cloth", 0.9)
        if c[0] in ("jacket",):
            self.later(0.9, lambda: self.snd("c_zip", 0.8))
        if self.kid["fem"] and self.age >= 1:
            self.later(1.4, lambda: self.snd("c_hairbrush", 0.6))
        self.s.wearing = c[0]
        self.s.st["love"] = min(100, self.s.st["love"] + 5)
        self.s.st["fun"] = min(100, self.s.st["fun"] + 3)
        self.later(2.0, lambda: self.s.voice("happy", 0.7))
        self.later(2.2, lambda: self.finish(4, 3, f"لبستي {self.n} {c[1]}. {c[3]} "
                                                 f"{self.t('تجنن', 'يجنن')}!"))


# ---------------------------------------------------------------- اللعب بالألعاب
class Play(Activity):
    name = "اللعب"
    BASE = ["الغميضة"]

    def start(self):
        opts = []
        if "rattle" in self.s.toys:
            opts.append("الخشخيشة")
        if "duck" in self.s.toys:
            opts.append("البطة اللي تصفر")
        if "teddy" in self.s.toys:
            opts.append("الدبدوب")
        if "ball" in self.s.toys and self.age >= 1:
            opts.append("الكورة")
        if "blocks" in self.s.toys and self.age >= 1:
            opts.append("المكعبات")
        if self.age < 2:
            opts.append("بيكابو")
        if not opts:
            opts.append("بيكابو")
        self.choices = opts
        self.tower = 0
        self.hidden = None
        self.say(f"وقت اللعب! يمين ويسار تختارين اللعبة، ومسافة تلعبين فيها. {self.choice_label()}")

    def choose(self, d):
        self.tower = 0
        self.hidden = None
        super().choose(d)

    def happy(self, amount, chance=0.6, vol=0.75, delay=0.5):
        st = self.s.st
        st["fun"] = min(100, st["fun"] + amount)
        st["energy"] = max(0, st["energy"] - amount * 0.15)
        self.s.play_points += amount
        if random.random() < chance:
            self.later(delay, lambda: self.s.voice("laugh", vol))

    def stop(self):
        pts = self.s.play_points
        self.s.play_points = 0
        if pts >= 10:
            self.s.reward(min(10, int(pts / 5)), min(10, int(pts / 5)))
        self.done = True

    def space(self):
        if self.busy:
            return
        toy = self.choices[self.ci]
        if toy == "الكورة":
            self.busy = 1.6
            pan = random.choice((-0.5, 0.5))
            for i, dt in enumerate((0.0, 0.32, 0.58, 0.78)):
                self.later(dt, lambda i=i: self.snd("c_ball" if i == 0 else "c_bounce", 0.9 - i * 0.18, pan * (1 - i / 4)))
            if random.random() < 0.65:
                self.later(1.05, lambda: self.snd("c_catch", 0.8))
                self.later(1.1, lambda: self.say(f"{self.t('مسكتها', 'مسكها')}!"))
                self.happy(8, 0.8, delay=1.3)
            else:
                if self.age >= 2:
                    self.later(1.0, lambda: self.snd("c_run", 0.6, pan))
                self.later(1.1, lambda: self.say(f"{self.t('طافتها', 'طافته')} الكورة! مرة ثانية."))
                self.happy(4, 0.4, delay=1.3)
        elif toy == "الخشخيشة":
            self.busy = 0.4
            self.snd("c_rattle", 0.85, random.uniform(-0.3, 0.3))
            self.happy(4, 0.35)
        elif toy == "الدبدوب":
            self.busy = 1.2
            self.snd("c_hug", 0.7)
            self.s.st["love"] = min(100, self.s.st["love"] + 3)
            self.happy(3, 0.5)
        elif toy == "المكعبات":
            self.busy = 0.7
            self.tower += 1
            self.snd("c_block", 0.8)
            if self.tower >= random.randint(4, 7):
                self.busy = 1.8
                h = self.tower
                self.later(0.6, lambda: self.snd("c_tower", 0.95))
                self.later(0.7, lambda: self.say(f"{self.n} {self.t('طيحت', 'طيح')} البرج! كان طوله {h} مكعبات."))
                self.happy(12, 1.0, delay=1.0)
                self.tower = 0
            else:
                self.say(f"{self.tower}")
                self.happy(2, 0.1)
        elif toy == "البطة اللي تصفر":
            self.busy = 0.5
            self.snd("c_squeak", 0.85)
            self.happy(4, 0.4)
        elif toy == "بيكابو":
            if self.hidden is None:
                self.hidden = time.time()
                self.snd("c_cloth", 0.7)
                self.say("غطيتي وجهك... اضغطي مسافة عشان تطلعين!")
            else:
                wait = time.time() - self.hidden
                self.hidden = None
                self.busy = 0.8
                self.snd("c_blanket", 0.6)
                big = 1.5 <= wait <= 5
                self.happy(10 if big else 4, 1.0 if big else 0.4, vol=0.9 if big else 0.6, delay=0.25)
                if wait > 5:
                    self.say(f"طولتي! {self.n} {self.t('ملت', 'مل')} شوي.")


# ---------------------------------------------------------------- الغميضة الحقيقية
class HideSeek(Activity):
    """الطفل يركض ويختبي في البيت، وأنتِ تدورين عليه بالصوت."""
    name = "الغميضة"
    SPOTS = {
        "nursery": ["تحت السرير", "داخل الدولاب", "ورا الستارة", "ورا صندوق الألعاب"],
        "kitchen": ["تحت الطاولة", "ورا الثلاجة", "داخل الكبت الكبير"],
        "bathroom": ["داخل البانيو", "ورا الباب", "ورا سلة الغسيل"],
        "living": ["ورا الكنب", "تحت البطانية", "ورا الستارة الكبيرة", "تحت الطاولة"],
    }

    def start(self):
        rooms = [r for r in self.SPOTS if r != self.s.room] if random.random() < 0.75 else list(self.SPOTS)
        self.where = random.choice(rooms)
        self.spot = random.choice(self.SPOTS[self.where])
        self.tries = 0
        self.ci = 0
        self.giggle_t = 6.0
        self.started = time.time()
        self.say(f"غمضي عيونك وعدي! {self.n} {self.t('تركض تختبي', 'يركض يختبي')}...")
        self.snd("c_run", 0.8, 0.0)
        self.later(1.2, lambda: self.snd("c_run", 0.5, random.choice((-0.6, 0.6))))
        self.later(1.0, lambda: self.s.voice("laugh", 0.6))
        self.later(3.5, lambda: self.say(
            "يلا دوري! واحد غرفة الطفل، اثنين المطبخ، ثلاثة الحمام، أربعة الصالة. "
            f"يمين ويسار تختارين مكان في الغرفة، ومسافة تشوفين فيه. اسمعي وين {self.t('تضحك', 'يضحك')}."))
        self.choices = self.SPOTS.get(self.s.room, ["هنا"])

    def number(self, k):
        rooms = ["nursery", "kitchen", "bathroom", "living"]
        if 1 <= k <= 4 and not self.busy:
            r = rooms[k - 1]
            if r == self.s.room:
                return self.say("أنتِ فيها أصلاً.")
            self.s.go_room(r)
            self.choices = self.SPOTS[r]
            self.ci = 0
            self.giggle_t = 1.5

    def space(self):
        if self.busy:
            return
        if self.s.room not in self.SPOTS:
            return
        spot = self.choices[self.ci]
        self.busy = 1.2
        self.tries += 1
        self.snd("c_cloth", 0.7)
        if self.s.room == self.where and spot == self.spot:
            self.busy = 3
            self.later(0.3, lambda: self.s.voice("laugh", 1.0))
            secs = int(time.time() - self.started)
            coins = max(5, 18 - self.tries * 2)
            tries = "من أول محاولة" if self.tries == 1 else f"بعد {self.tries} محاولات"
            self.later(0.4, lambda: self.finish(coins, 10, f"لقيتي {self.n} {spot}! {tries}، وخلال {secs} ثانية."))
            self.s.st["fun"] = min(100, self.s.st["fun"] + 20)
            self.s.st["love"] = min(100, self.s.st["love"] + 5)
        else:
            self.say(f"{spot}... مو هنا.")

    def update(self, dt):
        super().update(dt)
        self.giggle_t -= dt
        if self.giggle_t <= 0:
            self.giggle_t = random.uniform(5, 8)
            if self.s.room == self.where:
                idx = self.SPOTS[self.where].index(self.spot)
                pan = -0.6 + 1.2 * idx / max(1, len(self.SPOTS[self.where]) - 1)
                self.s.voice("laugh", 0.75, pan=pan)
            else:
                self.s.voice("laugh", 0.18, pan=random.choice((-0.8, 0.8)))
        if time.time() - self.started > 180:
            self.later(0.2, lambda: self.s.voice("laugh", 0.9))
            self.finish(3, 3, f"{self.n} {self.t('طلعت', 'طلع')} لحال{self.t('ها', 'ه')} من {self.spot}! "
                              f"{self.t('فازت', 'فاز')} هالمرة.")


# ---------------------------------------------------------------- الدغدغة
class Tickle(Activity):
    name = "الدغدغة"

    def start(self):
        self.streak = 0
        self.last = 0
        self.say(f"{self.t('دغدغيها', 'دغدغيه')}! اضغطي مسافة.")

    def space(self):
        if self.busy:
            return
        self.busy = 0.6
        now = time.time()
        self.streak = self.streak + 1 if now - self.last < 3 else 1
        self.last = now
        st = self.s.st
        self.snd("c_hug", 0.5, random.uniform(-0.3, 0.3))
        if self.streak > 8:
            st["fun"] = max(0, st["fun"] - 3)
            self.later(0.2, lambda: self.s.voice("fuss", 0.7))
            if self.streak == 9:
                self.say(f"بس بس! {self.n} {self.t('تعبت', 'تعب')} من الضحك. {self.t('خليها ترتاح', 'خليه يرتاح')} شوي.")
            return
        st["fun"] = min(100, st["fun"] + 5)
        st["love"] = min(100, st["love"] + 2)
        st["energy"] = max(0, st["energy"] - 1)
        self.s.play_points += 3
        self.s.voice("laugh", 0.6 + min(0.35, self.streak * 0.05))

    def stop(self):
        pts = self.s.play_points
        self.s.play_points = 0
        if pts >= 9:
            self.s.reward(3, 3)
        self.done = True


# ---------------------------------------------------------------- الحضن
class Hug(Activity):
    name = "الحضن"

    def start(self):
        st = self.s.st
        self.snd("c_hug", 0.9)
        st["love"] = min(100, st["love"] + 15)
        k, label, v = self.s.lowest()
        if self.s.crying:
            self.s.calm = 10.0
            self.s.stop_voice()
            if k == "love":
                self.later(1.0, lambda: self.s.voice("coo", 0.7))
                self.say(f"حضنتي {self.n} {self.t('وسكتت', 'وسكت')}. كان {self.t('يبيها', 'يبيه')} حضن بس.")
            else:
                self.later(1.5, lambda: self.s.voice("fuss", 0.6))
                self.say(f"{self.t('هدت', 'هدا')} شوي بحضنك، بس للحين {self.s.reason()}.")
        elif v < 35 and k in ("hunger", "energy"):
            self.later(0.8, lambda: self.s.voice("fuss", 0.6))
            self.say(f"{self.n} {self.t('تتململ', 'يتململ')} في حضنك... {self.s.reason()}.")
        elif random.random() < 0.6:
            self.later(0.7, lambda: self.s.voice("laugh", 0.65))
            self.say(f"حضنتي {self.n} و{self.t('ضحكت', 'ضحك')}!")
        else:
            self.later(0.7, lambda: self.s.voice("coo", 0.6))
            self.say(f"حضنتي {self.n}، {self.t('مستانسة', 'مستانس')} في حضنك.")
        if st["love"] < 100 and getattr(self.s, "hug_t", 0) < time.time():
            self.s.hug_t = time.time() + 60
            self.s.reward(1, 2)
        self.done = True


# ---------------------------------------------------------------- الأغاني والقصص
class Songs(Activity):
    name = "الأغاني"

    def start(self):
        self.choices = [s[0] for s in SONGS]
        self.say(f"الأغاني. اختاري بيمين ويسار، ومسافة تشغلينها. {self.choice_label()}")

    def space(self):
        if self.busy:
            return
        title, key = SONGS[self.ci]
        self.busy = 3
        self.s.music(key, 0.7)
        st = self.s.st
        st["fun"] = min(100, st["fun"] + 10)
        st["love"] = min(100, st["love"] + 5)
        self.s.play_points += 6
        for d in (4, 9, 15):
            if random.random() < 0.6:
                self.later(d, lambda: self.s.voice("happy", 0.45))

    def stop(self):
        self.s.music(None)
        if self.s.play_points >= 6:
            self.s.reward(3, 3)
        self.s.play_points = 0
        self.done = True


class Story(Activity):
    name = "قصة"

    def start(self):
        self.books = [b for b in ["book_rabbit"] + [t[0] for t in TOYS_SHOP if t[0].startswith("book")]
                      if b == "book_rabbit" or b in self.s.toys]
        self.choices = [BOOK_NAMES[b] for b in self.books]
        self.open = False
        self.page = 0
        self.say(f"القصص. اختاري الكتاب بيمين ويسار، وإنتر تفتحينه. {self.choice_label()}")

    def choose(self, d):
        if self.open:
            return self.flip(d)
        super().choose(d)

    def enter(self):
        if self.busy:
            return
        if not self.open:
            self.open = True
            self.page = 1
            self.snd("c_book", 0.9)
            self.say(f"فتحتي {self.choices[self.ci]}. {BOOK_PAGES[self.books[self.ci]]} صفحات. "
                     "مسافة أو يمين تقلبين الصفحة، ويسار ترجعين.")
        else:
            self.flip(1)

    def space(self):
        if self.busy:
            return
        if not self.open:
            return self.enter()
        self.flip(1)

    def flip(self, d):
        if self.busy:
            return
        pages = BOOK_PAGES[self.books[self.ci]]
        if d < 0 and self.page <= 1:
            return self.say("هذي أول صفحة.")
        self.busy = 1.0
        self.snd("c_page", 0.85, 0.2 if d > 0 else -0.2)
        self.page += d
        st = self.s.st
        if d > 0:
            st["love"] = min(100, st["love"] + 2)
            st["fun"] = min(100, st["fun"] + 2)
        if self.page > pages:
            self.later(0.9, lambda: self.snd("c_book", 0.9))
            self.say("خلصت القصة!")
            self.later(1.4, lambda: self.s.voice("happy", 0.6))
            st["love"] = min(100, st["love"] + 6)
            self.open = False
            self.busy = 2.6
            self.s.reward(5, 5)
            self.later(2.5, lambda: self.say(f"اختاري كتاب ثاني بيمين ويسار، أو إسكيب. {self.choice_label()}"))
            return
        self.say(f"صفحة {self.page} من {pages}.")
        if d > 0 and random.random() < 0.45:
            self.later(1.1, lambda: self.s.voice("happy", 0.5))


# ---------------------------------------------------------------- الحديقة
class Swing(Activity):
    name = "المرجيحة"

    def start(self):
        self.pushes = 0
        self.say(f"{self.t('قعّدي', 'قعّد')} {self.n} في المرجيحة. اضغطي مسافة عشان تدفينها، وكل ما دفيتي أكثر طارت أعلى.")

    def space(self):
        if self.busy:
            return
        self.busy = 1.4
        self.pushes += 1
        self.snd("c_swing", min(1.0, 0.45 + self.pushes * 0.06), random.choice((-0.3, 0.3)))
        self.s.st["fun"] = min(100, self.s.st["fun"] + 5)
        self.s.st["energy"] = max(0, self.s.st["energy"] - 0.5)
        self.s.play_points += 4
        if self.pushes > 2 and random.random() < 0.6:
            self.later(0.6, lambda: self.s.voice("laugh", 0.7 + min(0.25, self.pushes * 0.03)))

    def stop(self):
        pts = self.s.play_points
        self.s.play_points = 0
        if pts >= 12:
            self.s.reward(min(10, pts // 5), min(10, pts // 5))
        self.done = True


# ---------------------------------------------------------------- السيارة
class Drive(Activity):
    """تطلعين من البيت بالسيارة، أو ترجعين."""
    name = "السيارة"

    def __init__(self, scene, dest):
        super().__init__(scene)
        self.dest = dest

    def start(self):
        s = self.s
        leaving_home = s.room in ROOMS
        in_car = s.room == "car"
        t = 0.0
        if leaving_home:
            self.snd("c_keys", 0.8)
            self.later(1.2, lambda: self.snd("c_frontdoor", 0.85))
            t = 4.0
        if not in_car:
            self.later(t, lambda: self.snd("c_cardoor", 0.85))
            seat = "كرسي الأطفال" if self.age < 4 else "الكرسي الخلفي"
            self.later(t + 0.5, lambda: self.say(f"حطيتي {self.n} في {seat} وربطتي الحزام.", interrupt=False))
        self.later(t + 2.5, lambda: self.snd("c_engine", 0.85))
        self.later(t + 5.0, lambda: s.set_amb("c_amb_drive", 0.45))
        name = ROOMS.get(self.dest, PLACES.get(self.dest, "")).format(n=self.n) if self.dest != "home" else "البيت"
        self.later(t + 5.5, lambda: self.say(f"في الطريق إلى {name}...", interrupt=False))
        if random.random() < 0.5:
            self.later(t + 8, lambda: s.voice("happy", 0.5))
        self.later(t + 11, lambda: s.set_amb(None))
        self.later(t + 11, lambda: self.snd("c_carpark", 0.8))
        self.later(t + 17.5, lambda: self.snd("c_cardoor", 0.85))
        self.later(t + 19, self.arrive)
        self.busy = 999

    def arrive(self):
        if self.dest == "home":
            self.snd("c_frontdoor", 0.85)
            self.later(4.0, lambda: self.s.enter_place("living"))
        else:
            if self.dest in ("market", "shop"):
                self.snd("c_shopbell", 0.8)
            self.s.enter_place(self.dest)
        self.done = True

    def stop(self):
        pass      # ما ينوقف في نص الطريق


# ---------------------------------------------------------------- الكاشير
class Checkout(Activity):
    name = "الكاشير"

    def start(self):
        self.items = list(self.s.cart)
        self.total = sum(i["price"] for i in self.items)
        self.i = 0
        self.phase = "scan"
        self.snd("c_cart", 0.7)
        self.say(f"وصلتي الكاشير. عندك {len(self.items)} أغراض. اضغطي مسافة عشان الكاشير يمرر كل غرض.")

    def space(self):
        if self.busy:
            return
        if self.phase == "scan":
            it = self.items[self.i]
            self.snd("c_scan", 0.7)
            self.busy = 0.8
            self.say(f"{it['name']}، {it['price']} عملة.")
            self.i += 1
            if self.i >= len(self.items):
                self.phase = "pay"
                self.later(1.2, lambda: self.say(
                    f"المجموع {self.total} عملة، وعندك {self.s.coins}. اضغطي مسافة عشان تدفعين بالفيزا."))
        elif self.phase == "pay":
            self.busy = 4
            self.snd("c_pay", 0.8)
            if self.total > self.s.coins:
                self.later(2.0, lambda: self.snd("buzz", 0.5))
                self.later(2.3, lambda: self.say(
                    f"العملية مرفوضة! ما يكفي رصيدك. ناقصك {self.total - self.s.coins} عملة. "
                    "إسكيب ترجعين وتشيلين شي من العربة."))
                self.phase = "declined"
                return
            self.later(2.2, lambda: self.snd("c_paydone", 0.8))
            self.later(2.6, lambda: self.snd("c_register", 0.7))
            self.later(2.8, lambda: self.say(f"تمت العملية! دفعتي {self.total} عملة. حطي الأغراض في الكيس: اضغطي مسافة."))
            self.s.coins -= self.total
            self.phase = "bag"
            self.bagged = 0
        elif self.phase == "bag":
            self.snd("c_bag", 0.85)
            self.busy = 1.0
            self.bagged += 1
            if self.bagged >= min(3, len(self.items)):
                self.s.buy(self.items)
                self.s.cart = []
                self.later(1.0, lambda: self.say(f"خلاص! الأغراض في الكيس. باقي عندك {self.s.coins} عملة.", interrupt=False))
                self.later(1.2, lambda: setattr(self, "done", True))
                self.phase = "end"


ACT_KEYS = {}


# ====================================================================== المشهد
class CareScene:
    def __init__(self, app, kid_id):
        self.app = app
        self.kid_id = kid_id
        self.kid = KIDS[kid_id]
        saved = (app.profile.get("life") or {}).get(kid_id) or {}
        self.st = {k: float(saved.get(k, 80)) for k, _ in NEEDS}
        self.stage = int(saved.get("stage", 0))
        self.growth = float(saved.get("growth", 0))
        self.coins = int(saved.get("coins", 60))
        self.inv = dict(saved.get("inv") or {"milk": 30, "diapers": 10, "banana": 2})
        self.toys = list(saved.get("toys") or ["rattle"])
        self.clothes = list(saved.get("clothes") or (["onesie_pink"] if self.kid["fem"] else ["onesie_blue"]))
        self.wearing = saved.get("wearing") or self.clothes[0]
        self.diaper = int(saved.get("diaper", 0))
        self.potty = float(saved.get("potty", 0))
        self.diaper_at = time.time() + random.uniform(120, 240)
        self.room = "nursery"
        self.cart = []
        self.asleep = False
        self.act = None
        self.sel = 0
        self.timers = []
        self.voice_t = random.uniform(6, 12)
        self.calm = 0.0
        self.crying = False
        self.mood = "ok"
        self.vch = None
        self.mch = None
        self.ach = None
        self.amb_key = None
        self.save_t = 0.0
        self.paused = False
        self.bob = 0.0
        self.play_points = 0
        self.photos = {}
        self.first = not saved
        self.set_amb("c_amb_home", 0.25)
        k = self.kid
        if self.first:
            msg = (f"هذي {k['name']}، عمر{self.t('ها', 'ه')} {STAGES[0]['age']}. {self.t('بتكبر', 'بيكبر')} معك لين خمس سنين. "
                   f"كل ما اهتميتي في{self.t('ها', 'ه')} جمعتي عملات، وبالعملات تشترين من السوق. "
                   f"عندك ٦٠ عملة، وعلبة حليب فيها ٣٠ ملعقة، وعشر حفاضات. "
                   f"أنتِ في {self.room_name()}. فوق وتحت تختارين، وإنتر تسوين. إف وَن للمساعدة.")
        else:
            msg = (f"رجعتي ل{k['name']}، عمر{self.t('ها', 'ه')} {STAGES[self.stage]['age']}. "
                   f"معك {self.coins} عملة. أنتِ في {self.room_name()}.")
        app.say(msg, interrupt=True)
        self.later(1.5, lambda: self.voice("happy", 0.7))

    def t(self, fem, masc):
        return fem if self.kid["fem"] else masc

    def later(self, sec, fn):
        self.timers.append((time.time() + sec, fn))

    # ------------------------------------------------ الأصوات
    def voice(self, kind, vol=0.8, pan=0.0):
        if self.asleep and kind != "cry":
            return
        big = self.stage >= 3
        if kind == "happy":
            kind = "laugh" if big or random.random() >= 0.65 else "coo"
        if big:
            kind = {"coo": "laugh", "fuss": "cry"}.get(kind, kind)
            if kind == "cry" and vol < 0.7:
                vol *= 0.8
            names = [f"c_{self.kid_id}_big_{kind}", f"c_{self.kid_id}_{kind}"]
        else:
            names = [f"c_{self.kid_id}_{kind}", f"c_{kind}"]
            if kind == "laugh":
                names += [f"c_{self.kid_id}_coo"]
            elif kind == "coo":
                names += [f"c_{self.kid_id}_laugh"]
        lst = None
        for n in names:
            lst = self.app.sounds.snd.get(n)
            if lst:
                break
        if not lst:
            return
        if self.vch and self.vch.get_busy() and kind != "cry":
            return
        snd = random.choice(lst)
        self.vch = snd.play()
        if self.vch:
            v = max(0.0, min(1.0, vol * self.app.sounds.volume))
            l = v * min(1.0, 1 - pan)
            r = v * min(1.0, 1 + pan)
            self.vch.set_volume(l, r)

    def stop_voice(self):
        if self.vch:
            self.vch.fadeout(400)
            self.vch = None

    def music(self, key, vol=0.6):
        if self.mch:
            self.mch.fadeout(800)
            self.mch = None
        if not key:
            return
        lst = self.app.sounds.snd.get(key)
        if lst:
            self.mch = lst[0].play()
            if self.mch:
                v = vol * self.app.sounds.volume
                self.mch.set_volume(v, v)

    def set_amb(self, key, vol=0.4):
        if key == self.amb_key:
            return
        if self.ach:
            self.ach.fadeout(1200)
            self.ach = None
        self.amb_key = key
        if not key:
            return
        lst = self.app.sounds.snd.get(key)
        if lst:
            self.ach = lst[0].play(loops=-1, fade_ms=1500)
            if self.ach:
                v = vol * self.app.sounds.volume
                self.ach.set_volume(v, v)

    # ------------------------------------------------ الحالة
    def after_food(self, amount=1.0):
        if self.stage < 3:
            self.diaper_at -= 6 * amount
        else:
            self.potty = min(100, self.potty + 4 * amount)

    def lowest(self):
        k, label = min(NEEDS, key=lambda n: self.st[n[0]])
        return k, label, self.st[k]

    def reason(self):
        k, label, v = self.lowest()
        if self.stage < 3 and self.diaper == 2:
            return "الحفاض وسخ"
        if self.stage >= 3 and self.potty > 70:
            return self.t("تبي الحمام", "يبي الحمام")
        hints = {"hunger": self.t("جوعانة", "جوعان"), "energy": self.t("نعسانة", "نعسان"),
                 "clean": self.t("تبي تتحمم", "يبي يتحمم"), "fun": self.t("زهقانة، تبي تلعب", "زهقان، يبي يلعب"),
                 "love": self.t("تبي حضن", "يبي حضن")}
        if self.stage < 3 and self.diaper == 1 and v > 40:
            return "الحفاض مبلول"
        return hints[k]

    def status(self):
        parts = [f"{label} {int(self.st[k])}" for k, label in NEEDS]
        name = self.kid["name"]
        if self.stage < 3:
            extra = {0: "الحفاض نظيف", 1: "الحفاض مبلول", 2: "الحفاض وسخ"}[self.diaper]
        else:
            extra = self.t("تبي", "يبي") + " الحمام" if self.potty > 70 else "ما " + self.t("تبي", "يبي") + " الحمام"
        if self.asleep:
            head = f"{name} {self.t('نايمة', 'نايم')}."
        elif self.crying:
            head = f"{name} {self.t('تبكي', 'يبكي')}! {self.reason()}."
        elif self.mood == "fussy":
            head = f"{name} {self.t('متضايقة', 'متضايق')}: {self.reason()}."
        elif self.mood == "happy":
            head = f"{name} {self.t('مستانسة', 'مستانس')}!"
        else:
            head = f"{name} بخير."
        grow = STAGES[self.stage]["grow"]
        if grow:
            pct = int(100 * self.growth / grow)
            g = f"عمر{self.t('ها', 'ه')} {STAGES[self.stage]['age']}، و{pct} بالمية لين {self.t('تكبر', 'يكبر')}."
        else:
            g = f"عمر{self.t('ها', 'ه')} خمس سنين، {self.t('كبرت', 'كبر')}!"
        self.app.say(f"{head} {g} {'، '.join(parts)}، و{extra}. معك {self.coins} عملة. أنتِ في {self.room_name()}.",
                     interrupt=True)

    def inventory(self):
        names = {"milk": "ملعقة حليب", "diapers": "حفاض", "banana": "موز", "rice": "رز", "carrots": "جزر",
                 "eggs": "بيض", "apples": "تفاح"}
        food = [f"{v} {names.get(k, k)}" for k, v in self.inv.items() if v > 0]
        toys = [t[1] for t in TOYS_SHOP if t[0] in self.toys]
        clothes = [c[1] for c in CLOTHES if c[0] in self.clothes]
        wear = next((c[1] for c in CLOTHES if c[0] == self.wearing), "")
        self.app.say(f"في البيت: {'، '.join(food) or 'ما عندك شي'}. الألعاب: {'، '.join(toys) or 'ما فيه'}. "
                     f"الملابس: {'، '.join(clothes) or 'ما فيه'}. {self.t('لابسة', 'لابس')} الحين {wear}. "
                     f"معك {self.coins} عملة.", interrupt=True)

    def reward(self, coins=0, grow=0):
        if coins:
            self.coins += coins
            self.later(0.8, lambda: self.app.sounds.play("c_coins", 0.6))
            self.later(1.0, lambda: self.app.say(f"كسبتي {coins} عملة.", interrupt=False))
        if grow and STAGES[self.stage]["grow"]:
            avg = sum(self.st.values()) / len(self.st)
            if avg >= 50:
                self.growth += grow
            if self.growth >= STAGES[self.stage]["grow"]:
                self.later(2.5, self.grow_up)

    def grow_up(self):
        if not STAGES[self.stage]["grow"] or self.growth < STAGES[self.stage]["grow"]:
            return
        self.growth = 0
        self.stage += 1
        k = self.kid
        news = {1: f"{self.t('صارت تحبي', 'صار يحبي')} وتقدرين تطبخين ل{self.t('ها', 'ه')} أكل بالملعقة، "
                   f"وتلعبين ب{self.t('الكورة والمكعبات', 'الكورة والمكعبات')}، وتروحون الحديقة.",
                2: f"{self.t('صارت تمشي وتركض', 'صار يمشي ويركض')}! الحين تقدرون تلعبون غميضة حقيقية في البيت، "
                   f"وتفرشين أسنان{self.t('ها', 'ه')}، و{self.t('تاكل', 'ياكل')} بيض وتفاح.",
                3: f"{self.t('كبرت', 'كبر')} وما عاد {self.t('تلبس', 'يلبس')} حفاض! "
                   f"لما {self.t('تبي', 'يبي')} الحمام ودي{self.t('ها', 'ه')} للنونية.",
                4: f"{self.t('صارت تحب', 'صار يحب')} القصص الطويلة والمرجيحة العالية.",
                5: f"ربيتي{self.t('ها', 'ه')} من رضيع لين "
                   f"{self.t('صارت بنت كبيرة', 'صار ولد كبير')}. تقدرين تكملين تهتمين وتلعبين {self.t('معها', 'معه')}."}
        self.app.sounds.play("c_coins", 0.7)
        self.later(0.4, lambda: self.voice("laugh", 0.95))
        self.coins += 20
        self.app.say(f"مبروك! {k['name']} {self.t('كبرت', 'كبر')}، صار عمر{self.t('ها', 'ه')} {STAGES[self.stage]['age']}! "
                     f"{news.get(self.stage, '')} وهدية: ٢٠ عملة.", interrupt=True)
        if self.stage >= 3:
            self.diaper = 0
        self.save()

    def fall_asleep(self):
        self.asleep = True
        self.stop_voice()
        self.app.say(f"{self.t('نامت', 'نام')} {self.kid['name']}. {self.t('بتصحى', 'بيصحى')} لحال{self.t('ها', 'ه')} لما "
                     f"{self.t('ترتاح', 'يرتاح')}، أو اختاري النوم مرة ثانية عشان {self.t('تصحينها', 'تصحينه')}.",
                     interrupt=False)

    def wake(self, forced=False):
        self.asleep = False
        self.music(None)
        self.app.sounds.play("c_lighton", 0.8)
        if forced and self.st["energy"] < 70:
            self.st["love"] = max(0, self.st["love"] - 10)
            self.app.say(f"صحيتي {self.kid['name']} قبل لا {self.t('تشبع', 'يشبع')} نوم!", interrupt=True)
            self.later(0.4, lambda: self.voice("cry", 0.8))
        else:
            self.app.say(f"{self.t('صحت', 'صحا')} {self.kid['name']} {self.t('مرتاحة', 'مرتاح')}!", interrupt=True)
            self.later(0.6, lambda: self.voice("happy", 0.7))

    def save(self):
        life = self.app.profile.setdefault("life", {})
        life[self.kid_id] = {**{k: round(v, 1) for k, v in self.st.items()}, "diaper": self.diaper,
                             "potty": round(self.potty), "stage": self.stage, "growth": round(self.growth, 1),
                             "coins": self.coins, "inv": self.inv, "toys": self.toys, "clothes": self.clothes,
                             "wearing": self.wearing}
        try:
            self.app.save()
        except Exception:
            pass

    # ------------------------------------------------ الأماكن
    def room_name(self, r=None):
        r = r or self.room
        return (ROOMS.get(r) or PLACES.get(r, "")).format(n=self.kid["name"])

    def go_room(self, r):
        self.app.sounds.play("c_steps", 0.6)
        self.room = r
        self.sel = 0
        self.later(1.4, lambda: self.app.say(f"{self.room_name()}.", interrupt=False))

    def enter_place(self, p):
        self.room = p
        self.sel = 0
        if p in ROOMS:
            self.set_amb("c_amb_home", 0.25)
        else:
            amb, vol = PLACE_AMB.get(p, (None, 0))
            self.set_amb(amb, vol)
        extra = ""
        if p == "market":
            extra = " فوق وتحت تتنقلين بين الأغراض، مسافة تسمعين الوصف، وإنتر تحطينه في العربة."
        elif p == "shop":
            extra = " هنا ملابس وألعاب على عمر الطفل. مسافة تسمعين الوصف، وإنتر تحطينه في العربة."
        self.app.say(f"وصلتي {self.room_name()}.{extra} {self.menu_label(0)}", interrupt=False)

    def walk_items(self):
        items = []
        for r in HOME_ORDER:
            if r != self.room:
                items.append((f"روحي {self.room_name(r)}", lambda r=r: self.go_room(r)))
        return items

    def act_item(self, label, cls, *a):
        return (label, lambda: self.begin(cls, *a))

    def menu(self):
        """قائمة اللي تقدرين تسوينه في المكان الحالي."""
        r, age = self.room, self.stage
        it = []
        if self.asleep and r in ROOMS:
            it.append((f"{self.t('صحّيها', 'صحّيه')}", lambda: self.wake(forced=True)))
        if r == "nursery":
            if age < 3:
                it.append(self.act_item("تغيير الحفاض", Diaper))
            it.append(self.act_item("نومي " + self.kid["name"], Sleep))
            it.append(self.act_item("تلبيس", Dress))
            it.append(self.act_item("العبي بالألعاب", Play))
            it.append(self.act_item("حضن", Hug))
            it.append(self.act_item("دغدغة", Tickle))
            it.append(self.act_item("قصة", Story))
            if age >= 2:
                it.append(self.act_item("غميضة", HideSeek))
        elif r == "kitchen":
            if age <= 2:
                it.append(self.act_item("سوي رضاعة", Bottle))
            if age >= 1:
                it.append(self.act_item("اطبخي أكل", Cook))
            it.append(("افتحي الثلاجة", self.fridge))
            it.append(self.act_item("حضن", Hug))
        elif r == "bathroom":
            it.append(self.act_item("الاستحمام", Bath))
            if age >= 2:
                it.append(self.act_item("تفريش الأسنان", Teeth))
            if age >= 3:
                it.append(self.act_item("النونية", Potty))
        elif r == "living":
            it.append(self.act_item("العبي بالألعاب", Play))
            if age >= 2:
                it.append(self.act_item("غميضة", HideSeek))
            it.append(self.act_item("الأغاني", Songs))
            it.append(self.act_item("قصة", Story))
            it.append(self.act_item("حضن", Hug))
            it.append(self.act_item("دغدغة", Tickle))
        elif r == "door":
            for p in ("market", "shop", "park"):
                if p == "park" and age < 1:
                    continue
                it.append((f"اطلعي بالسيارة إلى {PLACES[p]}", lambda p=p: self.begin(Drive, p)))
        elif r in ("market", "shop"):
            for item in self.shop_items():
                it.append((self.item_label(item), lambda item=item: self.add_cart(item)))
            if self.cart:
                it.append((f"الكاشير والدفع: {len(self.cart)} أغراض بـ {sum(i['price'] for i in self.cart)} عملة",
                           lambda: self.begin(Checkout)))
                it.append(("فضّي العربة", self.empty_cart))
            it.append(self.act_item("حضن", Hug))
            it.append(("ارجعي للسيارة", self.back_to_car))
        elif r == "park":
            it.append(self.act_item("المرجيحة", Swing))
            if "ball" in self.toys:
                it.append(self.act_item("العبي بالكورة", Play))
            it.append(self.act_item("دغدغة", Tickle))
            it.append(self.act_item("حضن", Hug))
            it.append(("ارجعي للسيارة", self.back_to_car))
        elif r == "car":
            for p in ("market", "shop", "park"):
                if p == "park" and age < 1:
                    continue
                it.append((f"روحي {PLACES[p]}", lambda p=p: self.begin(Drive, p)))
            it.append(("ارجعي البيت", lambda: self.begin(Drive, "home")))
        if r in ROOMS:
            it += self.walk_items()
        return it

    def menu_label(self, i=None):
        m = self.menu()
        if not m:
            return ""
        i = self.sel if i is None else i
        return m[i % len(m)][0]

    # ------------------------------------------------ السوق
    def shop_items(self):
        out = []
        if self.room == "market":
            for mid, name, price, desc, a0, a1, gives in MARKET:
                if a0 <= self.stage <= a1:
                    out.append({"kind": "market", "id": mid, "name": name, "price": price, "desc": desc, "gives": gives})
        else:
            sex = "f" if self.kid["fem"] else "m"
            for cid, name, price, desc, a0, a1, who in CLOTHES:
                if a0 <= self.stage <= a1 and who in ("a", sex) and cid not in self.clothes:
                    out.append({"kind": "clothes", "id": cid, "name": name, "price": price, "desc": desc})
            for tid, name, price, desc, a0 in TOYS_SHOP:
                if a0 <= self.stage and tid not in self.toys:
                    out.append({"kind": "toy", "id": tid, "name": name, "price": price, "desc": desc})
        return out

    def item_label(self, item):
        inn = " (في العربة)" if any(c["id"] == item["id"] for c in self.cart) else ""
        return f"{item['name']}، {item['price']} عملة{inn}"

    def add_cart(self, item):
        if item["kind"] != "market" and any(c["id"] == item["id"] for c in self.cart):
            return self.app.say(f"{item['name']} أصلاً في العربة.", interrupt=True)
        self.cart.append(item)
        snd = {"clothes": "c_hanger", "toy": "c_squeak" if item["id"] == "duck" else "c_rattle" if item["id"] == "rattle"
               else "c_cart"}.get(item["kind"], "c_cart")
        self.app.sounds.play(snd, 0.75)
        if snd != "c_cart":
            self.later(0.8, lambda: self.app.sounds.play("c_cart", 0.5))
        total = sum(i["price"] for i in self.cart)
        self.app.say(f"حطيتي {item['name']} في العربة. المجموع {total} عملة.", interrupt=True)

    def empty_cart(self):
        self.cart = []
        self.app.sounds.play("c_cart", 0.6)
        self.app.say("فضيتي العربة.", interrupt=True)

    def buy(self, items):
        for it in items:
            if it["kind"] == "market":
                for k, v in it["gives"].items():
                    self.inv[k] = self.inv.get(k, 0) + v
            elif it["kind"] == "clothes":
                if it["id"] not in self.clothes:
                    self.clothes.append(it["id"])
            elif it["kind"] == "toy":
                if it["id"] not in self.toys:
                    self.toys.append(it["id"])
        self.save()

    def back_to_car(self):
        if self.cart:
            self.cart = []
            self.app.say("رجعتي الأغراض اللي في العربة لمكانها.", interrupt=False)
        self.app.sounds.play("c_shopbell" if self.room in ("market", "shop") else "c_steps", 0.6)
        self.later(1.2, lambda: self.app.sounds.play("c_cardoor", 0.8))
        self.room = "car"
        self.sel = 0
        self.set_amb(None)
        self.later(2.0, lambda: self.app.say(f"أنتِ في السيارة. وين تروحين؟ {self.menu_label(0)}", interrupt=False))

    def fridge(self):
        self.app.sounds.play("c_fridge", 0.8)
        names = {"banana": "موز", "rice": "رز", "carrots": "جزر", "eggs": "بيض", "apples": "تفاح"}
        food = [f"{v} {names[k]}" for k, v in self.inv.items() if k in names and v > 0]
        milk = self.inv.get("milk", 0)
        self.app.say(f"في الثلاجة والكبت: {'، '.join(food) or 'ما فيه أكل'}. حليب الأطفال: {milk} ملعقة.", interrupt=True)

    # ------------------------------------------------ كيبورد
    def begin(self, cls, *a):
        if self.asleep and cls not in (Hug, Story, Songs, Drive):
            if cls is Sleep:
                return self.wake(forced=True)
            self.wake(forced=True)
            return
        if self.asleep and cls is Drive:
            self.wake(forced=True)
        self.act = cls(self, *a)
        self.act.start()

    def keydown(self, ev):
        k = ev.key
        app = self.app
        if k == pygame.K_F1:
            return app.say(HELP, interrupt=True)
        if k == pygame.K_c:
            return self.status()
        if k == pygame.K_i:
            return self.inventory()
        if k == pygame.K_r:
            return app.say(app.speech.last, interrupt=True)
        if k in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            v = app.sounds.volume + (0.1 if k == pygame.K_PAGEUP else -0.1)
            app.sounds.volume = round(max(0.0, min(1.0, v)), 1)
            app.profile["volume"] = app.sounds.volume
            app.sounds.play("box")
            return app.say(f"الصوت {int(app.sounds.volume * 100)}", interrupt=True)
        if self.act and not self.act.done:
            a = self.act
            if hasattr(a, "letter") and a.letter(k):
                return
            if k == pygame.K_ESCAPE:
                if isinstance(a, Drive):
                    return app.say("في الطريق... انتظري لين توصلين.", interrupt=True)
                a.cancelled = True
                a.stop()
                self.act = None
                return app.say(f"وقفتي {a.name}. {self.menu_label()}", interrupt=True)
            if k == pygame.K_SPACE:
                return a.space()
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return a.enter()
            if k == pygame.K_RIGHT:
                return a.choose(1)
            if k == pygame.K_LEFT:
                return a.choose(-1)
            if pygame.K_1 <= k <= pygame.K_9:
                return a.number(k - pygame.K_0)
            return
        if k == pygame.K_ESCAPE:
            return self.pause()
        m = self.menu()
        if not m:
            return
        if k in (pygame.K_UP, pygame.K_DOWN):
            self.sel = (self.sel + (1 if k == pygame.K_DOWN else -1)) % len(m)
            app.sounds.play("tick", 0.5)
            return app.say(m[self.sel][0], interrupt=True)
        if k in (pygame.K_HOME, pygame.K_END):
            self.sel = 0 if k == pygame.K_HOME else len(m) - 1
            return app.say(m[self.sel][0], interrupt=True)
        if k == pygame.K_SPACE and self.room in ("market", "shop"):
            items = self.shop_items()
            if self.sel < len(items):
                return app.say(items[self.sel]["desc"], interrupt=True)
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            app.sounds.play("select", 0.5)
            self.sel %= len(m)
            return m[self.sel][1]()

    def keyup(self, ev):
        if ev.key == pygame.K_SPACE and self.act:
            self.act.space_up()

    def pause(self):
        self.paused = True
        self.app.open_menu("وقفت اللعبة", [("كمّل", self.resume),
                                          ("اطلع من اللعبة", self.end),
                                          ("المساعدة", lambda: self.app.say(HELP, interrupt=True))])

    def resume(self):
        self.app.close_menu()
        self.app.reset_menus()
        self.paused = False

    def end(self):
        self.save()
        self.music(None)
        self.set_amb(None)
        self.stop_voice()
        self.app.sounds.ambience(None)
        self.app.scene = None
        self.app.reset_menus()
        self.app.main_menu()

    # ------------------------------------------------ التحديث
    def update(self, dt):
        if self.paused or self.app.menus:
            return
        dt = min(dt, 0.1)
        now = time.time()
        for item in [x for x in self.timers if x[0] <= now]:
            if item in self.timers:
                self.timers.remove(item)
            try:
                item[1]()
            except Exception as ex:
                print("(خطأ في مؤقت:", ex, ")")
        if self.act:
            self.act.update(dt)
            if self.act.done:
                self.act = None
        st = self.st
        m = dt / 60.0
        if self.asleep:
            self.breath_t = getattr(self, "breath_t", 2.0) - dt
            if self.breath_t <= 0:
                self.breath_t = 6.0
                lst = self.app.sounds.snd.get(f"c_{self.kid_id}_sleep")
                if lst:
                    ch = random.choice(lst).play()
                    if ch:
                        v = 0.45 * self.app.sounds.volume
                        ch.set_volume(v, v)
            st["energy"] = min(100, st["energy"] + 1.8 * dt)
            for k in ("hunger", "fun", "love"):
                st[k] = max(0, st[k] - DECAY[k] * 0.3 * m)
            if st["energy"] >= 100:
                self.wake()
            elif st["hunger"] < 12:
                self.wake(forced=True)
        else:
            for k, _ in NEEDS:
                st[k] = max(0, st[k] - DECAY[k] * m)
        # الحفاض أو الحمام
        if self.stage < 3:
            if now >= self.diaper_at and self.diaper < 2:
                self.diaper += 1
                self.diaper_at = now + random.uniform(90, 160)
                if not self.asleep:
                    self.later(0.2, lambda: self.voice("fuss", 0.6))
            if self.diaper == 2:
                st["clean"] = max(0, st["clean"] - 6 * m)
        else:
            self.potty = min(100, self.potty + 2.5 * m)
            if self.potty >= 100:
                self.potty = 0
                st["clean"] = max(0, st["clean"] - 35)
                st["love"] = max(0, st["love"] - 5)
                self.app.say(f"أوه! {self.kid['name']} ما {self.t('لحقت', 'لحق')} الحمام. لازم حمام وتغيير ملابس.",
                             interrupt=False)
                self.later(0.3, lambda: self.voice("cry", 0.7))
        # المزاج
        low = min(st.values())
        if self.stage < 3 and self.diaper == 2:
            low = min(low, 28)
        if self.stage >= 3 and self.potty > 80:
            low = min(low, 30)
        self.calm = max(0.0, self.calm - dt)
        old = self.mood
        if self.asleep:
            self.mood = "asleep"
        elif low < 15 and self.calm <= 0:
            self.mood = "cry"
        elif low < 35:
            self.mood = "fussy"
        elif low > 65 and (self.stage >= 3 or self.diaper == 0):
            self.mood = "happy"
        else:
            self.mood = "ok"
        self.crying = self.mood == "cry"
        busy_act = self.act is not None and not self.act.done
        if self.mood != old and self.mood in ("cry", "fussy") and not busy_act:
            name = self.kid["name"]
            if self.mood == "cry":
                self.app.say(f"{name} {self.t('تبكي', 'يبكي')}! {self.reason()}.", interrupt=False)
            elif old in ("happy", "ok"):
                self.app.say(f"{name} {self.t('متضايقة', 'متضايق')}، {self.reason()}.", interrupt=False)
        self.voice_t -= dt
        if self.voice_t <= 0 and not self.asleep and not isinstance(self.act, HideSeek):
            if self.mood == "cry":
                self.voice("cry", 0.85)
                self.voice_t = random.uniform(5.5, 8)
                st["love"] = max(0, st["love"] - 1)
            elif self.mood == "fussy":
                if not busy_act:
                    self.voice("fuss", 0.6)
                self.voice_t = random.uniform(9, 15)
            elif self.mood == "happy":
                if not busy_act:
                    self.voice("happy", 0.5)
                self.voice_t = random.uniform(14, 28)
            else:
                if not busy_act and random.random() < 0.5:
                    self.voice("coo", 0.45)
                self.voice_t = random.uniform(18, 30)
        self.bob += dt
        self.save_t += dt
        if self.save_t > 20:
            self.save_t = 0
            self.save()

    # ------------------------------------------------ الرسم
    def photo(self, view):
        key = PHOTO.get(self.room)
        if key in self.photos:
            return self.photos[key]
        img = None
        try:
            import io, os, sys, zipfile
            here = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
                    else os.path.dirname(os.path.abspath(__file__)))
            for d in (here, getattr(sys, "_MEIPASS", here)):
                z = os.path.join(d, "bear_sounds.zip")
                if os.path.exists(z):
                    with zipfile.ZipFile(z) as zf:
                        img = pygame.image.load(io.BytesIO(zf.read(f"images/place_{key}.jpg")), "p.jpg").convert()
                    break
        except Exception:
            img = None
        self.photos[key] = img
        return img

    def draw(self, screen, view):
        try:
            from bear_view import W, H, font, ar, circ
        except Exception:
            screen.fill((30, 24, 34))
            return
        night = self.asleep and self.room in ROOMS
        img = self.photo(view)
        if img:
            sw, sh = screen.get_size()
            if getattr(self, "_pic_key", None) != (id(img), sw, sh):
                r = max(sw / img.get_width(), sh / img.get_height())
                big = pygame.transform.smoothscale(img, (int(img.get_width() * r) + 1, int(img.get_height() * r) + 1))
                self._pic = big.subsurface(((big.get_width() - sw) // 2, (big.get_height() - sh) // 2, sw, sh)).copy()
                self._pic_key = (id(img), sw, sh)
            screen.blit(self._pic, (0, 0))
            if night:
                dark = pygame.Surface((sw, sh), pygame.SRCALPHA)
                dark.fill((5, 5, 25, 170))
                screen.blit(dark, (0, 0))
        else:
            screen.fill((24, 22, 46) if night else (250, 236, 222))
        col = self.kid["color"]
        scale = 0.55 + 0.09 * self.stage
        cx, cy = W // 2, int(H * 0.58)
        bounce = 0 if night else 6 * math.sin(self.bob * (6 if self.mood == "happy" else 2))
        if self.mood == "cry":
            bounce = 3 * math.sin(self.bob * 18)
        R = int(80 * scale)
        pygame.draw.ellipse(screen, col, (cx - int(70 * scale), cy + int(40 * scale) + bounce, int(140 * scale), int(150 * scale)))
        circ(screen, (255, 222, 196), (cx, int(cy + bounce)), R)
        if self.kid["fem"]:
            for dx in (-62, 62):
                circ(screen, col, (cx + int(dx * scale), int(cy - 52 * scale + bounce)), int(18 * scale))
        ey = int(cy - 12 * scale + bounce)
        for dx in (-28, 28):
            x = cx + int(dx * scale)
            if night:
                pygame.draw.arc(screen, (60, 40, 40), (x - 12, ey - 6, 24, 16), 3.4, 6.0, 3)
            else:
                circ(screen, (50, 40, 40), (x, ey), max(4, int(9 * scale)))
        my = int(cy + 30 * scale + bounce)
        if self.mood == "cry":
            pygame.draw.ellipse(screen, (140, 40, 60), (cx - 18, my - 6, 36, 26))
        elif self.mood == "fussy":
            pygame.draw.arc(screen, (140, 40, 60), (cx - 20, my, 40, 20), 0.2, 2.9, 4)
        elif not night:
            pygame.draw.arc(screen, (140, 40, 60), (cx - 24, my - 18, 48, 30), 3.4, 6.0, 4)
        # لوحة المعلومات
        panel = pygame.Surface((330, 250), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 150))
        screen.blit(panel, (16, 16))
        fs = font(18)
        x0, y0 = 30, 30
        title = font(22, True).render(ar(f"{self.kid['name']} - {STAGES[self.stage]['age']}"), True, (255, 230, 170))
        screen.blit(title, (x0, y0))
        for i, (k, label) in enumerate(NEEDS):
            v = self.st[k] / 100
            y = y0 + 40 + i * 30
            pygame.draw.rect(screen, (90, 90, 90), (x0, y, 200, 18), border_radius=8)
            c = (90, 190, 110) if v > 0.6 else (240, 180, 60) if v > 0.3 else (230, 70, 70)
            pygame.draw.rect(screen, c, (x0, y, int(200 * v), 18), border_radius=8)
            t = fs.render(ar(label), True, (240, 240, 240))
            screen.blit(t, (x0 + 210, y - 2))
        coins = fs.render(ar(f"العملات: {self.coins}"), True, (255, 215, 90))
        screen.blit(coins, (x0, y0 + 200))
        place = font(26, True).render(ar(self.room_name()), True, (255, 255, 255))
        r = place.get_rect(topright=(W - 24, 22))
        bg = pygame.Surface((r.width + 20, r.height + 10), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 150))
        screen.blit(bg, (r.x - 10, r.y - 5))
        screen.blit(place, r)
        txt = self.act.name if (self.act and not self.act.done) else self.menu_label()
        t = font(22, True).render(ar(txt), True, (255, 225, 140))
        r2 = t.get_rect(topright=(W - 24, 70))
        bg = pygame.Surface((r2.width + 20, r2.height + 10), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 150))
        screen.blit(bg, (r2.x - 10, r2.y - 5))
        screen.blit(t, r2)
