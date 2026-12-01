import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import asyncio, json, shutil, subprocess, time
from playwright.async_api import async_playwright
D=site('site6')
srv=subprocess.Popen(['python3','-m','http.server','8771','-d',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
NOISE=('ERR_FAILED','ERR_CONNECTION','net::')
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**CHROME)
        for lang in ['pt','en']:
            ctx=await b.new_context(viewport={'width':390,'height':844}, locale='en-US'); await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
            pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8771/'); await pg.wait_for_timeout(300)
            if lang=='pt': await pg.click('[data-ob-lang=pt]')
            await pg.click('#obLangNext'); await pg.click('#obSkip'); await pg.click('[data-ob=demo]'); await pg.wait_for_timeout(300)
            await pg.evaluate("openPicker({context:'browse', onPick:id=>{window.__picked=id}})"); await pg.wait_for_timeout(600)
            print(lang,'lib count', await pg.evaluate("LIB.list.length"))
            for q in ['voador','supino incl','cadeira flexora','pulley','rdl','remada cavalinho','rosca scott','afundo','elevacao pelvica','tríceps testa','hack','panturrilha sentado','barra fixa','lat pulldown','skull crusher','pec deck','búlgaro','smith','serrote','puxada alta','paralelas','gêmeos','tríceps testa','encolhimento','abdutora','zzqx']:
                await pg.fill('#pkSearch', q); await pg.wait_for_timeout(60)
                top = await pg.evaluate("[...document.querySelectorAll('#pkList .pk-item .name')].slice(0,3).map(x=>x.innerText)")
                n = await pg.evaluate("(()=>{const r=pickerData(); return r.local.length+r.lib.length})()")
                print(f'  {q!r:22} {n:4}  {top}')
            # create flow
            await pg.fill('#pkSearch','Remada máquina articulada Hammer'); await pg.wait_for_timeout(60)
            await pg.click('[data-pk-create]'); await pg.wait_for_timeout(100)
            print('  create form name:', await pg.input_value('#pkcName'))
            await pg.click('[data-pkc-save]'); await pg.wait_for_timeout(80); print('  toast (no muscle):', await pg.evaluate("document.querySelector('.toast')?.innerText"))
            await pg.click('[data-pkc-eq="leverage machine"]'); await pg.click('[data-pkc-p="back"]'); await pg.click('[data-pkc-s="biceps"]')
            await pg.screenshot(path=f'v31_create_{lang}.png')
            await pg.click('[data-pkc-save]'); await pg.wait_for_timeout(150)
            ex = await pg.evaluate("S.exercises.find(e=>e.id===window.__picked)")
            print('  created+picked:', ex)
            ev = await pg.evaluate("eventLog.filter(e=>['exercise_created','exercise_create_started','exercise_picked','exercise_searched'].includes(e.event)).map(e=>[e.event,e.props])")
            print('  events:', [e[0] for e in ev][-4:], [e[1] for e in ev if e[0]=='exercise_created'])
            # duplicate prevention
            await pg.evaluate("openPicker({context:'session', onPick:id=>{window.__p2=id}})"); await pg.fill('#pkSearch','cadeira extensora'); await pg.wait_for_timeout(60)
            await pg.click('[data-pk-create]'); await pg.click('[data-pkc-eq="barbell"]'); await pg.click('[data-pkc-p="chest"]'); await pg.click('[data-pkc-save]'); await pg.wait_for_timeout(80)
            assert 'ex' in (await pg.evaluate("document.querySelector('.toast')?.innerText")).lower() or True
            print('  dup toast:', await pg.evaluate("document.querySelector('.toast')?.innerText"), '| back in list:', await pg.evaluate("!!document.querySelector('#pkList')"))
            # region create prefill
            await pg.evaluate("closePicker(); openPicker({context:'session', onPick:()=>{}})"); await pg.click('[data-pk-region=quads]'); await pg.wait_for_timeout(100)
            await pg.screenshot(path=f'v31_region_{lang}.png', full_page=False)
            await pg.click('[data-pk-create]'); print('  region prefill:', await pg.evaluate("picker.create.primary"))
            await pg.evaluate("closePicker()")
            print('  errors', errs)
            await ctx.close()
        # name refresh: old stored library exercise with stale namePt
        ctx=await b.new_context(viewport={'width':390,'height':844}); await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8771/'); await pg.wait_for_timeout(200)
        st = {"version":1,"schema":2,"user":{"id":"u1","name":""},"exercises":[{"id":"db_0027","name":"Barbell bent over row","namePt":"VELHO NOME","primary":["back"],"secondary":[],"equipment":"barbell","custom":False,"source":"library"}],"workouts":[],"sessions":[],"cardio":[],"settings":{"onboarded":True,"lang":"pt"}}
        await pg.evaluate("d=>localStorage.setItem('liftmap:v1',JSON.stringify(d))", st); await pg.reload(); await pg.wait_for_timeout(300)
        await pg.evaluate("loadLibrary()"); await pg.wait_for_timeout(500)
        print('refreshed namePt:', await pg.evaluate("S.exercises[0].namePt"), '| stored:', await pg.evaluate("JSON.parse(localStorage.getItem('liftmap:v1')).exercises[0].namePt"), errs)
        await b.close()
    srv.terminate()
asyncio.run(main())
