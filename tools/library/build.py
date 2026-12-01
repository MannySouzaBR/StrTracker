#!/usr/bin/env python3
"""StrTracker v3.1 exercise library = current library (hasaneyldrm, MIT data) + free-exercise-db (Unlicense)
+ PT-BR names from gugeldev/exercicios-bd-ptbr (CC0) + aliases (cross-dataset names, exercemus, PT gym slang)."""
import json, re, sys, os
from collections import Counter
from common import *
import translator as T

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'data', 'exercises.json')
report = {}

# ---------- 1) improve rule translator for entries without a PT-BR counterpart ----------
T.HEAD.insert(0, (r'side bends?','flexão lateral','f'))
T.HEAD.insert(0, (r'skull ?crushers?','tríceps testa','m'))
T.HEAD.insert(0, (r'good mornings?','bom-dia','m'))
T.HEAD.insert(0, (r'rack pulls?','rack pull','m'))
T.HEAD.insert(0, (r'battling ropes','cordas de batalha','f'))
T.HEAD.insert(0, (r'bicycle crunch','abdominal bicicleta','m'))
T.HEAD.insert(0, (r'jack ?knife','abdominal canivete','m'))
T.HEAD.insert(0, (r'mountain climbers?','escalador','m'))
T.HEAD.insert(0, (r'jumping jacks?','polichinelo','m'))
T.HEAD.insert(0, (r'inchworm','inchworm','m'))
T.WORDS.update({
 'push':'empurrando','cross':'cruzado','blaster':'blaster','squat':'agachamento','bend':'flexão','kneeling':'ajoelhado','throw':'arremesso',
 'lift':'elevação','lunge':'avanço','sit':'sentado','stance':'base','straight':'reto','donkey':'donkey','bent':'flexionado','squatting':'agachado',
 'pose':'postura','extended':'estendida','raised':'elevada','scapula':'escápula','flat':'reto','slingers':'balanço','piriformis':'piriforme',
 'balance':'equilíbrio','board':'prancha','fixed':'fixo','skull':'testa','zercher':'zercher','rocking':'balançando','pulley':'polia','flip':'giro',
 'rotational':'rotacional','twist':'rotação','cage':'gaiola','stork':'cegonha','cuban':'cubano','deltoid':'deltoide','pronation':'pronação',
 'supination':'supinação','world':'mundo','hug':'abraço','tennis':'tênis','flexion':'flexão','clasped':'entrelaçadas','squeeze':'contração',
 'pass':'passagem','gripless':'sem pegada','point':'pontos','response':'resposta','multiple':'múltipla','slam':'arremesso no chão','modified':'modificado',
 'spine':'coluna','straddle':'afastado','fours':'quatro apoios','all':'','squad':'quadríceps','quad':'quadríceps','apart':'afastados','ankle':'tornozelo','ankles':'tornozelos',
 'gluteus':'glúteo','rectus':'reto','femoris':'femoral','pectoralis':'peitoral','major':'maior','adductor':'adutor','pec':'peitoral','bicycle':'bicicleta',
 'guillotine':'guilhotina','lifting':'elevação','pin':'pino','basic':'básico','ropes':'cordas','stabilization':'estabilização','yoga':'yoga',
 'butterfly':'borboleta','stirrups':'estribos','touchers':'toques','plate':'anilha','plates':'anilhas','chains':'correntes','chain':'corrente',
 'medium':'média','climb':'escalada','drag':'arrasto','hops':'saltos','hop':'salto','sprint':'sprint','feet':'pés','foot':'pé','your':'','on-your-back':'de costas',
 'partial':'parcial','pause':'pausa','paused':'com pausa','tempo':'cadência','deficit':'déficit','band':'elástico','bands':'elástico','towel':'toalha',
 'jump':'salto','squats':'agachamentos','pulldown':'puxada','row':'remada','curl':'rosca','dip':'mergulho','bar':'barra','barbell':'barra',
})

# ---------- 2) map free-exercise-db ----------
def fe_equip(f):
    n = f['name'].lower(); q = f['equipment']
    if 'smith' in n: return 'smith machine'
    if re.search(r'\bsled\b', n) or 'prowler' in n: return 'sled machine'
    if 'trap bar' in n: return 'trap bar'
    if q == 'other' or q is None:
        if 'plate' in n: return 'plate'
        if re.search(r'\bbands?\b', n): return 'band'
        if 'rope' in n: return 'rope'
        if 'chain' in n: return 'chains' if q == 'other' else 'body weight'
        if q == 'other' and re.search(r'weighted|keg|atlas|stone|\blog\b|yoke|sandbag|axle|\bcar\b|rickshaw|tire|circus|crucifix|wrist roller|farmer|conan|husafell', n): return 'other'
        return 'body weight'
    return {'barbell':'barbell','dumbbell':'dumbbell','body only':'body weight','cable':'cable','machine':'leverage machine','kettlebells':'kettlebell',
            'bands':'band','medicine ball':'medicine ball','exercise ball':'stability ball','foam roll':'roller','e-z curl bar':'ez barbell'}[q]
def fe_regions(f):
    p = [MUS[m] for m in f['primaryMuscles'] if MUS.get(m)]; p = list(dict.fromkeys(p))
    s = [MUS[m] for m in f['secondaryMuscles'] if MUS.get(m) and MUS[m] not in p]; s = list(dict.fromkeys(s))
    return p, s

SMALL = {'de','da','do','das','dos','com','sem','e','em','no','na','nos','nas','para','a','o','ao','à','por','até','entre','sobre','sob','em','um','uma'}
KEEP_CASE = {'Scott','Arnold','Zottman','Pendlay','JM','Smith','Zercher','Jefferson','Bradford','Gironda','Pallof','EZ','RDL','V','W','T','Y','SMR','TRX'}
def pt_fix(s):
    s = s.strip().replace(' - ', ' – ')
    # sentence case, keeping proper nouns / acronyms
    words = s.split(' '); out = []
    for i, w in enumerate(words):
        core = re.sub(r'[^\wÀ-ÿ\-]', '', w)
        if core in KEEP_CASE or (core.isupper() and len(core) <= 4 and core not in ('E','A','O')) : out.append(w)
        elif i == 0: out.append(w[:1].upper() + w[1:].lower())
        else: out.append(w.lower())
    s = ' '.join(out)
    for a, b in [(r'\bbandas?\b','elástico'),(r'\bcom cabos?\b','na polia'),(r'\bno cabo\b','na polia'),(r'\bno cable\b','na polia'),(r'\bcabo\b','polia'),
                 (r'\bpulley\b','polia'),(r'\bhalter\b','halteres'),(r'\bkettlebells\b','kettlebell'),(r'\bpulldown\b','puxada'),(r'\bisquiotibiais\b','posterior de coxa'),
                 (r'\bbola de exercício\b','bola suíça'),(r'\bfaixas? elásticas?\b','elástico'),(r'\bsmith machine\b','Smith'),(r'\bno polia\b','na polia'),(r'\bno smith\b','no Smith'),(r'\bmáquina smith\b','Smith'),(r'\bbarra ez\b','barra W'),(r'\bbarra e-z\b','barra W')]:
        s = re.sub(a, b, s, flags=re.I)
    s = re.sub(r'\s+', ' ', s).strip()
    return s[:1].upper() + s[1:]

EQ_SUFFIX = {k: v[2] for k, v in T.EQUIP.items()}
EQ_SUFFIX.update({'plate':'com anilha','chains':'com correntes','other':''})
EQ_HINT = re.compile(r'halter|barra|polia|cabo|máquina|smith|elástico|kettlebell|anilha|bola|corda|rolo|sled|corrente|banco|peso corporal|medicine|trenó|prowler|pneu|w\b', re.I)
OVERRIDE_PT = {'Push-up':'Flexão de braço','Pushups':'Flexão de braço','Lever lying leg curl':'Mesa flexora','Lying Leg Curls':'Mesa flexora',
  'Lever seated leg curl':'Cadeira flexora','Seated Leg Curl':'Cadeira flexora','Lever leg extension':'Cadeira extensora','Leg Extensions':'Cadeira extensora',
  'Split Squat with Dumbbells':'Agachamento split com halteres','Power Clean from Blocks':'Power clean a partir de blocos com barra',
  'Barbell rack pull':'Rack pull com barra','Lever triceps extension':'Tríceps na máquina','Barbell Ab Rollout':'Rolamento abdominal com barra','Barbell reverse curl':'Rosca inversa com barra'}
def with_equip(name, q):
    suf = EQ_SUFFIX.get(q, '')
    if suf and not EQ_HINT.search(name): return f'{name} {suf}'
    return name

# ---------- 3) dedupe free-exercise-db against current library (strict, one-to-one) ----------
cx = cur['exercises']
EQX = re.compile(r'\b(lever|smith|cable|band|bands|exercise ball|stability ball|bosu|sled|assisted|weighted|ez|e-z|ez-bar|chains?|kettlebell|dumbbell|barbell|trap bar)\b', re.I)
def eqwords(s):
    w = set(m.lower() for m in EQX.findall(s))
    w = {{'bands':'band','e-z':'ez','ez-bar':'ez','chains':'chain','stability ball':'ball','exercise ball':'ball'}.get(x, x) for x in w}
    return w - {'dumbbell','barbell','kettlebell'}   # main implement is compared through the equipment field
JUMPY = re.compile(r'jump|hop|bound|plyo|skip|leap|depth', re.I)
idx = {}
for x in cx: idx.setdefault(key(x['n'][0]), []).append(x)
matched, new, used = [], [], set()
for f in fe:
    p, s = fe_regions(f)
    if not p: continue                      # neck-only (neck has no map region)
    if f['category'] == 'cardio': continue   # cardio has its own log
    q = fe_equip(f)
    cands = [x for x in idx.get(key(f['name']), []) if x['id'] not in used
             and (eqfam(q) == '*' or eqfam(x['q']) == '*' or eqfam(q) == eqfam(x['q']))
             and eqwords(f['name']) == eqwords(x['n'][0])
             and not (f['category'] == 'stretching' and not re.search(r'stretch', x['n'][0], re.I))
             and not (f['category'] == 'plyometrics' and not JUMPY.search(x['n'][0]))]
    if cands:
        nf = ' '.join(norm(f['name']))
        cands.sort(key=lambda x: (' '.join(norm(x['n'][0])) != nf, len(x['n'][0])))
        used.add(cands[0]['id']); matched.append((f, cands[0]))
    else: new.append((f, q, p, s))
report['fedb_total'] = len(fe); report['matched'] = len(matched); report['new'] = len(new)

# ---------- 4) aliases ----------
SLANG = [  # (regex on EN name, [aliases]) — Brazilian gym vocabulary + common EN shorthands
 (r'lat pull ?down|pulldown', ['puxada alta','puxada frente','pulley','pulldown','lat pulldown']),
 (r'(?<!close.grip )(?<!close grip )bench press', ['supino']),
 (r'^(barbell )?bench press|flat bench press|barbell bench press', ['supino reto']),
 (r'incline.*(bench )?press', ['supino inclinado']), (r'decline.*press', ['supino declinado']),
 (r'close.grip bench', ['supino fechado','supino pegada fechada']),
 (r'pec deck|butterfly|machine (chest )?fly', ['voador','peck deck','pec deck','crucifixo máquina']),
 (r'\bfly|flye', ['crucifixo','fly']), (r'cross.?over', ['crossover','cross over','crucifixo na polia']),
 (r'rear delt|reverse fly|reverse flye|rear lateral', ['crucifixo invertido','voador invertido','posterior de ombro','deltoide posterior']),
 (r'leg extension', ['cadeira extensora','extensora']),
 (r'seated leg curl|seated hamstring curl', ['cadeira flexora','flexora']), (r'lying leg curl|prone leg curl', ['mesa flexora','flexora']),
 (r'standing leg curl', ['flexora em pé','flexora unilateral']), (r'leg curl|hamstring curl', ['flexora']),
 (r'hip abduction|abductor', ['cadeira abdutora','abdutora','abdução de quadril']), (r'hip adduction|adductor', ['cadeira adutora','adutora','adução de quadril']),
 (r'leg press', ['leg press','leg 45','leg']), (r'hack squat', ['hack','agachamento hack','hack machine']),
 (r'romanian deadlift|\brdl\b', ['rdl','stiff','terra romeno']), (r'stiff.leg|straight.leg deadlift', ['stiff','terra pernas estendidas']),
 (r'sumo deadlift', ['terra sumô','deadlift sumô']), (r'deadlift', ['terra','levantamento terra','deadlift']),
 (r'bulgarian|split squat', ['búlgaro','agachamento búlgaro','bss','split squat']),
 (r'goblet', ['agachamento taça','goblet']), (r'front squat', ['agachamento frontal']),
 (r'^(barbell )?(full |back |high bar |low bar )?squat$|barbell (full |back )?squat', ['agachamento livre','agachamento com barra','back squat']),
 (r'squat', ['agachamento']), (r'lunge', ['afundo','passada','avanço']), (r'step.?ups?', ['subida no banco','step up','subida no step']),
 (r'hip thrust', ['elevação pélvica','hip thrust']), (r'glute bridge|hip bridge|butt lift', ['ponte de glúteo','elevação pélvica no chão']),
 (r'kickback|donkey kick', ['coice']), (r'glute kickback|donkey kick|hip extension', ['glúteo 4 apoios','coice de glúteo','glúteo na polia']),
 (r'calf raise', ['panturrilha','gêmeos','elevação de panturrilha']), (r'seated calf', ['panturrilha sentado','sóleo']),
 (r'seated (cable )?row|cable seated row|low row', ['remada baixa','remada sentada']), (r't.bar row', ['remada cavalinho','remada T','t-bar']),
 (r'bent.over.*row|bent over row', ['remada curvada']), (r'one.arm.*row|single.arm.*row', ['serrote','remada unilateral']),
 (r'upright row', ['remada alta']), (r'pendlay', ['remada pendlay']), (r'face pull', ['face pull','puxada para o rosto']),
 (r'shrug', ['encolhimento','trapézio']),
 (r'shoulder press|overhead press|military press|push press', ['desenvolvimento','ohp','press militar']), (r'arnold', ['desenvolvimento arnold']),
 (r'lateral raise', ['elevação lateral']), (r'front raise', ['elevação frontal']),
 (r'push ?down', ['tríceps pulley','tríceps na polia','pushdown']), (r'rope.*(push ?down|extension)|(push ?down|extension).*rope', ['tríceps corda']),
 (r'skull ?crusher|lying.*triceps extension|lying triceps', ['tríceps testa','testa','skull crusher']),
 (r'overhead.*triceps|triceps.*overhead|french press', ['tríceps francês','francês','tríceps nuca']),
 (r'triceps kickback|tricep kickback|dumbbell kickback', ['tríceps coice']),
 (r'bench dip', ['tríceps banco','mergulho no banco']), (r'\bdips?\b', ['paralelas','mergulho','dips']),
 (r'preacher|scott', ['rosca scott','scott']), (r'hammer curl', ['rosca martelo','martelo']), (r'concentration curl', ['rosca concentrada']),
 (r'(barbell|ez.?bar|e-z).*curl|biceps curl|bicep curl', ['rosca direta']), (r'alternat.*curl', ['rosca alternada']), (r'curl', ['rosca']),
 (r'reverse curl|reverse grip.*curl', ['rosca inversa','rosca invertida']), (r'wrist curl|wrist roller', ['rosca punho','antebraço']),
 (r'pull.?ups?|pullups?', ['barra fixa','barra','pull up']), (r'chin.?ups?|chinups?', ['barra supinada','barra fixa supinada','chin up']),
 (r'push.?ups?|pushups?', ['flexão','apoio','flexão de braço','push up']),
 (r'reverse crunch|leg raise|knee raise|knee up', ['abdominal infra','elevação de pernas']), (r'crunch|sit.?up', ['abdominal','abdominal supra']),
 (r'side plank', ['prancha lateral']), (r'plank', ['prancha']), (r'russian twist', ['giro russo','rotação russa']),
 (r'ab roller|ab wheel|rollout|roll.?out', ['roda abdominal','rolinho abdominal']),
 (r'good morning', ['bom dia','good morning']), (r'farmer', ['caminhada do fazendeiro','farmer walk']),
 (r'pullover', ['pullover','pulôver']), (r'hyperextension|back extension', ['hiperextensão','extensão lombar','banco romano','lombar']),
 (r'mountain climber', ['escalador','alpinista']), (r'jumping jack', ['polichinelo']), (r'burpee', ['burpee']), (r'swing', ['swing']),
 (r'thruster', ['thruster']), (r'clean', ['clean']), (r'snatch', ['arranco','snatch']),
 (r'smith', ['smith','barra guiada']), (r'cable', ['polia','cabo']), (r'machine|lever', ['máquina']),
 (r'pallof', ['pallof','antirrotação']), (r'landmine', ['landmine','mina terrestre']), (r'battling rope', ['corda naval','battle rope']),
]
SLANG = [(re.compile(a, re.I), b) for a, b in SLANG]
exm = json.load(open(f'{SRC}/exm/exercises.json'))['exercises']
exm_alias = {}
for e in exm:
    if e.get('aliases'): exm_alias[key(e['name'])] = e['aliases']

GUARD = {}
for k in ['rosca direta','rosca alternada','rosca inversa','rosca invertida','rosca scott','scott','rosca concentrada']: GUARD[k] = {'biceps','forearms'}
for k in ['rosca','rosca martelo','martelo']: GUARD[k] = {'biceps','forearms'}
for k in ['abdominal infra','abdominal','abdominal supra','elevação de pernas','prancha','prancha lateral','giro russo','rotação russa','roda abdominal','rolinho abdominal']: GUARD[k] = {'abs','obliques','lower_back'}
for k in ['flexora','cadeira flexora','mesa flexora','flexora em pé','flexora unilateral']: GUARD[k] = {'hamstrings','glutes'}
for k in ['panturrilha','gêmeos','elevação de panturrilha','panturrilha sentado','sóleo']: GUARD[k] = {'calves'}
for k in ['puxada alta','puxada frente','pulley','pulldown','lat pulldown','barra fixa','barra','pull up','barra supinada','barra fixa supinada','chin up']: GUARD[k] = {'back','biceps','traps'}
for k in ['remada alta']: GUARD[k] = {'shoulders','traps'}
for k in ['serrote','remada unilateral','remada curvada','remada baixa','remada sentada','remada cavalinho']: GUARD[k] = {'back','traps'}
for k in ['supino','supino reto','supino inclinado','supino declinado','supino fechado','supino pegada fechada','crucifixo','fly','voador','peck deck','pec deck','crucifixo máquina','crossover','cross over','crucifixo na polia','flexão','apoio','flexão de braço','push up']: GUARD[k] = {'chest','triceps','shoulders'}
for k in ['paralelas','mergulho','dips']: GUARD[k] = {'chest','triceps'}
for k in ['cadeira extensora','extensora']: GUARD[k] = {'quads'}
for k in ['agachamento','agachamento livre','agachamento com barra','back squat','afundo','passada','avanço','búlgaro','agachamento búlgaro','bss','leg press','leg 45','leg','hack','agachamento hack']: GUARD[k] = {'quads','glutes','hamstrings','adductors'}
NOT_FOR = {'paralelas': r'bench|scapula|jerk|dip squat', 'mergulho': r'jerk|dip squat', 'dips': r'jerk|dip squat',
           'rosca direta': r'wrist|reverse|hammer|preacher|concentration|leg', 'supino reto': r'decline|incline', 'abdominal infra': r'curl', 'remada alta': r'rear|delt'}
def aliases_for(en, extra=(), exclude=(), stretch=False, prim=()):
    out = []
    if not (stretch or re.search(r'stretch|yoga|pose|smr', en, re.I)):
        for rx, al in SLANG:
            if rx.search(en):
                out += [a for a in al if (a not in GUARD or set(prim) & GUARD[a]) and not (a in NOT_FOR and re.search(NOT_FOR[a], en, re.I))]
    out += exm_alias.get(key(en), [])
    out += list(extra)
    seen = set(strip_acc(x.lower()) for x in exclude); res = []
    for a in out:
        k = strip_acc(a.lower()).strip()
        if k and k not in seen: seen.add(k); res.append(a.lower())
    return res

# ---------- 5) assemble ----------
LOANS = {'crossover','pullover','kettlebell','smith','swing','clean','stiff','leg','press','hack','goblet','pistol','sissy','scott','arnold','face','pull','landmine','pallof',
 'thruster','step','core','burpee','bosu','jm','pendlay','zottman','drag','spider','v','w','t','y','ez','x','medicine','ball','air','bike','muscle','up','power','mountain','climber',
 'pike','drop','plank','jack','jacks','box','farmer','superman','bear','crawl','triceps','biceps','lateral','vertical','horizontal','circular','flexor','sumo','posterior',
 'planche','total','normal','central','frontal','hip','thrust','deadlift','jerk','snatch','zercher','jefferson','bradford','rocky','gironda','cuban','iron','cross','judo','hammer',
 'skull','crusher','sit','squat','push','lunge','row','curl','fly','pulldown','pushdown','dip','dips','shrug','bulgarian','romanian','good','morning','windmill','renegade','otis','kipping',
 'handstand','muscle-up','tire','yoke','atlas','sled','prowler','high','pull','ups','band','strap','yoga','pose','butterfly','inchworm','scorpion','spiderman','superman','bird','dog','hollow'}
PTOK = {'triceps','biceps','lateral','vertical','horizontal','circular','flexor','sumo','posterior','total','normal','central','frontal','core','step','press','crossover','pullover',
 'stiff','hack','smith','swing','clean','kettlebell','arnold','scott','goblet','pistol','sissy','jm','pendlay','zottman','landmine','pallof','thruster','burpee','bosu','planche','zercher','ez'}
def eng_left(en, ptn):
    enw = set(re.findall(r'[a-z]+', en.lower()))
    return [w for w in re.findall(r'[a-z]+', strip_acc(ptn.lower())) if w in enw and w not in PTOK and len(w) > 2 and w not in {'com','sem','para','que'}]
TERMS = [(r'\bscott\b', r'preacher|scott'), (r'\bmartelo\b', r'hammer'), (r'remada alta', r'upright|high row'), (r'\barranco\b', r'snatch'),
         (r'\barremesso\b', r'jerk|throw|toss|slam|push press|chest pass|put'), (r'\bcrucifixo\b', r'fly|flye|crucifix|butterfly|pec deck'), (r'\bsupino\b', r'press'),
         (r'\bstiff\b', r'stiff|straight|romanian|rdl'), (r'\bterra\b', r'deadlift|pull'), (r'\bcadeira\b', r'chair|seated|machine|lever|extension|curl'), (r'\binvertida\b', r'reverse|invert|revers')]
def ptbr_ok(en, ptn):
    e = en.lower(); p = strip_acc(ptn.lower())
    words = [w for w in re.findall(r'[a-z]{4,}', p) if w not in {'com','para','sem'}]
    if len(words) != len(set(words)): return False      # palavra repetida ("tríceps … tríceps")
    return all(not re.search(strip_acc(a), p) or re.search(z, e) for a, z in TERMS)
def fix_oly(en, ptn):
    e = en.lower()
    if 'snatch' not in e:
        ptn = re.sub(r'\barranco\b', 'clean' if 'clean' in e else ('arremesso' if 'jerk' in e else 'arranco'), ptn, flags=re.I)
    if not re.search(r'jerk|throw|toss|slam|push press|chest pass|put', e) and 'clean' in e:
        ptn = re.sub(r'\barremesso\b', 'clean', ptn, flags=re.I)
    if 'clean and jerk' in e: ptn = re.sub(r'clean e (clean|arranco)', 'clean e arremesso', ptn, flags=re.I)
    ptn = re.sub(r'\bclean (de )?clean\b', 'clean', ptn, flags=re.I)
    if 'high pull' in e: ptn = re.sub(r'puxada alta', 'high pull', ptn, flags=re.I)
    return ptn[:1].upper() + ptn[1:]
def polish(ptn):
    for a, z in [(r'elástico reversa', 'elástico reverso'), (r'elástico invertida', 'elástico invertido'), (r'elástico assistida', 'elástico assistido'),
                 (r'deltóides', 'deltoides'), (r'plyométric', 'pliométric'), (r'isquiostibia\w*', 'posterior de coxa'), (r'pegada média', 'pegada média'),
                 (r'\bgroiners\b', 'groiners (alongamento de virilha)')]:
        ptn = re.sub(a, z, ptn, flags=re.I)
    ptn = re.sub(r'\b(na polia|com halteres|com barra|com elástico|na máquina|no Smith|com kettlebell)( \1)+\b', r'\1', ptn)
    ptn = re.sub(r'com faixa com elástico', 'com elástico', ptn).replace('joelhos flexionado)', 'joelhos flexionados)')
    for suf in ['com barra','com halteres','na polia','com elástico','na máquina']:
        if ptn.count(suf) > 1: ptn = ptn.replace(f' ({suf})', '')
    m = re.match(r'(Tríceps)(.*?) tríceps\b(.*)', ptn)
    if m: ptn = m.group(1) + m.group(2) + m.group(3)
    return re.sub(r'\s+', ' ', ptn).strip()
OVERRIDE_PT.update({'Floor fly (with barbell)':'Crucifixo no chão com barra', 'Triceps press':'Tríceps press (peso corporal)','Barbell lying triceps extension skull crusher':'Tríceps testa com barra', 'Donkey calf raise':'Elevação de panturrilha burrinho',
  'Handstand Push-Ups':'Flexão em parada de mão', 'Rack Pulls':'Rack pull com barra', 'Lunge Sprint':'Afundo com sprint','Crucifix':'Crucifix (sustentação com pesos)', 'Kettlebell sumo high pull':'High pull sumô com kettlebell'})

base_by_id = {x['id']: x for x in cx}
fe_by_cur = {x['id']: f for f, x in matched}
out = []; ptbr_used = 0
for x in cx:
    en = x['n'][0]; pt_old = x['n'][1]; f = fe_by_cur.get(x['id'])
    ptb = fix_oly(en, with_equip(pt_fix(pt[f['id']]['name']), x['q'])) if f and f['id'] in pt else None
    if ptb and not ptbr_ok(en, ptb): ptb = None
    rule = T.to_pt(en, x['q'] if x['q'] in T.EQUIP else 'body weight', '')
    old_bad = eng_left(en, pt_old)
    if not old_bad: pt_new = pt_old
    elif ptb and not eng_left(en, ptb): pt_new = ptb; ptbr_used += 1
    elif not eng_left(en, rule) and ptbr_ok(en, rule): pt_new = rule
    else: pt_new = pt_old
    pt_new = polish(fix_oly(en, OVERRIDE_PT.get(en, pt_new)))
    extra = ([pt_old] if not old_bad else []) + ([f['name']] if f else []) + ([ptb] if ptb and en not in OVERRIDE_PT else [])
    a = aliases_for(en + ' ' + (f['name'] if f else ''), extra, exclude=[en, pt_new], stretch=bool(f and f['category'] == 'stretching'), prim=x['p'] + x['s'][:0])
    e = {'id':x['id'], 'n':[en, pt_new], 'p':x['p'], 's':x['s'], 'q':x['q']}
    if a: e['a'] = a
    if re.search(r'stretch', en, re.I) or (f and f['category'] == 'stretching'): e['c'] = 'stretch'
    out.append(e)
for f, q, p, s in new:
    en = f['name'].strip()
    ptn = fix_oly(en, with_equip(pt_fix(pt[f['id']]['name']), q)) if f['id'] in pt else None
    if ptn and ptbr_ok(en, ptn): ptbr_used += 1
    else: ptn = T.to_pt(en, q if q in T.EQUIP else 'body weight', '')
    ptn = polish(OVERRIDE_PT.get(en, ptn))
    src_alias = [pt[f['id']]['name']] if f['id'] in pt and en not in OVERRIDE_PT and ptbr_ok(en, pt[f['id']]['name']) else []
    a = aliases_for(en, src_alias, exclude=[en, ptn], stretch=f['category'] == 'stretching', prim=p)
    e = {'id':'fe_' + re.sub(r'[^A-Za-z0-9]+', '_', f['id']).strip('_').lower(), 'n':[en, ptn], 'p':p, 's':s, 'q':q}
    if a: e['a'] = a
    if f['category'] == 'stretching': e['c'] = 'stretch'
    elif f['category'] == 'plyometrics': e['c'] = 'plyo'
    out.append(e)
for e in out:
    if re.search(r'exercise ball|stability ball|swiss ball|physioball', e['n'][0], re.I) and 'bola' not in e['n'][1].lower(): e['n'][1] += ' na bola suíça'
    e['n'][1] = e['n'][1].replace('na bola suíça (na bola suíça)', 'na bola suíça')
# fe_ entries whose PT name collides with an existing entry (same equipment family) are near-duplicates: merge as aliases
by_pt = {}
for e in out:
    if not e['id'].startswith('fe_'): by_pt.setdefault((strip_acc(e['n'][1].lower()), eqfam(e['q'])), e)
merged = 0; keep = []
for e in out:
    if e['id'].startswith('fe_'):
        tgt = by_pt.get((strip_acc(e['n'][1].lower()), eqfam(e['q'])))
        if tgt and (('c' in tgt) == ('c' in e)):
            tgt['a'] = list(dict.fromkeys(tgt.get('a', []) + [e['n'][0].lower()] + e.get('a', []))); merged += 1; continue
    keep.append(e)
out = keep; report['merged_by_pt_name'] = merged
# exact duplicates inside the base dataset: keep the first visible, hide the rest (ids stay valid for old data)
seen = set()
for e in out:
    k = (' '.join(sorted(norm(re.sub(r'\s*\(\d\)$', '', e['n'][0])))), e['q'])
    if k in seen: e['h'] = 1
    else: seen.add(k)
# PT names still colliding (distinct EN): the canonical (shortest EN) keeps the plain name, others get the EN hint
groups = {}
for e in out:
    if not e.get('h'): groups.setdefault((e['n'][1].lower(), e['q']), []).append(e)
for g in groups.values():
    if len(g) > 1:
        EQWORD = {'barbell':'barbell','dumbbell':'dumbbell','cable':'cable','leverage machine':'lever','smith machine':'smith','band':'band','kettlebell':'kettlebell'}
        g.sort(key=lambda e: (0 if EQWORD.get(e['q'], '#') in e['n'][0].lower() else 1, len(e['n'][0]), e['id']))
        for e in g[1:]:
            if e['id'] in base_by_id: e['h'] = 1; e['n'][1] = base_by_id[e['id']]['n'][1]
            else: e['n'][1] += f" ({e['n'][0].lower()})"
for e in out:
    if e.get('a'): e['a'] = [a for a in e['a'] if strip_acc(a) != strip_acc(e['n'][1].lower()) and strip_acc(a) != strip_acc(e['n'][0].lower())] or None
    if not e.get('a'): e.pop('a', None)
STAPLES = set('barbell bench press|dumbbell bench press|barbell incline bench press|dumbbell incline bench press|barbell decline bench press|lever chest press|lever seated fly|dumbbell fly|dumbbell incline fly|cable cross-over variation|cable middle fly|push-up|chest dip|cable pulldown|pull-up|chin-up|cable seated row|barbell bent over row|dumbbell one arm bent-over row|lever t bar row|t-bar row with handle|barbell deadlift|barbell romanian deadlift|dumbbell romanian deadlift|barbell full squat|barbell squat|barbell front squat|lever leg extension|lever seated leg curl|lever lying leg curl|sled 45° leg press|sled hack squat|lever seated hip abduction|lever seated hip adduction|barbell hip thrust|barbell glute bridge|dumbbell lunge|barbell lunge|lever standing calf raise|lever seated calf raise|barbell seated overhead press|dumbbell seated shoulder press|dumbbell shoulder press|dumbbell lateral raise|cable lateral raise|dumbbell front raise|dumbbell rear fly|lever seated reverse fly|cable rear delt row (with rope)|barbell upright row|face pull|barbell shrug|dumbbell shrug|cable pushdown|cable triceps pushdown (v-bar)|cable pushdown (with rope attachment)|barbell lying triceps extension skull crusher|ez-bar skullcrusher|dumbbell seated triceps extension|cable overhead triceps extension (rope attachment)|dumbbell kickback|bench dip (knees bent)|barbell curl|ez barbell curl|dumbbell biceps curl|dumbbell alternate biceps curl|dumbbell hammer curl|barbell preacher curl|dumbbell concentration curl|cable curl|hanging leg raise|plank|russian twist|cable kneeling crunch|hyperextension|barbell good morning|kettlebell swing|dumbbell goblet squat|smith squat|smith bench press|farmer\'s walk'.split('|'))
for e in out:
    if e['n'][0].lower() in STAPLES and not e.get('h'): e['r'] = 1
report['staples'] = sum(1 for e in out if e.get('r'))
ids = Counter(e['id'] for e in out); assert max(ids.values()) == 1, [k for k, v in ids.items() if v > 1]
assert all(x['id'] in ids for x in cx)
assert all(e['n'][0] == base_by_id[e['id']]['n'][0] for e in out if e['id'] in base_by_id)
equipment = {k: v[:2] for k, v in T.EQUIP.items()}
equipment.update({'plate':['Plate','Anilha'], 'chains':['Chains','Correntes'], 'other':['Other','Outro'],
                  'upper body ergometer':['Arm ergometer','Ergômetro de braço'], 'skierg machine':['SkiErg','SkiErg']})
assert all(e['q'] in equipment for e in out)
payload = {
  'source': 'Merged: hasaneyldrm/exercises-dataset (data only, MIT) + yuhonas/free-exercise-db (Unlicense / public domain). '
            'Portuguese names: gugeldev/exercicios-bd-ptbr (CC0) where available, otherwise rule-based. Media not included.',
  'version': '3.1.0', 'equipment': equipment, 'exercises': out }
json.dump(payload, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
changed = [(e['id'], base_by_id[e['id']]['n'][1], e['n'][1]) for e in out if e['id'] in base_by_id and e['n'][1] != base_by_id[e['id']]['n'][1]]
report.update(total=len(out), hidden=sum(1 for e in out if e.get('h')), ptbr_names=ptbr_used, pt_changed=len(changed), with_aliases=sum(1 for e in out if e.get('a')),
              alias_count=sum(len(e.get('a', [])) for e in out), eng_left_remaining=sum(1 for e in out if eng_left(e['n'][0], e['n'][1])))
json.dump({'report':report, 'changed':changed}, open(os.path.join(HERE, 'report.json'),'w'), ensure_ascii=False, indent=1)
print(report)
