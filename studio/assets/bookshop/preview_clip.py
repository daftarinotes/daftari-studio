import sys, random, subprocess
sys.path.insert(0, '/tmp/shop')
import shop as S
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
S.CLEAR[:] = [462, 1070]; S.FAIRY_Y[0] = 290
XY, HH = (536, 280), 600
still = S.interior(hog_xy=XY, hog_h=HH); fr = S.front(4, '#28324F')
back, front_items = S.LAYERS['back'], S.LAYERS['front']
# everything outside (shop front, reflections, lantern glow, spill) without snow
outside = S.finish(Image.new('RGBA', (S.W, S.H), (0, 0, 0, 0)), fr, snow=False)
full_still = S.finish(still, fr, snow=False)
# the outside layer as RGBA: take the shop front with glass holes
N = 8 * 24
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-c:v', 'libvpx-vp9', '-i', '/home/claude/daftari-studio/studio/assets/hog/side-shawl-night.webm',
                      '-frames:v', str(N), '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '/home/claude/out/bookshop-preview.mp4'], stdin=subprocess.PIPE)
rnd = random.Random(2); flakes = [[rnd.uniform(0, 1920), rnd.uniform(0, 1080), rnd.uniform(2, 5), rnd.uniform(40, 90), rnd.uniform(0, 6)] for _ in range(220)]
glassmask = Image.fromarray(((np.array(fr.getchannel('A')) > 0) * 255).astype(np.uint8))
for i in range(N):
    b = p.stdout.read(1372 * 857 * 4)
    hog = Image.frombytes('RGBA', (1372, 857), b).crop((435, 123, 955, 804))
    hog = hog.resize((int(hog.width * HH / hog.height), HH), Image.LANCZOS)
    im = back.copy()
    sh = Image.new('RGBA', hog.size, (0, 0, 0, 0)); sh.putalpha(hog.getchannel('A').point(lambda v: v // 3))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (XY[0] + 18, XY[1] + 14)); im.alpha_composite(hog, XY)
    im.alpha_composite(front_items)
    frame = S.finish(im, fr, snow=False).convert('RGBA')
    d = ImageDraw.Draw(frame); t = i / 24
    for f in flakes:
        y = (f[1] + t * f[3]) % 1100 - 10; x = f[0] + 12 * np.sin(t * .8 + f[4])
        d.ellipse((x - f[2], y - f[2], x + f[2], y + f[2]), fill=(255, 255, 255, 200))
    enc.stdin.write(frame.convert('RGB').tobytes())
enc.stdin.close(); enc.wait()
