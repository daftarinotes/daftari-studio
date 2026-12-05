"""Turn short ambience recordings into 6-minute, gentle, seamless loops for the studio.
Each one: cleaned up (filters), shuffled into a longer texture so the repeat isn't
noticeable, the end blended into the start, and set to the same loudness (-30 LUFS)."""
import json, subprocess, sys
import numpy as np
SR = 48000
OUT_LEN = 360.0

def decode(path, af):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-af', af, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def texture(x, seed, seg=(6, 12), xf=2.0, out_len=OUT_LEN):
    rng = np.random.default_rng(seed)
    n = int(out_len * SR); X = int(xf * SR)
    fade_in = np.sin(np.linspace(0, np.pi / 2, X))[:, None] ** 2
    out = np.zeros((n + X, 2), np.float32); pos = 0; last = -1
    while pos < n:
        L = int(rng.uniform(*seg) * SR) + X
        L = min(L, len(x) - 1)
        s = int(rng.uniform(0, len(x) - L))
        if abs(s - last) < SR * 2: s = (s + len(x) // 2) % (len(x) - L)
        last = s
        piece = x[s:s + L].copy()
        piece[:X] *= np.sqrt(fade_in); piece[-X:] *= np.sqrt(fade_in[::-1])
        e = min(len(out), pos + L); out[pos:e] += piece[:e - pos]
        pos += L - X
    # blend the end into the start so the 6 minutes loop seamlessly
    out[:X] = out[:X] * np.sqrt(fade_in) + out[n:n + X] * np.sqrt(fade_in[::-1])
    return out[:n]

def loop_long(x, xf=4.0):
    X = int(xf * SR); f = np.sin(np.linspace(0, np.pi / 2, X))[:, None] ** 2
    y = x[:-X].copy(); y[:X] = y[:X] * np.sqrt(f) + x[-X:] * np.sqrt(f[::-1]); return y

def loudness(path):
    o = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float([l for l in o.splitlines() if l.strip().startswith('I:')][-1].split()[1])

def save(y, name, target=-30.0):
    tmp = f'/tmp/{name}_raw.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', tmp], input=y.astype(np.float32).tobytes(), check=True)
    g = target - loudness(tmp)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-af', f'volume={g:.2f}dB,alimiter=limit=0.7:level=false', '-c:a', 'aac', '-b:a', '160k', f'{name}.m4a'], check=True)
    print(name, 'gain', round(g, 1), 'LUFS now', loudness(f'{name}.m4a'))

U = '/mnt/user-data/uploads/'
# library: soft page turns and quiet footsteps; tame the louder moments, soften the top
save(texture(decode(U + '6e8ad73c-u_dreamysoul-library-ambience-542977.mp3',
     'highpass=f=60,lowpass=f=9000,acompressor=threshold=-36dB:ratio=3:attack=20:release=300:makeup=2'), 3), 'library')
# cafe: voices kept low and muffled (over 2.5 kHz removed) so words can't be made out, which is what makes speech distracting
save(texture(decode(U + '7284ea71-km007-cafe-ambience-9263_1.mp3',
     'highpass=f=120,lowpass=f=2500,acompressor=threshold=-30dB:ratio=3:attack=30:release=400'), 5, seg=(4, 8), xf=1.5), 'cafe')
# rain: steady, slightly softened highs
save(texture(decode(U + '37f69a42-bbrownmusic-rain-ambience-208505.mp3', 'highpass=f=50,lowpass=f=11000'), 7, seg=(8, 14)), 'rain')
# fireplace: 5 minutes already, just loop it smoothly and round off the sharpest crackles
save(loop_long(decode(U + '6f5bef71-king_of_the_christmas-fireplace-loop-original-noise-178209.mp3',
     'highpass=f=45,acompressor=threshold=-20dB:ratio=2.5:attack=2:release=120')), 'fireplace')
# the original quiet room, same loudness as the others
save(loop_long(decode('/home/claude/daftari-studio/studio/assets/sound/ambience-10min.mp3', 'anull')), 'room')

# brown noise is generated, not recorded: see the commit "Brown noise" (deep, soft hush,
# 30 Hz to 1.8 kHz, two independent channels, 6-minute seamless loop at -30 LUFS)
