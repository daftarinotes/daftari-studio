"""Glue pieces into one finished video, with one continuous sound track.

    python studio/join.py --pieces pieces/ --rounds 2 --out video.mp4

The order is: intro, then (focus, break) x rounds, then end, then outro.
--no-last-break drops the break after the last focus.
The pieces are joined without re-encoding (fast). The sound is made new:
the quiet room ambience for the whole length, the 2-note bell when a focus
starts, the 3-note bell when a break starts and at the end, and a soft pop
for each paper piece in the intro and outro.
"""
import argparse, json, math, subprocess, tempfile
from pathlib import Path

import numpy as np
import scipy.io.wavfile as wf
import scipy.signal as sg

HERE = Path(__file__).resolve().parent
SR = 48000
START = [(76, .05, 1, -.15), (81, .42, 1, .15)]                  # E5, A5
END = [(76, .05, .9, -.2), (81, .33, .9, 0), (85, .61, 1, .2)]    # E5, A5, C#6


def bell(m, dur=3.5):
    f = 440 * 2 ** ((m - 69) / 12)
    n = int(dur * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for r, a, d in [(.5, .35, 2.4), (1, 1, 1.9), (1.2, .4, 1.1), (1.5, .22, .9), (2, .3, .7), (2.51, .1, .4), (3.01, .06, .25)]:
        x += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) * (1 + .04 * np.sin(2 * np.pi * (1.3 + r) * t))
    x *= np.minimum(1, t / .003)
    x = sg.sosfilt(sg.butter(2, 6000, 'lowpass', fs=SR, output='sos'), x)
    return x / np.abs(x).max()


def pop(f, amp):
    n = int(.18 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t * (1 + .25 * np.exp(-t / .03))) * np.exp(-t / .05) * np.minimum(1, t / .006) * amp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pieces', required=True)
    ap.add_argument('--rounds', type=int, default=2)
    ap.add_argument('--no-last-break', action='store_true')
    ap.add_argument('--out', required=True)
    ap.add_argument('--mix', default='', help='sound mix as JSON (see mixer.py)')
    ap.add_argument('--sound', default='room', choices=['room', 'bells', 'none'],
                    help='room: ambience + bells + pops; bells: bells and pops only (add your own sounds); none: silent')
    a = ap.parse_args()
    pdir = Path(a.pieces).resolve()
    pj = json.loads((pdir / 'pieces.json').read_text()); dur = pj['durations']
    mode = pj.get('intro_mode', 'card')

    if pj.get('sequence'):
        return join_day(a, pdir, pj)
    seq = ['intro']
    for r in range(a.rounds):
        seq.append('focus')
        if r < a.rounds - 1 or not a.no_last_break:
            seq.append('break')
    seq += ['end', 'outro']

    tmp = Path(tempfile.mkdtemp())
    # a style can make one focus piece per round (focus_1.mp4, focus_2.mp4 ...)
    names, r = [], 0
    for s in seq:
        if s == 'focus':
            r += 1
            if (pdir / f'focus_{r}.mp4').exists():
                names.append(f'focus_{r}'); continue
        names.append(s)
    (tmp / 'list.txt').write_text(''.join(f"file '{pdir / n}.mp4'\n" for n in names))
    total = sum(dur[s] for s in seq)

    import mixer
    events = []

    def bells(notes, at):
        for m, t, g, pan in notes:
            events.append((at + t, (bell(m) * g * 10 ** (-12 / 20)).astype(np.float32), pan))

    rng = np.random.default_rng(1)

    def pops(name, at):
        f = pdir / f'{name}.json'
        if not f.exists():
            return
        for t in json.loads(f.read_text()):
            t = math.ceil(t * 12 - 1e-6) / 12
            events.append((at + t, pop(rng.choice([520, 600, 660, 720, 800]), 10 ** (-34 / 20)).astype(np.float32), rng.uniform(-.3, .3)))

    at, first_focus, segments = 0.0, True, []
    for s in seq:
        if s == 'intro':
            if mode == 'welcome':
                # her voice while she says hi; the study bell rings as the focus starts
                import scipy.io.wavfile as _wf
                vr, v = _wf.read(pdir / 'intro_voice.wav')
                events.append((at + .02, (v.astype(np.float32) * .55), -.1))
                bells(START, at + dur['intro'])
            else:
                bells(START, at); pops('intro', at)
        elif s == 'focus':
            if not first_focus:
                bells(START, at)
            first_focus = False
        elif s in ('break', 'end'):
            bells(END, at)
        elif s == 'outro':
            pops('outro', at)
        segments.append((at, at + dur[s], 'focus' if s == 'focus' else 'break'))
        at += dur[s]
    mix = mixer.parse(a.mix, a.sound)
    if (a.sound == 'none' and not a.mix) or (a.mix and json.loads(a.mix).get('bells') is False):
        events = []
    print('sound mix:', json.dumps(mix))
    if mode == 'welcome':      # the study sounds fade in under the end of her hello
        mixer.render(mix, segments, total, events, HERE / 'assets/sound', tmp / 'audio.wav', fade_in=3.5, fade_start=dur['intro'] - 3.5)
    else:
        mixer.render(mix, segments, total, events, HERE / 'assets/sound', tmp / 'audio.wav')

    subprocess.run(
        ['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(tmp / 'list.txt'),
         '-i', str(tmp / 'audio.wav'),
         '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
         '-t', str(total), '-movflags', '+faststart', a.out], check=True)
    m, s = divmod(round(total), 60)
    print(f'done: {a.out}  ({m // 60}:{m % 60:02d}:{s:02d}) order: {" ".join(seq)}')


def join_day(a, pdir, pj):
    """The full study day: the pieces in the order it gives, with its own sound phases."""
    import mixer, spacesound
    seq, dur = pj['sequence'], pj['durations']
    tmp = Path(tempfile.mkdtemp())
    (tmp / 'list.txt').write_text(''.join(f"file '{pdir / n}.mp4'\n" for n in seq))
    total = sum(dur[n] for n in seq)
    events, rng = [], np.random.default_rng(1)
    for t, kind in pj.get('events', []):
        if kind in spacesound.KINDS:    # the space room's soft little sounds
            events += spacesound.events(t, kind)
        elif kind in ('start', 'end'):
            for m, tt, g, pan in (START if kind == 'start' else END):
                events.append((t + tt, (bell(m) * g * 10 ** (-12 / 20)).astype(np.float32), pan))
        elif kind == 'blip':      # a letter typing on the game room's screen: a tiny, quiet square-wave tick
            tt = np.arange(int(.035 * SR)) / SR
            events.append((t, (np.sign(np.sin(2 * np.pi * 1100 * tt)) * np.exp(-tt * 90) * 10 ** (-34 / 20)).astype(np.float32), 0.0))
        elif kind == 'chime':     # stretch time: two soft notes
            for m, dt in ((76, 0), (79, .15)):
                events.append((t + dt, (bell(m, 1.5) * 10 ** (-26 / 20)).astype(np.float32), 0.0))
        else:      # the review begins: two soft paper pops
            for k in range(2):
                events.append((t + k * .25, pop(rng.choice([600, 720]), 10 ** (-30 / 20)).astype(np.float32), rng.uniform(-.3, .3)))
    mix = pj['mix']
    if a.mix:      # breaks can use the sounds picked in the studio's mixer
        user = mixer.parse(a.mix, a.sound)
        if user['break']:
            mix['break'] = user['break']
        if json.loads(a.mix).get('bells') is False:
            events = []
    print('sound mix:', json.dumps(mix))
    segs = [tuple(s) for s in pj['segments']]
    mixer.render(mix, segs, total, events, HERE / 'assets/sound', tmp / 'audio.wav')
    subprocess.run(
        ['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(tmp / 'list.txt'),
         '-i', str(tmp / 'audio.wav'),
         '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
         '-t', str(total), '-movflags', '+faststart', a.out], check=True)
    m, s = divmod(round(total), 60)
    print(f'done: {a.out}  ({m // 60}:{m % 60:02d}:{s:02d}) full study day, {len(seq)} pieces')


if __name__ == '__main__':
    main()
