"""Mock-ups: new decor for the Photo cabin room, mixing the old photos with Soaad's new ones.
The floor stays. The hedgehog's desk (focus) and her sofa (breaks) stay on the left; the new decor
goes on the right side of the room and on the walls. Usage: decor.py <version> <look> <out dir>"""
import sys
sys.path.insert(0, '/home/claude/daftari-studio/studio')
from pathlib import Path
from PIL import Image, ImageEnhance
import photocabin as PC
import render_pieces as rp

C = Path('/tmp/decor/cut')
V = sys.argv[1]


def put(room, name, x, y, h=None, w=None, top=False, bright=.85, shadow=.45):
    """Like photocabin.put, but for the new cut-outs."""
    img = Image.open(C / (name + '.png')).convert('RGBA'); s = (h / img.height) if h else (w / img.width)
    img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
    rgb = PC.warm(ImageEnhance.Brightness(img.convert('RGB')).enhance(bright), (255, 200, 140), .2).convert('RGBA')
    rgb.putalpha(img.getchannel('A'))
    px, py = int(x - img.width / 2), int(y if top else y - img.height)
    if shadow:
        room.alpha_composite(PC.shadow_of(img, 12, shadow), (px + 12, py + 10))
    room.alpha_composite(rgb, (px, py))


def wainscot(room, top=560):
    """Wood panelling on the lower wall; the wallpaper shows above it."""
    t = Image.open(C / 'wainscot.png').convert('RGBA'); h = PC.FL - top
    t = t.resize((int(t.width * h / t.height), h), Image.LANCZOS)
    t = ImageEnhance.Brightness(t).enhance(1.05)
    for x in range(0, PC.W, t.width):
        room.alpha_composite(t, (x, top))
    room.alpha_composite(Image.new('RGBA', (PC.W, 8), (25, 14, 8, 160)), (0, top - 4))


def floor(room):
    fl = PC.tile_planks(PC.A / 'floor.jpg', PC.H, PC.W).rotate(90, expand=True).resize((PC.W, 900))
    fl = ImageEnhance.Brightness(fl).enhance(.62)
    fl = fl.transform((PC.W, PC.H - PC.FL), Image.QUAD, (300, 0, -500, 900, PC.W + 500, 900, PC.W - 300, 0), Image.BICUBIC)
    room.paste(fl, (0, PC.FL)); room.alpha_composite(Image.new('RGBA', (PC.W, 16), (30, 18, 10, 255)), (0, PC.FL - 10))


def room_layer(wall, kind):
    room = PC.wall_img(wall).convert('RGBA')
    floor(room)
    if V.startswith('nofire'):   # no fireplace: garland, and optionally panelling and a pillow pile on the floor
        import os; G = os.environ.get('GARLAND', 'bunting_knit')
        if 'panel' in V: wainscot(room)
        gw, gy = (550, 92) if G == 'bunting_knit' else (540, 100)
        put(room, G, 555, gy, w=gw, top=True, shadow=.25)
        put(room, G, 1125, gy, w=gw, top=True, shadow=.25)
        PC.put(room, 'rug.png', 560, 910, w=640, shadow=0)
        if 'pillows' in V:
            put(room, 'pillows_kilim', 1125, 905, w=430, shadow=.5, bright=1.08)
        else:
            PC.put(room, 'rug.png', 1125, 920, w=470, shadow=0)
    elif V.startswith('three'):    # like the 2nd sketch, no pillows, a rug in front of the fireplace
        if V.endswith('panel'): wainscot(room)
        import os; G = os.environ.get('GARLAND', 'bunting')
        if G == 'bunting_wood':     # one string sagging across the window: left half as is, right half mirrored
            wd = Image.open(C / 'bunting_wood.png'); wd.transpose(Image.FLIP_LEFT_RIGHT).save('/tmp/decor/cut/bunting_wood_m.png')
            put(room, 'bunting_wood', 570, 140, w=500, top=True, shadow=.25)
            put(room, 'bunting_wood_m', 1110, 140, w=500, top=True, shadow=.25)
        else:
            gw, gy = (550, 92) if G == 'bunting_knit' else (400, 112) if G.endswith('c') else (450, 138)     # knit: wider, from the top corners of each pane
            put(room, G, 555, gy, w=gw, top=True, shadow=.25)
            put(room, G, 1125, gy, w=gw, top=True, shadow=.25)
        put(room, 'fireplace_brick', 1120, 790, w=390)
        PC.put(room, 'rug.png', 560, 910, w=640, shadow=0)
        if 'norug' not in V: PC.put(room, 'rug.png', 1125, 920, w=470, shadow=0)
        room = PC.add_light(room, 1120, 690, 180, (255, 150, 70), 38).convert('RGBA')
    elif V.startswith('two'):      # Soaad's 2nd sketch: bunting over both panes, fireplace right, a big pile of pillows in front of it
        if V.endswith('panel'): wainscot(room)
        put(room, 'bunting', 555, 138, w=450, top=True, shadow=.25)
        put(room, 'bunting', 1120, 138, w=450, top=True, shadow=.25)
        put(room, 'fireplace_brick', 1120, 770, w=370)
        PC.put(room, 'rug.png', 560, 910, w=640, shadow=0)
        room = PC.add_light(room, 1120, 670, 170, (255, 150, 70), 36).convert('RGBA')
        put(room, 'pillows_kilim', 1135, 1000, w=430, shadow=.5, bright=1.08)
    elif V.startswith('sketch'):   # Soaad's sketch: big fireplace, bunting right over the mantle, kilim pillows on the floor
        if V.endswith('panel'): wainscot(room)
        put(room, 'fireplace_brick', 1090, 805, w=440)
        put(room, 'bunting', 1090, 160, w=420, top=True, shadow=.25)
        put(room, 'pillows_kilim', 1225, 918, w=240)
        PC.put(room, 'rug.png', 560, 910, w=640, shadow=0)
        room = PC.add_light(room, 1090, 700, 170, (255, 150, 70), 36)
    elif V.startswith('mix'):      # mix-<panel 0/1>-<painting cur/above>-<table 0/1>
        _, pan, pai, tab = V.split('-')
        if pan == '1': wainscot(room)
        if pai == 'cur': PC.put(room, 'frame.png', 470, 190, w=150, top=True, shadow=.35)
        else: PC.put(room, 'frame.png', 1000, 392, w=110, top=True, shadow=.35)
        put(room, 'bunting', 1040, 112, w=400, top=True, shadow=.25)
        put(room, 'fireplace_brick', 1000, 800, w=340)
        if tab == '1':
            put(room, 'table_wood', 1238, 812, h=175, bright=1, shadow=.4)
            put(room, 'lamp_tiffany', 1238, 652, h=140, shadow=.25)
            room = PC.add_light(room, 1238, 570, 120, (255, 190, 120), 26).convert('RGBA')
            put(room, 'pillows', 1200, 915, w=185)
        else:
            put(room, 'pillows', 1235, 905, w=200)
        PC.put(room, 'rug.png', 560, 910, w=640, shadow=0)
        room = PC.add_light(room, 1000, 705, 150, (255, 150, 70), 34)
    elif V == 'hearth':          # brick fireplace with a stained-glass lamp, velvet pillows on the floor
        wainscot(room)
        put(room, 'bunting', 1120, 140, w=520, top=True, shadow=.25)
        PC.put(room, 'frame.png', 470, 190, w=150, top=True, shadow=.35)
        put(room, 'fireplace_brick', 1120, 800, w=470)
        put(room, 'lamp_tiffany', 1250, 452, h=170, shadow=.3)
        put(room, 'pillows', 1330, 905, w=210)
        PC.put(room, 'rug.png', 560, 910, w=640, shadow=0)
        room = PC.add_light(room, 1120, 690, 170, (255, 150, 70), 34)            # the fire's glow
        room = PC.add_light(room, 1250, 370, 120, (255, 190, 120), 24)
    elif V == 'library':       # the big bookcase with the green chaise in front, kilim pillows on the floor
        wainscot(room)
        put(room, 'bookcase', 1130, 790, w=560, shadow=.4)
        put(room, 'chaise_green', 1110, 860, w=540)
        put(room, 'pillows_kilim', 1270, 812, w=170, shadow=.3)
        PC.put(room, 'frame.png', 470, 190, w=150, top=True, shadow=.35)
        PC.put(room, 'rug.png', 560, 910, w=640, shadow=0)
        room = PC.add_light(room, 1120, 400, 220, (255, 200, 130), 16)
    elif V == 'parlour':       # carved fireplace, damask curtain and swag at the edges, kilim pillows
        PC.put(room, 'frame.png', 1100, 300, w=150, top=True, shadow=.35)
        put(room, 'fireplace_carved', 1120, 800, w=460)
        put(room, 'lamp_tiffany', 1265, 434, h=150, shadow=.3)
        put(room, 'pillows_kilim', 1300, 905, w=200)
        PC.put(room, 'books.png', 1340, 800, h=560)
        PC.put(room, 'rug.png', 560, 910, w=640, shadow=0)
        room = PC.add_light(room, 1120, 700, 150, (255, 150, 70), 30)
    elif V == 'craft':         # bunting, the yellow chaise with velvet pillows, the old floor lamp and books
        wainscot(room, 600)
        put(room, 'bunting', 1000, 135, w=620, top=True, shadow=.25)
        PC.put(room, 'lamp.png', 900, 800, h=600)
        put(room, 'chaise_yellow', 1140, 840, w=430, bright=.72)
        put(room, 'pillows', 1215, 700, w=170, shadow=.3)
        PC.put(room, 'books.png', 1340, 800, h=520)
        PC.put(room, 'rug.png', 560, 910, w=640, shadow=0)
        room = PC.add_light(room, 900, 270, 160, (255, 200, 130), 22)
    if kind == 'focus':
        room = PC.add_light(room, PC.HOG_AT[0] + 83, PC.HOG_AT[1] + 175, 110, (255, 200, 130), 26)
    return room


_front = PC.front_layer
def front_layer(snow, clear=False):
    """For the parlour: curtains hang inside the window, at the edges of the glass."""
    f = _front(snow, clear)
    if V == 'parlour' or V.startswith('mix'):
        x0, y0, x1, y1 = 300, 135, 1380, 910
        sw = Image.open(C / 'valance.png').convert('RGBA'); sw = sw.resize((x1 - x0 + 40, 330))
        sw = ImageEnhance.Brightness(sw).enhance(.8)
        cur = Image.open(C / 'curtain_damask.png').convert('RGBA'); cur = cur.resize((int(cur.width * 740 / cur.height), 740))
        cur = ImageEnhance.Brightness(cur).enhance(.78)
        layer = Image.new('RGBA', f.size, (0, 0, 0, 0))
        if V.startswith('mix'):
            cur = cur.resize((int(cur.width * .62), cur.height)); layer.alpha_composite(cur, (x1 - 120, y1 - 740))       # only the right curtain, partly behind the frame
        else:
            layer.alpha_composite(cur, (x1 - cur.width + 40, y1 - 740))
            layer.alpha_composite(sw, (x0 - 20, y0 - 10))
        layer.alpha_composite(f)                       # the window frame stays on top
        return layer
    return f


PC.room_layer = room_layer
PC.front_layer = front_layer
sys.argv = ['render_pieces.py', '--look', sys.argv[2], '--focus', '50', '--break', '10', '--rounds', '3', '--stills', '--out', sys.argv[3]]
rp.main()
