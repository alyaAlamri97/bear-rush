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
    "salon": "صالون أم نور",
    "hospital": "المستشفى",
    "pharmacy": "الصيدلية",
    "bakery": "المخبز",
    "restaurant": "المطعم",
    "beach": "البحر",
    "zoo": "حديقة الحيوانات",
    "kinder": "الروضة",
    "gas": "محطة البنزين",
    "carwash": "مغسلة السيارات",
    "car": "السيارة",
}
# أقل عمر لكل مكان
PLACE_AGE = {"zoo": 1, "beach": 1, "restaurant": 1, "kinder": 3, "park": 1}
PLACE_ORDER = ["salon", "market", "shop", "hospital", "pharmacy", "bakery", "restaurant", "park", "beach", "zoo",
               "kinder", "gas", "carwash"]
PLACE_AMB = {"market": ("c_amb_market", 0.45), "shop": ("c_amb_mall", 0.35), "park": ("c_amb_park", 0.5),
             "salon": ("c_amb_salon", 0.3), "car": ("c_amb_drive", 0.0),
             "hospital": ("c_amb_hospital", 0.35), "pharmacy": ("c_amb_city", 0.15), "bakery": ("c_amb_bakery", 0.35),
             "restaurant": ("c_amb_restaurant", 0.35), "beach": ("c_amb_beach", 0.5), "zoo": ("c_amb_zoo", 0.4),
             "kinder": ("c_amb_kinder", 0.35), "gas": ("c_amb_city", 0.35), "carwash": ("c_amb_city", 0.3)}
PHOTO = {"nursery": "nursery", "kitchen": "kitchen", "bathroom": "bathroom", "living": "living",
         "door": "frontdoor", "market": "market", "shop": "clothes", "park": "playground", "car": "car",
         "salon": "salon", "hospital": "hospital", "pharmacy": "pharmacy", "bakery": "bakery",
         "restaurant": "restaurant", "beach": "beach", "zoo": "zoo", "kinder": "kinder", "gas": "gas",
         "carwash": "carwash"}

# ====================================================================== الصالون
LADIES = ["سارة", "ريم", "نوف", "العنود", "دانة", "هيا", "لطيفة", "منيرة", "شهد", "جود", "مها", "أمل",
          "فاطمة", "مريم", "روان", "غلا", "لمى", "بشاير", "وعد", "رهف", "أسماء", "خلود", "نجلاء", "تهاني"]
NAIL_COLORS = ["أحمر", "وردي فاتح", "نود", "أسود", "ذهبي", "عنابي", "أبيض فرنسي"]
# كل خدمة: الاسم، السعر، الخطوات (كلام، صوت، كم ضغطة)، والاختيار إن وجد (السؤال، الخيارات)
SERVICES = {
    "moroccan": ("حمام مغربي", 90, [
        ("شغلي الدش الدافي وبللي جسمها.", "c_s_shower", 1),
        ("حطي الصابون البلدي الأسود وافركيه.", "c_s_lotion", 2),
        ("خليها في البخار شوي.", "c_s_steam", 1),
        ("افركي بليفة الحمام المغربي.", "c_s_towel", 4),
        ("اشطفيها بالمويه الدافية.", "c_s_shower", 1),
        ("لفيها بالفوطة وحطي كريم مرطب.", "c_s_lotion", 1)], None),
    "blowdry": ("استشوار", 40, [
        ("رشي مويه على الشعر.", "c_s_mist", 1),
        ("سرحي الشعر.", "c_s_comb", 2),
        ("استشوري بالفرشة المدورة.", "c_s_dryer", 3),
        ("رشي سبراي التثبيت.", "c_s_hairspray", 1)], ("وش الستايل؟", ["ستريت ناعم", "ويفي", "منفوش", "كيرلي"])),
    "cut": ("قص شعر", 35, [
        ("رشي مويه وسرحي.", "c_s_mist", 1),
        ("قصي الأطراف.", "c_s_scissors", 4),
        ("نشفي بالسشوار.", "c_s_dryer", 1)], ("كم تقصين؟", ["أطراف بس", "لين الكتف", "قصة كاريه قصيرة", "طبقات"])),
    "color": ("صبغة", 120, [
        ("اخلطي الصبغة في الوعاء.", "c_s_mix", 2),
        ("وزعي الصبغة بالفرشاة.", "c_s_brush", 4),
        ("انتظري الصبغة تمسك.", "c_s_timer", 1),
        ("اغسلي الشعر.", "c_s_shower", 1),
        ("نشفي بالسشوار.", "c_s_dryer", 2)], ("أي لون؟", ["بني شوكولا", "أشقر عسلي", "أسود فحمي", "كستنائي", "هايلايت"])),
    "makeup": ("مكياج", 80, [
        ("نظفي البشرة وحطي مرطب.", "c_s_lotion", 1),
        ("حطي الفاونديشن بالفرشة.", "c_s_brush", 3),
        ("حطي البودرة.", "c_s_puff", 2),
        ("حطي الماسكارا والكحل.", "c_s_mascara", 2),
        ("حطي الروج.", "c_s_gloss", 1),
        ("رشي مثبت المكياج.", "c_s_perfume", 1)], ("وش نوع المكياج؟", ["ناعم يومي", "سهرة", "عروس", "سموكي"])),
    "henna": ("حناء", 50, [
        ("اخلطي الحناء بالمويه والليمون.", "c_s_mix", 2),
        ("عبي القمع.", "c_s_squeeze", 1),
        ("ارسمي النقش.", "c_s_squeeze", 5),
        ("خليها تنشف.", "c_s_timer", 1),
        ("رشي سكر وليمون عشان يثبت اللون.", "c_s_mist", 1)], ("أي نقش؟", ["خليجي", "هندي ناعم", "مغربي", "سوداني", "ورد بسيط"])),
    "mani": ("منكير", 35, [
        ("نقعي اليدين في المويه الدافية.", "c_s_hotwater", 1),
        ("بردي الأظافر.", "c_s_nailfile", 3),
        ("نظفي الجلد حول الأظافر.", "c_s_tweezers", 2),
        ("حطي المناكير طبقتين.", "c_s_gloss", 2),
        ("نشفيه بمجفف الأظافر.", "c_s_dryer", 1)], ("أي لون مناكير؟", NAIL_COLORS)),
    "pedi": ("بدكير", 45, [
        ("حطي رجولها في حوض المويه والفقاعات.", "c_s_foam", 1),
        ("افركي الكعب.", "c_s_towel", 3),
        ("بردي الأظافر.", "c_s_nailfile", 2),
        ("مساج بالكريم.", "c_s_lotion", 2),
        ("حطي المناكير.", "c_s_gloss", 2)], ("أي لون؟", NAIL_COLORS)),
    "threading": ("حف", 25, [
        ("حطي بودرة على الوجه.", "c_s_puff", 1),
        ("حفي بالخيط.", "c_s_tape", 5),
        ("حطي جل مهدئ.", "c_s_lotion", 1)], None),
    "facial": ("تنظيف بشرة", 70, [
        ("بخري الوجه.", "c_s_steam", 1),
        ("سنفري البشرة.", "c_s_lotion", 2),
        ("حطي الماسك.", "c_s_brush", 3),
        ("انتظري الماسك ينشف.", "c_s_timer", 1),
        ("امسحي الماسك بالفوطة الدافية.", "c_s_towel", 2),
        ("حطي مرطب.", "c_s_lotionopen", 1)], None),
    "wax": ("واكس", 40, [
        ("سخني الواكس.", "c_s_hotwater", 1),
        ("وزعي الواكس.", "c_s_lotion", 1),
        ("شدي الشريط.", "c_s_tape", 3),
        ("حطي زيت مهدئ.", "c_s_lotion", 1)], None),
    "updo": ("تسريحة", 60, [
        ("سشوري الشعر.", "c_s_dryer", 2),
        ("لفي الخصل بالمكواة.", "c_s_comb", 3),
        ("ثبتي بالبنس.", "c_s_tweezers", 3),
        ("رشي سبراي.", "c_s_hairspray", 1)], ("أي تسريحة؟", ["شنيون", "ذيل حصان عالي", "ويفي مفتوح", "ضفيرة جانبية"])),
}
COMBOS = [["moroccan"], ["blowdry"], ["cut", "blowdry"], ["color", "blowdry"], ["makeup"], ["makeup", "updo"],
          ["henna"], ["mani"], ["pedi"], ["mani", "pedi"], ["threading"], ["threading", "facial"], ["facial"],
          ["wax"], ["moroccan", "facial"], ["updo"], ["henna", "mani"]]

# ====================================================================== مشروع الأكل
DISHES = [
    ("كبسة دجاج", 45, 3, [("قطعي البصل.", "c_chop", 2), ("حمري البصل بالزيت.", "c_fry", 1),
                          ("طحني البهارات وحطيها.", "c_k_grinder", 1), ("حطي الدجاج وقلبيه.", "c_fry", 2),
                          ("صبي المويه وحطي الرز.", "c_pourw", 1), ("خلي الرز يستوي.", "c_k_rice", 1)]),
    ("لقيمات", 25, 1, [("اخلطي العجينة بالخلاط.", "c_k_mixer", 1), ("خلي العجينة ترتاح.", "c_k_dough", 1),
                       ("كوري اللقيمات في الزيت الحار.", "c_k_deepfry", 3), ("صبي الدبس عليها.", "c_k_oil", 1)]),
    ("سمبوسة", 30, 2, [("قطعي الحشوة.", "c_chop", 2), ("لفي السمبوسة.", "c_k_dough", 2),
                       ("اقليها.", "c_k_deepfry", 2)]),
    ("كيك", 35, 2, [("اخلطي البيض والسكر.", "c_k_mixer", 1), ("صبي الخليط في القالب.", "c_pourw", 1),
                    ("دخليه الفرن.", "c_k_oven", 1), ("انتظري الفرن.", "c_k_ding", 1)]),
    ("مكرونة بالصلصة", 30, 2, [("غلي المويه.", "c_k_boil", 1), ("حطي المكرونة.", "c_stir", 2),
                               ("سوي الصلصة.", "c_fry", 1), ("اخلطيها.", "c_stir", 2)]),
    ("هريس", 40, 3, [("حطي الهريس واللحم في القدر.", "c_k_boil", 1), ("حركي.", "c_stir", 4),
                     ("صبي السمن.", "c_k_oil", 1)]),
]

# السوبرماركت: (المعرّف، الاسم، السعر، الوصف، أقل عمر، أكبر عمر، وش يضيف)
MARKET = [
    ("milk", "علبة حليب أطفال", 25, "علبة معدنية بيضا وغطاها أزرق، فيها ٣٠ ملعقة حليب، ومعها ملعقة قياس صغيرة.", 0, 2, {"milk": 30}),
    ("diapers", "كيس حفاضات", 20, "كيس فيه ٢٠ حفاض، مقاسها على عمر الطفل، ناعمة وفيها رسمات نجوم.", 0, 2, {"diapers": 20}),
    ("banana", "موز", 5, "أربع حبات موز صفرا ناضجة.", 1, 5, {"banana": 4}),
    ("rice", "رز", 6, "كيس رز أبيض صغير، يكفي خمس طبخات.", 1, 5, {"rice": 5}),
    ("carrots", "جزر", 5, "حزمة جزر برتقالي طازج، تكفي أربع طبخات.", 1, 5, {"carrots": 4}),
    ("eggs", "بيض", 8, "كرتون فيه ست بيضات بنية.", 2, 5, {"eggs": 6}),
    ("apples", "تفاح", 6, "أربع تفاحات حمرا مقرمشة.", 2, 5, {"apples": 4}),
    ("biz", "مقاضي مشروع الأكل", 40, "كرتون فيه رز ودجاج وطحين وبيض وسكر وزيت وبهارات، يكفي عشر حصص من أكلات البيع.", 0, 5, {"biz": 10}),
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
        "كل شي تسوينه للطفل يعطيك عملات، ولما تهتمين فيه زين يكبر. "
        "بالسيارة: سهم فوق تمشين، تحت فرامل، يمين ويسار تلفين لما أقول لك، ومسافة بوري، أو إنتر والسيارة تمشي لحالها. "
        "انتبهي للإشارات وممرات المشاة والمطبات، والبنزين. "
        "تقدرين تشتغلين في صالون أم نور بالسيارة، والطفل يقعد عند جدته. وفي المطبخ مشروع الأكل: "
        "تطبخين وتبيعين، والمقاضي من السوبرماركت. العملات مشتركة بين نور وفهد. "
        "بيج أب وبيج داون للصوت، وإسكيب يوقف اللعبة.")


def ar_num(n):
    return str(n)




# ====================================================================== أنشطة الأماكن
WEIGHTS = ["٧ كيلو ونص", "عشرة كيلو", "١٢ كيلو", "١٤ كيلو", "١٦ كيلو", "١٨ كيلو"]
HEIGHTS = ["٦٧ سنتي", "٧٥ سنتي", "٨٧ سنتي", "٩٥ سنتي", "١٠٣ سنتي", "١١٠ سنتي"]


def _checkup_done(s, _):
    msg = f"الدكتورة قالت {s.kid['name']} وزن{s.t('ها', 'ه')} {WEIGHTS[s.stage]}، وطول{s.t('ها', 'ه')} {HEIGHTS[s.stage]}. "
    if s.sick:
        s.prescription = True
        return msg + f"بس {s.t('عندها', 'عنده')} حرارة وكحة. كتبت لك وصفة دوا، روحي الصيدلية."
    return msg + "صحت" + s.t("ها", "ه") + " ممتازة!"


def _vaccine_check(s):
    if s.stage in s.vaccines:
        return f"{s.kid['name']} أخذ{s.t('ت', '')} تطعيم هالعمر قبل. التطعيم الجاي لما {s.t('تكبر', 'يكبر')}."
    return None


def _vaccine_done(s, _):
    s.vaccines.append(s.stage)
    return f"خلص التطعيم! {s.kid['name']} {s.t('بطلة', 'بطل')}، وعطتها الممرضة ملصق نجمة."


def _medicine_check(s):
    if not s.sick:
        return f"{s.kid['name']} مو مريض{s.t('ة', '')}، ما يحتاج دوا."
    return None


def _medicine_done(s, _):
    s.sick = False
    s.prescription = False
    return f"شربتي {s.kid['name']} الدوا. الحرارة بتنزل، و{s.t('بترتاح', 'بيرتاح')} قريب."


def _fuel_check(s):
    if s.fuel >= 95:
        return "التانكي مليان."
    return None


def _fuel_done(s, _):
    s.fuel = 100
    return "عبيتي البنزين، التانكي مليان."


PLACE_ACTS = {
    "hospital": [
        {"name": "فحص عند الدكتورة", "intro": "دخلتي عيادة الأطفال.", "steps": [
            ("وزني {n} على الميزان.", "c_h_scale", 1),
            ("قيسي الحرارة.", "c_h_thermo", 1),
            ("الدكتورة تسمع القلب بالسماعة.", "c_h_heart", 1),
            ("الدكتورة تفحص الأذن والحلق.", "voice:fuss", 1)],
         "done": _checkup_done, "grow": 5, "voice": "happy"},
        {"name": "التطعيم", "intro": "غرفة التطعيمات.", "check": _vaccine_check, "steps": [
            ("الممرضة تعقم مكان الإبرة.", "c_wipe", 1),
            ("الإبرة!", "c_h_inject", 1),
            ("{n} [تبكي|يبكي]... احضني{h}.", "voice:cry", 1),
            ("طبطبي علي{h} لين [تهدا|يهدا].", "c_hug", 3)],
         "done": _vaccine_done, "grow": 12, "coins": 5, "effects": {"love": 10}, "voice": "coo"},
    ],
    "pharmacy": [
        {"name": "اصرفي الدوا", "check": _medicine_check, "cost": 15, "intro": "الصيدلي جاب الدوا.", "steps": [
            ("افتحي علبة الشراب.", "c_h_pills", 1),
            ("صبي الجرعة في الملعقة.", "c_pourw", 1),
            ("عطي {n} الدوا.", "voice:fuss", 1)],
         "done": _medicine_done, "effects": {"energy": 10}, "voice": "coo"},
        {"name": "فيتامينات أطفال", "cost": 10, "steps": [
            ("طلعي حبة الفيتامين من الشريط.", "c_h_blister", 1),
            ("عطي {n} الحبة.", "c_eat", 1)],
         "done": "الفيتامينات تساعد على النمو.", "grow": 6, "effects": {"energy": 5}},
        {"name": "مناديل ومعقم", "cost": 6, "steps": [("حطيها في الكيس.", "c_bag", 1)],
         "done": "اشتريتي مناديل ومعقم.", "effects": {"clean": 15}, "voice": None},
    ],
    "bakery": [
        {"name": "خبز طازج", "cost": 3, "intro": "ريحة الخبز الحار!", "steps": [
            ("الخباز يطلع الخبز من الفرن.", "c_b_oven", 1),
            ("يقطعه ويحطه في الكيس.", "c_b_knife", 1),
            ("ذوقي {n} قطعة.", "c_b_crunch", 1)],
         "done": "خبز حار ولذيذ!", "effects": {"hunger": 15}},
        {"name": "كرواسون وكعك", "cost": 6, "choices": ["كرواسون جبن", "كعك سمسم", "دونات", "فطيرة زعتر"],
         "ask": "وش تاخذين؟", "steps": [("الخباز يحطه في الكيس.", "c_bag", 1), ("{n} [تاكل|ياكل].", "c_b_crunch", 2)],
         "done": lambda s, c: f"{s.kid['name']} {s.t('تاكل', 'ياكل')} {c} و{s.t('مستانسة', 'مستانس')}!",
         "effects": {"hunger": 20, "fun": 5}},
    ],
    "restaurant": [
        {"name": "اطلبي غدا", "cost": 25, "intro": "قعدتوا على الطاولة، وجاب لكم الجرسون المنيو.",
         "choices": ["مكرونة صغار", "رز ودجاج", "برجر صغير", "شوربة عدس", "سمك وبطاطس"], "ask": "وش تطلبين لـ{n}؟",
         "steps": [("الجرسون يحط الصحون.", "c_k_plate", 1), ("أكّلي {n}.", "c_spoon", 3),
                   ("طعم {choice}... يمي!", "c_eat", 1)],
         "done": lambda s, c: f"{s.kid['name']} {s.t('شبعت', 'شبع')} من {c}. دفعتي الحساب.",
         "effects": {"hunger": 60, "fun": 10, "love": 5}},
        {"name": "عصير وحلا", "cost": 12, "choices": ["عصير برتقال وكيكة", "ميلك شيك فراولة", "آيس كريم بالشوكولا"],
         "ask": "وش تطلبين؟", "steps": [("الجرسون جاب الطلب.", "c_k_plate", 1), ("{n} [تشرب وتاكل|يشرب وياكل].", "c_drink", 2)],
         "done": lambda s, c: f"{c} لـ{s.kid['name']}، {s.t('انبسطت', 'انبسط')}!", "effects": {"fun": 15, "hunger": 15}},
    ],
    "beach": [
        {"name": "قلعة رمل", "steps": [("احفروا الرمل.", "c_p_dig", 3), ("طبطبوا على القلعة.", "c_hug", 2),
                                       ("الموجة جات وأخذت القلعة!", "c_splash", 1)],
         "done": "الموجة خربت القلعة، و{n} [ضحكت|ضحك]!", "effects": {"fun": 18, "clean": -10},
         "grow": 4, "coins": 3, "voice": "laugh"},
        {"name": "لعب في الموج", "steps": [("امسكي يد {n} وخلوا الموج يلمس رجول{h}.", "c_splash", 3)],
         "done": "الموج يدغدغ الرجول!", "effects": {"fun": 15, "clean": -5}, "coins": 3, "grow": 3, "voice": "laugh"},
        {"name": "طاردي النوارس", "steps": [("{n} [تركض|يركض] ورا النوارس!", "c_run", 2),
                                             ("النوارس طارت.", "c_amb_beach", 1)],
         "done": "النوارس طارت للبحر.", "effects": {"fun": 12, "energy": -5}, "coins": 2, "voice": "laugh"},
        {"name": "جمع أصداف", "steps": [("دوري صدف في الرمل.", "c_p_dig", 2), ("حطيها في السطل.", "c_block", 3)],
         "done": "جمعتوا أصداف حلوة، وحدة وردية ووحدة بيضا مخططة.", "effects": {"fun": 10}, "coins": 2, "grow": 3},
    ],
    "zoo": [
        {"name": "الأسد", "steps": [("قربوا من قفص الأسد.", "c_steps", 1), ("الأسد يزأر!", "c_z_lion", 1)],
         "done": "أسد كبير لونه ذهبي وعنده لبدة كثيفة حول راسه.", "effects": {"fun": 8}, "voice": "laugh"},
        {"name": "الفيل", "steps": [("روحوا عند الفيل.", "c_steps", 1), ("الفيل يرفع خشمه!", "c_z_elephant", 1)],
         "done": "فيل رمادي ضخم، أذانه كبيرة مثل المراوح، ويرش مويه بخشمه.", "effects": {"fun": 8}, "voice": "laugh"},
        {"name": "القرود", "steps": [("القرود تنط على الشجر.", "c_z_monkey", 2)],
         "done": "قرود بنية صغيرة تتمرجح وتاكل موز.", "effects": {"fun": 10}, "voice": "laugh"},
        {"name": "الببغاوات", "steps": [("الببغاوات تصفر!", "c_z_parrot", 2)],
         "done": "ببغاوات ألوانها أحمر وأزرق وأخضر.", "effects": {"fun": 8}, "voice": "laugh"},
        {"name": "الفلامنغو", "steps": [("بحيرة الفلامنغو.", "c_z_flamingo", 1)],
         "done": "طيور وردية طويلة، واقفة على رجل وحدة.", "effects": {"fun": 6}},
        {"name": "أكلي الماعز", "cost": 3, "steps": [("اشتري أكل الحيوانات.", "c_s_cash", 1),
                                                     ("خلي {n} [تأكل|يأكل] الماعز الصغير.", "c_z_goat", 2)],
         "done": "الماعز الصغير أكل من يد {n}!", "effects": {"fun": 15, "love": 3}, "coins": 0, "grow": 5,
         "voice": "laugh"},
    ],
    "kinder": [
        {"name": "يوم في الروضة", "intro": "دخلتي {n} الفصل، والمعلمة رحبت في{h}.",
         "steps": [("جرس الطابور.", "c_g_bell", 1), ("حصة الرسم: {n} [ترسم|يرسم] بالألوان.", "c_g_crayon", 2),
                   ("حصة اللعب بالمكعبات.", "c_block", 3), ("وقت الفسحة.", "c_amb_kinder", 1),
                   ("ترجعين تاخذين{h} آخر الدوام.", "c_frontdoor", 1)],
         "done": "المعلمة قالت إن {n} [شاطرة وتحب ترسم|شاطر ويحب يرسم]، وعطت{h} نجمة!",
         "effects": {"fun": 15, "energy": -15, "love": 5}, "grow": 15, "coins": 10},
    ],
    "gas": [
        {"name": "عبي بنزين", "check": _fuel_check, "intro": "وقفتي عند المضخة.", "steps": [
            ("شيلي مسدس البنزين.", "c_d_nozzle", 1), ("عبي التانكي.", "c_d_gaspump", 1),
            ("رجعي المسدس.", "c_d_nozzle", 1)],
         "done": _fuel_done, "cost": 20, "voice": None},
    ],
    "carwash": [
        {"name": "غسيل السيارة", "cost": 10, "intro": "دخلتي السيارة المغسلة، و{n} معك داخل السيارة.",
         "steps": [("المويه والصابون!", "c_d_carwash", 1), ("الفرش الكبيرة تدور.", "c_d_carwash", 1),
                   ("هوا التنشيف.", "c_s_dryer", 1)],
         "done": "السيارة تلمع! و{n} [انبسطت|انبسط] من الفرش الملونة.", "effects": {"fun": 12}, "voice": "laugh"},
    ],
}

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
    """تطلعين بالسيارة. تسوقينها بنفسك: سهم فوق تمشين، تحت فرامل، يمين ويسار تلفين، مسافة بوري.
    أو إنتر في البداية والسيارة تمشي لحالها."""
    name = "السواقة"
    UNITS_PER_SEC = 1.0

    def __init__(self, scene, dest):
        super().__init__(scene)
        self.dest = dest

    def dest_name(self):
        if self.dest == "home":
            return "البيت"
        return ROOMS.get(self.dest, PLACES.get(self.dest, "")).format(n=self.n)

    def start(self):
        s = self.s
        self.phase = "board"
        self.mode = None
        self.speed = 0.0
        self.up = False
        self.down = False
        self.pos = 0.0
        self.warned = set()
        self.eng = None
        self.idle = None
        self.fines = 0
        self.horns = 0
        self.light_t = 0
        self.slow_car = False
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
            if not s.with_grandma:
                self.later(t + 0.5, lambda: self.say(f"حطيتي {self.n} في {seat} وربطتي الحزام.", interrupt=False))
        self.later(t + 2.5, lambda: self.snd("c_engine", 0.85))
        self.later(t + 5.0, self.ask_mode)
        self.busy = t + 5.0

    def ask_mode(self):
        if self.s.fuel <= 0:
            self.say("البنزين خلص! اتصلتي بالسطحة توديك، وكلفتك ٣٠ عملة.")
            self.s.coins = max(0, self.s.coins - 30)
            self.s.fuel = 15
            self.mode = "auto"
            return self.auto()
        if getattr(self, "pre_auto", False):
            self.mode = "auto"
            return self.auto()
        self.phase = "mode"
        self.busy = 0
        fuel = int(self.s.fuel)
        warn = " البنزين قليل، روحي محطة البنزين قريب." if fuel < 20 else ""
        self.say(f"رايحين {self.dest_name()}. البنزين {fuel} بالمية.{warn} "
                 "تبين تسوقين بنفسك؟ مسافة تسوقين، وإنتر السيارة تمشي لحالها.")

    def enter(self):
        if self.phase == "mode":
            self.mode = "auto"
            self.auto()
        elif self.phase == "board":
            self.pre_auto = True
            self.say("تمام، السيارة بتمشي لحالها.")

    def auto(self):
        s = self.s
        self.phase = "auto"
        self.busy = 999
        self.s.set_amb("c_amb_engine", 0.4)
        self.say(f"في الطريق إلى {self.dest_name()}...", interrupt=False)
        if self.dest == "salon":
            self.later(3.5, lambda: self.say(f"مريتي بيت الجدة وخليتي {self.n} عندها.", interrupt=False))
        if random.random() < 0.5:
            self.later(3, lambda: s.voice("happy", 0.5))
        self.later(8, lambda: s.set_amb(None))
        self.later(8, lambda: self.snd("c_carpark", 0.8))
        self.later(13, self.arrive)
        s.fuel = max(0, s.fuel - random.uniform(5, 9))

    # ------------------------------------------------ السواقة بنفسك
    def make_route(self):
        r = []
        n = random.randint(4, 6)
        events = ["turn", "turn", "light", "crossing", "slow", "bump", "turn", "light"]
        random.shuffle(events)
        for e in events[:n]:
            r.append(("road", random.uniform(4, 7)))
            if e == "turn":
                r.append(("turn", random.choice(("يمين", "يسار"))))
            else:
                r.append((e, None))
        r.append(("road", random.uniform(3, 5)))
        r.append(("arrive", None))
        return r

    def space(self):
        if self.phase == "mode":
            self.mode = "drive"
            self.phase = "drive"
            self.route = self.make_route()
            self.ri = 0
            self.seg_left = self.route[0][1]
            self.eng_start()
            self.say("يلا نسوق! امسكي سهم فوق عشان تمشين، وسهم تحت فرامل. يمين ويسار تلفين لما أقول لك، "
                     "ومسافة البوري. خليني أدلك.")
            if self.dest == "salon":
                self.later(6, lambda: self.say(f"مريتي بيت الجدة وخليتي {self.n} عندها.", interrupt=False))
            return
        if self.phase in ("drive", "wait_light", "turning"):
            self.snd("c_d_horn", 0.8)
            self.horns += 1
            if self.slow_car:
                self.slow_car = False
                self.later(1.0, lambda: self.say("السيارة اللي قدامك وسعت لك الطريق.", interrupt=False))
            elif random.random() < 0.4:
                self.later(0.5, lambda: self.s.voice("laugh", 0.6))

    def eng_start(self):
        e = self.app.sounds.snd.get("c_amb_engine")
        i = self.app.sounds.snd.get("c_amb_idle")
        if e:
            self.eng = e[0].play(loops=-1)
        if i:
            self.idle = i[0].play(loops=-1)
        self.mix()

    def mix(self):
        v = self.app.sounds.volume
        if self.eng:
            self.eng.set_volume(0.15 * v + 0.5 * v * self.speed)
        if self.idle:
            self.idle.set_volume(0.35 * v * (1 - self.speed))

    def eng_stop(self):
        for ch in (self.eng, self.idle):
            if ch:
                ch.fadeout(800)
        self.eng = self.idle = None

    def key_hold(self, up=None, down=None):
        if up is not None:
            self.up = up
        if down is not None:
            if down and not self.down and self.speed > 0.5:
                self.snd("c_d_brake", 0.6)
            self.down = down

    def choose(self, d):
        if self.phase != "drive":
            return
        kind, val = self.route[self.ri]
        want = "يمين" if d > 0 else "يسار"
        if kind == "turn" and self.seg_left <= 1.6:
            if want == val:
                self.snd("c_d_blinker", 0.5, 0.5 if d > 0 else -0.5)
                self.say(f"لفيتي {val}. ممتاز!")
                self.next_seg()
            else:
                self.say(f"لا، {val} مو {want}!")
        else:
            self.say("كملي سيدا.")

    def next_seg(self):
        self.ri += 1
        self.warned.discard(self.ri)
        kind, val = self.route[self.ri]
        self.seg_left = val if kind == "road" else 1.6
        if kind == "light":
            self.light_red = random.random() < 0.7
            self.light_t = random.uniform(3, 6)
        if kind == "slow":
            self.slow_car = True
        if kind == "arrive":
            self.arrive_drive()

    def warn(self, kind, val):
        self.snd("c_d_chime", 0.5)
        msg = {"turn": f"بعد شوي لفي {val}.",
               "light": "قدامك إشارة.",
               "crossing": "قدامك ممر مشاة، خففي.",
               "slow": "قدامك سيارة تمشي بطيء. دقي بوري.",
               "bump": "قدامك مطب، خففي.",
               "arrive": f"وصلنا تقريباً، {self.dest_name()} على يمينك."}[kind]
        self.say(msg, interrupt=False)

    def update(self, dt):
        super().update(dt)
        if self.mode != "drive" or self.phase not in ("drive",):
            return
        # السرعة
        if self.down:
            self.speed = max(0.0, self.speed - 1.5 * dt)
        elif self.up:
            cap = 0.35 if self.slow_car else 1.0
            self.speed = min(cap, self.speed + 0.45 * dt)
        else:
            self.speed = max(0.0, self.speed - 0.25 * dt)
        self.mix()
        kind, val = self.route[self.ri]
        nxt = self.route[self.ri + 1] if self.ri + 1 < len(self.route) else ("arrive", None)
        # تنبيه قبل الحدث
        if kind == "road" and self.seg_left < 2.5 and (self.ri + 1) not in self.warned:
            self.warned.add(self.ri + 1)
            self.warn(*nxt)
        self.seg_left -= self.speed * self.UNITS_PER_SEC * dt
        self.s.fuel = max(0, self.s.fuel - self.speed * dt * 0.25)
        if kind == "road":
            if self.seg_left <= 0:
                self.next_seg()
                k2, v2 = self.route[self.ri]
                if k2 == "turn":
                    self.say(f"لفي {v2} الحين!")
                elif k2 == "light":
                    self.say("الإشارة حمرا! وقفي." if self.light_red else "الإشارة خضرا، كملي.")
        elif kind == "turn":
            if self.seg_left <= 0:
                self.snd("c_d_chime", 0.5)
                self.say(f"فاتك اللف! نعيد الطريق... لفي {val} الجاية.")
                self.route.insert(self.ri + 1, ("road", 4))
                self.route.insert(self.ri + 2, ("turn", val))
                self.next_seg()
        elif kind == "light":
            if self.light_red:
                self.light_t -= dt
                if self.light_t <= 0:
                    self.light_red = False
                    self.snd("c_d_chime", 0.5)
                    self.say("خضرا! امشي.")
                elif self.seg_left <= 0.2 and self.speed > 0.15:
                    self.snd("c_d_skid", 0.8)
                    self.later(0.6, lambda: self.snd("c_d_otherhorn", 0.7, -0.5))
                    self.later(0.8, lambda: self.s.voice("cry", 0.7))
                    self.fines += 10
                    self.say("قطعتي الإشارة الحمرا! مخالفة ١٠ عملات. انتبهي!")
                    self.light_red = False
                if self.light_red:
                    self.seg_left = max(0.2, self.seg_left)
            if not self.light_red and self.seg_left <= 0:
                self.next_seg()
        elif kind in ("crossing", "bump"):
            if self.seg_left <= 0.3 and self.speed > 0.45:
                if kind == "crossing":
                    self.snd("c_d_brake", 0.8)
                    self.say("كنتي مسرعة عند ممر المشاة! خففي المرة الجاية.")
                    self.fines += 5
                else:
                    self.snd("c_tower", 0.6)
                    self.later(0.3, lambda: self.s.voice("fuss", 0.6))
                    self.say("بوم! نطيتي المطب بسرعة.")
                self.next_seg()
            elif self.seg_left <= 0:
                if kind == "crossing":
                    self.say("الناس قطعوا. كملي.", interrupt=False)
                self.next_seg()
        elif kind == "slow":
            if self.seg_left <= 0:
                self.slow_car = False
                self.next_seg()

    def arrive_drive(self):
        self.phase = "parking"
        self.eng_stop()
        self.snd("c_d_reverse", 0.5)
        self.later(2.0, lambda: self.snd("c_carpark", 0.8))
        if self.fines:
            self.s.coins = max(0, self.s.coins - self.fines)
        good = self.fines == 0
        msg = "وصلتي بالسلامة! سواقة ممتازة." if good else f"وصلتي، بس عليك مخالفات {self.fines} عملة."
        self.say(msg)
        if good:
            self.s.reward(5, 0)
        self.later(4.0, self.arrive)

    def arrive(self):
        self.s.set_amb(None)
        self.eng_stop()
        self.snd("c_cardoor", 0.85)
        if self.dest == "home":
            self.later(1.2, lambda: self.snd("c_frontdoor", 0.85))
            self.later(4.5, lambda: self.s.enter_place("living"))
            self.later(4.6, lambda: setattr(self, "done", True))
        else:
            if self.dest in ("market", "shop", "pharmacy", "bakery"):
                self.later(1.0, lambda: self.snd("c_shopbell", 0.8))
            self.later(1.5, lambda: self.s.enter_place(self.dest))
            self.later(1.6, lambda: setattr(self, "done", True))
        self.busy = 999

    def stop(self):
        if self.phase in ("drive",):
            self.say("ما تقدرين توقفين في نص الشارع! كملي السواقة.")
            self.cancelled = False
            return
        pass


# ---------------------------------------------------------------- أماكن الحياة اليومية: نشاط بخطوات من البيانات
class PlaceAct(Activity):
    """نشاط في مكان: خطوات (كلام، صوت، ضغطات)، سعر، وتأثير على الطفل."""

    def __init__(self, scene, spec):
        super().__init__(scene)
        self.spec = spec
        self.name = spec["name"]

    def start(self):
        sp = self.spec
        cost = sp.get("cost", 0)
        if cost and self.s.coins < cost:
            self.say(f"{self.name} بـ {cost} عملة، وما يكفي رصيدك.")
            self.done = True
            return
        if sp.get("check"):
            msg = sp["check"](self.s)
            if msg:
                self.say(msg)
                self.done = True
                return
        self.steps = sp["steps"]
        self.step = 0
        self.count = 0
        if sp.get("choices"):
            self.choices = sp["choices"]
            self.phase = "choose"
            self.say(self.fmt(f"{sp.get('intro', '')} {sp['ask']} يمين ويسار، وإنتر. ") + self.choice_label())
        else:
            self.phase = "steps"
            self.say(self.fmt(sp.get("intro", "")) + " " + self.instr())

    def fmt(self, txt):
        import re
        txt = txt.format(n=self.n, h=self.t("ها", "ه"), choice=getattr(self, "picked", ""))
        return re.sub(r"\[([^|\]]*)\|([^\]]*)\]", lambda m: m.group(1) if self.kid["fem"] else m.group(2), txt)

    def instr(self):
        txt, _, n = self.steps[self.step]
        return self.fmt(txt) + {1: " مسافة.", 2: " مسافة مرتين.", 3: " مسافة ثلاث مرات.", 4: " مسافة أربع مرات."}[n]

    def enter(self):
        if self.phase == "choose":
            self.picked = self.choices[self.ci]
            self.choices = None
            self.phase = "steps"
            self.say(f"اخترتي {self.picked}. " + self.instr())
        else:
            self.space()

    def space(self):
        if self.busy or self.phase != "steps":
            return
        txt, sound, n = self.steps[self.step]
        if sound.startswith("voice:"):
            self.s.voice(sound[6:], 0.85)
        else:
            self.snd(sound, 0.85, random.uniform(-0.25, 0.25))
        self.busy = 1.6 if sound.startswith(("c_amb", "c_d_carwash", "c_d_gaspump", "c_z_", "c_h_heart", "c_p_carousel")) else 1.0
        self.count += 1
        if self.count < n:
            return
        self.count = 0
        self.step += 1
        if self.step >= len(self.steps):
            self.phase = "end"
            self.later(self.busy, self.complete)
        else:
            self.later(self.busy, lambda: self.say(self.instr()))

    def complete(self):
        sp = self.spec
        cost = sp.get("cost", 0)
        if cost:
            self.s.coins -= cost
            self.snd("c_pay", 0.7)
            self.later(2.0, lambda: self.snd("c_paydone", 0.7))
        st = self.s.st
        for k, v in sp.get("effects", {}).items():
            st[k] = max(0, min(100, st[k] + v))
        msg = sp["done"](self.s, getattr(self, "picked", None)) if callable(sp.get("done")) else self.fmt(sp.get("done", ""))
        mood = sp.get("voice", "happy")
        if mood:
            self.later(0.4 if not cost else 2.4, lambda: self.s.voice(mood, 0.75))
        self.later(0.2 if not cost else 2.2, lambda: self.finish(sp.get("coins", 0), sp.get("grow", 0), msg))
        self.busy = 3


# ---------------------------------------------------------------- الصالون: خدمة زبونة
class SalonVisit(Activity):
    """أم نور تخدم زبونة: كل خدمة خطوات بأصوات حقيقية، وبعدين الدفع."""
    name = "خدمة زبونة"

    def __init__(self, scene, cust):
        super().__init__(scene)
        self.c = cust

    def start(self):
        c = self.c
        self.si = 0
        self.step = 0
        self.count = 0
        self.score = 0
        self.max_score = 0
        self.phase = "service"
        self.snd("c_s_towel", 0.6)
        names = " و".join(SERVICES[x][0] for x in c["want"])
        detail = "".join(f" {SERVICES[x][3][0]} {c['detail'][x]}." for x in c["want"] if c["detail"].get(x))
        self.say(f"{c['name']} {('قعدت على الكرسي')}. تبي {names}.{detail} " + self.begin_service())

    def begin_service(self):
        sid = self.c["want"][self.si]
        name, price, steps, choice = SERVICES[sid]
        self.steps = steps
        self.step = 0
        self.count = 0
        self.choice = choice
        if choice:
            self.phase = "choose"
            self.choices = choice[1]
            self.ci = 0
            return f"{name}: {choice[0]} يمين ويسار تختارين، وإنتر توافقين. {self.choice_label()}"
        self.phase = "service"
        return f"{name}: " + self.instr()

    def instr(self):
        txt, _, n = self.steps[self.step]
        more = {1: " مسافة.", 2: " مسافة مرتين.", 3: " مسافة ثلاث مرات.", 4: " مسافة أربع مرات.",
                5: " مسافة خمس مرات."}[n]
        return txt + more

    def enter(self):
        if self.phase == "choose":
            sid = self.c["want"][self.si]
            picked = self.choices[self.ci]
            want = self.c["detail"].get(sid)
            self.max_score += 2
            if picked == want:
                self.score += 2
                msg = f"اخترتي {picked}، مثل ما طلبت."
            else:
                msg = f"اخترتي {picked}، بس هي طلبت {want}! بتتضايق شوي."
            self.choices = None
            self.phase = "service"
            self.say(msg + " " + self.instr())
        elif self.phase == "pay":
            self.space()
        else:
            self.space()

    def space(self):
        if self.busy:
            return
        if self.phase == "service":
            txt, sound, n = self.steps[self.step]
            self.snd(sound, 0.85, random.uniform(-0.2, 0.2))
            self.busy = 0.9 if sound not in ("c_s_dryer", "c_s_shower", "c_s_steam", "c_s_timer", "c_s_hotwater", "c_s_foam") else 3.0
            self.count += 1
            if self.count < n:
                return
            self.count = 0
            self.step += 1
            self.max_score += 1
            self.score += 1
            if self.step >= len(self.steps):
                self.si += 1
                if self.si >= len(self.c["want"]):
                    self.later(self.busy, self.ask_pay)
                    self.phase = "wait"
                else:
                    self.later(self.busy, lambda: self.say("خلصت. " + self.begin_service()))
                return
            self.later(self.busy, lambda: self.say(self.instr()))
        elif self.phase == "pay":
            self.pay()

    def ask_pay(self):
        c = self.c
        total = sum(SERVICES[x][1] for x in c["want"])
        disc = 0
        if self.s.offer and self.s.offer in c["want"]:
            disc = int(SERVICES[self.s.offer][1] * 0.2)
        self.total = total - disc
        happy = self.score / max(1, self.max_score)
        self.tip = 0
        if happy >= 0.99:
            self.tip = random.choice((5, 10, 15))
        self.snd("c_s_perfume", 0.5)
        mood = ("عجبها الشغل مرة!" if happy >= 0.99 else "عجبها الشغل." if happy >= 0.7 else "مو مرة مبسوطة.")
        off = f" بعد خصم العرض {disc}." if disc else ""
        self.phase = "pay"
        self.say(f"خلصتي. {c['name']} {mood} الحساب {self.total} عملة{off} اضغطي مسافة عشان تدفع.")

    def pay(self):
        self.busy = 4
        self.phase = "end"
        c = self.c
        if random.random() < 0.6:
            self.snd("c_pay", 0.8)
            self.later(2.2, lambda: self.snd("c_paydone", 0.8))
            how = "دفعت بالفيزا"
        else:
            self.snd("c_s_cash", 0.8)
            how = "دفعت كاش"
        self.later(2.8, lambda: self.snd("c_register", 0.7))
        tip = f" وعطتك بخشيش {self.tip} عملة!" if self.tip else ""
        self.later(3.0, lambda: self.say(f"{how}.{tip}"))
        self.later(4.2, lambda: self.snd("c_s_door", 0.6))
        self.s.salon_done += 1
        self.later(3.2, lambda: self.finish(self.total + self.tip, 0, f"طلعت {c['name']} من الصالون."))

    def stop(self):
        # لو وقفتي في النص، الزبونة ترجع للانتظار
        if self.phase != "end":
            self.s.queue.insert(0, self.c)
        self.done = True


# ---------------------------------------------------------------- مشروع الأكل
class FoodBiz(Activity):
    """أم نور تطبخ وتبيع: تجي طلبات، تطبخين، تغلفين، والمندوب يجي يستلم ويدفع."""
    name = "مشروع الأكل"

    def start(self):
        self.phase = "idle"
        self.order = None
        self.next_t = 3.0
        self.sold = 0
        self.say(f"فتحتي مشروع الأكل. عندك {self.s.inv.get('biz', 0)} حصص مقاضي. "
                 "انتظري الطلبات توصل على الجوال. إسكيب يسكر المشروع.")

    def update(self, dt):
        super().update(dt)
        if self.phase == "idle":
            self.next_t -= dt
            if self.next_t <= 0:
                self.new_order()

    def new_order(self):
        d = random.choice(DISHES)
        qty = random.choice((1, 1, 2, 2, 3))
        self.order = {"dish": d, "qty": qty, "name": random.choice(LADIES)}
        self.phase = "offer"
        self.snd("c_k_notify", 0.8)
        need = d[2] * qty
        self.later(0.6, lambda: self.say(
            f"طلب جديد من {self.order['name']}: {qty} {d[0]}، بـ {d[1] * qty} عملة. يحتاج {need} حصص مقاضي. "
            "إنتر تقبلين، أو مسافة ترفضين."))

    def enter(self):
        if self.busy:
            return
        if self.phase == "offer":
            d, qty = self.order["dish"], self.order["qty"]
            need = d[2] * qty
            if self.s.inv.get("biz", 0) < need:
                self.phase = "idle"
                self.next_t = 15
                return self.say("ما يكفي المقاضي! اشتري مقاضي مشروع الأكل من السوبرماركت. رفضتي الطلب.")
            self.s.inv["biz"] -= need
            self.steps = d[3]
            self.step = 0
            self.count = 0
            self.phase = "cook"
            self.snd("c_fridge", 0.7)
            self.say(f"قبلتي الطلب. يلا نطبخ {d[0]}. " + self.instr())
        else:
            self.space()

    def instr(self):
        txt, _, n = self.steps[self.step]
        return txt + {1: " مسافة.", 2: " مسافة مرتين.", 3: " مسافة ثلاث مرات.", 4: " مسافة أربع مرات."}[n]

    def space(self):
        if self.busy:
            return
        if self.phase == "offer":
            self.phase = "idle"
            self.next_t = random.uniform(15, 30)
            return self.say("رفضتي الطلب.")
        if self.phase == "cook":
            txt, sound, n = self.steps[self.step]
            self.snd(sound, 0.85)
            long = sound in ("c_k_rice", "c_k_boil", "c_k_deepfry", "c_k_dough", "c_k_mixer", "c_k_ding", "c_fry")
            self.busy = 3.5 if long else 0.9
            self.count += 1
            if self.count < n:
                return
            self.count = 0
            self.step += 1
            if self.step >= len(self.steps):
                self.phase = "pack"
                self.packed = 0
                self.later(self.busy, lambda: self.say(
                    f"{self.order['dish'][0]} جاهز! غلفي الطلب: حطيه في العلب وسكريها، وبعدين في الكيس. مسافة ثلاث مرات."))
            else:
                self.later(self.busy, lambda: self.say(self.instr()))
        elif self.phase == "pack":
            self.busy = 1.2
            self.packed += 1
            self.snd("c_k_plate" if self.packed == 1 else "c_k_lid" if self.packed == 2 else "c_bag", 0.8)
            if self.packed >= 3:
                self.phase = "deliver"
                self.busy = 8
                self.later(1.5, lambda: self.say("الطلب جاهز. ننتظر المندوب..."))
                self.later(4.5, lambda: self.snd("c_k_moto", 0.8, 0.4))
                self.later(6.5, lambda: self.snd("c_k_doorbell", 0.8))
                self.later(7.5, lambda: self.say("وصل المندوب! اضغطي مسافة عشان تسلمينه الطلب."))
        elif self.phase == "deliver":
            self.busy = 4
            self.phase = "paid"
            o = self.order
            total = o["dish"][1] * o["qty"]
            self.snd("c_frontdoor", 0.6)
            if random.random() < 0.5:
                self.later(1.0, lambda: self.snd("c_pay", 0.8))
                self.later(3.0, lambda: self.snd("c_paydone", 0.8))
                how = "دفع بالفيزا"
            else:
                self.later(1.0, lambda: self.snd("c_s_cash", 0.8))
                how = "دفع كاش"
            self.sold += 1
            self.later(3.4, lambda: self.say(f"سلمتي الطلب ل{o['name']}، و{how}."))
            self.later(3.6, lambda: self.s.reward(total, 0))
            self.later(4.2, self.back_idle)

    def back_idle(self):
        self.phase = "idle"
        self.order = None
        self.next_t = random.uniform(15, 35)

    def stop(self):
        self.say(f"سكرتي مشروع الأكل. بعتي {self.sold} طلبات اليوم.", interrupt=False)
        self.done = True


# ---------------------------------------------------------------- ألعاب الحديقة
PARK_FUN = {
    "slide": ("الزحليقة", 2, [("اطلعي معه الدرج", "c_steps"), ("وزحلقيه", "c_p_slide")],
              "اضغطي مسافة عشان {n} {t_climb}، ومسافة ثانية {t_slide}."),
    "seesaw": ("السي سو", 2, [("فوق", "c_p_creak"), ("تحت", "c_p_creak")], "اضغطي مسافة عشان تطلعين وتنزلين."),
    "carousel": ("الدوامة", 1, [("دوري الدوامة", "c_p_carousel")], "اضغطي مسافة عشان تدفين الدوامة."),
    "sand": ("الرمل", 1, [("احفري", "c_p_dig")], "اضغطي مسافة عشان تحفرون وتبنون قلعة رمل."),
    "bubbles": ("فقاعات الصابون", 0, [("انفخي", "c_p_bubbles"), ("طقيها", "c_p_pop")], "اضغطي مسافة عشان تنفخين فقاعات."),
    "jump": ("النطاطية", 3, [("نطي", "c_p_jump")], "اضغطي مسافة عشان {n} {t_jump}."),
}


class ParkFun(Activity):
    def __init__(self, scene, key):
        super().__init__(scene)
        self.key = key
        self.name = PARK_FUN[key][0]

    def start(self):
        name, age, steps, intro = PARK_FUN[self.key]
        self.steps = steps
        self.i = 0
        self.say(intro.format(n=self.n, t_climb=self.t("تطلع", "يطلع"), t_slide=self.t("تتزحلق", "يتزحلق"),
                              t_jump=self.t("تنط", "ينط")))

    def space(self):
        if self.busy:
            return
        txt, sound = self.steps[self.i % len(self.steps)]
        self.snd(sound, 0.85, random.uniform(-0.3, 0.3))
        self.busy = 1.5 if sound in ("c_p_carousel", "c_p_bubbles", "c_p_jump", "c_p_dig") else 0.9
        self.i += 1
        st = self.s.st
        st["fun"] = min(100, st["fun"] + 4)
        st["energy"] = max(0, st["energy"] - 0.8)
        st["clean"] = max(0, st["clean"] - (1.5 if self.key == "sand" else 0.3))
        self.s.play_points += 4
        if self.i % len(self.steps) == 0 and random.random() < 0.7:
            self.later(0.5, lambda: self.s.voice("laugh", 0.8))

    def stop(self):
        pts = self.s.play_points
        self.s.play_points = 0
        if pts >= 12:
            self.s.reward(min(10, pts // 5), min(10, pts // 5))
        self.done = True


class IceCream(Activity):
    name = "آيس كريم"

    def start(self):
        if self.s.coins < 5:
            self.say("ما معك عملات كفاية للآيس كريم.")
            self.done = True
            return
        self.snd("c_p_bell", 0.8, 0.5)
        self.choices = ["فانيلا", "شوكولا", "فراولة", "مانجو"]
        self.say(f"عربية الآيس كريم! بخمس عملات. اختاري النكهة بيمين ويسار، وإنتر تشترين. {self.choice_label()}")

    def enter(self):
        if self.busy:
            return
        self.busy = 3
        self.s.coins -= 5
        self.snd("c_s_cash", 0.6)
        f = self.choices[self.ci]
        self.later(1.2, lambda: self.snd("c_eat", 0.8))
        self.later(2.0, lambda: self.s.voice("laugh", 0.8))
        self.s.st["fun"] = min(100, self.s.st["fun"] + 15)
        self.s.st["hunger"] = min(100, self.s.st["hunger"] + 8)
        self.later(2.2, lambda: self.finish(0, 4, f"{self.n} {self.t('تاكل', 'ياكل')} آيس كريم {f} ومبسوط{self.t('ة', '')}!"))

    def space(self):
        self.enter()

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
        life = app.profile.setdefault("life", {})
        if "_wallet" not in life:
            life["_wallet"] = int(saved.get("coins", 60))
        self.inv = dict(saved.get("inv") or {"milk": 30, "diapers": 10, "banana": 2})
        self.toys = list(saved.get("toys") or ["rattle"])
        self.clothes = list(saved.get("clothes") or (["onesie_pink"] if self.kid["fem"] else ["onesie_blue"]))
        self.wearing = saved.get("wearing") or self.clothes[0]
        self.diaper = int(saved.get("diaper", 0))
        self.potty = float(saved.get("potty", 0))
        self.sick = bool(saved.get("sick", False))
        self.prescription = bool(saved.get("prescription", False))
        self.vaccines = list(saved.get("vaccines") or [])
        self.cough_t = 8.0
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
        self.with_grandma = False
        self.queue = []
        self.offer = None
        self.salon_done = 0
        self.arrive_t = 3.0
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

    @property
    def coins(self):
        return int(self.app.profile.setdefault("life", {}).get("_wallet", 60))

    @coins.setter
    def coins(self, v):
        self.app.profile.setdefault("life", {})["_wallet"] = int(v)

    @property
    def fuel(self):
        return float(self.app.profile.setdefault("life", {}).get("_fuel", 80))

    @fuel.setter
    def fuel(self, v):
        self.app.profile.setdefault("life", {})["_fuel"] = max(0.0, min(100.0, float(v)))

    # ------------------------------------------------ الأصوات
    def voice(self, kind, vol=0.8, pan=0.0):
        if self.with_grandma or (self.asleep and kind != "cry"):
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
        if self.sick:
            return self.t("مريضة، فيها حرارة وكحة. وديها المستشفى", "مريض، فيه حرارة وكحة. وديه المستشفى")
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
        sick = (" " + self.t("مريضة", "مريض") + "، " + ("معك وصفة الدكتورة." if self.prescription else "تحتاج دكتور.")) if self.sick else ""
        self.app.say(f"{head}{sick} {g} {'، '.join(parts)}، و{extra}. معك {self.coins} عملة، والبنزين {int(self.fuel)} بالمية. "
                     f"أنتِ في {self.room_name()}.", interrupt=True)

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
                             "inv": self.inv, "toys": self.toys, "clothes": self.clothes,
                             "wearing": self.wearing, "sick": self.sick, "prescription": self.prescription,
                             "vaccines": self.vaccines}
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
        if p == "salon":
            self.with_grandma = True
            self.queue = []
            self.arrive_t = 3.0
            extra = (f" {self.kid['name']} عند جدت{self.t('ها', 'ه')}، وأنتِ تشتغلين. الزبونات بيدخلون واحدة واحدة، "
                     "فوق وتحت تختارين الزبونة، وإنتر تخدمينها. تقدرين تسوين عرض اليوم عشان يجونك زبونات أكثر.")
        if p == "hospital" and self.sick:
            extra = f" {self.kid['name']} {self.t('مريضة', 'مريض')}، اختاري الفحص عند الدكتورة."
        if p == "pharmacy" and self.prescription:
            extra = " معك وصفة الدكتورة، اصرفي الدوا."
        if p == "kinder":
            extra = " روضة فيها ألوان وألعاب ومعلمات."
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
            it.append(self.act_item("مشروع الأكل: استقبلي طلبات وبيعي", FoodBiz))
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
            for p in PLACE_ORDER:
                if age < PLACE_AGE.get(p, 0):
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
        elif r in PLACE_ACTS:
            for sp in PLACE_ACTS[r]:
                label = sp["name"] + (f"، {sp['cost']} عملة" if sp.get("cost") else "")
                it.append((label, lambda sp=sp: self.begin(PlaceAct, sp)))
            if r != "kinder":
                it.append(self.act_item("حضن", Hug))
            it.append(("ارجعي للسيارة", self.back_to_car))
        elif r == "salon":
            it += self.salon_menu()
            it.append(("سكري الصالون وارجعي للسيارة", self.back_to_car))
        elif r == "park":
            it.append(self.act_item("المرجيحة", Swing))
            for key, (name, a0, _, _) in PARK_FUN.items():
                if age >= a0:
                    it.append((name, lambda key=key: self.begin(ParkFun, key)))
            if age >= 2:
                it.append(self.act_item("آيس كريم", IceCream))
            if "ball" in self.toys:
                it.append(self.act_item("العبي بالكورة", Play))
            it.append(self.act_item("دغدغة", Tickle))
            it.append(self.act_item("حضن", Hug))
            it.append(("ارجعي للسيارة", self.back_to_car))
        elif r == "car":
            for p in PLACE_ORDER:
                if age < PLACE_AGE.get(p, 0):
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
        if self.room == "salon":
            self.with_grandma = False
            n = len(self.queue)
            self.queue = []
            self.app.say(f"سكرتي الصالون. خدمتي {self.salon_done} زبونات. "
                         + (f"ومشت {n} زبونات كانوا ينتظرون. " if n else "")
                         + f"أخذتي {self.kid['name']} من بيت جدت{self.t('ها', 'ه')}.", interrupt=True)
            self.salon_done = 0
            self.later(3.0, lambda: self.voice("happy", 0.8))
        if self.cart:
            self.cart = []
            self.app.say("رجعتي الأغراض اللي في العربة لمكانها.", interrupt=False)
        self.app.sounds.play("c_shopbell" if self.room in ("market", "shop") else "c_steps", 0.6)
        self.later(1.2, lambda: self.app.sounds.play("c_cardoor", 0.8))
        self.room = "car"
        self.sel = 0
        self.set_amb(None)
        self.later(2.0, lambda: self.app.say(f"أنتِ في السيارة. وين تروحين؟ {self.menu_label(0)}", interrupt=False))

    def new_customer(self):
        if self.offer and random.random() < 0.5:
            pool = [c for c in COMBOS if self.offer in c] or COMBOS
        else:
            pool = COMBOS
        want = list(random.choice(pool))
        detail = {x: random.choice(SERVICES[x][3][1]) for x in want if SERVICES[x][3]}
        used = {c["name"] for c in self.queue}
        name = random.choice([n for n in LADIES if n not in used])
        cust = {"name": name, "want": want, "detail": detail, "since": time.time()}
        self.queue.append(cust)
        self.app.sounds.play("c_s_door", 0.7)
        names = " و".join(SERVICES[x][0] for x in want)
        self.later(1.5, lambda: self.app.say(f"دخلت {name}، تبي {names}.", interrupt=False))

    def salon_menu(self):
        it = []
        for c in self.queue[:4]:
            names = " و".join(SERVICES[x][0] for x in c["want"])
            it.append((f"خدمي {c['name']}: {names}", lambda c=c: self.serve(c)))
        if not self.queue:
            it.append(("ما فيه زبونات الحين، انتظري شوي", lambda: self.app.say("انتظري، بتدخل زبونة قريب.", interrupt=True)))
        off = SERVICES[self.offer][0] if self.offer else "ما فيه"
        it.append((f"عرض اليوم: {off}", self.next_offer))
        it.append(("قائمة الأسعار", self.price_list))
        return it

    def serve(self, c):
        if c in self.queue:
            self.queue.remove(c)
        self.begin(SalonVisit, c)

    def next_offer(self):
        keys = [None] + list(SERVICES)
        i = keys.index(self.offer) if self.offer in keys else 0
        self.offer = keys[(i + 1) % len(keys)]
        self.app.sounds.play("tick", 0.5)
        if self.offer:
            self.app.say(f"عرض اليوم: خصم ٢٠ بالمية على {SERVICES[self.offer][0]}. بيجونك زبونات يبونه أكثر.",
                         interrupt=True)
        else:
            self.app.say("شلتي العرض.", interrupt=True)

    def price_list(self):
        self.app.say("الأسعار: " + "، ".join(f"{v[0]} {v[1]}" for v in SERVICES.values()) + ".", interrupt=True)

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
            if isinstance(a, Drive) and k in (pygame.K_UP, pygame.K_DOWN):
                return a.key_hold(up=True) if k == pygame.K_UP else a.key_hold(down=True)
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
        if self.act and isinstance(self.act, Drive):
            if ev.key == pygame.K_UP:
                self.act.key_hold(up=False)
            elif ev.key == pygame.K_DOWN:
                self.act.key_hold(down=False)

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
        if self.room == "salon":
            busy = self.act is not None and not self.act.done
            self.arrive_t -= dt
            if self.arrive_t <= 0 and len(self.queue) < 3:
                self.new_customer()
                self.arrive_t = random.uniform(25, 45) if busy else random.uniform(10, 20)
            for c in list(self.queue):
                if now - c["since"] > 150:
                    self.queue.remove(c)
                    self.app.sounds.play("c_s_door", 0.5)
                    self.app.say(f"{c['name']} طال انتظارها ومشت.", interrupt=False)
        if self.with_grandma:
            self.bob += dt
            return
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
        # المرض
        if not self.sick and (st["clean"] < 25 or st["hunger"] < 15) and random.random() < dt / 120:
            self.sick = True
            self.app.say(f"{self.kid['name']} {self.t('تعبانة', 'تعبان')}! جسم{self.t('ها', 'ه')} حار و{self.t('تكح', 'يكح')}. "
                         "وديه المستشفى.", interrupt=False)
        if self.sick:
            st["energy"] = max(0, st["energy"] - 2 * m)
            self.cough_t -= dt
            if self.cough_t <= 0:
                self.cough_t = random.uniform(10, 20)
                lst = self.app.sounds.snd.get("c_h_cough")
                if lst and not self.asleep:
                    ch = random.choice(lst).play()
                    if ch:
                        v = 0.6 * self.app.sounds.volume
                        ch.set_volume(v, v)
        # المزاج
        low = min(st.values())
        if self.sick:
            low = min(low, 30)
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
        if self.with_grandma:
            return self.draw_panel(screen, W, font, ar)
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
        self.draw_panel(screen, W, font, ar)

    def draw_panel(self, screen, W, font, ar):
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
