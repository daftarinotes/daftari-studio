"""The sound track: a mix of ambience layers that can differ between focus and
breaks, plus the bells and paper pops. Written in 10-second chunks so even a
4-hour video needs little memory.

A mix looks like:
  {"focus": [{"s": "library", "lvl": "soft", "move": "steady"},
             {"s": "cafe", "lvl": "low", "move": "waves"}],
   "break": "nature"}
"break" can be its own list, "same" (as focus), or "nature" (focus without the
study sounds: library and cafe). Intro, end and outro use the break mix.

Levels (all sounds are prepared at the same loudness): low, soft, medium, full.
Movement: steady; waves (slowly comes and goes, down to about a quarter, every
few minutes); fade (clear at the start of each part, then settles 12 dB lower
after the first two minutes).
"""
import json, subprocess
import numpy as np

SR = 48000
CHUNK = 10 * SR
SOUNDS = ('room', 'library', 'cafe', 'rain', 'fireplace', 'brown', 'space')
STUDY = {'library', 'cafe'}
LEVEL_DB = {'low': -12, 'soft': -7, 'medium': -3, 'full': 0}
XF = 3.0  # seconds of crossfade between focus and break sounds


def db(x):
    return 10 ** (x / 20)


def parse(mix_json, sound='room'):
    """Turn the build options into a mix. Old builds only had 'sound'."""
    if mix_json:
        m = json.loads(mix_json) if isinstance(mix_json, str) else mix_json
    elif sound == 'room':
        m = {'focus': [{'s': 'room', 'lvl': 'medium'}], 'break': 'same'}
    else:
        m = {'focus': [], 'break': 'same'}
    focus = [l for l in m.get('focus', []) if l.get('s') in SOUNDS]
    br = m.get('break', 'nature')
    if br == 'same':
        br = focus
    elif br == 'nature':
        br = [l for l in focus if l['s'] not in STUDY]
    else:
        br = [l for l in br if l.get('s') in SOUNDS]
    return {'focus': focus, 'break': br}


def envelopes(mix, segments, total):
    """For each sound, breakpoints of its volume over the whole video, and
    how much 'waves' movement applies when."""
    names = sorted({l['s'] for k, v in mix.items() if isinstance(v, list) for l in v})
    env = {}
    for n in names:
        pts, wav = [], []
        for (a, b, phase) in segments:
            # a phase can have its own layers (the full study day: settle, focus:cafe, review:cafe ...)
            layers = mix[phase] if isinstance(mix.get(phase), list) else (mix['focus'] if phase == 'focus' else mix['break'])
            lay = next((l for l in layers if l['s'] == n), None)
            g = db(LEVEL_DB.get(lay.get('lvl', 'medium'), -3)) if lay else 0.0
            mv = lay.get('move', 'steady') if lay else 'steady'
            s0 = a + (XF / 2 if a > 0 else 0)
            s1 = b - (XF / 2 if b < total else 0)
            if mv == 'fade' and b - a > 200:
                pts += [(s0, g), (a + 90, g), (a + 150, g * db(-12)), (s1, g * db(-12))]
            else:
                pts += [(s0, g), (s1, g)]
            w = 1.0 if mv == 'waves' else 0.0
            wav += [(s0, w), (s1, w)]
        t, v = zip(*pts); tw, vw = zip(*wav)
        env[n] = (np.array(t), np.array(v), np.array(tw), np.array(vw))
    return env


def decoder(path):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', str(path),
                             '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], stdout=subprocess.PIPE)


def render(mix, segments, total, fx_events, sound_dir, out_wav, fade_in=2, fade_out=3, fade_start=0):
    """fx_events: list of (time, mono numpy array, pan). Writes a 16-bit wav."""
    env = envelopes(mix, segments, total)
    decs = {n: decoder(sound_dir / f'{n}.m4a') for n in env}
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                            '-c:a', 'pcm_s16le', str(out_wav)], stdin=subprocess.PIPE)
    n_total = int(total * SR)
    ev = sorted(fx_events, key=lambda e: e[0])
    for start in range(0, n_total, CHUNK):
        n = min(CHUNK, n_total - start)
        t = (start + np.arange(n)) / SR
        buf = np.zeros((n, 2), np.float32)
        for name, (bt, bv, wt, wv) in env.items():
            raw = decs[name].stdout.read(n * 8)
            x = np.frombuffer(raw, np.float32).reshape(-1, 2)
            if len(x) < n:
                x = np.vstack([x, np.zeros((n - len(x), 2), np.float32)])
            g = np.interp(t, bt, bv)
            w = np.interp(t, wt, wv)
            if w.any():  # slow, uneven swell: two slow waves, down to about 25%
                wave = .5 + .25 * np.sin(2 * np.pi * t / 223) + .25 * np.sin(2 * np.pi * t / 367 + 1.3)
                g = g * (1 - w * .75 * (1 - wave))
            buf += x * g[:, None].astype(np.float32)
        # master fade in/out
        f = np.clip((t - fade_start) / fade_in, 0, 1) * np.clip((total - t) / fade_out, 0, 1)
        buf *= f[:, None].astype(np.float32)
        # bells and pops that land in this chunk
        for (et, sig, pan) in ev:
            i0 = int(et * SR) - start
            if i0 >= n or i0 + len(sig) <= 0:
                continue
            a, b = max(0, i0), min(n, i0 + len(sig))
            s = sig[a - i0:b - i0]
            buf[a:b, 0] += s * np.cos((pan + 1) * np.pi / 4) * 1.414
            buf[a:b, 1] += s * np.sin((pan + 1) * np.pi / 4) * 1.414
        # gentle safety limit
        np.clip(buf, -.95, .95, out=buf)
        enc.stdin.write(buf.tobytes())
    enc.stdin.close(); enc.wait()
    for d in decs.values():
        d.kill()
