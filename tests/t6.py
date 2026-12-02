import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import asyncio, re, json, shutil, subprocess, time
from playwright.async_api import async_playwright
D=site('site2')
srv=subprocess.Popen(['python3','-m','http.server','8766','-d',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
PT_MARK=r"\b(Treinos?|Séries|Carga|Registrar|Salvar|Cancelar|Excluir|Faixa|recorde|Músculos?|Peito|Costas|Progresso|Exercícios?|sessões|dias|Agora não|Bem-vindo|Escolha)\b"
EN_MARK=r"\b(Workouts?|Sets|Load|Log|Save|Cancel|Delete|record|Muscles?|Chest|Progress|Exercises?|sessions|days|Not now|Welcome|Choose|Range|History|heaviest|primary|secondary)\b"
GIS="""window.google={accounts:{oauth2:{initTokenClient:function(c){return {requestAccessToken:function(){setTimeout(function(){c.callback({access_token:'tok',expires_in:3600})},50)}}}}}};"""
drive={}
async def handle(route, req):
    u=req.url
    if 'gsi/client' in u: return await route.fulfill(body=GIS, content_type='text/javascript')
    if 'www.googleapis.com' in u:
        if req.method=='GET' and '/drive/v3/files?' in u: return await route.fulfill(json={'files':[{'id':k,'modifiedTime':'2026-11-10T18:00:00Z'} for k in drive]})
        if req.method=='GET' and 'alt=media' in u: return await route.fulfill(body=drive['f1'], content_type='application/json')
        if req.method=='POST':
            b=req.post_data; drive['f1']=b.split('\r\n\r\n')[2].rsplit('\r\n--',1)[0]; return await route.fulfill(json={'id':'f1'})
        if req.method=='PATCH': drive['f1']=req.post_data; return await route.fulfill(json={'id':'f1'})
    if 'localhost' in u: return await route.continue_()
    return await route.abort()
leaks=[]
async def scan(pg, lang, where):
    txt = await pg.evaluate("document.body.innerText")
    # remove user/workout custom names & PostHog event dump & brand
    txt = re.sub(r'(PostHog|StrTracker|English|Português|EN|PT)','',txt)
    pat = PT_MARK if lang=='en' else EN_MARK
    found = sorted(set(re.findall(pat, txt)))
    if lang=='pt': found=[f for f in found if f not in ('Load',)] if False else found
    if found: leaks.append((lang, where, found))
async def tour(pg, lang, shots):
    await pg.evaluate('ui.selected=null'); await pg.click('a[data-tab=mapa]'); await pg.wait_for_timeout(100)
    await scan(pg, lang, 'map')
    await pg.click('[data-band=low]'); await pg.click('.m[data-m="chest"]'); await scan(pg, lang, 'map-muscle')
    if shots: await pg.screenshot(path=f'i18n_{lang}_map.png', full_page=True)
    await pg.click('#musclePanel .ex-row >> nth=0'); await pg.wait_for_timeout(150); await scan(pg, lang, 'exercise-modal')
    if shots: await pg.screenshot(path=f'i18n_{lang}_ex.png')
    await pg.click('#logEx'); await pg.wait_for_timeout(150); await scan(pg, lang, 'session-modal')
    await pg.click('#saveSs'); await pg.wait_for_timeout(80)
    if await pg.evaluate("!!document.querySelector('[data-sx-rate]')"): await pg.click('[data-sx-rate=""]'); await pg.wait_for_timeout(150)
    for tab in ['treinos','historico','exercicios']:
        await pg.click(f'a[data-tab={tab}]'); await pg.wait_for_timeout(150); await scan(pg, lang, tab)
    if shots: await pg.screenshot(path=f'i18n_{lang}_settings.png', full_page=True)
    await pg.click('a[data-tab=treinos]'); await pg.click('[data-action=edit-workout] >> nth=0'); await scan(pg, lang, 'workout-editor'); await pg.click('.modal [data-action=close]')
    await pg.click('[data-action=start-session] >> nth=0'); await scan(pg, lang, 'session-from-workout'); await pg.click('[data-sx-discardbtn]'); await pg.click('[data-sx-discard]')
    await pg.click('a[data-tab=exercicios]'); await pg.click('text=' + ('+ New exercise' if lang=='en' else '+ Novo exercício')); await scan(pg, lang, 'exercise-editor'); await pg.click('.modal [data-action=close]')
    await pg.click('#cloudBtn'); await pg.wait_for_timeout(100); await scan(pg, lang, 'backup-modal'); await pg.click('.modal [data-action=close]')
    await pg.evaluate("openDebug()"); await pg.wait_for_timeout(100); await pg.keyboard.press('Escape')
    # debug modal contains event names (english) – only scan the header paragraph
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(**CHROME)
        # 1) evaluator: English browser, keeps English
        ctx=await b.new_context(viewport={'width':390,'height':844}, locale='en-US'); await ctx.route('**/*',handle)
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8766/'); await pg.wait_for_timeout(600)
        await pg.screenshot(path='i18n_ob0_en.png'); await scan(pg,'en','onboarding-lang')
        await pg.click('#obLangNext'); await scan(pg,'en','onboarding-name'); await pg.screenshot(path='i18n_ob1_en.png')
        await pg.fill('#obName','Alex'); await pg.click('#obNext'); await scan(pg,'en','onboarding-start')
        await pg.click('[data-ob=demo]'); await pg.wait_for_timeout(300)
        await tour(pg,'en',True)
        # switch to PT from header with a modal open (session) -> rerender keeps values
        await pg.click('a[data-tab=treinos]'); await pg.click('[data-action=start-session] >> nth=0')
        await pg.fill('[data-sx=reps] >> nth=0','5')
        await pg.evaluate("switchLang('pt','header')"); await pg.wait_for_timeout(100)
        reps=await pg.input_value('[data-sx=reps] >> nth=0'); print('rerender keeps input:', reps)
        await scan(pg,'pt','session-after-switch'); await pg.click('[data-sx-discardbtn]'); await pg.click('[data-sx-discard]')
        await tour(pg,'pt',True)
        # Drive backup + restore on a PT device B
        await pg.click('#cloudBtn'); await pg.click('.modal [data-action=drive-backup]'); await pg.wait_for_timeout(500)
        ev=await pg.evaluate("eventLog.map(e=>e.event)"); 
        langev=await pg.evaluate("JSON.stringify(eventLog.filter(e=>e.event.startsWith('language')||e.event.startsWith('onboarding')).map(e=>[e.event,e.props]).reverse())")
        pr=await pg.evaluate("JSON.stringify(eventLog.find(e=>e.event==='personal_record_set')?.props||null)")
        print('lang/onboarding events:', langev); print('pr props:', pr); print('backup in drive:', 'f1' in drive)
        print('errors A:', errs); await ctx.close()
        # 2) Portuguese browser, new device: onboarding in PT, restore from Drive
        ctx=await b.new_context(viewport={'width':1280,'height':900}, locale='pt-BR'); await ctx.route('**/*',handle)
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8766/'); await pg.wait_for_timeout(600)
        await pg.screenshot(path='i18n_ob0_pt.png'); await scan(pg,'pt','onboarding-lang')
        await pg.click('[data-ob-lang=en]'); await scan(pg,'en','onboarding-lang-preview'); await pg.click('[data-ob-lang=pt]')
        await pg.click('#obLangNext'); await pg.click('#obSkip'); await pg.click('[data-ob=restore]'); await pg.wait_for_timeout(500)
        await scan(pg,'pt','restore-modal'); await pg.screenshot(path='i18n_restore_pt.png')
        await pg.click('#doRestore'); await pg.wait_for_timeout(300)
        print('B restored sessions:', await pg.evaluate("S.sessions.length"), 'lang', await pg.evaluate("LANG"), 'user', await pg.evaluate("S.user.name"))
        await tour(pg,'pt',False)
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(400); print('offline ok:', await pg.evaluate("S.sessions.length")>0)
        print('errors B:', errs); await ctx.close()
        # 3) existing v1.3 user (old data, no lang) -> no onboarding, migrate
        ctx=await b.new_context(viewport={'width':390,'height':844}, locale='pt-BR'); await ctx.route('**/*',handle)
        pg=await ctx.new_page(); await pg.goto('http://localhost:8766/'); await pg.wait_for_timeout(300)
        old=json.loads(drive['f1']); del old['settings']['lang']; old['settings']['onboarded']=True
        await pg.evaluate("d=>{localStorage.setItem('liftmap:v1', JSON.stringify(d))}", old); await pg.reload(); await pg.wait_for_timeout(400)
        print('old user: onboarding shown?', await pg.evaluate("!!document.querySelector('[data-ob-lang]')"), 'lang', await pg.evaluate("LANG"), 'sessions', await pg.evaluate("S.sessions.length"))
        await ctx.close(); await b.close()
    srv.terminate()
    print('LEAKS:'); [print(' ',l) for l in leaks]
asyncio.run(main())
