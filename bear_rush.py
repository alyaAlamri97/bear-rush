"""
اندفاع الدب — اللعبة.
تشغيل:  py -3.13 bear_rush.py

الكلام كله يطلع من قارئ الشاشة (NVDA). الأزرار:
  ↑ ↓  تنقل        Enter  اختيار        Esc  رجوع
  C    وين الدب وكم طاقته وصحته
  Space  وين كل اللاعبين
  I    أغراضك (أحجار، سم، عسل)
  R    يعيد آخر رسالة
  M    يسكّت المايك أو يشغله (أونلاين)
  F1   كيف ألعب
  PageUp / PageDown   صوت المؤثرات
"""
import io
import json
import math
import os
import queue
import random
import sys
import threading
import time
import zipfile
from collections import deque

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import numpy as np
import pygame

import server as rules
try:
    import care
except Exception as _ex:
    care = None
    print("(لعبة محاكاة الحياة الطبيعية ما اشتغلت:", _ex, ")")
try:
    import bear_view          # الشكل البصري (اختياري)
except Exception as _ex:
    bear_view = None
    print("(الشكل البصري ما اشتغل:", _ex, ")")   # قوانين اللعبة نفسها (نفس الملف اللي على السيرفر)

# عنوان السيرفر اللي يجي جاهز في ملف exe (عشان أصحابك ما يكتبونه). نحطه بعد ما نرفع السيرفر.
DEFAULT_SERVER = "bear-rush.onrender.com"

if getattr(sys, "frozen", False):          # شغال من ملف exe
    HERE = os.path.dirname(sys.executable)
    RES = getattr(sys, "_MEIPASS", HERE)
else:
    HERE = RES = os.path.dirname(os.path.abspath(__file__))
PROFILE = os.path.join(HERE, "profile.json")
# لو فيه bear_sounds.zip جنب البرنامج ياخذه، وإلا ياخذ اللي داخل الـexe
SOUNDS_ZIP = os.path.join(HERE, "bear_sounds.zip")
if not os.path.exists(SOUNDS_ZIP):
    SOUNDS_ZIP = os.path.join(RES, "bear_sounds.zip")
MY_SOUNDS = os.path.join(HERE, "my_sounds")   # أصواتك: تغلب على كل الأصوات الثانية
MAX_LEN = {"c_lullaby": 90, "c_song": 90, "c_fill": 8, "c_scrub": 6, "c_nour_cry": 8, "c_fahd_cry": 8,
           "c_nour_laugh": 8, "c_fahd_laugh": 8, "c_drink": 5, "c_page": 4,
           "forest": 90, "win": 8, "lose": 6, "bear_roar": 6, "bear_die": 5, "eat": 5, "honey": 4,
           "bear_step": 3, "run": 2.5, "dice": 2.5}  # الباقي: ٤ ثواني
VOICE_RATE, VOICE_FRAME = 48000, 960   # ٢٠ ملي ثانية، ٤٨ كيلوهيرتز


# ====================================================================== الكلام
class Speech:
    def __init__(self):
        self.out = None
        self.last = ""
        try:
            from accessible_output2.outputs.auto import Auto
            self.out = Auto()
        except Exception as ex:
            print("(ما قدرت أوصل لقارئ الشاشة، بكتب الكلام هني بس)", ex)

    def say(self, text, interrupt=False):
        if not text:
            return
        self.last = text
        print(text, flush=True)
        if self.out:
            try:
                self.out.speak(text, interrupt=interrupt)
            except Exception:
                pass

    def stop(self):
        if self.out:
            try:
                self.out.silence()
            except Exception:
                pass


# ====================================================================== المؤثرات
class Sounds:
    def __init__(self):
        self.snd = {}
        self.mine = set()
        self.volume = 0.8
        self.amb = None
        if not os.path.exists(SOUNDS_ZIP):
            print("(ملف bear_sounds.zip مو موجود، اللعبة بتشتغل بدون مؤثرات)")
            return
        with zipfile.ZipFile(SOUNDS_ZIP) as z:
            for n in z.namelist():
                if not n.lower().endswith((".ogg", ".wav")):
                    continue
                base = os.path.basename(n).rsplit(".", 1)[0]
                key = base.rsplit("_", 1)[0] if base.rsplit("_", 1)[-1].isdigit() else base
                try:
                    s = pygame.mixer.Sound(file=io.BytesIO(z.read(n)))
                    self.snd.setdefault(key, []).append(s)
                except Exception:
                    pass

    def add_real(self, real):
        for k, v in real.items():
            if v and k not in self.mine:
                self.snd[k] = v

    def load_mine(self):
        """يقرا مجلد my_sounds: مثلاً bear_roar.mp3 أو bear_roar_1.mp3 و bear_roar_2.mp3."""
        self.mine = set()
        if not os.path.isdir(MY_SOUNDS):
            os.makedirs(MY_SOUNDS, exist_ok=True)
            return
        found = {}
        for f in sorted(os.listdir(MY_SOUNDS)):
            base, ext = os.path.splitext(f)
            if ext.lower() not in (".mp3", ".ogg", ".wav", ".flac"):
                continue
            key = base.rsplit("_", 1)[0] if base.rsplit("_", 1)[-1].isdigit() else base
            key = key.strip().lower()
            try:
                x = sound_to_mono(pygame.mixer.Sound(os.path.join(MY_SOUNDS, f)))
            except Exception as ex:
                print("(ما قدرت أقرا", f, ex, ")")
                continue
            # نشيل الصمت من البداية والنهاية، ونقص الطول، ونظبط المستوى
            loud = np.where(np.abs(x) > 0.02 * (np.abs(x).max() or 1))[0]
            if len(loud):
                x = x[max(0, loud[0] - 2000): loud[-1] + 4000]
            x = x[: int(MAX_LEN.get(key, MAX_LEN.get(key.rsplit("_", 1)[0], 4)) * 44100)]
            fade = min(len(x) // 4, 2000)
            if fade:
                x[-fade:] *= np.linspace(1, 0, fade)
            x = x / (np.abs(x).max() or 1) * (0.5 if key == "forest" else 0.9)
            found.setdefault(key, []).append(mono_to_sound(x))
        for k, v in found.items():
            self.snd[k] = v
            self.mine.add(k)
        if found:
            print("أصواتك من my_sounds:", ", ".join(sorted(found)))

    def play(self, name, vol=1.0, pan=0.0):
        lst = self.snd.get(name)
        if not lst:
            return
        ch = random.choice(lst).play()
        if ch:
            v = max(0.0, min(1.0, vol * self.volume))
            l = v * min(1.0, 1 - pan)
            r = v * min(1.0, 1 + pan)
            ch.set_volume(l, r)

    def ambience(self, name, vol=0.25):
        if self.amb:
            self.amb.fadeout(600)
            self.amb = None
        lst = self.snd.get(name)
        if lst:
            self.amb = lst[0].play(loops=-1, fade_ms=1200)
            if self.amb:
                self.amb.set_volume(vol * self.volume)


# ====================================================================== أصوات دب حقيقية
# تسجيلات حقيقية لدببة غريزلي من هيئة الحدائق الوطنية الأمريكية (nps.gov).
# اللعبة تنزّلها أول مرة، وتقطّع منها لحظات الزئير والزمجرة لحالها.
REAL_DIR = os.path.join(HERE, "bear_real")
# الحزمة bear_sounds.zip صارت فيها أصوات دب مختارة، فما نحتاج نحمّل شي.
# لو حبيتي ترجعين تسجيلات الحدائق الوطنية، حطي الروابط هني مرة ثانية.
REAL_BEAR = {}


def download_real_bear():
    """يشتغل في الخلفية. يرجع True لو الملفات جاهزة."""
    import urllib.request
    os.makedirs(REAL_DIR, exist_ok=True)
    ok = True
    for key, url in REAL_BEAR.items():
        path = os.path.join(REAL_DIR, key + ".mp3")
        if os.path.exists(path) and os.path.getsize(path) > 10000:
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 BearRush"})
            with urllib.request.urlopen(req, timeout=60) as r, open(path + ".part", "wb") as f:
                f.write(r.read())
            os.replace(path + ".part", path)
        except Exception as ex:
            print("(ما قدرت أنزّل صوت الدب", key, ex, ")")
            ok = False
    return ok


def sound_to_mono(snd):
    a = pygame.sndarray.array(snd).astype(np.float32) / 32768
    return a.mean(axis=1) if a.ndim == 2 else a


def mono_to_sound(x):
    x = np.clip(x, -1, 1)
    st = np.ascontiguousarray(np.stack([x, x], axis=1) * 32000).astype(np.int16)
    return pygame.sndarray.make_sound(st)


def find_calls(x, sr, min_len=0.35, max_len=4.0):
    """يلقى لحظات الصوت العالي (زئير، زمجرة) في تسجيل طويل. يرجع [(بداية، نهاية، قوة)]."""
    win = int(sr * 0.03)
    n = len(x) // win
    if n < 3:
        return []
    env = np.sqrt((x[: n * win].reshape(n, win) ** 2).mean(axis=1))
    thr = max(env.max() * 0.2, np.median(env) * 3)
    loud = env > thr
    segs, i = [], 0
    while i < n:
        if loud[i]:
            j = i
            while j < n and (loud[j] or loud[j:j + 10].any()):   # نسمح بسكتات قصيرة (٠.٣ ثانية)
                j += 1
            segs.append((i, j))
            i = j
        else:
            i += 1
    out = []
    for a, b in segs:
        s0 = max(0, a * win - int(0.08 * sr))
        s1 = min(len(x), b * win + int(0.25 * sr))
        if min_len <= (s1 - s0) / sr <= max_len * 2:
            s1 = min(s1, s0 + int(max_len * sr))
            out.append((s0, s1, float(env[a:b].max())))
    return sorted(out, key=lambda t: -t[2])


def cut(x, s0, s1, sr, peak=0.9):
    y = x[s0:s1].copy()
    f = min(len(y) // 4, int(0.03 * sr))
    if f:
        y[:f] *= np.linspace(0, 1, f)
        y[-f * 3:] *= np.linspace(1, 0, f * 3)
    m = np.abs(y).max() or 1
    return y / m * peak


def load_real_bear():
    """يرجع {اسم الصوت: [pygame.Sound]} من التسجيلات الحقيقية."""
    out = {}
    sr = 44100
    def get(key):
        p = os.path.join(REAL_DIR, key + ".mp3")
        if not os.path.exists(p):
            return None
        try:
            return sound_to_mono(pygame.mixer.Sound(p))
        except Exception:
            return None
    x = get("roar")
    if x is not None:
        calls = [c for c in find_calls(x, sr, 0.6, 4.0)][:3]
        if calls:
            out["bear_roar"] = [mono_to_sound(cut(x, a, b, sr, 0.95)) for a, b, _ in calls]
    x = get("vocal")
    if x is not None:
        calls = find_calls(x, sr, 0.35, 3.0)
        long_ = [c for c in calls if (c[1] - c[0]) / sr >= 0.8][:5]
        short = [c for c in calls if (c[1] - c[0]) / sr < 0.8][:4]
        if long_:
            out["bear_growl"] = [mono_to_sound(cut(x, a, b, sr, 0.85)) for a, b, _ in long_]
        if short:
            out["bear_hurt"] = [mono_to_sound(cut(x, a, b, sr, 0.9)) for a, b, _ in short]
        if "bear_roar" not in out and long_:
            out["bear_roar"] = out["bear_growl"][:2]
    x = get("eating")
    if x is not None:
        calls = find_calls(x, sr, 0.8, 3.0)[:3]
        if calls:
            out["eat"] = [mono_to_sound(cut(x, a, b, sr, 0.95)) for a, b, _ in calls]
            out["honey"] = out["eat"]
    return out


# ====================================================================== الشبكة والمايك
class Net:
    """اتصال بالسيرفر في خيط لحاله. الرسائل توصل في self.inbox."""

    def __init__(self, url, on_voice):
        self.url = url
        self.inbox = queue.Queue()
        self.outbox = queue.Queue()
        self.on_voice = on_voice
        self.ws = None
        self.alive = False
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            from websockets.sync.client import connect
            with connect(self.url, open_timeout=90, max_size=2 ** 20, ping_interval=20, ping_timeout=40) as ws:
                self.ws = ws
                self.alive = True
                self.inbox.put({"t": "_connected"})
                threading.Thread(target=self.sender, daemon=True).start()
                for raw in ws:
                    if isinstance(raw, (bytes, bytearray)):
                        if len(raw) > 1:
                            self.on_voice(raw[0], raw[1:])
                        continue
                    try:
                        self.inbox.put(json.loads(raw))
                    except ValueError:
                        pass
        except Exception as ex:
            self.inbox.put({"t": "_failed", "why": str(ex)})
        finally:
            self.alive = False
            self.inbox.put({"t": "_closed"})

    def sender(self):
        while self.alive:
            try:
                item = self.outbox.get(timeout=1)
            except queue.Empty:
                continue
            try:
                self.ws.send(item)
            except Exception:
                return

    def send(self, msg):
        if self.alive:
            self.outbox.put(json.dumps(msg, ensure_ascii=False))

    def send_bytes(self, data):
        if self.alive and self.outbox.qsize() < 50:
            self.outbox.put(bytes(data))

    def close(self):
        self.alive = False
        try:
            self.ws.close()
        except Exception:
            pass


def _find_lib(pkg, names):
    """يدور على مكتبة (dll) داخل حزمة بايثون، أو داخل ملف exe، أو في النظام."""
    import ctypes
    import ctypes.util
    import importlib.util
    dirs = []
    try:
        spec = importlib.util.find_spec(pkg)
        if spec and spec.submodule_search_locations:
            dirs += list(spec.submodule_search_locations)
    except Exception:
        pass
    dirs += [os.path.join(RES, pkg), RES, HERE]
    for d in dirs:
        for n in names:
            path = os.path.join(d, n)
            if os.path.exists(path):
                try:
                    if os.name == "nt":
                        os.add_dll_directory(d)
                    return ctypes.CDLL(path)
                except Exception as ex:
                    print("(ما قدرت أفتح", path, ex, ")")
    for n in names:
        found = ctypes.util.find_library(n.replace("lib", "").split(".")[0])
        if found:
            try:
                return ctypes.CDLL(found)
            except Exception:
                pass
    return None


class Opus:
    """ضغط Opus (نفس اللي يستخدمه تيليقرام وواتساب) عن طريق ctypes."""
    VOIP, SET_BITRATE, SET_COMPLEXITY, SET_SIGNAL, SIGNAL_VOICE = 2048, 4002, 4010, 4024, 3001

    def __init__(self):
        import ctypes
        self.c = ctypes
        self.lib = _find_lib("pyogg", ["opus.dll", "libopus.dll", "libopus-0.dll", "libopus.so.0", "libopus.so"])
        if not self.lib:
            raise OSError("opus مو موجود")
        L = self.lib
        L.opus_encoder_create.restype = ctypes.c_void_p
        L.opus_encoder_create.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_int)]
        L.opus_decoder_create.restype = ctypes.c_void_p
        L.opus_decoder_create.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_int)]
        L.opus_encode.restype = ctypes.c_int
        L.opus_encode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
        L.opus_decode.restype = ctypes.c_int
        L.opus_decode.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]

    def encoder(self, bitrate):
        err = self.c.c_int()
        enc = self.lib.opus_encoder_create(VOICE_RATE, 1, self.VOIP, self.c.byref(err))
        if err.value != 0 or not enc:
            raise OSError("opus encoder")
        ctl = self.lib.opus_encoder_ctl
        ctl(self.c.c_void_p(enc), self.c.c_int(self.SET_BITRATE), self.c.c_int(bitrate))
        ctl(self.c.c_void_p(enc), self.c.c_int(self.SET_COMPLEXITY), self.c.c_int(10))
        ctl(self.c.c_void_p(enc), self.c.c_int(self.SET_SIGNAL), self.c.c_int(self.SIGNAL_VOICE))
        return enc

    def decoder(self):
        err = self.c.c_int()
        dec = self.lib.opus_decoder_create(VOICE_RATE, 1, self.c.byref(err))
        if err.value != 0 or not dec:
            raise OSError("opus decoder")
        return dec

    def encode(self, enc, pcm16):
        out = self.c.create_string_buffer(1500)
        n = self.lib.opus_encode(enc, pcm16.ctypes.data, len(pcm16), out, 1500)
        return out.raw[:n] if n > 0 else b""

    def decode(self, dec, data):
        """data=None يعني الحزمة ضاعت: Opus يخمّن صوت مكانها (PLC)."""
        pcm = np.zeros(VOICE_FRAME, dtype=np.int16)
        if data is None:
            n = self.lib.opus_decode(dec, None, 0, pcm.ctypes.data, VOICE_FRAME, 0)
        else:
            n = self.lib.opus_decode(dec, data, len(data), pcm.ctypes.data, VOICE_FRAME, 0)
        return pcm if n > 0 else np.zeros(VOICE_FRAME, dtype=np.int16)


class Denoise:
    """RNNoise: يشيل صوت المروحة والمكيف والكيبورد، ويعطي احتمال إن فيه كلام."""

    def __init__(self):
        import ctypes
        self.c = ctypes
        self.lib = _find_lib("pyrnnoise", ["rnnoise.dll", "librnnoise.so", "librnnoise.dylib"])
        if not self.lib:
            raise OSError("rnnoise مو موجود")
        self.lib.rnnoise_create.restype = ctypes.c_void_p
        self.lib.rnnoise_create.argtypes = [ctypes.c_void_p]
        self.lib.rnnoise_process_frame.restype = ctypes.c_float
        self.lib.rnnoise_process_frame.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        self.st = self.lib.rnnoise_create(None)
        self.buf = np.zeros(480, dtype=np.float32)

    def process(self, x):
        """x: float32 بمقياس int16، طوله ٩٦٠. يرجع (الصوت النظيف، احتمال الكلام)."""
        out = np.empty_like(x)
        vad = 0.0
        for k in (0, 480):
            inp = np.ascontiguousarray(x[k:k + 480], dtype=np.float32)
            res = np.empty(480, dtype=np.float32)
            vad = max(vad, self.lib.rnnoise_process_frame(self.st, res.ctypes.data, inp.ctypes.data))
            out[k:k + 480] = res
        return out, vad


class Voice:
    """المايك والسماعة بجودة عالية:
    ٤٨ كيلوهيرتز + Opus + إزالة ضوضاء RNNoise + تعديل مستوى الصوت + مخزن ضد التقطيع."""
    BITRATE = 40000
    PKT_OPUS, PKT_END = 2, 3

    def __init__(self):
        self.ok = False
        self.mic_on = True
        self.active = False         # داخل طاولة؟
        self.net = None
        self.peers = {}             # slot -> {"dec", "q", "playing", "plc", "ended"}
        self.lock = threading.Lock()
        self.open = False           # البوابة مفتوحة (يتكلم)
        self.hang = 0
        self.preroll = deque(maxlen=2)
        self.gain = 1.0
        self.hp_x = 0.0
        self.hp_y = 0.0
        self.play_level = 0.0       # مستوى صوت الأصحاب (عشان الصدى)
        try:
            self.opus = Opus()
            self.enc = self.opus.encoder(self.BITRATE)
        except Exception as ex:
            print("(Opus ما اشتغل:", ex, ")")
            self.opus = None
        try:
            self.dn = Denoise()
        except Exception as ex:
            print("(إزالة الضوضاء ما اشتغلت:", ex, ")")
            self.dn = None
        if not self.opus:
            return
        try:
            import sounddevice as sd
            self.sd = sd
            self.inp = sd.InputStream(samplerate=VOICE_RATE, channels=1, dtype="int16",
                                      blocksize=VOICE_FRAME, latency="low", callback=self.mic_cb)
            self.outp = sd.OutputStream(samplerate=VOICE_RATE, channels=1, dtype="float32",
                                        blocksize=VOICE_FRAME, latency="low", callback=self.spk_cb)
            self.inp.start()
            self.outp.start()
            self.ok = True
        except Exception as ex:
            print("(المايك ما اشتغل:", ex, ")")

    # ---------------------------------------------------------------- المايك
    def clean(self, x):
        """فلتر يشيل الهمهمة تحت ٨٠ هيرتز، وبعدها RNNoise."""
        a = 0.9896      # ٨٠ هيرتز عند ٤٨ كيلو
        y = np.empty_like(x)
        px, py = self.hp_x, self.hp_y
        for i in range(len(x)):          # ٩٦٠ عينة بس، سريع كفاية
            py = a * (py + x[i] - px)
            px = x[i]
            y[i] = py
        self.hp_x, self.hp_y = px, py
        if self.dn:
            return self.dn.process(y)
        rms = float(np.sqrt(np.mean(y ** 2)))
        return y, (1.0 if rms > 500 else 0.0)

    def mic_cb(self, data, frames, t, status):
        if not (self.mic_on and self.active and self.net):
            self.open = False
            return
        try:
            x = data[:, 0].astype(np.float32)
            y, vad = self.clean(x)
            rms = float(np.sqrt(np.mean(y ** 2))) + 1e-3
            # ضد الصدى البسيط: لو أصحابك يتكلمون وصوتك مو أعلى منهم بوضوح، ما نفتح
            echo = self.play_level > 0.02 and rms < self.play_level * 32768 * 0.6
            if vad > 0.6 and not echo:
                self.hang = 20          # نكمل ٤٠٠ ملي ثانية بعد ما تسكت
            elif self.hang > 0:
                self.hang -= 1
            # تعديل المستوى بهدوء: نخلي الكلام حوالي -٢٠ dBFS
            if vad > 0.6:
                want = min(6.0, max(0.5, 2600.0 / rms))
                self.gain += (want - self.gain) * 0.05
            y = y * self.gain
            peak = float(np.max(np.abs(y)))
            if peak > 30000:
                y *= 30000 / peak
            pcm = y.astype(np.int16)
            if self.hang > 0:
                if not self.open:
                    self.open = True
                    for old in self.preroll:          # اللي قبل الكلمة بشوي عشان ما تنقطع أول حرف
                        self.send(old)
                    self.preroll.clear()
                self.send(pcm)
            else:
                if self.open:
                    fade = (pcm * np.linspace(1, 0, len(pcm))).astype(np.int16)
                    self.send(fade)
                    self.net.send_bytes(bytes([self.PKT_END]))
                    self.open = False
                self.preroll.append(pcm)
        except Exception as ex:
            print("(خطأ في المايك:", ex, ")")

    def send(self, pcm):
        pkt = self.opus.encode(self.enc, pcm)
        if pkt:
            self.net.send_bytes(bytes([self.PKT_OPUS]) + pkt)

    # ---------------------------------------------------------------- السماعة
    def incoming(self, slot, data):
        if not data or not self.opus:
            return
        kind = data[0]
        with self.lock:
            p = self.peers.get(slot)
            if p is None:
                p = self.peers[slot] = {"dec": self.opus.decoder(), "q": deque(), "playing": False,
                                        "plc": 0, "ended": False}
            if kind == self.PKT_END:
                p["ended"] = True
                return
            if kind != self.PKT_OPUS:
                return                       # نسخة قديمة من اللعبة
            p["ended"] = False
            p["q"].append(self.opus.decode(p["dec"], bytes(data[1:])))
            if len(p["q"]) > 12:             # تأخر كثير (النت علّق): نلحق
                while len(p["q"]) > 4:
                    p["q"].popleft()

    def spk_cb(self, out, frames, t, status):
        mix = np.zeros(frames, dtype=np.float32)
        with self.lock:
            for p in self.peers.values():
                q = p["q"]
                if not p["playing"]:
                    # نبدأ لما يكون عندنا ٦٠ ملي ثانية مخزنة، أو الكلام خلص
                    if len(q) >= 3 or (q and p["ended"]):
                        p["playing"] = True
                    else:
                        continue
                if q:
                    f = q.popleft()
                    p["plc"] = 0
                elif not p["ended"] and p["plc"] < 3:
                    f = self.opus.decode(p["dec"], None)     # النت تأخر: Opus يكمّل الصوت
                    p["plc"] += 1
                else:
                    p["playing"] = False
                    continue
                n = min(frames, len(f))
                mix[:n] += f[:n].astype(np.float32) / 32768.0
        level = float(np.sqrt(np.mean(mix ** 2)))
        self.play_level = max(level, self.play_level * 0.9)
        # ليميتر ناعم لو تكلموا كلهم مرة وحدة
        peak = float(np.max(np.abs(mix))) if frames else 0
        if peak > 0.95:
            mix = np.tanh(mix)
        out[:, 0] = mix


# ====================================================================== الملف الشخصي
def copy_to_clipboard(text):
    """ينسخ النص عشان تلصقينه في الواتساب أو أي مكان."""
    try:
        import ctypes
        k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
        k32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
        k32.GlobalAlloc.restype = ctypes.c_void_p
        k32.GlobalLock.argtypes = [ctypes.c_void_p]
        k32.GlobalLock.restype = ctypes.c_void_p
        k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        u32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
        u32.SetClipboardData.restype = ctypes.c_void_p
        data = text.encode("utf-16-le") + b"\x00\x00"
        if not u32.OpenClipboard(None):
            return False
        u32.EmptyClipboard()
        h = k32.GlobalAlloc(0x0002, len(data))
        ptr = k32.GlobalLock(h)
        ctypes.memmove(ptr, data, len(data))
        k32.GlobalUnlock(h)
        u32.SetClipboardData(13, h)
        u32.CloseClipboard()
        return True
    except Exception:
        return False


def load_profile():
    p = {"name": "", "server": DEFAULT_SERVER, "friends": [], "volume": 0.8, "mic": True}
    try:
        with open(PROFILE, encoding="utf-8") as f:
            p.update(json.load(f))
    except Exception:
        pass
    if not p.get("server"):
        p["server"] = DEFAULT_SERVER
    return p


def save_profile(p):
    try:
        with open(PROFILE, "w", encoding="utf-8") as f:
            json.dump(p, f, ensure_ascii=False, indent=1)
    except Exception:
        pass


def server_url(s):
    s = s.strip().rstrip("/")
    if s.startswith(("ws://", "wss://")):
        return s
    if s.startswith("https://"):
        return "wss://" + s[8:]
    if s.startswith("http://"):
        return "ws://" + s[7:]
    host = s.split("/")[0]
    if host.startswith(("localhost", "127.", "192.168.", "10.")) or host.replace(".", "").isdigit():
        return "ws://" + (s if ":" in host else s + ":8765")
    return "wss://" + s


HELP_FARKLE = ("فاركل. لعبة زهر، ستة زهرات. في دورك ترمي الستة، ولازم تاخذ مجموعة وحدة على الأقل تنحسب. "
               "الواحد بعشر نقاط، والخمسة بخمس. ثلاثة متشابهة: الاثنينات عشرين لين الستات ستين، والوحايد خمسة وسبعين. "
               "أربعة متشابهة من مية وعشر لين مية وستين، وخمسة من ثلاث مية وعشرين لين أربع مية وعشرين، "
               "وستة من ست مية وخمسة وعشرين لين سبع مية وخمسين. الستريت الصغير مية، والكبير ميتين، "
               "وثلاث أزواج مية وخمسين، والفل هاوس ومجموعتين ثلاثية ميتين وخمسين. "
               "بعدها ترمي الباقي أو تحفظ نقاطك. إذا رميت وما طلع شي ينحسب، فاركل وتروح نقاط الدور كلها. "
               "وإذا كل الستة انحسبت، زهر حار وترمي الستة من جديد. ما تقدر تحفظ أقل من ثلاثين، وأول حفظ لازم خمسين. "
               "الأزرار: سي الزهر الحالي، المسافة نقاط الكل، آي نقاطك، تي دور مين، آر يعيد آخر رسالة.")

HELP_JACK = ("جاكارو. سباق كرات بالورق. كل واحد عنده أربع كرات بالبيت، والطريق ستة وسبعين خانة، "
             "والهدف تمشي كراتك الدورة كاملة وتدخلها الأمان. بالفريق لازم الثمان كرات كلها تدخل، "
             "وإذا خلّصت تكمل تلعب على كرات شريكك. "
             "الإكّة تطلّع كرة أو تمشي وحدة أو إحدى عشر، والشايب يطلّع كرة. الأربع ترجع لورا أربع. "
             "السبع تمشي كرة سبع أو تقسمها على كرتين. الولد يبدّل كرة لك مع كرة لاعب ثاني. البنت اثنعش، والباقي على رقمه. "
             "إذا نزلت على كرة، ترجع بيتها، حتى لو كرتك أو كرة شريكك. ما تقدر تعدي كرتك. "
             "الكرة اللي على قاعدتها ما أحد يعديها ولا ينزل عليها، والكرة اللي قدام جدار محمية. "
             "إذا ما عندك حركة تحرق ورقة، وإذا كل كراتك بالبيت وما عندك إكّة ولا شايب تنحرق أوراقك كلها. "
             "في المعقدة: الشايب يمشي ثلاثطعش ويكنس كل اللي في طريقه، والخمس تحرك أي كرة، والعشر تخلي اللي بعدك يحرق ورقة ويضيع دوره. "
             "الأزرار: المسافة تقرا اللوحة كلها، آي أوراقك، سي آخر ورقة انلعبت، تي دور مين، آر يعيد آخر رسالة.")

HELP_MAIN = ("ألعاب الطاولة: اندفاع الدب، وفاركل، وجاكارو. تقدر تلعب مع بوتات بدون نت، أو أونلاين مع أصحابك والمايك. "
             "داخل أي لعبة، اضغط إف وَن تسمع قوانينها. الأسهم تتنقل، وإنتر يختار، وإسكيب يرجع، "
             "إم يسكت المايك، وبيج أب وبيج داون صوت المؤثرات.")

GAME_AR = {"bear": "اندفاع الدب", "farkle": "فاركل", "jackaroo": "جاكارو", "uno": "أونو", "domino": "دومينو"}

HELP_UNO = ("أونو. كل واحد معه ٧ أوراق، وأول واحد يخلص أوراقه ياخذ نقاط اللي باقي عند الكل. "
            "تلعب ورقة نفس اللون أو نفس الرقم أو الرمز، أو جوكر. أوراقك مرتبة: الأصفر، بعده الأحمر، بعده الأخضر، بعده الأزرق، وآخر شي الجواكر. "
            "المنع يضيع دور اللي بعدك، والعكس يقلب الاتجاه، واسحب ٢ يخلي اللي بعدك يسحب ورقتين ويضيع دوره. "
            "الجوكر تختار فيه اللون، وجوكر اسحب ٤ تلعبه بس إذا ما عندك من اللون اللي على الطاولة، واللي بعدك يقدر يتحداك. "
            "إذا تحداك وعندك اللون، تسحب أنت ٤. وإذا ما عندك، هو يسحب ٦. "
            "إذا ما عندك ورقة، اسحب وحدة، وإذا تنلعب تقدر تلعبها على طول. "
            "لما يبقى معك ورقة وحدة، اضغط يو خلال ٣ ثواني وتقول أونو، وإلا يقدرون يمسكونك وتسحب ٣. "
            "وإذا أحد نسى يقولها، اضغط يو تمسكه. النقاط: الأرقام على رقمها، المنع والعكس واسحب ٢ عشرين، والجواكر خمسين. "
            "الأزرار: سي الورقة اللي على الطاولة، آي أوراقك، المسافة أو إس النقاط، تي دور مين، يو أونو.")

HELP_DOMINO = ("دومينو. القطع من صفر لين ستة، وكل واحد معه ٧ قطع. يبدأ اللي عنده أكبر دبل. "
               "في دورك تركّب قطعة رقمها يطابق واحد من طرفين السلسلة، يمين أو يسار. "
               "إذا ما عندك شي يركب، تسحب من الكومة، وإذا القطعة تركب تقدر تلعبها على طول. وإذا الكومة فاضية، باص. "
               "الجولة تخلص لما أحد يخلص قطعه، أو لما تنقفل وما أحد يقدر يلعب. "
               "كل واحد ينحسب عليه مجموع النقاط اللي باقية في قطعه، والدبل صفر لو هو آخر قطعة ينحسب عشر. الأقل أحسن. "
               "اللي يوصل للحد يطلع من اللعبة، وآخر واحد يبقى يفوز. "
               "الأزرار: سي طرفين السلسلة، في السلسلة كاملة، آي قطعك، المسافة أو إس النقاط، إي معلومات اللعبة، تي دور مين.")
LV_AR = {"easy": "سهل", "medium": "متوسط", "hard": "صعب"}

HELP = ("اندفاع الدب. الهدف توصل خط النهاية قبل الكل، وقبل ما ياكلك الدب. "
        "كلكم تبدون عند المربع ثلاثين، والدب وراكم. في دورك تقدر ترمي النرد، أو تسحب حجر يقفزك من أربعة لين ستة، "
        "أو ترجع تضرب الدب من الخلف لو كنت قريب منه، فتنقص صحته ويرجع ثلاث مربعات، أو تدف صاحبك لقدّام. "
        "والسم والعسل تستخدمهم وبعدها تكمل دورك: السم يحرق الدب ويبطئه، والعسل يوقفه دور كامل. "
        "كل عشر مربعات فيه صندوق فيه غرض. إذا مات الدب يطلع دب أقوى منه. "
        "وإذا أكلك الدب، تقدر تدف صاحب لك آخر دفعة، وتبقى تسمع وتسولف لين تخلص الجولة. "
        "الأزرار: سي وين الدب، المسافة وين اللاعبين، آي أغراضك، آر يعيد آخر رسالة، إم يسكت المايك، "
        "بيج أب وبيج داون صوت المؤثرات، وإسكيب رجوع.")


# ====================================================================== اللعبة
class App:
    def __init__(self):
        pygame.mixer.pre_init(44100, -16, 2, 1024)
        pygame.init()
        pygame.mixer.set_num_channels(64)
        self.screen = pygame.display.set_mode((bear_view.W, bear_view.H) if bear_view else (640, 240))
        self.view = None
        self.scene = None
        if bear_view:
            try:
                self.view = bear_view.View(self.screen)
            except Exception as ex:
                print("(الشكل البصري ما اشتغل:", ex, ")")
        pygame.display.set_caption("ألعاب الطاولة")
        pygame.key.set_repeat(350, 80)
        self.speech = Speech()
        self.sounds = Sounds()
        self.sounds.load_mine()
        self.profile = load_profile()
        self.sounds.volume = self.profile.get("volume", 0.8)
        self.voice = Voice()
        self.voice.mic_on = self.profile.get("mic", True)
        self.net = None
        self.menus = []          # [{"title", "items": [(label, fn)], "i"}]
        self.input = None        # {"prompt", "text", "done": fn}
        self.mode = "menu"       # menu | offline | online
        self.local = None        # BearGame للعب بدون نت
        self.local_q = deque()
        self.state = None        # آخر حالة لعبة
        self.table = None
        self.invites = []        # [(from, table)]
        self.online = set()
        self.my_turn = False
        self.running = True
        self.last_ping = 0
        self.delayed = []         # أصوات تنتظر وقتها
        self.want_lobby = False   # لما يوصل الاتصال، نفتح قائمة أونلاين؟
        self.welcomed = False
        self.net_done = True
        self.retry_at = 0
        self.real_thread = None
        self.real_done = None
        if REAL_BEAR and not os.path.exists(os.path.join(REAL_DIR, "eating.mp3")):
            self.real_thread = threading.Thread(target=lambda: setattr(self, "real_done", download_real_bear()),
                                                daemon=True)
            self.real_thread.start()
        else:
            self.real_done = True

    # ------------------------------------------------------------ أدوات
    def say(self, text, interrupt=False):
        self.speech.say(text, interrupt)
        if getattr(self, "view", None):
            self.view.text(text)

    def save(self):
        save_profile(self.profile)

    @property
    def me(self):
        return self.profile.get("name") or "أنا"

    def open_menu(self, title, items, replace=False, quiet_title=False):
        if replace and self.menus:
            self.menus.pop()
        self.menus.append({"title": title, "items": items, "i": 0})
        if quiet_title:
            self.say(items[0][0])
        else:
            self.say(f"{title}. {items[0][0]}")

    def close_menu(self):
        if len(self.menus) > 1:
            self.menus.pop()
            m = self.menus[-1]
            self.say(f"{m['title']}. {m['items'][m['i']][0]}", interrupt=True)

    def reset_menus(self):
        self.menus = []

    def ask_text(self, prompt, done, initial=""):
        self.input = {"prompt": prompt, "text": initial, "done": done}
        pygame.key.start_text_input()
        self.say(prompt + (f". المكتوب الحين: {initial}" if initial else "") + ". اكتب واضغط إنتر.", interrupt=True)

    # ------------------------------------------------------------ القائمة الرئيسية
    def main_menu(self):
        self.mode = "menu"
        self.reset_menus()
        if not getattr(self, "intro_done", False):
            self.intro_done = True
            self.sounds.play("intro", 0.9)
        self.sounds.ambience("room", 0.4)
        self.state = None
        self.open_menu("ألعاب الطاولة", [
            ("العب مع بوتات، بدون نت", self.choose_offline_game),
            ("العب أونلاين مع أصحابك", self.go_online),
            ("أصدقائي", self.friends_menu),
            ("الإعدادات", self.settings_menu),
            ("كيف ألعب", lambda: self.say(HELP_MAIN, interrupt=True)),
            ("اطلع من اللعبة", self.quit),
        ])

    def quit(self):
        self.running = False

    def first_run(self):
        if not self.profile.get("name"):
            self.say("هلا فيك في ألعاب الطاولة!", interrupt=True)

            def done(t):
                if t.strip():
                    self.profile["name"] = t.strip()[:20]
                    save_profile(self.profile)
                    self.say(f"تمام يا {self.profile['name']}. هذا معرّفك، وأصحابك يضيفونك فيه.")
                    self.main_menu()
                    self.connect()
                else:
                    self.first_run()
            self.ask_text("اكتب اسمك اللي بيشوفه أصحابك", done)
        else:
            self.main_menu()

    # ------------------------------------------------------------ بدون نت
    def choose_offline_game(self):
        self.open_menu("اختار اللعبة", [
            ("اندفاع الدب", lambda: self.offline_setup("bear")),
            ("فاركل", lambda: self.offline_setup("farkle")),
            ("جاكارو", lambda: self.offline_setup("jackaroo")),
            ("أونو", lambda: self.offline_setup("uno")),
            ("دومينو", lambda: self.offline_setup("domino")),
            ("محاكاة الحياة الطبيعية: نور وفهد", self.care_setup),
            ("رجوع", self.close_menu)])

    def care_setup(self):
        if not care:
            return self.say("محاكاة الحياة الطبيعية ما اشتغلت في جهازك.", interrupt=True)
        life = self.profile.get("life") or {}

        def both():
            ok = all(int((life.get(k) or {}).get("level", 0)) >= 1 for k in ("nour", "fahd"))
            if not ok:
                return self.say("عشان تلعبين بالاثنين مع بعض، خلصي يوم الولادة لنور وفهد أول.", interrupt=True)
            self.care_start("both", None)

        self.open_menu("محاكاة الحياة الطبيعية. مين تبين تربين", [
            ("نور، البنت", lambda: self.care_levels("nour")),
            ("فهد، الولد", lambda: self.care_levels("fahd")),
            ("نور وفهد مع بعض", both),
            ("رجوع", self.close_menu)])

    def care_start(self, kid, level):
        self.reset_menus()
        self.state = None
        self.scene = care.CareScene(self, kid, level)

    def care_levels(self, kid):
        life = self.profile.get("life") or {}
        sv = life.get(kid) or {}
        name = care.KIDS[kid]["name"]
        started = "level" in sv
        cur = int(sv.get("level", 0))
        done = list(sv.get("done_levels") or [])
        items = []
        if started:
            items.append((f"كملي: المرحلة {cur + 1}، {care.LEVELS[cur]['title']}", lambda: self.care_start(kid, None)))
        else:
            items.append(("ابدئي الحياة من يوم الولادة", lambda: self.care_start(kid, None)))
        for i, L in enumerate(care.LEVELS):
            n = i + 1
            unlocked = n == 1 or (n - 1) in done or n == cur + 1
            state = "خلصتيها" if n in done else ("مفتوحة" if unlocked else "مقفلة")
            if unlocked and started:
                act = (lambda i=i: self.care_start(kid, i))
            elif unlocked:
                act = (lambda: self.care_start(kid, None))
            else:
                act = (lambda n=n: self.say(f"المرحلة {n} مقفلة. خلصي المرحلة {n - 1} أول.", interrupt=True))
            items.append((f"المرحلة {n}: {L['title']}، {state}", act))
        if started:
            def restart():
                (self.profile.setdefault("life", {})).pop(kid, None)
                self.care_start(kid, None)
            items.append(("ابدئي من جديد من يوم الولادة", lambda: self.open_menu(
                f"متأكدة؟ بتبدين حياة {name} من جديد", [("لا، رجوع", self.close_menu), ("نعم، من جديد", restart)])))
        items.append(("رجوع", self.close_menu))
        self.open_menu(f"مراحل {name}", items)

    def offline_setup(self, game):
        cfg = {"game": game, "bots": 3 if game == "jackaroo" else 2, "level": "medium",
               "finish": 300, "target": 1000, "mode": "regular", "teams": True,
               "uno_target": 500, "limit": 100, "dteams": False}

        def items():
            if game == "jackaroo":
                its = [(f"عدد اللاعبين: {cfg['bots'] + 1}. إنتر يغيره", cycle_bots)]
            else:
                its = [(f"عدد البوتات: {cfg['bots']}. إنتر يغيره", cycle_bots)]
            its.append((f"صعوبة البوتات: {LV_AR[cfg['level']]}. إنتر يغيرها", cycle_level))
            if game == "bear":
                its.append((f"خط النهاية: {cfg['finish']}. إنتر يغيره", cycle_finish))
            elif game == "farkle":
                its.append((f"الهدف: {cfg['target']} نقطة. إنتر يغيره", cycle_target))
            elif game == "uno":
                its.append((f"الهدف: {cfg['uno_target']} نقطة. إنتر يغيره", cycle_uno))
            elif game == "domino":
                its.append((f"حد النقاط: {cfg['limit']}. إنتر يغيره", cycle_limit))
                if cfg["bots"] == 3:
                    its.append((f"اللعب: {'فريقين' if cfg['dteams'] else 'كل واحد لحاله'}. إنتر يغيره", cycle_dteams))
            else:
                its.append((f"النوع: {'معقدة' if cfg['mode'] == 'complex' else 'عادية'}. إنتر يغيره", cycle_mode))
                if cfg["bots"] == 3:
                    its.append((f"اللعب: {'فريقين' if cfg['teams'] else 'كل واحد لحاله'}. إنتر يغيره", cycle_teams))
            its += [("ابدأ", start), ("رجوع", self.close_menu)]
            return its

        def refresh():
            m = self.menus[-1]
            i = m["i"]
            m["items"] = items()
            m["i"] = min(i, len(m["items"]) - 1)
            self.say(m["items"][m["i"]][0], interrupt=True)

        def cycle_uno():
            tg = list(rules.games.UNO_TARGETS)
            cfg["uno_target"] = tg[(tg.index(cfg["uno_target"]) + 1) % len(tg)]
            refresh()

        def cycle_limit():
            tg = list(rules.games.DOM_LIMITS)
            cfg["limit"] = tg[(tg.index(cfg["limit"]) + 1) % len(tg)]
            refresh()

        def cycle_dteams():
            cfg["dteams"] = not cfg["dteams"]
            refresh()

        def cycle_bots():
            if game == "jackaroo":
                cfg["bots"] = 1 if cfg["bots"] == 3 else 3
            elif game == "domino":
                cfg["bots"] = cfg["bots"] % 3 + 1
            elif game == "uno":
                cfg["bots"] = cfg["bots"] % 7 + 1
            else:
                cfg["bots"] = cfg["bots"] % 5 + 1
            refresh()

        def cycle_level():
            order = ["easy", "medium", "hard"]
            cfg["level"] = order[(order.index(cfg["level"]) + 1) % 3]
            refresh()

        def cycle_finish():
            opts = [150, 200, 300, 400, 500, 600, 800, 1000]
            cfg["finish"] = opts[(opts.index(cfg["finish"]) + 1) % len(opts)]
            refresh()

        def cycle_target():
            opts = list(rules.games.FARKLE_TARGETS)
            cfg["target"] = opts[(opts.index(cfg["target"]) + 1) % len(opts)]
            refresh()

        def cycle_mode():
            cfg["mode"] = "complex" if cfg["mode"] == "regular" else "regular"
            refresh()

        def cycle_teams():
            cfg["teams"] = not cfg["teams"]
            refresh()

        def start():
            players = [{"name": self.me}] + [{"name": bn, "bot": cfg["level"], "fem": fem}
                                              for bn, fem in rules.pick_bot_names(cfg["bots"], [self.me])]
            random.shuffle(players)
            self.start_offline(players, cfg)

        self.open_menu(GAME_AR[game], items())

    def game_ambience(self, game):
        if game == "bear":
            self.sounds.ambience("forest", 0.45)
        elif game == "farkle":
            self.sounds.ambience(None)            # فاركل هادية، بدون جو
        else:
            self.sounds.ambience("room", 0.25)    # ألعاب الطاولة في غرفة دافية جنب المدفأة

    def start_offline(self, players, cfg):
        self.mode = "offline"
        self.reset_menus()
        self.local_q.clear()
        self.state = None
        self.offline_cfg = (players, cfg)
        self.game_ambience(cfg["game"])

        def emit(to, msg):
            if to is None or to == self.me:
                self.local_q.append(msg)
        self.local = rules.make_game(cfg["game"], players, cfg, emit, False)

    # ------------------------------------------------------------ أونلاين
    def reconnect(self):
        if self.net:
            self.net.close()
        self.net = None
        self.net_done = True
        self.welcomed = False
        self.online = set()
        self.connect()

    def net_alive(self):
        return bool(self.net and self.net.alive)

    def connected(self):
        return bool(self.net and self.net.alive and self.welcomed)

    def connect(self, want_lobby=False):
        """يتصل بالسيرفر. بدون want_lobby يتصل بهدوء (عشان نعرف مين متصل وتوصلنا الدعوات)."""
        if not self.profile.get("server") or not self.profile.get("name"):
            return
        if want_lobby:
            self.want_lobby = True
        if self.net and (self.net.alive or not self.net_done):
            return
        self.welcomed = False
        self.net_done = False
        self.net = Net(server_url(self.profile["server"]), self.voice.incoming)
        self.voice.net = self.net

    def go_online(self):
        if not self.profile.get("server"):
            self.say("ما حطيت عنوان السيرفر للحين.", interrupt=True)
            return self.edit_server(then=self.go_online)
        self.mode = "online"
        self.table = None
        if self.connected():
            return self.lobby_menu()
        self.reset_menus()
        self.say("أتصل بالسيرفر… إذا كان نايم ممكن ياخذ دقيقة يصحى. اصبر علي.", interrupt=True)
        self.connect(want_lobby=True)

    def lobby_menu(self):
        self.mode = "online"
        self.reset_menus()
        inv = len(self.invites)
        items = [("سوّ طاولة جديدة", lambda: self.net.send({"t": "create"}))]
        if inv:
            items.insert(0, (f"عندك {inv} دعوة. اسمعها", self.invites_menu))
        n_on = len([f for f in self.profile["friends"] if f in self.online])
        items += [(f"أصدقائي، {n_on} أونلاين", self.friends_menu),
                  ("ارجع للقائمة الرئيسية", self.leave_online)]
        self.open_menu("أونلاين", items)

    def invites_menu(self):
        items = [(f"دعوة من {f}. إنتر تدخل طاولته", (lambda tid=tid: self.join(tid))) for f, tid in self.invites]
        items.append(("رجوع", self.close_menu))
        self.open_menu("الدعوات", items)

    def join(self, tid):
        self.invites = [x for x in self.invites if x[1] != tid]
        self.mode = "online"
        self.net.send({"t": "join", "table": tid})

    def leave_online(self):
        """نطلع من الطاولة ونرجع للقائمة، بس نخلي الاتصال عشان نعرف مين متصل."""
        if self.table and self.connected():
            self.net.send({"t": "leave"})
        self.voice.active = False
        self.table = None
        self.state = None
        self.main_menu()

    def table_menu(self, keep_index=False):
        t = self.table
        i = self.menus[-1]["i"] if (keep_index and self.menus) else 0
        self.reset_menus()
        host = t["host"] == self.me
        game = t.get("game", "bear")
        o = t.get("opts", {"finish": t["finish"], "target": 1000, "mode": "regular", "teams": True})
        who = "، ".join(t["members"] + [f"بوت {LV_AR.get(b, b)}" for b in t["bots"]])
        items = [(f"اللعبة: {GAME_AR[game]}", lambda: self.say(GAME_AR[game], interrupt=True)),
                 (f"مين في الطاولة: {who}", lambda: self.say(who, interrupt=True))]
        if host:
            opts = [150, 200, 300, 400, 500, 600, 800, 1000]
            order = ["bear", "farkle", "jackaroo", "uno", "domino"]

            def nxt():
                v = opts[(opts.index(t["finish"]) + 1) % len(opts)] if t["finish"] in opts else 300
                self.net.send({"t": "finish", "value": v})

            def nxt_game():
                self.net.send({"t": "game", "value": order[(order.index(game) + 1) % len(order)]})

            def cyc_opt(key, vals):
                cur = o.get(key, vals[0])
                self.net.send({"t": "opt", "key": key, "value": vals[(vals.index(cur) + 1) % len(vals)] if cur in vals else vals[0]})

            def nxt_target():
                tg = list(rules.games.FARKLE_TARGETS)
                self.net.send({"t": "opt", "key": "target", "value": tg[(tg.index(o["target"]) + 1) % len(tg)]})
            game_opts = []
            if game == "bear":
                game_opts.append((f"خط النهاية: {t['finish']}. إنتر يغيره", nxt))
            elif game == "farkle":
                game_opts.append((f"الهدف: {o['target']} نقطة. إنتر يغيره", nxt_target))
            elif game == "uno":
                game_opts.append((f"الهدف: {o.get('uno_target', 500)} نقطة. إنتر يغيره",
                                  lambda: cyc_opt("uno_target", list(rules.games.UNO_TARGETS))))
            elif game == "domino":
                game_opts.append((f"حد النقاط: {o.get('limit', 100)}. إنتر يغيره",
                                  lambda: cyc_opt("limit", list(rules.games.DOM_LIMITS))))
                game_opts.append((f"لو أربعة: {'فريقين' if o.get('dteams') else 'كل واحد لحاله'}. إنتر يغيره",
                                  lambda: self.net.send({"t": "opt", "key": "dteams", "value": not o.get("dteams")})))
            else:
                game_opts.append((f"النوع: {'معقدة' if o['mode'] == 'complex' else 'عادية'}. إنتر يغيره",
                                  lambda: self.net.send({"t": "opt", "key": "mode",
                                                         "value": "regular" if o["mode"] == "complex" else "complex"})))
                game_opts.append((f"لو أربعة: {'فريقين' if o['teams'] else 'كل واحد لحاله'}. إنتر يغيره",
                                  lambda: self.net.send({"t": "opt", "key": "teams", "value": not o["teams"]})))
            items = [("ابدأ اللعبة", lambda: self.net.send({"t": "start"})),
                     (f"اللعبة: {GAME_AR[game]}. إنتر يغيرها", nxt_game)] + game_opts + [
                     ("ادعُ صديق", self.invite_menu),
                     ("ضيف بوت سهل", lambda: self.net.send({"t": "add_bot", "level": "easy"})),
                     ("ضيف بوت متوسط", lambda: self.net.send({"t": "add_bot", "level": "medium"})),
                     ("ضيف بوت صعب", lambda: self.net.send({"t": "add_bot", "level": "hard"})),
                     ("شيل آخر بوت", lambda: self.net.send({"t": "remove_bot"}))] + items[1:]
        items.append(("اطلع من الطاولة", lambda: self.net.send({"t": "leave"})))
        self.menus.append({"title": "الطاولة", "items": items, "i": min(i, len(items) - 1)})
        if not keep_index:
            self.say(f"أنت في الطاولة. المايك {'شغال' if self.voice.mic_on else 'مسكّت'}. {items[0][0]}")

    def invite_menu(self):
        fr = self.profile["friends"]
        if not fr:
            self.say("ما عندك أصدقاء للحين. ضيفهم من قائمة أصدقائي.", interrupt=True)
            return
        self.net.send({"t": "who", "names": fr})
        on = [f for f in fr if f in self.online]
        off = [f for f in fr if f not in self.online]
        items = [(f"{f}، أونلاين", (lambda f=f: self.net.send({"t": "invite", "to": f}))) for f in on]
        items += [(f"{f}، أوفلاين", (lambda f=f: self.say(f"{f} أوفلاين الحين.", interrupt=True))) for f in off]
        items.append(("رجوع", self.close_menu))
        self.open_menu("ادعُ صديق", items)

    # ------------------------------------------------------------ الأصدقاء والإعدادات
    def friend_status(self, f):
        if not self.connected():
            return "ما أعرف، اللعبة مو متصلة بالسيرفر"
        return "أونلاين" if f in self.online else "أوفلاين"

    def friends_items(self):
        fr = self.profile["friends"]
        items = [(f"معرّفي: {self.me}. إنتر ينسخه عشان ترسله لأصحابك", self.share_id),
                 ("ضيف صديق بمعرّفه", self.add_friend)]
        # المتصلين أول
        for f in sorted(fr, key=lambda x: (x not in self.online, x)):
            items.append((f"{f}، {self.friend_status(f)}", (lambda f=f: self.friend_actions(f))))
        items.append(("رجوع", self.close_menu))
        return items

    def friends_menu(self):
        if self.connected():
            self.net.send({"t": "who", "names": self.profile["friends"]})
        elif self.profile.get("server"):
            self.connect()
        n_on = len([f for f in self.profile["friends"] if f in self.online])
        title = f"أصدقائي. عندك {len(self.profile['friends'])}، و{n_on} منهم أونلاين" if self.connected() else "أصدقائي"
        self.open_menu(title, self.friends_items())

    def refresh_friends(self):
        if self.menus and self.menus[-1]["title"].startswith("أصدقائي"):
            m = self.menus[-1]
            m["items"] = self.friends_items()
            m["i"] = min(m["i"], len(m["items"]) - 1)

    def share_id(self):
        if copy_to_clipboard(self.me):
            self.say(f"نسخت معرّفك: {self.me}. الحين الصقه لأصحابك في الواتساب بكنترول في.", interrupt=True)
        else:
            self.say(f"معرّفك هو: {self.me}. قوله لأصحابك يكتبونه بالضبط.", interrupt=True)

    def friend_actions(self, f):
        items = []
        if self.table and f in self.online:
            items.append((f"ادعُ {f} لطاولتك", lambda: self.net.send({"t": "invite", "to": f})))
        items += [(f"شيل {f} من أصدقائي", lambda: self.remove_friend(f)),
                  ("رجوع", self.close_menu)]
        self.open_menu(f"{f}، {self.friend_status(f)}", items)

    def add_friend(self):
        def done(t):
            t = t.strip()
            if t and t not in self.profile["friends"] and t != self.me:
                self.profile["friends"].append(t)
                save_profile(self.profile)
                self.say(f"ضفت {t}.")
                if self.connected():
                    self.net.send({"t": "who", "names": self.profile["friends"]})
            self.menus.pop()
            self.friends_menu()
        self.ask_text("اكتب معرّف صديقك بالضبط مثل ما كتبه هو", done)

    def remove_friend(self, f):
        if f in self.profile["friends"]:
            self.profile["friends"].remove(f)
            save_profile(self.profile)
        self.say(f"شلت {f}.", interrupt=True)
        while self.menus and not self.menus[-1]["title"].startswith("أصدقائي"):
            self.menus.pop()
        if self.menus:
            self.menus.pop()
        self.friends_menu()

    def settings_menu(self):
        p = self.profile
        items = [(f"اسمي: {p['name']}. إنتر يغيره", self.edit_name),
                 (f"عنوان السيرفر: {p['server'] or 'ما انحط'}. إنتر يغيره", lambda: self.edit_server()),
                 (f"المايك: {'شغال' if p.get('mic', True) else 'مسكّت'}. إنتر يغيره", self.toggle_mic_setting),
                 ("رجوع", self.close_menu)]
        if self.menus and self.menus[-1]["title"] == "الإعدادات":
            i = self.menus[-1]["i"]
            self.menus[-1]["items"] = items
            self.say(items[i][0], interrupt=True)
        else:
            self.open_menu("الإعدادات", items)

    def edit_name(self):
        def done(t):
            if t.strip():
                self.profile["name"] = t.strip()[:20]
                save_profile(self.profile)
                self.reconnect()
            self.settings_menu()
        self.ask_text("اكتب اسمك الجديد", done, self.profile["name"])

    def edit_server(self, then=None):
        def done(t):
            self.profile["server"] = t.strip()
            save_profile(self.profile)
            self.reconnect()
            if then:
                then()
            elif self.menus and self.menus[-1]["title"] == "الإعدادات":
                self.settings_menu()
        self.ask_text("اكتب عنوان السيرفر، مثلاً bear-rush.onrender.com", done, self.profile.get("server", ""))

    def toggle_mic_setting(self):
        self.profile["mic"] = not self.profile.get("mic", True)
        self.voice.mic_on = self.profile["mic"]
        save_profile(self.profile)
        self.settings_menu()

    # ------------------------------------------------------------ رسائل اللعبة
    def handle(self, msg):
        t = msg.get("t")
        if t == "_connected":
            self.net.send({"t": "hello", "name": self.me, "friends": self.profile["friends"]})
        elif t in ("_failed", "_closed"):
            was = self.welcomed
            self.welcomed = False
            self.net_done = True
            self.online = set()
            self.retry_at = time.time() + 60
            if self.want_lobby and not was:
                self.want_lobby = False
                self.say("ما قدرت أتصل بالسيرفر. تأكد من العنوان والنت، وجرب مرة ثانية.", interrupt=True)
                if self.mode == "online":
                    self.leave_online()
            elif self.mode == "online" and was:
                self.say("انقطع الاتصال بالسيرفر.", interrupt=True)
                self.leave_online()
            self.voice.active = False
        elif t == "error":
            self.say(msg["text"], interrupt=True)
            self.want_lobby = False
            self.retry_at = time.time() + 600
            if self.net:
                self.net.close()
            if self.mode == "online":
                self.leave_online()
        elif t == "welcome":
            self.welcomed = True
            if self.want_lobby:
                self.want_lobby = False
                self.sounds.play("join")
                self.say(f"اتصلت يا {msg['name']}.")
                self.lobby_menu()
        elif t == "online":
            self.online = set(msg["names"])
            self.refresh_friends()
        elif t == "presence":
            if msg["online"]:
                self.online.add(msg["name"])
                self.sounds.play("join", 0.7)
                self.say(f"{msg['name']} الحين أونلاين.")
            else:
                self.online.discard(msg["name"])
                self.say(f"{msg['name']} الحين أوفلاين.")
            self.refresh_friends()
        elif t == "invite":
            self.invites.append((msg["from"], msg["table"]))
            self.sounds.play("join")
            self.say(f"{msg['from']} يدعوك لطاولته. روح لقائمة العب أونلاين عشان تدخل.")
            if self.table is None and self.menus and self.menus[-1]["title"] == "أونلاين":
                self.lobby_menu()
        elif t == "table":
            self.mode = "online"
            first = self.table is None
            self.table = msg["table"]
            self.voice.active = True
            if not self.table["playing"] and (self.state is None or self.state.get("phase") == "over" or first):
                if not (self.menus and self.menus[-1]["title"] in ("ادعُ صديق",)):
                    self.table_menu(keep_index=not first)
        elif t == "left":
            self.table = None
            self.state = None
            self.voice.active = False
            self.lobby_menu()
        elif t == "note":
            for s in msg.get("sfx", []):
                self.sounds.play(s)
            self.say(msg["text"])
        elif t == "ev":
            self.on_event(msg)
        elif t == "state":
            first = self.state is None or self.state.get("phase") == "over"
            self.state = msg["state"]
            if first and self.mode == "online" and self.state["phase"] != "over":
                self.reset_menus()   # بدت اللعبة
                self.game_ambience(self.state.get("game", "bear"))
        elif t == "turn_of":
            if msg["name"] and msg["name"] != self.me:
                self.say(f"دور {msg['name']}.")
        elif t == "your_turn":
            self.my_turn = True
            if not msg.get("again"):
                self.sounds.play("your_turn")
            self.reset_menus()
            if msg.get("title"):
                title = msg["title"]
            else:
                me = self.my_player()
                d = (me["pos"] - self.state["bear"]["pos"]) if me and self.state and "bear" in self.state else 99
                if d <= 6:
                    self.sounds.play("heartbeat", 0.8)
                title = "كمّل دورك" if msg.get("again") else f"دورك. أنت عند {me['pos'] if me else ''}، والدب وراك بـ {rules.plural_squares(d)}"
            self.turn_menu(title, msg["options"])
        elif t == "last_push":
            self.reset_menus()
            self.sounds.play("your_turn")
            self.open_menu("الدب أكلك! بس عندك آخر دفعة تنقذ فيها صاحبك",
                           [(o["label"], (lambda a=o["id"]: self.act(a))) for o in msg["options"]])
        elif t == "game_over":
            self.state = msg["state"]
            self.my_turn = False
            # فزت = تسفيق، خسرت أو أكلك الدب = واك واك وااااك
            won = self.me in (msg.get("winners") or [msg.get("winner")])
            self.delayed.append((time.time() + 1.0, "win" if won else "lose", 1.0))
            if self.view and won:
                self.view.fx(["win"], self.state)
            self.after_game()

    def turn_menu(self, title, options):
        """قائمة الدور. لو الخيارات مجموعات (أوراق جاكارو): أول تختار الورقة، وبعدها الحركة."""
        if not options or "group" not in options[0]:
            return self.open_menu(title, [(o["label"], (lambda a=o["id"]: self.act(a))) for o in options])
        groups = []
        for o in options:
            key = (o["group"], o.get("card"))
            if not groups or groups[-1][0] != key:
                groups.append((key, []))
            groups[-1][1].append(o)
        items = []
        for (gname, _), opts in groups:
            if len(opts) == 1:
                items.append((f"{gname}: {opts[0]['label']}" if gname != opts[0]["label"] else gname,
                              (lambda a=opts[0]["id"]: self.act(a))))
            else:
                def sub(gname=gname, opts=opts):
                    self.open_menu(gname, [(o["label"], (lambda a=o["id"]: self.act(a))) for o in opts]
                                   + [("رجوع للأوراق", self.close_menu)])
                if all(o["label"].startswith("اختار") for o in opts):
                    items.append((f"{gname}، وتختار اللون", sub))
                else:
                    items.append((f"{gname}، {len(opts)} حركات", sub))
        self.open_menu(title, items)

    def on_event(self, msg):
        me = self.my_player()
        bear = self.state.get("bear") if self.state else None
        d = (me["pos"] - bear["pos"]) if (me and bear and "pos" in me) else 20
        near = max(0.25, min(1.0, 1.2 - d / 25))   # أصوات الدب أعلى كل ما قرب منك
        sfx = msg.get("sfx", [])
        if self.view:
            self.view.fx([x for x in sfx if x != "win"], self.state)
        walking = "bear_step" in sfx
        for s in sfx:
            if s == "win":
                continue   # صوت الفوز/الخسارة يطلع مع نهاية اللعبة، كل واحد على حسب نتيجته
            if walking and s in ("bear_roar", "bear_growl"):
                # يبدا يمشي، وبعد نص ثانية يزأر
                self.delayed.append((time.time() + 0.6, s, near))
            elif s.startswith("bear"):
                self.sounds.play(s, near, pan=0.0)
            else:
                self.sounds.play(s)
        if msg.get("text"):
            self.say(msg["text"])

    def my_player(self):
        if not self.state:
            return None
        return next((p for p in self.state["players"] if p["name"] == self.me), None)

    def act(self, action):
        self.my_turn = False
        self.reset_menus()
        if self.mode == "offline" and self.local:
            err = self.local.act(self.me, action)
        else:
            self.net.send({"t": "act", "action": action})
            err = None
        if err:
            self.say(err)

    def after_game(self):
        self.reset_menus()
        if self.mode == "offline":
            players, cfg = self.offline_cfg
            self.open_menu("خلصت الجولة", [
                ("العب مرة ثانية", lambda: self.start_offline(players, cfg)),
                ("القائمة الرئيسية", self.main_menu)], quiet_title=True)
        else:
            self.state = {"phase": "over"}
            self.open_menu("خلصت الجولة", [("ارجع للطاولة", lambda: self.table and self.table_menu())],
                           quiet_title=True)

    # ------------------------------------------------------------ معلومات سريعة
    def info_bear(self):
        if not self.state or "bear" not in self.state:
            return self.say("ما فيه سباق الحين.", interrupt=True)
        b = self.state["bear"]
        me = self.my_player()
        txt = f"الدب رقم {b['no']} عند المربع {b['pos']}. صحته {max(0, b['hp'])} من {b['max_hp']}، وطاقته {b['energy']}."
        if b["poison"]:
            txt += f" مسموم لـ {b['poison']} أدوار."
        if b["honey"]:
            txt += " مشغول بالعسل."
        if me and me["alive"]:
            txt += f" ووراك بـ {rules.plural_squares(me['pos'] - b['pos'])}."
        self.say(txt, interrupt=True)

    def info_players(self):
        if not self.state or "players" not in self.state:
            return self.say("ما فيه سباق الحين.", interrupt=True)
        f = self.state["finish"]
        parts = []
        for p in sorted(self.state["players"], key=lambda x: -x["pos"]):
            if p["alive"]:
                parts.append(f"{p['name']} عند {p['pos']}، باقي {rules.g(p, 'له', 'لها')} {max(0, f - p['pos'])}")
            else:
                parts.append(f"{p['name']} {rules.g(p, 'أكله', 'أكلها')} الدب")
        self.say(f"خط النهاية {f}. " + ". ".join(parts), interrupt=True)

    def info_items(self):
        me = self.my_player()
        if not me:
            return self.say("ما فيه سباق الحين.", interrupt=True)
        self.say(f"عندك {me['stones']} حجر، و{me['poison']} سم، و{me['honey']} عسل.", interrupt=True)

    # ---- أونو والدومينو
    def card_game_key(self, k, game):
        st = self.state
        G = rules.games
        me = self.my_player()
        if k == pygame.K_u and game == "uno":
            if self.mode == "offline" and self.local:
                err = self.local.act(self.me, "uno")
            else:
                self.net.send({"t": "act", "action": "uno"})
                err = None
            if err:
                self.say(err, interrupt=True)
            return None
        if k == pygame.K_c:
            if game == "uno":
                col = f"، واللون المطلوب {G.UNO_COL_AR[st['color']]}" if st["top"][0] == "W" else ""
                return self.say(f"على الطاولة {G.uno_name(tuple(st['top']))}{col}.", interrupt=True)
            if not st["chain"]:
                return self.say("الطاولة فاضية.", interrupt=True)
            return self.say(f"الطرفين: يسار {st['chain'][0][0]}، يمين {st['chain'][-1][1]}.", interrupt=True)
        if k == pygame.K_v and game == "domino":
            if not st["chain"]:
                return self.say("الطاولة فاضية.", interrupt=True)
            return self.say("السلسلة من اليسار: " + "، ".join(f"{a} {b}" for a, b in st["chain"]), interrupt=True)
        if k in (pygame.K_i, pygame.K_h):
            if not me or not me.get("hand"):
                return self.say("ما عندك شي.", interrupt=True)
            if game == "uno":
                return self.say(f"عندك {len(me['hand'])}: " + "، ".join(G.uno_name(tuple(c)) for c in me["hand"]),
                                interrupt=True)
            return self.say(f"عندك {len(me['hand'])} قطع: " + "، ".join(G.dom_name(tuple(t)) for t in me["hand"]),
                            interrupt=True)
        if k in (pygame.K_SPACE, pygame.K_s):
            what = "أوراق" if game == "uno" else "قطع"
            parts = [f"{p['name']} {p['score']} نقطة" + ("، طالع" if p.get("out") else f" و{p['cards']} {what}")
                     for p in st["players"]]
            lim = st.get("target") or st.get("limit")
            return self.say(("الهدف " if game == "uno" else "الحد ") + f"{lim}. " + "، ".join(parts), interrupt=True)
        if k == pygame.K_e:
            if game == "domino":
                return self.say(f"في الكومة {st['boneyard']} قطع. " + ("فريقين." if st.get("teams") else ""),
                                interrupt=True)
            return self.say(f"في الكومة {st['deck']} ورقة. الاتجاه {'عادي' if st['dir'] == 1 else 'معكوس'}.",
                            interrupt=True)
        return False

    # ---- فاركل
    def info_dice(self):
        st = self.state
        if not st or st.get("game") != "farkle":
            return
        if st["roll"]:
            txt = f"الزهر اللي قدّامك: {rules.games.dice_text(st['roll'])}."
        else:
            txt = "ما رمى أحد للحين في هالدور."
        if st["kept"]:
            txt += " مأخوذ من هالرمية: " + "، ".join(st["kept"]) + "."
        txt += f" نقاط الدور {st['turn_pts']}."
        self.say(txt, interrupt=True)

    def info_scores(self):
        st = self.state
        if not st or st.get("game") != "farkle":
            return
        parts = [f"{p['name']} {p['score']}" for p in sorted(st["players"], key=lambda x: -x["score"])]
        self.say(f"الهدف {st['target']}. " + "، ".join(parts), interrupt=True)

    def info_mine(self):
        me = self.my_player()
        if me:
            self.say(f"عندك {me['score']} نقطة.", interrupt=True)

    # ---- جاكارو
    def info_last(self):
        st = self.state
        if st and st.get("game") == "jackaroo":
            self.say(st.get("last_card") or "ما انلعبت ورقة للحين.", interrupt=True)

    def info_hand(self):
        me = self.my_player()
        if me and "hand" in me:
            self.say("أوراقك: " + ("، ".join(rules.games.card_name(c) for c in me["hand"]) or "ما عندك أوراق"),
                     interrupt=True)

    def info_board(self):
        st = self.state
        if not st or st.get("game") != "jackaroo":
            return
        parts = []
        for p in st["players"]:
            home = sum(1 for m in p["marbles"] if m is None)
            safe = sorted(m[1] for m in p["marbles"] if m and m[0] == "s")
            track = sorted(m[1] for m in p["marbles"] if m and m[0] == "t")
            who = "أنت" if p["name"] == self.me else p["name"]
            t = f"{who}، {p['color']}"
            if track:
                t += ": على الطريق عند " + "، ".join(str(c) for c in track)
            if home:
                t += f"، {home} بالبيت"
            if safe:
                t += f"، {len(safe)} بالأمان"
            t += f"، معه {p['cards']} أوراق" if not p.get("fem") else f"، معها {p['cards']} أوراق"
            parts.append(t)
        bases = "القواعد: الأحمر صفر، الأزرق تسعطعش، الأخضر ثمانية وثلاثين، الأصفر سبعة وخمسين."
        self.say(". ".join(parts) + ". " + bases, interrupt=True)

    # ------------------------------------------------------------ الكيبورد
    def key(self, ev):
        k = ev.key
        if self.input is not None:
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                inp, self.input = self.input, None
                pygame.key.stop_text_input()
                inp["done"](inp["text"])
            elif k == pygame.K_BACKSPACE:
                if self.input["text"]:
                    ch = self.input["text"][-1]
                    self.input["text"] = self.input["text"][:-1]
                    self.say(f"حذفت {ch}", interrupt=True)
            elif k == pygame.K_ESCAPE:
                self.input = None
                pygame.key.stop_text_input()
                self.say("لغيت.", interrupt=True)
                if self.menus:
                    m = self.menus[-1]
                    self.say(m["items"][m["i"]][0])
            elif k == pygame.K_F2:
                self.say(self.input["text"] or "فاضي", interrupt=True)
            return
        game = (self.state or {}).get("game", "bear")
        if game in ("uno", "domino"):
            r = self.card_game_key(k, game)
            if r is not False:
                return r
        if k == pygame.K_c:
            return {"bear": self.info_bear, "farkle": self.info_dice, "jackaroo": self.info_last}[game]()
        if k == pygame.K_SPACE:
            return {"bear": self.info_players, "farkle": self.info_scores, "jackaroo": self.info_board}[game]()
        if k == pygame.K_i:
            return {"bear": self.info_items, "farkle": self.info_mine, "jackaroo": self.info_hand}[game]()
        if k == pygame.K_t:
            tn = (self.state or {}).get("turn")
            return self.say(("دورك." if tn == self.me else f"دور {tn}.") if tn else "ما فيه دور لأحد الحين.",
                            interrupt=True)
        if k == pygame.K_r:
            return self.say(self.speech.last, interrupt=True)
        if k == pygame.K_F1:
            return self.say({"bear": HELP, "farkle": HELP_FARKLE, "jackaroo": HELP_JACK, "uno": HELP_UNO,
                             "domino": HELP_DOMINO}.get(
                game, HELP_MAIN) if self.state else HELP_MAIN, interrupt=True)
        if k == pygame.K_m:
            self.voice.mic_on = not self.voice.mic_on
            self.profile["mic"] = self.voice.mic_on
            save_profile(self.profile)
            return self.say("المايك شغال." if self.voice.mic_on else "سكّتت المايك.", interrupt=True)
        if k in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            v = self.sounds.volume + (0.1 if k == pygame.K_PAGEUP else -0.1)
            self.sounds.volume = round(max(0.0, min(1.0, v)), 1)
            self.profile["volume"] = self.sounds.volume
            save_profile(self.profile)
            self.sounds.play("box")
            return self.say(f"صوت المؤثرات {int(self.sounds.volume * 100)}", interrupt=True)
        if not self.menus:
            if k == pygame.K_ESCAPE and self.mode == "offline":
                self.open_menu("توقف", [("كمّل السباق", self.reset_menus),
                                        ("اطلع للقائمة الرئيسية", self.main_menu)])
            return
        m = self.menus[-1]
        if k in (pygame.K_UP, pygame.K_DOWN):
            m["i"] = (m["i"] + (1 if k == pygame.K_DOWN else -1)) % len(m["items"])
            self.sounds.play("tick", 0.5)
            self.say(m["items"][m["i"]][0], interrupt=True)
        elif k in (pygame.K_HOME, pygame.K_END):
            m["i"] = 0 if k == pygame.K_HOME else len(m["items"]) - 1
            self.say(m["items"][m["i"]][0], interrupt=True)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.sounds.play("select", 0.6)
            m["items"][m["i"]][1]()
        elif k == pygame.K_ESCAPE:
            if self.my_turn and len(self.menus) > 1:
                self.close_menu()
            elif self.my_turn:
                self.say("لازم تختار حركة. " + m["items"][m["i"]][0], interrupt=True)
            else:
                self.close_menu()

    def text(self, ev):
        if self.input is not None:
            self.input["text"] += ev.text
            self.say(ev.text if ev.text != " " else "مسافة", interrupt=True)

    # ------------------------------------------------------------ الحلقة
    def run(self):
        self.first_run()
        self.connect()          # اتصال هادي في الخلفية
        clock = pygame.time.Clock()
        real_loaded = False
        while self.running:
            if not real_loaded and self.real_done is not None:
                real_loaded = True
                try:
                    real = load_real_bear()
                    self.sounds.add_real(real)
                    if real and self.real_thread:
                        self.say("جهزت أصوات الدب الحقيقية.")
                except Exception as ex:
                    print("(أصوات الدب الحقيقية ما اشتغلت:", ex, ")")
            if self.delayed:
                now = time.time()
                for item in [d for d in self.delayed if d[0] <= now]:
                    self.sounds.play(item[1], item[2])
                self.delayed = [d for d in self.delayed if d[0] > now]
            if not self.net_alive() and self.profile.get("server") and self.retry_at and time.time() > self.retry_at:
                self.retry_at = time.time() + 60
                self.connect()
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.running = False
                elif ev.type == pygame.KEYDOWN:
                    if self.scene and not self.menus and self.input is None:
                        self.scene.keydown(ev)
                    else:
                        self.key(ev)
                elif ev.type == pygame.KEYUP:
                    if self.scene:
                        self.scene.keyup(ev)
                elif ev.type == pygame.TEXTINPUT:
                    self.text(ev)
            if self.mode == "offline" and self.local:
                self.local.tick()
                while self.local_q:
                    self.handle(self.local_q.popleft())
            if self.net:
                try:
                    while True:
                        self.handle(self.net.inbox.get_nowait())
                except queue.Empty:
                    pass
                if time.time() - self.last_ping > 25 and self.net.alive:
                    self.net.send({"t": "ping"})
                    self.last_ping = time.time()
            dt = clock.tick(60 if self.scene else 30) / 1000.0
            if self.scene:
                try:
                    self.scene.update(dt)
                    self.scene.draw(self.screen, self.view)
                except Exception as ex:
                    import traceback
                    traceback.print_exc()
                    self.say("صار خطأ في اللعبة، رجعتك للقائمة.", interrupt=True)
                    self.scene = None
                    self.main_menu()
            elif self.view:
                try:
                    self.view.draw(self, dt)
                except Exception as ex:      # الرسم ما يوقف اللعبة أبداً
                    print("(خطأ في الرسم:", ex, ")")
                    self.view = None
            else:
                self.screen.fill((10, 10, 10))
            pygame.display.flip()
        if self.net:
            self.net.close()
        pygame.quit()


if __name__ == "__main__":
    App().run()
