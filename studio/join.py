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
    ap.add_argument('--sound', default='room', choices=['room', 'bells', 'none'],
                    help='room: ambience + bells + pops; bells: bells and pops only (add your own sounds); none: silent')
    a = ap.parse_args()
    pdir = Path(a.pieces).resolve()
    dur = json.loads((pdir / 'pieces.json').read_text())['durations']

    seq = ['intro']
    for r in range(a.rounds):
        seq.append('focus')
        if r < a.rounds - 1 or not a.no_last_break:
            seq.append('break')
    seq += ['end', 'outro']

    tmp = Path(tempfile.mkdtemp())
    (tmp / 'list.txt').write_text(''.join(f"file '{pdir / s}.mp4'\n" for s in seq))
    total = sum(dur[s] for s in seq)

    fx = np.zeros((int((total + 1) * SR), 2))

    def bells(notes, at):
        for m, t, g, pan in notes:
            b = bell(m) * g * 10 ** (-12 / 20)
            i = int((at + t) * SR); b = b[:len(fx) - i]
            fx[i:i + len(b), 0] += b * np.cos((pan + 1) * np.pi / 4) * 1.414
            fx[i:i + len(b), 1] += b * np.sin((pan + 1) * np.pi / 4) * 1.414

    rng = np.random.default_rng(1)

    def pops(name, at):
        f = pdir / f'{name}.json'
        if not f.exists():
            return
        for t in json.loads(f.read_text()):
            t = math.ceil(t * 12 - 1e-6) / 12
            p = pop(rng.choice([520, 600, 660, 720, 800]), 10 ** (-34 / 20))
            i = int((at + t) * SR); p = p[:max(0, len(fx) - i)]
            pan = rng.uniform(-.3, .3)
            fx[i:i + len(p), 0] += p * (1 - pan); fx[i:i + len(p), 1] += p * (1 + pan)

    at, first_focus = 0.0, True
    for s in seq:
        if s == 'intro':
            bells(START, at); pops('intro', at)
        elif s == 'focus':
            if not first_focus:
                bells(START, at)
            first_focus = False
        elif s in ('break', 'end'):
            bells(END, at)
        elif s == 'outro':
            pops('outro', at)
        at += dur[s]
    fx = fx[:int(total * SR)]
    if a.sound == 'none':
        fx[:] = 0
    wf.write(tmp / 'fx.wav', SR, (np.clip(fx, -.98, .98) * 32767).astype(np.int16))

    amb = HERE / 'assets/sound/ambience-10min.mp3'
    subprocess.run(
        ['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(tmp / 'list.txt'),
         '-stream_loop', '-1', '-i', str(amb), '-i', str(tmp / 'fx.wav'),
         '-filter_complex',
         f'[1:a]aresample={SR},atrim=0:{total},afade=t=in:d=2,afade=t=out:st={total - 3}:d=3,volume={1 if a.sound == "room" else 0}[bed];'
         f'[bed][2:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]',
         '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
         '-t', str(total), '-movflags', '+faststart', a.out], check=True)
    m, s = divmod(round(total), 60)
    print(f'done: {a.out}  ({m // 60}:{m % 60:02d}:{s:02d}) order: {" ".join(seq)}')


if __name__ == '__main__':
    main()
