import asyncio, base64
from playwright.async_api import async_playwright
URL = 'file:///home/claude/daftari-studio/studio/web/hearth3d.html?none&cat=ginger'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 1920, 'height': 1080})
        await pg.goto(URL); await pg.wait_for_timeout(800)
        for i in range(240):
            await pg.evaluate(f'draw({i / 30})')
            data = await pg.evaluate("document.querySelector('canvas').toDataURL('image/png')")
            open(f'cat/c_{i:03d}.png', 'wb').write(base64.b64decode(data.split(',')[1]))
        await b.close()
asyncio.run(main())
