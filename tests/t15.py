"""v3.4: esforço no cardio (mesma escala da força), escada em andares/degraus e relatório mensal."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import asyncio, json, subprocess, time
from playwright.async_api import async_playwright
D=site('site15')
srv=subprocess.Popen(['python3','-m','http.server','8775','-d',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
URL='http://localhost:8775/'
ok=[]
def check(name, cond, extra=''):
    ok.append((name, bool(cond))); print(('PASS ' if cond else 'FAIL ')+name, extra)
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**CHROME)
        ctx=await b.new_context(viewport={'width':390,'height':844}, locale='en-US', device_scale_factor=2)
        await ctx.route('**/*', lambda r: r.continue_() if 'localhost' in r.request.url else r.abort())
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(400)
        await pg.click('#obLangNext'); await pg.fill('#obName','Alex'); await pg.click('#obNext'); await pg.click('[data-ob=demo]'); await pg.wait_for_timeout(300)

        # ---- cardio: escala de esforço de 5 níveis
        await pg.goto(URL + '#consistencia'); await pg.wait_for_timeout(200)
        await pg.click('[data-action=new-cardio]'); await pg.wait_for_timeout(150)
        n = await pg.evaluate("document.querySelectorAll('.modal [data-cd-eff]').length")
        check('cardio form shows 5 effort levels', n == 5, n)
        check('old 3-level intensity is gone', await pg.evaluate("!document.querySelector('.modal [data-int]')"))
        check('new cardio starts unrated', await pg.evaluate("!document.querySelector('.modal [data-cd-eff].on')"))
        # escada: andares/degraus em vez de km
        await pg.click('[data-ct=stairs]'); await pg.wait_for_timeout(100)
        check('stairs hides km field', await pg.evaluate("!document.querySelector('#cdKm') && !!document.querySelector('#cdClimb')"))
        units = await pg.evaluate("[...document.querySelectorAll('[data-cd-unit]')].map(b=>b.dataset.cdUnit + (b.classList.contains('on')?'*':''))")
        check('stairs unit floors (default) / steps', units == ['floors*','steps'], units)
        await pg.fill('#cdClimb', '42'); await pg.click('[data-cd-eff="4"]'); await pg.wait_for_timeout(80)
        check('effort selection sticks', await pg.evaluate("document.querySelector('[data-cd-eff=\"4\"]').classList.contains('on')"))
        check('climb value survives re-render', await pg.input_value('#cdClimb') == '42')
        await pg.screenshot(path='v34_cardio_form.png')
        await pg.click('#saveCd'); await pg.wait_for_timeout(200)
        c = await pg.evaluate("S.cardio.slice().sort((a,b)=>(b.createdAt||0)-(a.createdAt||0))[0]")
        print('saved:', c)
        check('stairs saved with floors and effort', c['type']=='stairs' and c.get('floors')==42 and c.get('effort')==4 and c.get('km') is None and 'steps' not in c)
        check('intensity mirror for old clients', c.get('intensity')=='hard')
        ev = await pg.evaluate("eventLog.filter(e=>e.event==='cardio_logged').pop().props")
        check('cardio_logged has effort + floors', ev.get('effort_rating')==4 and ev.get('effort_label')=='hard' and ev.get('floors')==42, ev)
        row = await pg.evaluate("[...document.querySelectorAll('[data-action=edit-cardio]')].map(r=>r.innerText).find(t=>t.includes('Stairs')) || ''")
        check('cardio row shows floors and effort', '42 floors' in row and '🔥' in row, repr(row))
        today_cell = await pg.evaluate("document.querySelector('.day.today .eff')?.textContent || ''")
        check('calendar day shows cardio effort emoji', today_cell != '', repr(today_cell))
        # editar: trocar para degraus, depois tirar o esforço
        cid = c['id']
        await pg.click(f'[data-action=edit-cardio][data-id="{cid}"]'); await pg.wait_for_timeout(150)
        await pg.click('[data-cd-unit=steps]'); await pg.wait_for_timeout(80)
        check('unit switch keeps number', await pg.input_value('#cdClimb') == '42')
        await pg.fill('#cdClimb', '640'); await pg.click('[data-cd-eff="4"]'); await pg.click('#saveCd'); await pg.wait_for_timeout(150)
        c = await pg.evaluate(f"S.cardio.find(x=>x.id==='{cid}')")
        check('edit to steps + clear effort', c.get('steps')==640 and 'floors' not in c and 'effort' not in c and c.get('intensity') is None, c)
        check('stair unit remembered', await pg.evaluate("S.settings.stairUnit") == 'steps')
        # trocar de escada para corrida limpa andares/degraus
        await pg.click(f'[data-action=edit-cardio][data-id="{cid}"]'); await pg.wait_for_timeout(150)
        await pg.click('[data-ct=run]'); await pg.wait_for_timeout(60); await pg.fill('#cdKm', '3.5'); await pg.click('#saveCd'); await pg.wait_for_timeout(150)
        c = await pg.evaluate(f"S.cardio.find(x=>x.id==='{cid}')")
        check('switching away from stairs drops climb', c.get('km')==3.5 and 'steps' not in c and 'floors' not in c, c)
        # registro antigo (só intensidade) aparece como 🙂/💪/🔥 sem reescrever o dado
        legacy = await pg.evaluate("""(()=>{ const c = S.cardio.find(x=>x.intensity==='moderate' && !x.effort); return c ? { e: cardioEffort(c), stored: 'effort' in c } : null; })()""")
        check('legacy intensity maps to effort without rewriting', legacy and legacy['e']==3 and not legacy['stored'], legacy)
        # migração higieniza
        res = await pg.evaluate("""(()=>{ const s = JSON.parse(JSON.stringify(S)); s.cardio.push({id:'x1',date:'2026-01-01',type:'stairs',minutes:20,effort:9,floors:-3},{id:'x2',date:'2026-01-02',type:'stairs',minutes:20,effort:'2',steps:'300.4'});
            const m = migrate(s); const a = m.cardio.find(c=>c.id==='x1'), b = m.cardio.find(c=>c.id==='x2'); return [a.effort ?? null, a.floors ?? null, b.effort, b.steps]; })()""")
        check('migrate sanitizes cardio effort/floors/steps', res == [None, None, 2, 300], res)
        # resumo de esforço do mês inclui cardio
        effn = await pg.evaluate("""(()=>{ const ym = todayISO().slice(0,7); return [...S.sessions.filter(s=>s.date.startsWith(ym)).map(s=>s.effort), ...S.cardio.filter(c=>c.date.startsWith(ym)).map(cardioEffort)].filter(Boolean).length; })()""")
        bars = await pg.evaluate("[...document.querySelectorAll('.eff-bar b')].reduce((a,b)=>a+ +b.textContent,0)")
        check('month effort summary counts cardio too', effn == bars and bars > 0, (effn, bars))

        # ---- relatório mensal
        await pg.goto(URL + '#consistencia'); await pg.wait_for_timeout(150)
        await pg.click('[data-action=cal-prev]'); await pg.wait_for_timeout(100)
        check('report button on calendar', await pg.evaluate("!!document.querySelector('[data-action=open-report]')"))
        prev_ym = await pg.evaluate("ui.calMonth")
        await pg.click('[data-action=open-report]'); await pg.wait_for_timeout(300)
        check('report route', await pg.evaluate("location.hash") == '#relatorio')
        check('consistency tab stays active', await pg.evaluate("document.querySelector('nav.tabs a.active')?.dataset.tab") == 'consistencia')
        txt = (await pg.evaluate("document.body.innerText")).lower()
        for k in ['Monthly report','Within the month','Overview','Last 6 months','Benchmarks','Health guidelines (WHO)','Strength progress this month']:
            check('report section: ' + k, k.lower() in txt)
        kp = await pg.evaluate("document.querySelectorAll('.rep-grid .stat').length")
        check('report has 10 KPIs', kp == 10, kp)
        wk = await pg.evaluate("document.querySelectorAll('.rep-tbl tbody tr').length")
        check('weekly breakdown has 4–6 weeks', 4 <= wk <= 6, wk)
        # números batem com os dados
        exp = await pg.evaluate(f"""(()=>{{ const ym='{prev_ym}'; const ss=S.sessions.filter(s=>s.date.startsWith(ym)), cs=S.cardio.filter(c=>c.date.startsWith(ym));
            return {{ active: new Set([...ss.map(s=>s.date),...cs.map(c=>c.date)]).size, sets: ss.reduce((a,s)=>a+s.entries.reduce((b,e)=>b+e.log.filter(x=>x.reps>0).length,0),0) }}; }})()""")
        got = await pg.evaluate("[...document.querySelectorAll('.rep-grid .stat b')].slice(0,4).map(b=>b.textContent.replace(/[^0-9]/g,''))")
        check('KPI active days and sets match data', int(got[0]) == exp['active'] and int(got[3]) == exp['sets'], (got, exp))
        wsum = await pg.evaluate("[...document.querySelectorAll('.rep-tbl tbody tr')].reduce((a,r)=>a + +r.children[2].textContent,0)")
        check('weekly sets add up to month total', wsum == exp['sets'], (wsum, exp['sets']))
        check('6-month trend has 6 bars each', await pg.evaluate("[...document.querySelectorAll('.rep-bars')].slice(1).every(b=>b.children.length===6)"))
        ev = await pg.evaluate("eventLog.filter(e=>e.event==='monthly_report_viewed').map(e=>e.props)")
        check('monthly_report_viewed tracked once with payload', len(ev)==1 and ev[0]['month']==prev_ym and ev[0]['source']=='consistency' and ev[0]['active_days']==exp['active'], ev)
        await pg.screenshot(path='v34_report_top.png')
        await pg.screenshot(path='v34_report_full.png', full_page=True)
        # navegar meses
        await pg.click('[data-action=rep-next]'); await pg.wait_for_timeout(200)
        check('next month = current month', await pg.evaluate("ui.repMonth") == await pg.evaluate("todayISO().slice(0,7)"))
        check('next disabled on current month', await pg.evaluate("document.querySelector('[data-action=rep-next]').disabled"))
        partial = await pg.evaluate("document.body.innerText.includes('Month in progress')")
        day = await pg.evaluate("+todayISO().slice(8)")
        check('current month notes pace comparison', partial or day >= 28)
        ev = await pg.evaluate("eventLog.filter(e=>e.event==='monthly_report_viewed').map(e=>e.props.source)")
        check('month nav tracked', ev[0] == 'month_nav', ev)   # eventLog: mais recente primeiro
        # mês vazio
        await pg.evaluate("ui.repMonth='2001-01'; viewRelatorio()")
        check('empty month message', await pg.evaluate("document.body.innerText.includes('Nothing logged in')"))
        # idioma
        await pg.evaluate("ui.repMonth=null; ui.calMonth=null"); await pg.evaluate("switchLang('pt','test')"); await pg.wait_for_timeout(200)
        await pg.evaluate("viewRelatorio()")
        pt = await pg.evaluate("document.body.innerText")
        check('report in Portuguese', 'relatório mensal' in pt.lower() and 'referências' in pt.lower() and 'de novembro de' in pt, pt[:200])
        await pg.screenshot(path='v34_report_pt.png', full_page=True)
        # escada em PT
        await pg.goto(URL + '#consistencia'); await pg.wait_for_timeout(150)
        await pg.click('[data-action=new-cardio]'); await pg.click('[data-ct=stairs]'); await pg.wait_for_timeout(80)
        lbl = await pg.evaluate("document.querySelector('.stair-unit').innerText")
        check('stairs units in PT', 'Andares' in lbl and 'Degraus' in lbl, lbl)
        await pg.screenshot(path='v34_cardio_pt.png')
        # ---- regressões da revisão
        r = await pg.evaluate("""(()=>{ const c = {type:'run', effort:5, intensity:'light', floors:30};   // editado por cliente antigo
            return [cardioEffort(c), climbText(c)]; })()""")
        check('old-client intensity edit wins over stale effort; no floors on a run', r == [2, ''], r)
        await pg.evaluate("switchLang('en','test')")
        await pg.evaluate("S.cardio.push(null, {id:'nod', type:'run', minutes:'abc'}); S = migrate(S); save()")
        await pg.goto(URL + '#consistencia'); await pg.wait_for_timeout(200)
        check('cardio without date / null entries do not break the calendar', await pg.evaluate("!!document.querySelector('.cal')") and await pg.evaluate("S.cardio.every(c=>c && typeof c.minutes==='number')"))
        lab = await pg.evaluate("""(()=>{ openCardio(); document.querySelector('[data-ct=stairs]').click(); return document.querySelector('#cdClimb').labels.length; })()""")
        check('climb label targets the input', lab == 1, lab)
        await pg.keyboard.press('Escape')
        pr = await pg.evaluate("""(()=>{ const ex = S.exercises.find(e=>e.equipment==='assisted') || (S.exercises.push({id:'asx', name:'Assisted dip', primary:['triceps'], secondary:[], equipment:'assisted', custom:true}), S.exercises.at(-1));
            const mk = (d,l) => ({id:'pr'+d, date:d, entries:[{exerciseId:ex.id, log:[{load:l, reps:8}]}]});
            const keep = S.sessions; S.sessions = [mk('2001-02-01',30), mk('2001-02-08',40)]; dataRev++;
            const n = prsBetween('2001-02-01','2001-02-28'); S.sessions = keep; dataRev++; return n; })()""")
        check('assisted exercises never count as records', pr == 0, pr)
        wk = await pg.evaluate("""(()=>{ const keepS = S.sessions, keepC = S.cardio, d = todayISO().slice(0,8) + '01';
            S.cardio = [{id:'w1', date:d, type:'run', minutes:30, effort:3}]; S.sessions = []; dataRev++;
            const st = monthStats(d.slice(0,7), 1); S.sessions = keepS; S.cardio = keepC; dataRev++;
            return Math.round(st.whoMin / (Math.max(7, st.days) / 7)); })()""")
        check('day-1 benchmark is not extrapolated to a full week', wk == 30, wk)
        check('no page errors', not errs, errs)
        await b.close()
asyncio.run(main()); srv.terminate()
bad=[n for n,c in ok if not c]; print(f'\n{len(ok)-len(bad)}/{len(ok)} passed'); sys.exit(1 if bad else 0)
