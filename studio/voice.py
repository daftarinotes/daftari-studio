"""The study buddy's own little voice for the welcome intro: soft, rounded
'coo' syllables made in code (a warm buzz through two vowel formants). Not
speech and not sampled, so it is the buddy's own sound.

The syllable times are fixed (they match the mouth in hello.webm), and the
vowels follow the words that are being typed in the bubble."""
import re
import numpy as np
import scipy.signal as sg

SR = 48000
VOW = {'a': (1100, 1750), 'e': (720, 2900), 'i': (430, 3300), 'o': (780, 1250), 'u': (560, 1150)}
BASE = 430.0
VMAP = {'a': 'a', 'e': 'e', 'i': 'i', 'o': 'o', 'u': 'u', 'y': 'i'}

# the same timing as the 3D clip: two lines, one syllable every 0.17 s
def _syl(a, b):
    out, t = [], a
    while t + .12 <= b:
        out.append((round(t, 3), .13)); t += .17
    return out


WINDOWS = [(1.0, 2.4), (3.0, 5.4)]
SYL = [_syl(a, b) for a, b in WINDOWS]


def syllable(vowel, dur, f0, glide, accent, rng):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f0 * (1 + glide * np.sin(np.pi * t / dur) * .5 + .012 * np.sin(2 * np.pi * 6 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    src = sum(np.sin(k * ph) / k ** 1.8 for k in range(1, 10)) + .05 * rng.standard_normal(n)
    f1, f2 = VOW[vowel]; out = np.zeros(n)
    for fc, bw, g in [(f1, 160, 1.0), (f2, 260, .45)]:
        b, a = sg.iirpeak(fc, fc / bw, fs=SR); out += g * sg.lfilter(b, a, src)
    out = sg.sosfilt(sg.butter(2, [160, 4200], 'bandpass', fs=SR, output='sos'), out)
    env = np.minimum(1, t / .012) * np.minimum(1, (dur - t) / .035).clip(0) * (1 - .25 * t / dur)
    return out * env * accent


def make(lines, total=10.0, seed=7):
    """lines: two strings. Returns (mono float32 audio, typing schedule [(time, line, chars shown)])."""
    rng = np.random.default_rng(seed)
    buf = np.zeros(int(total * SR) + SR)
    typing = []
    for li, (text, syls, (a, b)) in enumerate(zip(lines, SYL, WINDOWS)):
        vowels = [next((VMAP[c] for c in w.lower() if c in VMAP), 'a') for w in re.findall(r"[A-Za-z']+", text)] or ['a']
        vs = []
        for v in vowels:
            vs += [v, v] if len(vs) < len(syls) else []
        vs = (vs * 3)[:len(syls)]
        for i, (st, d) in enumerate(syls):
            last = i == len(syls) - 1
            f0 = BASE * rng.uniform(.93, 1.08) * (1.12 if last and text.rstrip().endswith('!') else 1) * (1.04 if i == 0 else 1)
            x = syllable(vs[i], d, f0, rng.uniform(-.06, .12) + (.15 if last else 0), rng.uniform(.8, 1), rng)
            j = int(st * SR); buf[j:j + len(x)] += x
        for k in range(len(text) + 1):            # letters appear evenly while she talks
            typing.append((a + (b - a) * k / len(text), li, k))
    buf = buf[:int(total * SR)]
    return (buf / max(1e-6, np.abs(buf).max()) * .5).astype(np.float32), typing
