import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import asyncio, re, json, shutil, subprocess, time
from playwright.async_api import async_playwright
D=site('site3')
srv=subprocess.Popen(['python3','-m','http.server','8767','-d',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
PT_MARK=r"\b(Treinos?|Séries|Carga|Registrar|Salvar|Cancelar|Excluir|Faixa|recorde|Músculos?|Peito|Progresso|Exercícios?|sessões|dias|Agora não|Biblioteca|Regiões|Consistência|Corrida|Duração|Meta|Força|descanso|Repetir|Trocar|Buscar)\b"
EN_MARK=r"\b(Workouts?|Sets|Load|Save|Cancel|Delete|record|Muscles?|Chest|Progress|Exercises?|sessions|days|Not now|Library|Regions|Consistency|Run|Duration|Goal|Strength|rest|Repeat|Swap|Search|Your|Show more)\b"
leaks=[]
async def scan(pg, lang, where, strip_library=False):
    txt = await pg.evaluate("document.body.innerText")
    txt = re.sub(r'(PostHog|StrTracker|English|Português|HIIT|Bike|Cardio|Normal)','',txt)
    if lang=='pt':   # nomes originais em inglês da biblioteca aparecem de propósito no PT (linha em itálico)
        it = await pg.evaluate("[...document.querySelectorAll('.pk-item .meta[style*=italic]')].map(e=>e.innerText)")
        for s in it: txt = txt.replace(s,'')
        txt = txt.replace('exercises-dataset','')
    f = sorted(set(re.findall(PT_MARK if lang=='en' else EN_MARK, txt)))
    if f: leaks.append((lang, where, f))
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**CHROME)
        ctx=await b.new_context(viewport={'width':390,'height':844}, locale='en-US')
        await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8767/'); await pg.wait_for_timeout(600)
        await pg.click('#obLangNext'); await pg.fill('#obName','Alex'); await pg.click('#obNext'); await pg.click('[data-ob=demo]'); await pg.wait_for_timeout(300)
        for lang in ['en','pt']:
            if lang=='pt': await pg.click('#langBtn'); await pg.wait_for_timeout(100)
            # ---- workout editor + picker
            await pg.click('a[data-tab=treinos]'); await pg.click('[data-action=new-workout] >> nth=0'); await pg.fill('#wkName', 'Push day' if lang=='en' else 'Treino de empurrar')
            await pg.click('#addExBtn'); await pg.wait_for_timeout(400)
            await scan(pg, lang, 'picker-regions'); await pg.screenshot(path=f'v21_{lang}_picker_regions.png')
            await pg.click('#layer2 .m[data-m="chest"] >> nth=0'); await pg.wait_for_timeout(200)
            await scan(pg, lang, 'picker-chest'); await pg.screenshot(path=f'v21_{lang}_picker_chest.png')
            n_lib = await pg.evaluate("document.querySelectorAll('#pkList .pk-item').length")
            await pg.click('#layer2 [data-pk-eq=dumbbell]'); await pg.wait_for_timeout(100)
            n_db = await pg.evaluate("document.querySelectorAll('#pkList .pk-item').length")
            await pg.fill('#pkSearch', 'incline'); await pg.wait_for_timeout(100)
            first = await pg.inner_text('#pkList .pk-item .name >> nth=0'); 
            # pick a library item (first library item after "Your exercises")
            lib_id = await pg.evaluate("[...document.querySelectorAll('#pkList [data-pk-pick]')].map(e=>e.dataset.pkPick).find(id=>id.startsWith('db_'))")
            await pg.click(f'#layer2 [data-pk-pick="{lib_id}"]'); await pg.wait_for_timeout(150)
            items = await pg.evaluate("document.querySelectorAll('#wkItems .set-row').length")
            # swap it via region list button
            await pg.click('[data-swap="0"]'); await pg.click('#layer2 [data-pk-region="shoulders"]'); await pg.wait_for_timeout(100)
            await pg.click('#layer2 #pkList [data-pk-pick] >> nth=2'); await pg.wait_for_timeout(100)
            swapped = await pg.inner_text('#wkItems .set-row b >> nth=0')
            await scan(pg, lang, 'workout-editor'); await pg.click('#saveWk'); await pg.wait_for_timeout(150)
            print(lang, 'chest items:', n_lib, 'dumbbell:', n_db, '| search first:', first, '| picked', lib_id, 'items', items, '| swapped to:', swapped)
            # ---- repeat session
            await pg.click('a[data-tab=historico]'); await pg.click('[data-action=repeat-session] >> nth=0'); await pg.wait_for_timeout(150)
            await scan(pg, lang, 'repeat-modal'); await pg.screenshot(path=f'v21_{lang}_repeat.png')
            date = await pg.input_value('#ssDate'); n_entries = await pg.evaluate("document.querySelectorAll('#ssItems .sx-ex').length")
            await pg.click('[data-sx-step=load][data-d="1"] >> nth=0'); await pg.click('#saveSs'); await pg.click('[data-sx-rate="2"]'); await pg.wait_for_timeout(150)
            print(lang, 'repeat: date', date, 'entries', n_entries)
            # ---- consistency
            await pg.click('a[data-tab=consistencia]'); await pg.wait_for_timeout(150)
            await scan(pg, lang, 'consistency'); await pg.screenshot(path=f'v21_{lang}_consistency.png', full_page=True)
            cls = await pg.evaluate("({s:document.querySelectorAll('.day.s').length,c:document.querySelectorAll('.day.c').length,b:document.querySelectorAll('.day.b').length})")
            stats = await pg.evaluate("[...document.querySelectorAll('.stat b')].map(e=>e.innerText)")
            print(lang, 'calendar', cls, 'stats', stats)
            await pg.click('[data-action=goal][data-d="1"]'); await pg.click('[data-action=cal-prev]'); await pg.wait_for_timeout(100); await scan(pg, lang, 'consistency-prev')
            await pg.click('[data-action=cal-next]')
            await pg.click('.day.today'); await pg.wait_for_timeout(100); await scan(pg, lang, 'day-modal'); await pg.screenshot(path=f'v21_{lang}_day.png')
            await pg.click('[data-action=day-cardio]'); await pg.wait_for_timeout(100)
            await pg.click('[data-ct=swim]'); await pg.click('[data-cd-eff="4"]'); await pg.fill('#cdKm','1.5')
            await scan(pg, lang, 'cardio-modal'); await pg.screenshot(path=f'v21_{lang}_cardio.png')
            await pg.click('#saveCd'); await pg.wait_for_timeout(150)
            todaycls = await pg.evaluate("document.querySelector('.day.today').className")
            print(lang, 'today cell:', todaycls)
            # ---- browse library from exercises tab
            await pg.click('a[data-tab=exercicios]'); await pg.click('[data-action=browse-library]'); await pg.wait_for_timeout(150)
            await pg.click('#layer2 [data-pk-region="quads"]'); await pg.wait_for_timeout(100)
            await pg.click('#layer2 #pkList [data-pk-pick^="db_"] >> nth=0'); await pg.wait_for_timeout(150)
            await scan(pg, lang, 'exercise-detail-library'); await pg.keyboard.press('Escape')
        evs = await pg.evaluate("eventLog.map(e=>e.event)")
        want = ['exercise_picker_opened','exercise_library_loaded','exercise_region_selected','exercise_picked','exercise_searched','session_repeated','cardio_logged','calendar_day_opened','weekly_goal_changed','calendar_month_changed']
        print('missing events:', [w for w in want if w not in evs])
        print('picked props:', await pg.evaluate("JSON.stringify(eventLog.find(e=>e.event==='exercise_picked').props)"))
        print('cardio props:', await pg.evaluate("JSON.stringify(eventLog.find(e=>e.event==='cardio_logged').props)"))
        print('repeat props:', await pg.evaluate("JSON.stringify(eventLog.find(e=>e.event==='session_repeated').props)"))
        lib_ex = await pg.evaluate("JSON.stringify(S.exercises.filter(e=>e.source==='library').map(e=>[e.name,e.namePt]))"); print('library ex saved:', lib_ex[:300])
        # offline: picker library still available from SW cache
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(500)
        await pg.click('a[data-tab=treinos]'); await pg.click('[data-action=new-workout] >> nth=0'); await pg.click('#addExBtn'); await pg.wait_for_timeout(500)
        await pg.click('#layer2 [data-pk-region="back"]'); await pg.wait_for_timeout(200)
        print('offline library items:', await pg.evaluate("document.querySelectorAll('#pkList .pk-item').length"), 'failed?', await pg.evaluate("LIB.failed"))
        print('errors:', errs); await ctx.close()
        # migration from v2.0 data (no cardio, no equipment)
        ctx=await b.new_context(viewport={'width':390,'height':844}); pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8767/'); await pg.wait_for_timeout(300)
        old = {"version":1,"user":{"id":"u_old","name":"Old"},"exercises":[{"id":"ex_supino-reto-barra","name":"Supino reto (barra)","primary":["chest"],"secondary":[],"custom":False}],"workouts":[],"sessions":[{"id":"ss1","date":"2026-11-01","workoutId":None,"entries":[{"exerciseId":"ex_supino-reto-barra","load":60,"sets":3,"reps":8}]}],"settings":{"onboarded":True,"lang":"pt"}}
        await pg.evaluate("d=>localStorage.setItem('liftmap:v1',JSON.stringify(d))", old); await pg.reload(); await pg.wait_for_timeout(300)
        await pg.click('a[data-tab=consistencia]'); await pg.wait_for_timeout(100)
        print('migrated: cardio', await pg.evaluate("S.cardio.length"), 'goal', await pg.evaluate("S.settings.weeklyGoal"), 'eq', await pg.evaluate("S.exercises[0].equipment"), 'errors', errs)
        await b.close()
    srv.terminate()
    print('LEAKS:'); [print(' ',l) for l in leaks]
asyncio.run(main())
