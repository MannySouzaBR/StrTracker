"""v3.5: músculos pendentes em janela móvel de 7 dias e descanso padrão configurável (onboarding + ajustes)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import asyncio, json, subprocess, time, datetime
from playwright.async_api import async_playwright
D=site('site16')
srv=subprocess.Popen(['python3','-m','http.server','8776','-d',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
URL='http://localhost:8776/'
ok=[]
def check(name, cond, extra=''):
    ok.append((name, bool(cond))); print(('PASS ' if cond else 'FAIL ')+name, extra)
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**CHROME)
        ctx=await b.new_context(viewport={'width':390,'height':844}, locale='en-US', device_scale_factor=2)
        await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        # segunda-feira, 10h: a semana "de calendário" acabou de começar
        await pg.clock.install(time=datetime.datetime(2026, 12, 7, 10, 0, 0))
        await pg.goto(URL); await pg.wait_for_timeout(400)

        # ---- onboarding: descanso padrão junto do nome
        await pg.click('#obLangNext'); await pg.wait_for_timeout(100)
        opts = await pg.evaluate("[...document.querySelectorAll('[data-ob-rest]')].map(b=>b.dataset.obRest + (b.classList.contains('on')?'*':''))")
        check('onboarding offers rest options (auto preselected)', opts == ['auto*','60','90','120','150','180','240'], opts)
        await pg.fill('#obName', 'Alex'); await pg.click('[data-ob-rest="90"]'); await pg.wait_for_timeout(80)
        check('name survives choosing rest', await pg.input_value('#obName') == 'Alex')
        await pg.screenshot(path='v35_onboarding_rest.png')
        await pg.click('#obNext'); await pg.wait_for_timeout(100)
        check('rest default saved from onboarding', await pg.evaluate("S.settings.restSec") == 90)
        ev = await pg.evaluate("eventLog.filter(e=>e.event==='rest_default_changed').map(e=>e.props)")
        check('rest_default_changed tracked (onboarding)', len(ev)==1 and ev[0]['rest_sec']==90 and ev[0]['source']=='onboarding' and ev[0]['mode']=='fixed', ev)
        ev2 = await pg.evaluate("eventLog.find(e=>e.event==='onboarding_name_step_completed').props")
        check('name step carries rest default', ev2.get('rest_default_sec') == 90, ev2)
        await pg.click('[data-ob=explore]'); await pg.wait_for_timeout(150)
        r = await pg.evaluate("[restDefault('db_x', {lo:3,hi:5}), restDefault('db_x', {lo:12,hi:15})]")
        check('fixed default applies to every rep range', r == [90, 90], r)
        await pg.evaluate("S.settings.restByEx = { db_x: 135 }; save()")
        check('per-exercise ±15 s override still wins', await pg.evaluate("restDefault('db_x', {lo:8,hi:12})") == 135)

        # ---- ajustes
        check('settings button in header', await pg.evaluate("!!document.querySelector('#setBtn')"))
        await pg.click('#setBtn'); await pg.wait_for_timeout(150)
        on = await pg.evaluate("[...document.querySelectorAll('[data-set-rest].on')].map(b=>b.dataset.setRest)")
        check('settings shows current rest', on == ['90'], on)
        check('settings offers clearing per-exercise overrides', await pg.evaluate("!!document.querySelector('[data-set-rest-clear]')"))
        await pg.screenshot(path='v35_settings.png')
        await pg.click('[data-set-rest="180"]'); await pg.wait_for_timeout(80)
        check('settings changes rest', await pg.evaluate("S.settings.restSec") == 180)
        await pg.click('[data-set-rest-clear]'); await pg.wait_for_timeout(80)
        check('overrides cleared', await pg.evaluate("Object.keys(S.settings.restByEx).length") == 0 and await pg.evaluate("restDefault('db_x', {lo:8,hi:12})") == 180)
        await pg.click('[data-set-rest="auto"]'); await pg.wait_for_timeout(80)
        r = await pg.evaluate("[restDefault('db_x', {lo:3,hi:5}), restDefault('db_x', {lo:8,hi:12}), restDefault('db_x', {lo:12,hi:15})]")
        check('auto = old behavior by rep range', r == [180, 120, 90], r)
        await pg.click('[data-set-toggle=restSound]'); await pg.wait_for_timeout(50)
        check('sound toggle in settings', await pg.evaluate("S.settings.restSound") is False)
        await pg.click('[data-set-goal="1"]'); await pg.wait_for_timeout(50)
        check('weekly goal in settings', await pg.evaluate("S.settings.weeklyGoal") == 4)
        await pg.click('[data-set-lang=pt]'); await pg.wait_for_timeout(150)
        txt = await pg.evaluate("document.querySelector('.modal').innerText")
        check('settings re-render in PT', 'descanso padrão entre séries' in txt.lower() and 'automático' in txt.lower(), txt[:120])
        await pg.screenshot(path='v35_settings_pt.png')
        await pg.click('.modal [data-action=close]'); await pg.wait_for_timeout(100)
        ev = await pg.evaluate("eventLog.filter(e=>e.event==='rest_default_changed').map(e=>[e.props.source, e.props.rest_sec, e.props.previous_sec])")
        check('settings changes tracked', ['settings_modal', 180, 90] in ev and ['settings_modal', None, 180] in ev, ev)
        # migração higieniza valores estranhos
        m = await pg.evaluate("[migrate({version:1, settings:{restSec:77}}).settings.restSec, migrate({version:1, settings:{restSec:120}}).settings.restSec, migrate({version:1}).settings.restSec]")
        check('migrate sanitizes restSec', m == ['auto', 120, 'auto'], m)
        await pg.evaluate("switchLang('en','test')")

        # ---- janela móvel de 7 dias (hoje é segunda)
        res = await pg.evaluate("""(()=>{ const ex = S.exercises.find(e=>e.primary.includes('chest')) || S.exercises[0]; const m = ex.primary[0];
            const mk = (d) => ({ id:'s'+d, date:d, entries:[{ exerciseId:ex.id, log:[{load:50, reps:8},{load:50, reps:8},{load:50, reps:8}] }] });
            S.sessions = [mk(addDays(todayISO(), -2)), mk(addDays(todayISO(), -6)), mk(addDays(todayISO(), -7))]; save();
            return { m, ws: weekStart(todayISO()) === todayISO(), vol: weekVolume()[m], last: muscleLast(m) }; })()""")
        check('today is Monday (calendar week just reset)', res['ws'])
        check('rolling window counts the last 7 days, not since Monday', res['vol'] == 6, res)
        check('day 7 ago is outside the window', res['vol'] < 9)
        await pg.goto(URL + '#mapa'); await pg.wait_for_timeout(200)
        await pg.click('[data-action=start-sheet]'); await pg.click('[data-start-step=oneoff]'); await pg.wait_for_timeout(200)
        txt = await pg.evaluate("document.querySelector('.modal').innerText")
        check('sheet labels the rolling window', 'last 7 days' in txt.lower(), txt[:200])
        check('gap rows show when the muscle was last trained', 'last trained:' in txt.lower(), txt[:300])
        await pg.screenshot(path='v35_gaps.png')
        # ---- regressões da revisão
        r = await pg.evaluate("""(()=>{ const ex = S.exercises.find(e=>e.secondary.length && e.primary.length); const m2 = ex.secondary[0];
            const mk = (d) => ({ id:'q'+d, date:d, entries:[{ exerciseId:ex.id, log:[{load:50, reps:8}] }] });
            S.sessions = [mk(addDays(todayISO(), -3)), mk(addDays(todayISO(), 5))]; save();
            return [muscleLast(ex.primary[0]) === addDays(todayISO(), -3), muscleLast(m2) === addDays(todayISO(), -3),
                    muscleLast(m2, [{exerciseId:ex.id, log:[{load:1, reps:5}]}]) === todayISO()]; })()""")
        check('last trained: ignores future, counts secondary and the live draft', r == [True, True, True], r)
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(150)
        await pg.evaluate("rest = null; restStart(90, S.exercises[0].id, 'set_done')"); await pg.wait_for_timeout(100)
        cover = await pg.evaluate("""(()=>{ const r = document.querySelector('#setBtn').getBoundingClientRect(); const el = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2); return !!el.closest('#setBtn'); })()""")
        check('rest pill does not cover the settings button', cover)
        await pg.click('#setBtn'); await pg.wait_for_timeout(150)
        snd0 = await pg.evaluate("document.querySelector('[data-set-toggle=restSound]').checked")
        await pg.click('#restPill [data-rest=snd]'); await pg.wait_for_timeout(100)
        snd1 = await pg.evaluate("document.querySelector('[data-set-toggle=restSound]').checked")
        check('settings checkbox follows the pill sound button', snd0 != snd1 and snd1 == (await pg.evaluate("S.settings.restSound !== false")), (snd0, snd1))
        await pg.keyboard.press('Escape'); await pg.evaluate("restClear()")
        for w in (320, 360):
            await pg.set_viewport_size({'width': w, 'height': 700}); await pg.wait_for_timeout(100)
            sw = await pg.evaluate("document.documentElement.scrollWidth")
            check(f'no horizontal scroll at {w}px', sw <= w, sw)
        check('no page errors', not errs, errs)
        await b.close()
asyncio.run(main()); srv.terminate()
bad=[n for n,c in ok if not c]; print(f'\n{len(ok)-len(bad)}/{len(ok)} passed'); sys.exit(1 if bad else 0)
