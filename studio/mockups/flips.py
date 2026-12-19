import asyncio, base64
from playwright.async_api import async_playwright
URL = 'file:///home/claude/daftari-studio/studio/web/hog3d.html?yaw=-0.7&layer=front'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 1080, 'height': 1080})
        await pg.goto(URL); await pg.wait_for_timeout(800)
        ts = [0] + [5 + 1.2 * i / 36 for i in range(37)]
        for i, t in enumerate(ts):
            await pg.evaluate(f'draw({t})')
            data = await pg.evaluate("document.getElementById('view').toDataURL('image/png')")
            open(f'front_{i:02d}.png', 'wb').write(base64.b64decode(data.split(',')[1]))
        await b.close()
asyncio.run(main())
