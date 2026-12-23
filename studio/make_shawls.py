"""New colours for the hedgehog's plaid shawl in her side clip (assets/hog/side-shawl-night.webm).

    python studio/make_shawls.py [pine navy ...]     # writes assets/hog/side-shawl-night-<name>.webm

Only the shawl's coloured bands and lines change (brick bands, green lines, gold lines, tassels); the cream base,
the plaid, the folds and the shading stay as Soaad made them. Used by Photo cabin and Cozy cabin when the look
has _shawl<name> in it (render_pieces.py strips it and sets DS_SHAWL)."""
import subprocess, sys
from pathlib import Path
import numpy as np, cv2

HERE = Path(__file__).resolve().parent
SRC = HERE / 'assets/hog/side-shawl-night.webm'
CW, CH, FPS = 1372, 857, 24
WAYS = {   # bands (the wide brick-red), lines (green), thin lines (gold), tassels
    'pine':     ('#3E6B4A', '#B8403A', '#E3B54C', '#B8403A'),
    'navy':     ('#3C4E7A', '#C9707E', '#E3B54C', '#3C4E7A'),
    'blush':    ('#D9919C', '#7E9A72', '#E8C27A', '#C27080'),
    'lavender': ('#9C8CC4', '#7E9A72', '#E3B54C', '#8A78B8'),
    'mustard':  ('#D4A23C', '#5E7FA6', '#B8403A', '#B8862A'),
    'berry':    ('#8E2E46', '#3E6B4A', '#E3B54C', '#8E2E46'),
}
Y0, Y1, X0, X1 = 352, 548, 668, 965           # the shawl's area in the clip (it hardly moves)


def lab_of(hexc):
    c = np.uint8([[[int(hexc[i:i + 2], 16) for i in (1, 3, 5)]]]); return cv2.cvtColor(c, cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)
REF = {'band': lab_of('#B86A4A'), 'line': lab_of('#6E7A48'), 'thin': lab_of('#D9A050'), 'tassel': lab_of('#B5513A')}


def recolor(rgba, way):
    band, line, thin, tas = [lab_of(h) for h in WAYS[way]]
    part = rgba[Y0:Y1, X0:X1]; al = part[..., 3]
    lab = cv2.cvtColor(np.ascontiguousarray(part[..., :3]), cv2.COLOR_RGB2LAB).astype(np.float32)
    L, A, B = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
    yy = np.arange(Y0, Y1)[:, None] + np.zeros((1, X1 - X0))
    on = al > 30
    green = on & (A < -4) & (B > 8)
    gold = on & (B > 38) & (A < 22) & (L > 150) & ~green
    hood = (L < 100) & (A > 18) & (yy < 420)                                # her chestnut hood: its light streaks are not shawl
    near_hood = cv2.dilate(hood.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    gold &= ~near_hood
    red = on & (A > 16) & ((L > 95) | ((L > 58) & (yy > 380))) & ~gold     # brick bands, also in the shade lower down
    tassel = red & (yy > 488)
    out = lab.copy()
    for m, tgt, ref in ((red & ~tassel, band, REF['band']), (tassel, tas, REF['tassel']), (green, line, REF['line']), (gold, thin, REF['thin'])):
        w = cv2.GaussianBlur(m.astype(np.float32), (5, 5), 0)[..., None]
        new = np.stack([np.clip(L + (tgt[0] - ref[0]) * .8, 0, 255), tgt[1] + (A - (ref[1] - 128)) * .3, tgt[2] + (B - (ref[2] - 128)) * .3], -1)
        out = out * (1 - w) + new * w
    res = rgba.copy()
    res[Y0:Y1, X0:X1, :3] = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    return res


def make(way):
    out = HERE / f'assets/hog/side-shawl-night-{way}.webm'; tmp = out.with_suffix('.tmp.webm')
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-c:v', 'libvpx-vp9', '-i', str(SRC), '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{CW}x{CH}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '0', '-crf', '30', '-deadline', 'good', '-cpu-used', '4',
                            '-row-mt', '1', '-auto-alt-ref', '0', str(tmp)], stdin=subprocess.PIPE)
    n = CW * CH * 4
    while True:
        buf = dec.stdout.read(n)
        if len(buf) < n: break
        enc.stdin.write(recolor(np.frombuffer(buf, np.uint8).reshape(CH, CW, 4), way).tobytes())
    enc.stdin.close(); dec.wait()
    if enc.wait() == 0: tmp.replace(out); print(out.name, flush=True)


if __name__ == '__main__':
    for w in (sys.argv[1:] or WAYS):
        make(w)
