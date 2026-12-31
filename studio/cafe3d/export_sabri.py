import os
import asyncio, base64, json, sys
from playwright.async_api import async_playwright
POSE = dict(stance=sys.argv[3] if len(sys.argv)>3 else 'sit', yaw=int(sys.argv[2]) if len(sys.argv)>2 else 0, lean=int(sys.argv[5]) if len(sys.argv)>5 else 8, hyaw=0, hpitch=int(sys.argv[6]) if len(sys.argv)>6 else 2, rhand=os.environ.get('RH') or ('write' if (len(sys.argv)<4 or sys.argv[3]=='sit') else 'lap'), lhand=os.environ.get('LH') or ('desk' if (len(sys.argv)<4 or sys.argv[3]=='sit') else 'lap'), shawl='off', phones='off', outline=False,
            seat='none', seatWood='walnut', table='desk', deskWood='walnut', things=['notebook', 'pencil', 'mug'], deskFollows=True,
            dyaw=0, ddist=float(sys.argv[7]) if len(sys.argv)>7 else 1.05, dside=0, dh=2.6, dw=3.2, layer=sys.argv[1] if len(sys.argv)>1 else 'all')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--allow-file-access-from-files'])
        pg = await b.new_page(viewport={'width': 1200, 'height': 800})
        pg.on('console', lambda m: print('console:', m.text))
        await pg.goto('file:///home/claude/daftari-notes/website/sabri3d.html'); await pg.wait_for_timeout(1500)
        await pg.evaluate(f'setPose({json.dumps(POSE)})'); await pg.wait_for_timeout(500)
        # glTF has no alphaMap: bake the hood's face opening into its colour map's alpha, so the face shows
        await pg.evaluate('''() => { scene.traverse(o => { const m = o.material; if (!m || !m.alphaMap || !m.map) return;
            const a = m.map.image, h = m.alphaMap.image, c = document.createElement('canvas'); c.width = a.width; c.height = a.height;
            const g = c.getContext('2d'); g.drawImage(a, 0, 0); const d = g.getImageData(0, 0, c.width, c.height);
            const g2 = document.createElement('canvas'); g2.width = c.width; g2.height = c.height; const gg = g2.getContext('2d'); gg.drawImage(h, 0, 0, c.width, c.height);
            const hd = gg.getImageData(0, 0, c.width, c.height).data; for (let i = 0; i < d.data.length; i += 4) d.data[i + 3] = hd[i];
            g.putImageData(d, 0, 0); const t = new THREE.CanvasTexture(c); t.flipY = m.map.flipY; t.wrapS = m.map.wrapS; t.wrapT = m.map.wrapT;
            m.map = t; m.alphaMap = null; m.needsUpdate = true; console.log('baked hole') }) }''')
        await pg.screenshot(path='/tmp/sabri/pose.png')
        data = await pg.evaluate('''() => new Promise(r => sabriGLB(bl => { const f = new FileReader(); f.onload = () => r(f.result.split(',')[1]); f.readAsDataURL(bl) }))''')
        open((sys.argv[4] if len(sys.argv)>4 else f'/tmp/sabri/sabri-{POSE["layer"]}.glb'), 'wb').write(base64.b64decode(data)); await b.close()
asyncio.run(main())
