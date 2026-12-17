# -*- coding: utf-8 -*-
"""العناية بالأطفال: نور وفهد. تهتمين فيهم، تأكلينهم، تغيرين حفاضهم، تحممينهم، تنومينهم، وتلاعبينهم.
كل الأصوات بدون كلام. قارئ الشاشة يقول لك وش يصير."""
import math
import random
import time

import pygame

KIDS = {
    "nour": {"name": "نور", "fem": True, "color": (255, 140, 180), "love_food": "موز مهروس",
             "hate_food": "بطاطا مهروسة", "love_toy": "الخشخيشة"},
    "fahd": {"name": "فهد", "fem": False, "color": (90, 160, 255), "love_food": "زبادي",
             "hate_food": "رز بالحليب", "love_toy": "الكورة"},
}
NEEDS = [("hunger", "الشبع"), ("energy", "النشاط"), ("clean", "النظافة"), ("fun", "المرح"), ("love", "الحنان")]
# كم تنقص كل دقيقة (والطفل صاحي)
DECAY = {"hunger": 4.0, "energy": 3.0, "clean": 1.6, "fun": 5.0, "love": 3.5}
FOODS = ["موز مهروس", "زبادي", "رز بالحليب", "بطاطا مهروسة", "تفاح مهروس"]
TOYS = ["الكورة", "الخشخيشة", "المكعبات", "البطة اللي تصفر", "الغميضة"]
SONGS = [("نجمة صغيرة", "c_song_twinkle"), ("الأخ جاك", "c_song_jacques"), ("تهويدة برامز", "c_song_brahms")]
BOOKS = [("الأرنب النعسان", 6), ("البطة الصغيرة في البحر", 8), ("القمر والنجوم", 7), ("الفيل اللي يحب الموز", 6)]

HELP = ("العناية بالأطفال. فوق وتحت تختارين النشاط، وإنتر تبدينه. داخل النشاط: مسافة تسوين الخطوة، "
        "ويمين ويسار تختارين الأكل أو اللعبة أو الأغنية أو القصة، وإسكيب توقفين النشاط. "
        "سي يقول لك حال الطفل، وآر يعيد آخر كلام. لو الطفل تضايق اسمعي: يتضايق شوي لما شي ينقص، "
        "ويبكي لما شي ينقص وايد. الحضن يهديه. الأزرار السريعة: إف أكل، بي رضاعة، دي حفاض، دبليو حمام، "
        "إس نوم، بي لعب، تي دغدغة، إتش حضن، جي أغاني، كيه قصص. بيج أب وبيج داون الصوت، وإسكيب يوقف اللعبة.")


def pick(lst):
    return random.choice(lst)


class Activity:
    """نشاط واحد: مجموعة خطوات. كل خطوة لها كلام، وكم ضغطة مسافة تحتاج."""
    name = ""
    choices = None     # قائمة يختار منها بيمين ويسار

    def __init__(self, scene):
        self.s = scene
        self.app = scene.app
        self.kid = scene.kid
        self.step = 0
        self.count = 0
        self.ci = 0
        self.busy = 0.0          # وقت انتظار بين الضغطات
        self.done = False

    # أدوات
    def say(self, t, interrupt=True):
        self.app.say(t, interrupt=interrupt)

    def snd(self, name, vol=1.0, pan=0.0):
        self.app.sounds.play(name, vol, pan)

    def later(self, sec, fn):
        self.s.timers.append((time.time() + sec, fn))

    @property
    def he(self):
        return "هي" if self.kid["fem"] else "هو"

    def t(self, fem, masc):
        return fem if self.kid["fem"] else masc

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

    def stop(self):
        self.done = True

    def update(self, dt):
        self.busy = max(0.0, self.busy - dt)


# ---------------------------------------------------------------- الأكل
class Feed(Activity):
    name = "الأكل"

    def start(self):
        self.choices = FOODS
        self.ci = FOODS.index(self.kid["love_food"]) if random.random() < 0.3 else 0
        self.chosen = None
        self.spoons = 0
        self.say(f"وقت الأكل. اختاري الأكل بيمين ويسار، وإنتر تحطينه في الصحن. {self.choice_label()}")

    def enter(self):
        if self.chosen is None:
            self.chosen = self.choices[self.ci]
            self.choices = None
            self.snd("c_spoon", 0.9)
            self.say(f"حطيتي {self.chosen} في الصحن. اضغطي مسافة عشان تعطين {self.kid['name']} ملعقة. "
                     "إسكيب لما تخلصين.")
        else:
            self.space()

    def space(self):
        if self.chosen is None:
            return self.enter()
        if self.busy:
            return
        self.busy = 1.1
        st = self.s.st
        self.snd("c_spoon", 0.8)
        if st["hunger"] >= 98:
            self.later(0.5, lambda: self.s.voice("fuss", 0.7))
            return self.say(f"{self.kid['name']} {self.t('شبعانة', 'شبعان')}، {self.t('تدف', 'يدف')} الملعقة.")
        if self.chosen == self.kid["hate_food"] and random.random() < 0.6:
            self.later(0.45, lambda: self.s.voice("fuss", 0.8))
            st["clean"] = max(0, st["clean"] - 4)
            return self.say(f"{self.kid['name']} {self.t('ما تحب', 'ما يحب')} {self.chosen}! {self.t('تفته', 'يفته')}. "
                            "جربي أكل ثاني.")
        gain = 14 if self.chosen == self.kid["love_food"] else 10
        self.spoons += 1

        def eat():
            self.snd("c_eat" if random.random() < 0.5 else "c_gulp", 0.85)
            st["hunger"] = min(100, st["hunger"] + gain)
            st["clean"] = max(0, st["clean"] - 1.5)
            self.s.after_food()
            if self.chosen == self.kid["love_food"] and random.random() < 0.45:
                self.later(0.5, lambda: self.s.voice("laugh", 0.6))
            if st["hunger"] >= 98:
                self.later(0.6, lambda: self.say(f"{self.t('شبعت', 'شبع')} {self.kid['name']}! "
                                                 f"{self.t('أكلت', 'أكل')} {self.spoons} ملاعق. إسكيب تخلصين."))
            elif self.spoons % 3 == 0:
                self.say(f"{self.spoons} ملاعق.", interrupt=False)
        self.later(0.5, eat)


# ---------------------------------------------------------------- الرضاعة
class Bottle(Activity):
    name = "الرضاعة"

    def start(self):
        self.shaken = 0
        self.drinking = False
        self.ch = None
        self.drunk = 0.0
        self.patted = 0
        self.say("الرضاعة. أول شي رجّي الحليب: اضغطي مسافة مرتين.")

    def space(self):
        if self.shaken < 2:
            if self.busy:
                return
            self.busy = 0.6
            self.shaken += 1
            self.snd("c_shake", 0.9)
            if self.shaken == 2:
                self.later(0.9, lambda: self.say(f"الحليب جاهز. امسكي مسافة وخلي {self.kid['name']} "
                                                 f"{self.t('تشرب', 'يشرب')}، وفكي مسافة لو تبين توقفين."))
            return
        if self.drunk >= 1.0:
            if self.busy:
                return
            self.busy = 0.5
            self.patted += 1
            self.snd("c_hug", 0.7)
            if self.patted >= 3:
                self.s.st["love"] = min(100, self.s.st["love"] + 8)
                self.later(0.6, lambda: self.s.voice("coo", 0.6))
                self.say(f"{self.t('ارتاحت', 'ارتاح')} {self.kid['name']}. إسكيب تخلصين.")
                self.patted = -99
            return
        if not self.drinking:
            self.drinking = True
            self.next_sip = 0.0

    def space_up(self):
        self.drinking = False

    def update(self, dt):
        super().update(dt)
        if not self.drinking or self.drunk >= 1.0:
            return
        st = self.s.st
        if st["hunger"] >= 99:
            self.drinking = False
            self.drunk = 1.0
            return self.say(f"{self.kid['name']} {self.t('شبعت', 'شبع')}. طبطبي على ظهر"
                            f"{self.t('ها', 'ه')}: اضغطي مسافة ثلاث مرات.")
        self.next_sip -= dt
        if self.next_sip <= 0:
            self.snd("c_drink", 0.75)
            self.next_sip = 2.6
        st["hunger"] = min(100, st["hunger"] + 7 * dt)
        st["love"] = min(100, st["love"] + 2 * dt)
        self.s.after_food(dt * 0.3)
        self.drunk = min(1.0, self.drunk + dt / 9)
        if self.drunk >= 1.0:
            self.drinking = False
            self.say(f"خلصت الرضاعة. طبطبي على ظهر{self.t('ها', 'ه')}: اضغطي مسافة ثلاث مرات.")


# ---------------------------------------------------------------- الحفاض
class Diaper(Activity):
    name = "تغيير الحفاض"
    STEPS = [("نومي {n} على الفرشة.", "c_cloth", 1),
             ("افتحي لزقات الحفاض.", "c_velcro", 2),
             ("شيلي الحفاض القديم.", "c_diaper", 1),
             ("امسحي بالمناديل.", "c_wipe", 3),
             ("حطي حفاض جديد.", "c_diaper", 1),
             ("سكري اللزقات.", "c_velcro", 2)]

    def start(self):
        dirty = self.s.diaper
        self.say(("الحفاض وسخ، وقت التغيير! " if dirty > 0 else "الحفاض نظيف، بس عادي نغيره. ")
                 + self.instr())

    def instr(self):
        txt, _, n = self.STEPS[self.step]
        more = {1: " اضغطي مسافة.", 2: " اضغطي مسافة مرتين.", 3: " اضغطي مسافة ثلاث مرات."}[n]
        return txt.format(n=self.kid["name"]) + more

    def space(self):
        if self.busy:
            return
        txt, sound, n = self.STEPS[self.step]
        self.snd(sound, 0.9)
        self.busy = 0.7
        self.count += 1
        if self.count < n:
            return
        self.count = 0
        self.step += 1
        if self.step == 3 and self.s.diaper > 1:
            self.s.st["clean"] = max(0, self.s.st["clean"] - 3)
        if self.step == 2 and random.random() < 0.35:     # الطفل يتلوى
            self.later(0.3, lambda: self.s.voice("fuss", 0.6))
            self.say(f"{self.kid['name']} {self.t('تتلوى', 'يتلوى')}! بشويش. " + self.instr())
            return
        if self.step >= len(self.STEPS):
            self.s.diaper = 0
            self.s.diaper_at = time.time() + random.uniform(150, 260)
            self.s.st["clean"] = min(100, self.s.st["clean"] + 35)
            self.s.st["love"] = min(100, self.s.st["love"] + 4)
            self.later(0.7, lambda: self.s.voice("happy", 0.6))
            self.say(f"خلصنا! {self.kid['name']} {self.t('مرتاحة', 'مرتاح')} بالحفاض الجديد.")
            self.done = True
            return
        self.later(0.6, lambda: self.say(self.instr()))


# ---------------------------------------------------------------- الحمام
class Bath(Activity):
    name = "الاستحمام"

    def start(self):
        self.step = 0
        self.scrubs = 0
        self.say("وقت الحمام! اضغطي مسافة عشان تعبين المويه في البانيو.")

    def space(self):
        if self.busy:
            return
        st = self.s.st
        if self.step == 0:
            self.busy = 6.5
            self.snd("c_fill", 0.8)
            self.step = 1
            self.later(6.3, lambda: self.say(f"المويه دافية وجاهزة. اضغطي مسافة عشان تحطين {self.kid['name']} في البانيو."))
        elif self.step == 1:
            self.busy = 2.5
            self.snd("c_getin", 0.9)
            self.step = 2
            self.later(1.8, lambda: self.s.voice("laugh", 0.7))
            self.later(2.4, lambda: self.say("صوبنيه: اضغطي مسافة أربع مرات."))
        elif self.step == 2:
            self.busy = 0.9
            self.snd("c_scrub" if self.scrubs % 2 == 0 else "c_bubble", 0.8)
            self.scrubs += 1
            st["clean"] = min(100, st["clean"] + 9)
            if random.random() < 0.3:
                self.later(0.5, lambda: self.s.voice("laugh", 0.5))
            if self.scrubs >= 4:
                self.step = 3
                self.later(0.9, lambda: self.say(
                    f"{self.kid['name']} {self.t('تحب', 'يحب')} الفقاعات! مسافة تلعبين {self.t('معها', 'معه')} "
                    f"بالمويه، وإنتر {self.t('تشطفينها', 'تشطفينه')}."))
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
            self.later(1.6, lambda: self.say(f"{self.kid['name']} {self.t('نظيفة وريحتها حلوة', 'نظيف وريحته حلوة')}!"))
            self.done = True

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
            self.later(0.6, lambda: self.say(f"حطي {self.kid['name']} في السرير وغطي{self.t('ها', 'ه')}: مسافة."))
        elif self.step == 1:
            self.snd("c_blanket", 0.8)
            self.busy = 1.8
            self.step = 2
            self.s.music("c_lullaby", 0.55)
            self.later(1.6, lambda: self.say("صندوق الموسيقى شغال. هزي السرير: اضغطي مسافة على مهلك."))
        elif self.step == 2:
            self.snd("c_creak", 0.55, random.choice((-0.25, 0.25)))
            self.busy = 0.9
            self.rocks += 1
            need = 4 if st["energy"] < 40 else 8 if st["energy"] < 75 else 99
            if st["energy"] >= 75 and self.rocks == 5:
                self.later(0.4, lambda: self.s.voice("laugh", 0.45))
                self.say(f"{self.kid['name']} {self.t('مو نعسانة', 'مو نعسان')}، {self.t('تبي', 'يبي')} تلعب! "
                         "إسكيب ترجعين.")
            elif self.rocks >= need:
                self.step = 3
                self.s.fall_asleep()
                self.done = True

    def stop(self):
        if not self.s.asleep:
            self.s.music(None)
            if self.step >= 1:
                self.app.sounds.play("c_lighton", 0.8)
        self.done = True


# ---------------------------------------------------------------- اللعب
class Play(Activity):
    name = "اللعب"

    def start(self):
        self.choices = TOYS
        self.ci = TOYS.index(self.kid["love_toy"]) if random.random() < 0.4 else 0
        self.tower = 0
        self.hidden = None
        self.say(f"وقت اللعب! يمين ويسار تختارين اللعبة، ومسافة تلعبين فيها. {self.choice_label()}")

    def choose(self, d):
        self.tower = 0
        self.hidden = None
        super().choose(d)

    def happy(self, amount, chance=0.6, vol=0.75, delay=0.5):
        st = self.s.st
        bonus = 1.4 if self.choices[self.ci] == self.kid["love_toy"] else 1.0
        st["fun"] = min(100, st["fun"] + amount * bonus)
        st["energy"] = max(0, st["energy"] - amount * 0.15)
        if random.random() < chance * bonus:
            self.later(delay, lambda: self.s.voice("laugh", vol))

    def space(self):
        if self.busy:
            return
        toy = self.choices[self.ci]
        if toy == "الكورة":
            self.busy = 1.6
            pan = random.choice((-0.5, 0.5))
            for i, dt in enumerate((0.0, 0.32, 0.58, 0.78)):
                self.later(dt, lambda i=i: self.snd("c_bounce", 0.9 - i * 0.18, pan * (1 - i / 4)))
            if random.random() < 0.65:
                self.later(1.05, lambda: self.snd("c_catch", 0.8))
                self.later(1.1, lambda: self.say(f"{self.t('مسكتها', 'مسكها')}!", interrupt=True))
                self.happy(8, 0.8, delay=1.3)
            else:
                self.later(1.1, lambda: self.say(f"{self.t('طافتها', 'طافته')} الكورة! مرة ثانية.", interrupt=True))
                self.happy(4, 0.4, delay=1.3)
        elif toy == "الخشخيشة":
            self.busy = 0.4
            self.snd("c_rattle", 0.85, random.uniform(-0.3, 0.3))
            self.happy(4, 0.35)
        elif toy == "المكعبات":
            self.busy = 0.7
            self.tower += 1
            self.snd("c_block", 0.8)
            if self.tower >= random.randint(4, 7):
                self.busy = 1.8
                self.later(0.6, lambda: self.snd("c_tower", 0.95))
                h = self.tower
                self.later(0.7, lambda: self.say(f"{self.kid['name']} {self.t('طيحت', 'طيح')} البرج! "
                                                 f"كان طوله {h} مكعبات."))
                self.happy(12, 1.0, delay=1.0)
                self.tower = 0
            else:
                self.say(f"{self.tower}")
                self.happy(2, 0.1)
        elif toy == "البطة اللي تصفر":
            self.busy = 0.5
            self.snd("c_squeak", 0.85)
            self.happy(4, 0.4)
        elif toy == "الغميضة":
            if self.hidden is None:
                self.hidden = time.time()
                self.snd("c_cloth", 0.7)
                self.say("تغطيتي وجهك... اضغطي مسافة عشان تطلعين!")
            else:
                wait = time.time() - self.hidden
                self.hidden = None
                self.busy = 0.8
                self.snd("c_blanket", 0.6)
                big = 1.5 <= wait <= 5
                self.happy(10 if big else 4, 1.0 if big else 0.4, vol=0.9 if big else 0.6, delay=0.25)
                if wait > 5:
                    self.say(f"طولتي! {self.kid['name']} {self.t('ملت', 'مل')} شوي.")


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
                self.say(f"بس بس! {self.kid['name']} {self.t('تعبت', 'تعب')} من الضحك. {self.t('خليها ترتاح', 'خليه يرتاح')} شوي.")
            return
        st["fun"] = min(100, st["fun"] + 5)
        st["love"] = min(100, st["love"] + 2)
        st["energy"] = max(0, st["energy"] - 1)
        self.s.voice("laugh", 0.6 + min(0.35, self.streak * 0.05))


# ---------------------------------------------------------------- الحضن
class Hug(Activity):
    name = "الحضن"

    def start(self):
        self.space()
        self.done = True

    def space(self):
        st = self.s.st
        self.snd("c_hug", 0.9)
        was = self.s.crying
        st["love"] = min(100, st["love"] + 15)
        self.s.calm = 8.0
        self.s.stop_voice()
        if was:
            self.say(f"حضنتي {self.kid['name']}، {self.t('هدت', 'هدا')} شوي. بس لازم تعرفين وش {self.t('تبي', 'يبي')}: اضغطي سي.")
        else:
            self.say(f"حضنتي {self.kid['name']}.")
            self.later(0.9, lambda: self.s.voice("coo", 0.55))


# ---------------------------------------------------------------- الأغاني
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
        self.s.music(key, 0.75)
        st = self.s.st
        st["fun"] = min(100, st["fun"] + 10)
        st["love"] = min(100, st["love"] + 5)
        if key == "c_song_brahms":
            st["energy"] = max(0, st["energy"] - 2)
        for d in (4, 9, 15):
            if random.random() < 0.6:
                self.later(d, lambda: self.s.voice("happy", 0.45))

    def stop(self):
        self.s.music(None)
        self.done = True


# ---------------------------------------------------------------- القصص
class Story(Activity):
    name = "القصص"

    def start(self):
        self.choices = [b[0] for b in BOOKS]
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
            self.say(f"فتحتي {self.choices[self.ci]}. {BOOKS[self.ci][1]} صفحات. "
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
        pages = BOOKS[self.ci][1]
        if d < 0 and self.page <= 1:
            return self.say("هذي أول صفحة.")
        self.busy = 1.0
        self.snd("c_page", 0.85, 0.2 if d > 0 else -0.2)
        self.page += d
        st = self.s.st
        if d > 0:
            st["love"] = min(100, st["love"] + 2)
            st["fun"] = min(100, st["fun"] + 2)
            st["energy"] = max(0, st["energy"] - 0.5)
        if self.page > pages:
            self.later(0.9, lambda: self.snd("c_book", 0.9))
            self.say("خلصت القصة!", interrupt=True)
            self.later(1.4, lambda: self.s.voice("laugh", 0.6))
            st["love"] = min(100, st["love"] + 6)
            self.open = False
            self.busy = 2.6
            self.later(2.5, lambda: self.say(f"اختاري كتاب ثاني بيمين ويسار. {self.choice_label()}"))
            return
        self.say(f"صفحة {self.page} من {pages}.")
        if d > 0 and random.random() < 0.45:
            self.later(1.1, lambda: self.s.voice("happy", 0.5))


ACTIVITIES = [(Feed, pygame.K_f), (Bottle, pygame.K_b), (Diaper, pygame.K_d), (Bath, pygame.K_w),
              (Sleep, pygame.K_s), (Play, pygame.K_p), (Tickle, pygame.K_t), (Hug, pygame.K_h),
              (Songs, pygame.K_g), (Story, pygame.K_k)]


# ====================================================================== المشهد
class CareScene:
    def __init__(self, app, kid_id):
        self.app = app
        self.kid_id = kid_id
        self.kid = KIDS[kid_id]
        saved = (app.profile.get("care") or {}).get(kid_id) or {}
        self.st = {k: float(saved.get(k, 80)) for k, _ in NEEDS}
        self.diaper = int(saved.get("diaper", 0))       # ٠ نظيف، ١ مبلول، ٢ وسخ
        self.diaper_at = time.time() + random.uniform(120, 240)
        self.asleep = False
        self.act = None
        self.sel = 0
        self.timers = []
        self.voice_t = random.uniform(6, 12)
        self.calm = 0.0
        self.crying = False
        self.mood = "ok"
        self.vch = None          # قناة صوت الطفل
        self.mch = None          # قناة الموسيقى
        self.save_t = 0.0
        self.paused = False
        self.bob = 0.0
        k = self.kid
        app.say(f"{k['name']} {self.t('تنتظرك', 'ينتظرك')}! فوق وتحت تختارين وش تسوين، وإنتر تبدين. "
                f"سي تعرفين حال{self.t('ها', 'ه')}. إف وَن للمساعدة. {ACTIVITIES[0][0].name}", interrupt=True)
        self.later(1.5, lambda: self.voice("laugh", 0.7))

    def t(self, fem, masc):
        return fem if self.kid["fem"] else masc

    def later(self, sec, fn):
        self.timers.append((time.time() + sec, fn))

    # ------------------------------------------------ الأصوات
    def voice(self, kind, vol=0.8):
        """صوت الطفل: ضحك، تضايق، بكا. ما فيه كلام أبداً."""
        if self.asleep and kind != "cry":
            return
        if kind == "happy":       # مناغاة أو ضحكة
            kind = "coo" if random.random() < 0.65 else "laugh"
        names = [f"c_{self.kid_id}_{kind}", f"c_{kind}"]
        if kind == "laugh":
            names += [f"c_{self.kid_id}_coo", "c_coo"]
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
            return       # ما نركّب ضحكة على ضحكة
        snd = random.choice(lst)
        self.vch = snd.play()
        if self.vch:
            v = max(0.0, min(1.0, vol * self.app.sounds.volume))
            self.vch.set_volume(v, v)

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

    # ------------------------------------------------ الحالة
    def after_food(self, amount=1.0):
        """بعد الأكل الحفاض يتوسخ أسرع."""
        self.diaper_at -= 6 * amount

    def lowest(self):
        k, label = min(NEEDS, key=lambda n: self.st[n[0]])
        return k, label, self.st[k]

    def reason(self):
        k, label, v = self.lowest()
        name = self.kid["name"]
        if self.diaper == 2:
            return "الحفاض وسخ"
        hints = {"hunger": self.t("جوعانة", "جوعان"), "energy": self.t("نعسانة", "نعسان"),
                 "clean": self.t("تبي تتحمم", "يبي يتحمم"), "fun": self.t("زهقانة، تبي تلعب", "زهقان، يبي يلعب"),
                 "love": self.t("تبي حضن", "يبي حضن")}
        if self.diaper == 1 and v > 40:
            return "الحفاض مبلول"
        return hints[k]

    def status(self):
        parts = [f"{label} {int(self.st[k])}" for k, label in NEEDS]
        dia = {0: "الحفاض نظيف", 1: "الحفاض مبلول", 2: "الحفاض وسخ"}[self.diaper]
        name = self.kid["name"]
        if self.asleep:
            head = f"{name} {self.t('نايمة', 'نايم')}."
        elif self.crying:
            head = f"{name} {self.t('تبكي', 'يبكي')}! {self.reason()}."
        elif self.mood == "fussy":
            head = f"{name} {self.t('متضايقة', 'متضايق')}: {self.reason()}."
        elif self.mood == "happy":
            head = f"{name} {self.t('مستانسة', 'مستانس')}!"
        else:
            head = f"{name} {self.t('بخير', 'بخير')}."
        self.app.say(f"{head} {'، '.join(parts)}، و{dia}.", interrupt=True)

    def fall_asleep(self):
        self.asleep = True
        self.stop_voice()
        self.app.say(f"{self.t('نامت', 'نام')} {self.kid['name']}. بتصحى لحال{self.t('ها', 'ه')} لما "
                     f"{self.t('ترتاح', 'يرتاح')}، أو إنتر على النوم {self.t('تصحينها', 'تصحينه')}.", interrupt=True)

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
            self.later(0.6, lambda: self.voice("laugh", 0.7))

    def save(self):
        care = self.app.profile.setdefault("care", {})
        care[self.kid_id] = {**{k: round(v, 1) for k, v in self.st.items()}, "diaper": self.diaper}
        try:
            self.app.save()
        except Exception:
            pass

    # ------------------------------------------------ كيبورد
    def menu_item(self):
        cls = ACTIVITIES[self.sel][0]
        if cls is Sleep and self.asleep:
            return f"{self.t('صحّيها', 'صحّيه')}"
        return cls.name

    def begin(self, i):
        cls = ACTIVITIES[i][0]
        if self.asleep:
            if cls is Sleep:
                return self.wake(forced=True)
            if cls not in (Hug, Story, Songs):
                self.wake(forced=True)
                return
        if self.crying and cls not in (Hug,):
            self.app.say(f"{self.kid['name']} {self.t('تبكي', 'يبكي')}. الحضن {self.t('يهديها', 'يهديه')}، إتش.",
                         interrupt=True)
        self.act = cls(self)
        self.act.start()

    def keydown(self, ev):
        k = ev.key
        app = self.app
        if k == pygame.K_F1:
            return app.say(HELP, interrupt=True)
        if k == pygame.K_c:
            return self.status()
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
            for i, (cls, key) in enumerate(ACTIVITIES):
                if k == key and not isinstance(a, cls):
                    a.stop()
                    self.act = None
                    self.sel = i
                    return self.begin(i)
            if k == pygame.K_ESCAPE:
                a.stop()
                self.act = None
                return app.say(f"وقفتي {a.name}. {self.menu_item()}", interrupt=True)
            if k == pygame.K_SPACE:
                return a.space()
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return a.enter()
            if k == pygame.K_RIGHT:
                return a.choose(1)
            if k == pygame.K_LEFT:
                return a.choose(-1)
            return
        if k == pygame.K_ESCAPE:
            return self.pause()
        if k in (pygame.K_UP, pygame.K_DOWN):
            self.sel = (self.sel + (1 if k == pygame.K_DOWN else -1)) % len(ACTIVITIES)
            app.sounds.play("tick", 0.5)
            return app.say(self.menu_item(), interrupt=True)
        if k in (pygame.K_HOME, pygame.K_END):
            self.sel = 0 if k == pygame.K_HOME else len(ACTIVITIES) - 1
            return app.say(self.menu_item(), interrupt=True)
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            app.sounds.play("select", 0.6)
            return self.begin(self.sel)
        for i, (cls, key) in enumerate(ACTIVITIES):
            if k == key:
                self.sel = i
                return self.begin(i)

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
            st["energy"] = min(100, st["energy"] + 18 * m * 60 / 10)     # تقريباً ١٠٠ خلال دقيقة
            for k in ("hunger", "fun", "love"):
                st[k] = max(0, st[k] - DECAY[k] * 0.3 * m)
            if st["energy"] >= 100:
                self.wake()
            if st["hunger"] < 12:
                self.wake(forced=True)
        else:
            for k, _ in NEEDS:
                st[k] = max(0, st[k] - DECAY[k] * m)
        # الحفاض
        if now >= self.diaper_at and self.diaper < 2:
            self.diaper += 1
            self.diaper_at = now + random.uniform(90, 160)
            if not self.asleep:
                self.later(0.2, lambda: self.voice("fuss", 0.6))
        if self.diaper == 2:
            st["clean"] = max(0, st["clean"] - 6 * m)
        # المزاج
        low = min(st.values())
        if self.diaper == 2:
            low = min(low, 28)
        self.calm = max(0.0, self.calm - dt)
        old = self.mood
        if self.asleep:
            self.mood = "asleep"
        elif low < 15 and self.calm <= 0:
            self.mood = "cry"
        elif low < 35:
            self.mood = "fussy"
        elif low > 65 and self.diaper == 0:
            self.mood = "happy"
        else:
            self.mood = "ok"
        self.crying = self.mood == "cry"
        if self.mood != old and self.mood in ("cry", "fussy") and not (self.act and not self.act.done):
            name = self.kid["name"]
            if self.mood == "cry":
                self.app.say(f"{name} {self.t('تبكي', 'يبكي')}! {self.reason()}.", interrupt=False)
            elif old in ("happy", "ok"):
                self.app.say(f"{name} {self.t('متضايقة', 'متضايق')}، {self.reason()}.", interrupt=False)
        # أصوات الطفل لحاله
        busy_act = self.act is not None and not self.act.done
        self.voice_t -= dt
        if self.voice_t <= 0 and not self.asleep:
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
    def draw(self, screen, view):
        try:
            from bear_view import W, H, font, ar, circ
        except Exception:
            screen.fill((30, 24, 34))
            return
        night = self.asleep
        screen.fill((24, 22, 46) if night else (250, 236, 222))
        pygame.draw.rect(screen, (40, 36, 70) if night else (232, 206, 180), (0, int(H * 0.68), W, H))
        col = self.kid["color"]
        cx, cy = W // 2, int(H * 0.45)
        bounce = 0 if night else 6 * math.sin(self.bob * (6 if self.mood == "happy" else 2))
        if self.mood == "cry":
            bounce = 3 * math.sin(self.bob * 18)
        # الجسم والراس
        pygame.draw.ellipse(screen, col, (cx - 70, cy + 40 + bounce, 140, 150))
        circ(screen, (255, 222, 196), (cx, int(cy + bounce)), 80)
        if self.kid["fem"]:
            for dx in (-62, 62):
                circ(screen, col, (cx + dx, int(cy - 52 + bounce)), 18)
        else:
            pygame.draw.arc(screen, (120, 80, 50), (cx - 30, cy - 92 + bounce, 60, 40), 0.3, 2.8, 5)
        ey = int(cy - 12 + bounce)
        if night:
            for dx in (-28, 28):
                pygame.draw.arc(screen, (60, 40, 40), (cx + dx - 12, ey - 6, 24, 16), 3.4, 6.0, 3)
        else:
            for dx in (-28, 28):
                circ(screen, (50, 40, 40), (cx + dx, ey), 9)
                circ(screen, (255, 255, 255), (cx + dx + 3, ey - 3), 3)
        my = int(cy + 30 + bounce)
        if self.mood == "cry":
            pygame.draw.ellipse(screen, (140, 40, 60), (cx - 18, my - 6, 36, 26))
            for dx in (-28, 28):
                pygame.draw.line(screen, (120, 180, 255), (cx + dx, ey + 10), (cx + dx, ey + 40), 4)
        elif self.mood == "fussy":
            pygame.draw.arc(screen, (140, 40, 60), (cx - 20, my, 40, 20), 0.2, 2.9, 4)
        elif not night:
            pygame.draw.arc(screen, (140, 40, 60), (cx - 24, my - 18, 48, 30), 3.4, 6.0, 4)
        f = font(28, True)
        lab = f.render(ar(self.kid["name"]), True, (240, 240, 255) if night else (70, 50, 60))
        screen.blit(lab, lab.get_rect(midtop=(cx, cy + 200)))
        # الأشرطة
        fs = font(18)
        x0, y0 = 30, 30
        for i, (k, label) in enumerate(NEEDS):
            v = self.st[k] / 100
            y = y0 + i * 34
            pygame.draw.rect(screen, (200, 190, 190), (x0, y, 220, 20), border_radius=8)
            c = (90, 190, 110) if v > 0.6 else (240, 180, 60) if v > 0.3 else (230, 70, 70)
            pygame.draw.rect(screen, c, (x0, y, int(220 * v), 20), border_radius=8)
            t = fs.render(ar(label), True, (220, 220, 240) if night else (60, 50, 60))
            screen.blit(t, (x0 + 230, y - 2))
        # النشاط الحالي
        txt = self.act.name if (self.act and not self.act.done) else self.menu_item()
        t = font(24, True).render(ar(txt), True, (240, 220, 120) if night else (120, 60, 90))
        screen.blit(t, t.get_rect(topright=(W - 30, 30)))
