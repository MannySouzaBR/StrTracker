import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**CHROME)
        pg=await b.new_page(viewport={'width':390,'height':844}, locale='en-US'); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('file://'+ROOT+'/index.html#selftest'); await pg.wait_for_timeout(500)
        res = await pg.evaluate("runSelfTest()")
        for r in res: print('OK ' if r['ok'] else 'FAIL', r['name'], r['got'], '' if r['ok'] else ' want '+r['want'])
        print('errors', errs); await b.close()
asyncio.run(main())
