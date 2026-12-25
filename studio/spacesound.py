"""The little sounds of the space room (the "space ambiance" Soaad picked on 25 Dec).

The background is assets/sound/space.m4a: a steady brown-noise engine hum and far-away vents.
These are the rare small sounds on top. They all start softly, are low-passed and sit only a
little above the background, because steady sound is easy to study with and sudden, changing
sounds pull attention away.

    power  three soft rising notes when focus starts
    clear  four soft notes when a break starts
    ship   a distant whoosh that moves from right to left with the ship in the window
    bloop  the cup floating up
    chirp  two quiet notes, now and then
    whoosh the smoke transition
    sblip  a letter typing (breaks, opening and end only)
    tick   a new stretch
    done   the end jingle
"""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
BED = 3 * 10 ** (-30 / 20)      # the sounds are set against the background's loudness (space.m4a at full)
KINDS = ('power', 'clear', 'ship', 'bloop', 'chirp', 'whoosh', 'sblip', 'tick', 'done', 'bubL', 'bubR', 'ringland', 'allin')
_rng = np.random.default_rng(11)


def lp(x, f, o=2):
    return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)


def env(n, a, r):
    e = np.ones(n); A = int(a * SR); R = int(r * SR)
    e[:A] = np.linspace(0, 1, A); e[-R:] *= np.linspace(1, 0, R); return e


def tone(f, d):
    tt = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * f * tt) * env(len(tt), .005, d * .7)


def soft(x, att=.06):
    e = np.ones(len(x)); A = int(att * SR); e[:A] = np.linspace(0, 1, A) ** 2; return lp(x * e, 1800)


def jingle(notes, d=.16):
    return soft(np.concatenate([tone(f, d) for f in notes]), .02) * .5


def whoosh_raw(dur=3.2, top=1500):
    n = int(dur * SR); x = _rng.standard_normal(n); out = np.zeros(n); seg = int(.05 * SR)
    for i in range(0, n, seg):
        k = i / n; out[i:i + seg] = lp(x[i:i + seg], 300 + (top - 300) * np.sin(np.pi * k))
    return lp(out, 2500) * env(n, .8, 1.4) * 1.2


def bloop():
    tt = np.arange(int(.18 * SR)) / SR; f = 300 + 400 * (tt / .18)
    return soft(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(tt), .01, .12) * .6, .03)


def blub(f0):
    d = .16; tt = np.arange(int(d * SR)) / SR
    f = f0 * (1 + .35 * np.exp(-tt * 30))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, tt / .015) * np.exp(-tt * 22)


def bubbles():
    """Space Rings: soft, muffled bubbling for an air button (Soaad asked for nothing jarring)"""
    d = 1.6; n = int(d * SR)
    hush = lp(lp(_rng.standard_normal(n), 260), 260) * env(n, .35, .9) * .35
    bl = np.zeros(n)
    for _ in range(16):
        i = int(_rng.uniform(.05, 1.1) * SR); s_ = blub(_rng.uniform(170, 380)) * _rng.uniform(.25, .6)
        bl[i:i + len(s_)] += s_[:n - i]
    return lp(hush + bl * env(n, .2, .6), 650)


def tone_soft(f, d, a=.012):
    tt = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * f * tt) * env(len(tt), a, d * .8)


_cache = {}


def _snd(kind):
    if kind not in _cache:
        _cache[kind] = {
            'power': lambda: jingle([392.0, 493.9, 587.3]) * .9,
            'clear': lambda: jingle([587.3, 493.9, 392.0, 493.9], .15) * .9,
            'done': lambda: jingle([392.0, 493.9, 587.3, 784.0], .18) * .9,
            'chirp': lambda: soft(np.concatenate([tone(660, .10), np.zeros(int(.05 * SR)), tone(880, .12)]), .03) * .5 * .3,
            'bloop': lambda: bloop() * .25,
            'whoosh': lambda: lp(whoosh_raw(2.4, 1500), 1500) * .4,
            'sblip': lambda: soft(tone(990, .03), .004) * .12,
            'tick': lambda: soft(tone(740, .05), .004) * .2,
            'ship': lambda: lp(whoosh_raw(4.2, 1500), 900) * .35,
            'bubL': lambda: bubbles() * .5,
            'bubR': lambda: bubbles() * .5,
            'ringland': lambda: lp(np.concatenate([tone_soft(523, .14), tone_soft(659, .22)]), 1400) * .4,
            'allin': lambda: lp(np.concatenate([tone_soft(f, .26, .03) for f in (392, 494, 587, 784)]), 1800) * .8,
        }[kind]().astype(np.float32)
    return _cache[kind]


def events(t, kind):
    """(time, mono sound, pan) for join.py's mixer."""
    s = _snd(kind) * BED
    if kind in ('bubL', 'bubR'):
        return [(t, s, -.35 if kind == 'bubL' else .35)]
    if kind != 'ship':
        return [(t, s, 0.0)]
    out, step = [], int(.05 * SR)      # the ship moves from the right of the window to the left
    for i in range(0, len(s), step):
        out.append((t + i / SR, s[i:i + step], .8 - 1.6 * i / len(s)))
    return out
