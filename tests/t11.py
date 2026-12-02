import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import asyncio, json, shutil, subprocess, time
from playwright.async_api import async_playwright
D=site('site5'); shutil.copy(os.path.join(TESTS,'fixtures','index_v22.html'), D+'/v22.html')
srv=subprocess.Popen(['python3','-m','http.server','8769','-d',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**CHROME)
        # ---------- 1) stats parity: v2.2 data → v2.2 functions vs v3 functions after migration
        ctx=await b.new_context(viewport={'width':390,'height':844}, locale='en-US'); await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append('v22:'+str(e)))
        await pg.goto('http://localhost:8769/v22.html'); await pg.wait_for_timeout(500)
        await pg.click('#obLangNext'); await pg.click('#obSkip'); await pg.click('[data-ob=demo]'); await pg.wait_for_timeout(300)
        old = await pg.evaluate("JSON.parse(localStorage.getItem('liftmap:v1'))")
        calc = """() => ({ vol30: muscleVolume(30), vol30b: muscleVolume(30,'normal'), prs90: countPRs(90), prs90b: countPRs(90,'low'),
          bands: Object.fromEntries(S.exercises.map(e => [e.id, bestByBand(e.id)])), best: Object.fromEntries(S.exercises.map(e => [e.id, bestLoad(e.id)])) })"""
        before = await pg.evaluate(calc)
        await ctx.close()
        ctx=await b.new_context(viewport={'width':390,'height':844}, locale='en-US'); await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
        pg=await ctx.new_page(); pg.on('pageerror',lambda e: errs.append('v3:'+str(e)))
        await pg.goto('http://localhost:8769/'); await pg.wait_for_timeout(300)
        await pg.evaluate("d=>localStorage.setItem('liftmap:v1',JSON.stringify(d))", old); await pg.reload(); await pg.wait_for_timeout(500)
        after = await pg.evaluate(calc)
        mig = await pg.evaluate("eventLog.filter(e=>e.event==='data_migrated').map(e=>e.props)")
        print('PARITY vol/prs/bands/best:', before['vol30']==after['vol30'], before['vol30b']==after['vol30b'], before['prs90']==after['prs90'], before['prs90b']==after['prs90b'], before['bands']==after['bands'], before['best']==after['best'])
        print('data_migrated:', mig)
        # idempotent reload
        snap = await pg.evaluate("JSON.stringify(S.sessions)"); await pg.reload(); await pg.wait_for_timeout(300)
        print('idempotent:', snap == await pg.evaluate("JSON.stringify(S.sessions)"), '| migrated event on 2nd load:', await pg.evaluate("eventLog.filter(e=>e.event==='data_migrated').length"))
        await ctx.close()
        # ---------- 2) fresh v3: demo + live logging
        ctx=await b.new_context(viewport={'width':390,'height':844}, locale='en-US'); await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
        pg=await ctx.new_page(); pg.on('pageerror',lambda e: errs.append('v3b:'+str(e)))
        await pg.goto('http://localhost:8769/'); await pg.wait_for_timeout(400)
        await pg.click('#obLangNext'); await pg.fill('#obName','Alex'); await pg.click('#obNext'); await pg.click('[data-ob=demo]'); await pg.wait_for_timeout(300)
        await pg.click('a[data-tab=treinos]'); await pg.wait_for_timeout(150)
        await pg.screenshot(path='v3_workouts.png', full_page=True)
        cards = await pg.evaluate("[...document.querySelectorAll('.wk-items div')].slice(0,5).map(d=>d.innerText.replace(/\\n/g,' | '))"); print('cards:', cards)
        await pg.click('[data-action=start-session] >> nth=1'); await pg.wait_for_timeout(250)
        await pg.screenshot(path='v3_session_en.png')
        first = await pg.evaluate("""(()=>{const r=document.querySelector('#sx-ex-0'); return {chip:r.querySelector('.sx-chip')?.innerText, why:r.querySelector('.sx-why')?.innerText, pl:[...r.querySelectorAll('[data-sx=load]')].map(i=>i.placeholder), plr:[...r.querySelectorAll('[data-sx=reps]')].map(i=>i.placeholder)} })()""")
        print('ex0:', first)
        # type comma load in set 1 → copy-down placeholders
        await pg.fill('#sx-ex-0 .sx-row[data-j="0"] [data-sx=load]', '77,5'); await pg.wait_for_timeout(50)
        print('copy-down pl:', await pg.evaluate("[...document.querySelectorAll('#sx-ex-0 [data-sx=load]')].map(i=>i.value+'/'+i.placeholder)"))
        # stepper on empty reps of set 2 starts at placeholder
        pl2 = await pg.get_attribute('#sx-ex-0 .sx-row[data-j="1"] [data-sx=reps]','placeholder')
        await pg.click('#sx-ex-0 .sx-row[data-j="1"] [data-sx-step=reps][data-d="1"]'); print('stepper from pl', pl2, '→', await pg.input_value('#sx-ex-0 .sx-row[data-j="1"] [data-sx=reps]'))
        # tick set 1 → RIR strip opens; pick 2
        await pg.click('#sx-ex-0 .sx-row[data-j="0"] [data-sx-done]'); await pg.wait_for_timeout(50)
        strip = await pg.evaluate("!!document.querySelector('.sx-rirstrip')"); await pg.click('.sx-rirstrip [data-rir-v="2"]')
        await pg.click('#sx-ex-0 .sx-row[data-j="1"] [data-sx-done]'); await pg.click('.sx-rirstrip [data-rir-v="1"]')
        print('rir strip opened:', strip, '| progress tag:', await pg.inner_text('#sxProg'))
        await pg.screenshot(path='v3_session_live.png')
        # Esc minimizes: the session keeps running in the bar, nothing is lost
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(80); print('minimized after Esc:', await pg.evaluate("!document.querySelector('#ssItems') && !!document.querySelector('#sessionBar')"))
        await pg.click('#sessionBar'); await pg.wait_for_timeout(150)
        # language switch keeps values
        await pg.evaluate("switchLang('pt','header')"); await pg.wait_for_timeout(80)
        print('after lang switch: set1 load', await pg.input_value('#sx-ex-0 .sx-row[data-j="0"] [data-sx=load]'), 'done rows', await pg.evaluate("document.querySelectorAll('.sx-row.done').length"), 'why:', await pg.inner_text('#sx-ex-0 .sx-why'))
        await pg.screenshot(path='v3_session_pt.png')
        await pg.evaluate("switchLang('en','header')")
        # draft persistence: reload mid-workout
        await pg.wait_for_timeout(600); await pg.reload(); await pg.wait_for_timeout(400)
        await pg.click('a[data-tab=treinos]'); await pg.wait_for_timeout(100)
        banner = await pg.evaluate("document.querySelector('[data-action=draft-resume]')?.closest('.card')?.innerText")
        print('banner:', banner)
        await pg.click('[data-action=draft-resume]'); await pg.wait_for_timeout(150)
        print('resumed: done', await pg.evaluate("document.querySelectorAll('.sx-row.done').length"), 'load', await pg.input_value('#sx-ex-0 .sx-row[data-j="0"] [data-sx=load]'), 'rir btn', await pg.inner_text('#sx-ex-0 .sx-row[data-j="0"] [data-sx-rir]'))
        # finish with unticked → panel → save all
        await pg.click('#saveSs'); await pg.wait_for_timeout(80); print('unticked panel:', await pg.evaluate("!!document.querySelector('[data-sx-finish=save_all]')"))
        await pg.click('[data-sx-finish=save_all]'); await pg.wait_for_timeout(100); await pg.click('[data-sx-rate="4"]'); await pg.wait_for_timeout(250)
        sc = await pg.evaluate("eventLog.find(e=>e.event==='session_completed').props"); ex0 = sc['exercises'][0]
        print('session_completed:', {k:sc[k] for k in ['logging_mode','sets_ticked_count','rir_sets_count','suggestions_shown','suggestions_accepted','draft_restored','unticked_discarded_count','total_sets']})
        print('exercise[0]:', {k:ex0[k] for k in ['exercise_name','sets','load_kg','set_loads','set_reps','set_rir','suggestion_kind','suggested_load_kg','suggestion_outcome','target_rep_min','target_rep_max']})
        print('draft cleared:', await pg.evaluate("localStorage.getItem('liftmap:draft')===null"), '| saved log:', await pg.evaluate("JSON.stringify(S.sessions[S.sessions.length-1].entries[0])"))
        print('other events:', [e for e in await pg.evaluate("eventLog.map(e=>e.event)") if e in ('session_draft_restored','unticked_sets_resolved','suggestion_applied','personal_record_set')])
        # exercise detail next-session card + history
        await pg.click('a[data-tab=historico]'); await pg.click('.ex-row.clickable >> nth=0'); await pg.wait_for_timeout(150)
        await pg.screenshot(path='v3_exercise.png')
        print('next card:', await pg.evaluate("document.querySelector('.modal .sx-chip')?.innerText"), '|', await pg.evaluate("document.querySelector('.modal .sx-why')?.innerText"))
        await pg.keyboard.press('Escape')
        # edit session: values present, no done column; save
        await pg.click('[data-action=edit-session] >> nth=0'); await pg.wait_for_timeout(120)
        print('edit mode rows nodone:', await pg.evaluate("document.querySelectorAll('.sx-row.nodone:not(.sx-hdr)').length"), 'values:', await pg.evaluate("[...document.querySelectorAll('#sx-ex-0 [data-sx=load]')].map(i=>i.value)"))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(50); print('edit closes on Esc:', await pg.evaluate("!document.querySelector('#ssItems')"))
        # horizontal overflow check
        await pg.click('a[data-tab=treinos]'); await pg.click('[data-action=start-session] >> nth=0'); await pg.wait_for_timeout(150)
        print('overflow-x:', await pg.evaluate("[...document.querySelectorAll('.sx-row')].some(r=>r.scrollWidth>r.clientWidth+1) || document.querySelector('.modal').scrollWidth > document.querySelector('.modal').clientWidth"))
        # chip apply
        await pg.fill('#sx-ex-0 .sx-row[data-j="0"] [data-sx=load]', '1'); await pg.click('#sx-ex-0 [data-sx-apply]'); print('chip reset value:', repr(await pg.input_value('#sx-ex-0 .sx-row[data-j="0"] [data-sx=load]')))
        # discard via cancel
        await pg.click('#sx-ex-0 .sx-row[data-j="0"] [data-sx-done]'); await pg.wait_for_timeout(500)
        await pg.click('[data-sx-discardbtn]'); await pg.click('[data-sx-discard]'); await pg.wait_for_timeout(100)
        print('discarded closed:', await pg.evaluate("!document.querySelector('#ssItems')"), 'draft gone:', await pg.evaluate("localStorage.getItem('liftmap:draft')===null"))
        print('errors:', errs)
        await b.close()
    srv.terminate()
asyncio.run(main())
