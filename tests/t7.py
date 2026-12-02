import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**CHROME)
        for named in [False, True]:
            pg=await b.new_page(viewport={'width':390,'height':844}, locale='en-US'); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
            await pg.goto('file://'+ROOT+'/index.html'); await pg.wait_for_timeout(300)
            await pg.click('#obLangNext')
            if named: await pg.fill('#obName','Alex'); await pg.click('#obNext')
            else: await pg.click('#obSkip')
            await pg.click('[data-ob=demo]'); await pg.click('a[data-tab=treinos]'); await pg.click('[data-action=start-session] >> nth=0'); await pg.click('#saveSs'); await pg.click('[data-sx-rate="3"]'); await pg.wait_for_timeout(100)
            calls = await pg.evaluate("Array.from(window.posthog).map(c=>c[0]).filter(n=>['identify','setPersonProperties'].includes(n))")
            print('named' if named else 'anonymous', '-> person calls:', calls, 'errors', errs); await pg.close()
        await b.close()
asyncio.run(main())
