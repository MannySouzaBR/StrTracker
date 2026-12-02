import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import asyncio, shutil, subprocess, time
from playwright.async_api import async_playwright
D=site('site7')
srv=subprocess.Popen(['python3','-m','http.server','8772','-d',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**CHROME)
        ctx=await b.new_context(viewport={'width':390,'height':844}, has_touch=True, is_mobile=True); await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8772/'); await pg.wait_for_timeout(300)
        await pg.click('#obLangNext'); await pg.click('#obSkip'); await pg.click('[data-ob=demo]'); await pg.wait_for_timeout(300)
        await pg.evaluate("openSession({exerciseId:'ex_supino-reto-barra', source:'quick'})"); await pg.wait_for_timeout(200)
        await pg.fill('#sx-ex-0 .sx-row[data-j="0"] [data-sx=load]','60')
        n0 = await pg.evaluate("S.sessions.length")
        await pg.click('#addExBtn'); await pg.wait_for_timeout(300)
        await pg.fill('#pkSearch','Meu exercicio X'); await pg.wait_for_timeout(50)
        await pg.click('[data-pk-create]'); await pg.click('[data-pkc-eq="body weight"]'); await pg.click('[data-pkc-p="chest"]')
        box = await pg.locator('[data-pkc-save]').bounding_box(); x=box['x']+box['width']/2; y=box['y']+box['height']/2
        await pg.mouse.click(x,y); await pg.wait_for_timeout(60); await pg.mouse.click(x,y); await pg.wait_for_timeout(400)
        print('session still open:', await pg.evaluate("!!document.querySelector('#ssItems')"), '| sessions added:', await pg.evaluate("S.sessions.length")-n0, '| entries:', await pg.evaluate("document.querySelectorAll('.sx-ex').length"))
        print('custom count:', await pg.evaluate("S.exercises.filter(e=>e.custom).length"))
        await pg.evaluate("closeModal(); clearDraft()")
        # needLoad for 'other'→body weight library ex (muscle up)
        r = await pg.evaluate("""loadLibrary().then(()=>{ const x=LIB.list.find(y=>/muscle up/i.test(y.n[0])&&y.id.startsWith('fe_')) || LIB.list.find(y=>y.id==='db_0631'); return [x.id,x.q]; })"""); print('muscle up:', r)
        await pg.evaluate(f"ensureExercise('{r[0]}'); openSession({{exerciseId:'{r[0]}', source:'quick'}})"); await pg.wait_for_timeout(200)
        await pg.fill('#sx-ex-0 .sx-row[data-j="0"] [data-sx=reps]','5'); await pg.click('#sx-ex-0 .sx-row[data-j="0"] [data-sx-done]')
        n1 = await pg.evaluate("S.sessions.length"); await pg.click('#saveSs'); await pg.wait_for_timeout(100)
        if await pg.evaluate("!!document.querySelector('[data-sx-finish=discard]')"): await pg.click('[data-sx-finish=discard]'); await pg.wait_for_timeout(150)
        if await pg.evaluate("!!document.querySelector('[data-sx-rate]')"): await pg.click('[data-sx-rate=""]'); await pg.wait_for_timeout(150)
        print('bodyweight saved:', await pg.evaluate("S.sessions.length")-n1, await pg.evaluate("document.querySelector('.toast')?.innerText"))
        # editor chips show translated plate/other before library load
        await pg.evaluate("openExerciseEditor(null)"); await pg.wait_for_timeout(100)
        print('editor chips:', await pg.evaluate("[...document.querySelectorAll('[data-q]')].map(c=>c.innerText).join(', ')"))
        print('errors', errs)
        await b.close()
    srv.terminate()
asyncio.run(main())
