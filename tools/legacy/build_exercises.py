#!/usr/bin/env python3
"""Gera strtracker/data/exercises.json a partir de hasaneyldrm/exercises-dataset (dados MIT).
Só usa DADOS (nome, alvo, músculos, equipamento). As imagens/GIFs são © Gym visual e NÃO são usados.
Nomes em português: tradução por regras (glossário de academia + reordenação movimento → modificadores → equipamento).
Uso: python3 build_exercises.py <caminho/exercises.json> <saída.json>
"""
import json, re, sys

SRC, OUT = sys.argv[1], sys.argv[2]

# ---------- músculos do dataset → regiões do mapa ----------
TARGET = {
    'abs':'abs', 'pectorals':'chest', 'biceps':'biceps', 'glutes':'glutes', 'delts':'shoulders',
    'triceps':'triceps', 'upper back':'back', 'lats':'back', 'calves':'calves', 'quads':'quads',
    'forearms':'forearms', 'hamstrings':'hamstrings', 'spine':'lower_back', 'traps':'traps',
    'adductors':'adductors', 'serratus anterior':'chest', 'abductors':'glutes', 'levator scapulae':'traps',
}
SECOND = {
    'shoulders':'shoulders','deltoids':'shoulders','rotator cuff':'shoulders',
    'forearms':'forearms','wrist flexors':'forearms','wrist extensors':'forearms','wrists':'forearms','hands':'forearms',
    'biceps':'biceps','triceps':'triceps','hamstrings':'hamstrings','quadriceps':'quads','glutes':'glutes',
    'obliques':'obliques','chest':'chest','trapezius':'traps','traps':'traps',
    'calves':'calves','soleus':'calves','ankles':'calves','ankle stabilizers':'calves',
    'core':'abs','abdominals':'abs','lower back':'lower_back',
    'rhomboids':'back','upper back':'back','latissimus dorsi':'back','lats':'back',
    # 'hip flexors' e 'groin' não têm região no mapa: ignorados
}
EQUIP = {  # chave do dataset → [en, pt, sufixo pt no nome]
    'body weight':['Body weight','Peso corporal',''], 'dumbbell':['Dumbbell','Halteres','com halteres'],
    'cable':['Cable','Polia','na polia'], 'barbell':['Barbell','Barra','com barra'],
    'leverage machine':['Machine','Máquina','na máquina'], 'band':['Band','Elástico','com elástico'],
    'smith machine':['Smith machine','Smith','no smith'], 'kettlebell':['Kettlebell','Kettlebell','com kettlebell'],
    'weighted':['Weighted','Com peso','com peso'], 'stability ball':['Stability ball','Bola suíça','na bola suíça'],
    'ez barbell':['EZ bar','Barra W','com barra W'], 'assisted':['Assisted','Assistido','assistido'],
    'sled machine':['Sled machine','Máquina sled','na máquina'], 'medicine ball':['Medicine ball','Medicine ball','com medicine ball'],
    'rope':['Rope','Corda','com corda'], 'roller':['Roller','Rolo','com rolo'],
    'resistance band':['Resistance band','Elástico','com elástico'], 'bosu ball':['Bosu ball','Bosu','no bosu'],
    'olympic barbell':['Olympic barbell','Barra olímpica','com barra olímpica'], 'wheel roller':['Ab wheel','Roda abdominal','com roda abdominal'],
    'hammer':['Hammer','Marreta','com marreta'], 'tire':['Tire','Pneu','com pneu'], 'trap bar':['Trap bar','Barra hexagonal','com barra hexagonal'],
}

# ---------- tradução de nomes ----------
# Prefixos/menções de equipamento removidos do nome (o equipamento vira sufixo pelo campo do dataset)
EQUIP_WORDS = ['olympic barbell','ez barbell','ez-bar','ez bar','sz-bar','trap bar','medicine ball','stability ball','exercise ball',
    'bosu ball','resistance band','smith machine','leverage machine','sled machine','wheel roller','kettlebell','dumbbells','dumbbell','barbell',
    'cable','lever','smith','band','weighted','sled','assisted','body weight','bodyweight','roller']

# movimento principal: (padrão EN, pt, gênero) — ordem importa (mais específico primeiro)
HEAD = [
    (r'lat pulldown','puxada frontal','f'), (r'straight arm pulldown','pulldown com braços estendidos','m'), (r'pulldown','puxada','f'),
    (r'close-grip bench press|close grip bench press','supino fechado','m'), (r'bench press|chest press','supino','m'), (r'floor press','supino no chão','m'),
    (r'military press','desenvolvimento militar','m'), (r'arnold press','desenvolvimento Arnold','m'),
    (r'shoulder press|overhead press','desenvolvimento','m'), (r'leg press','leg press','m'), (r'french press','tríceps francês','m'),
    (r'jm press','JM press','m'), (r'push press','push press','m'),
    (r'hip thrust','elevação pélvica','f'), (r'glute bridge|hip bridge','ponte de glúteos','f'), (r'bridge','ponte','f'),
    (r'calf raises?','elevação de panturrilha','f'), (r'lateral raises?','elevação lateral','f'), (r'front raises?','elevação frontal','f'),
    (r'leg raises?','elevação de pernas','f'), (r'knee raises?','elevação de joelhos','f'), (r'y-raise','elevação em Y','f'), (r't-raise','elevação em T','f'),
    (r'raises?','elevação','f'),
    (r'leg extension','cadeira extensora','f'), (r'triceps? extension','extensão de tríceps','f'), (r'back extension','extensão lombar','f'),
    (r'hyperextension|hyper extension','hiperextensão','f'), (r'extension','extensão','f'),
    (r'leg curl','flexão de pernas','f'), (r'wrist curls?','rosca de punho','f'), (r'hammer curls?','rosca martelo','f'),
    (r'preacher curls?|scott curl|peacher curl','rosca Scott','f'), (r'concentration curls?','rosca concentrada','f'),
    (r'drag curl','rosca drag','f'), (r'zottman curl','rosca Zottman','f'), (r'spider curl','rosca spider','f'),
    (r'biceps? curls?','rosca bíceps','f'), (r'curl-up','abdominal curto','m'), (r'curls?','rosca','f'),
    (r'upright row','remada alta','f'), (r't-bar row','remada cavalinho','f'), (r'pendlay row','remada Pendlay','f'), (r'rows?','remada','f'),
    (r'rear delt fly|rear fly|reverse fly|rear delt raise','crucifixo invertido','m'), (r'flyes|flye|fly','crucifixo','m'),
    (r'cross-?over|cross over|crossovers','crossover','m'), (r'pullover','pullover','m'),
    (r'chin-ups?|chin ups?','barra fixa supinada','f'), (r'pull-ups?|pull ups?','barra fixa','f'),
    (r'push-ups?|push ups?','flexão de braço','f'), (r'pushdown|push down','tríceps pulley','m'),
    (r'glute kickback|donkey kick(back)?s?','coice de glúteo','m'), (r'kickbacks?','tríceps coice','m'),
    (r'skull ?crusher','tríceps testa','m'), (r'dips?','mergulho','m'),
    (r'russian twists?','rotação russa','f'), (r'v-up','abdominal V','m'), (r'crunch','abdominal','m'), (r'sit-ups?|sit ups?','abdominal completo','m'),
    (r'twists?','rotação de tronco','f'),
    (r'goblet squat','agachamento goblet','m'), (r'sumo squat','agachamento sumô','m'), (r'hack squat','agachamento hack','m'),
    (r'front squat','agachamento frontal','m'), (r'split squat','agachamento búlgaro','m'), (r'pistol squat','agachamento pistol','m'),
    (r'sissy squat','agachamento sissy','m'), (r'squats?','agachamento','m'),
    (r'lunges?','avanço','m'),
    (r'romanian deadlift','levantamento terra romeno','m'), (r'stiff[- ]leg(ged)? deadlift|straight leg deadlift|stiff','stiff','m'),
    (r'sumo deadlift','levantamento terra sumô','m'), (r'deadlift','levantamento terra','m'),
    (r'good morning','bom-dia','m'), (r'shrugs?','encolhimento','m'), (r'stretch','alongamento','m'),
    (r'plank','prancha','f'), (r'step-ups?|step ups?','subida no banco','f'), (r'rollerout|rollout','rolamento abdominal','m'),
    (r'power clean|hang clean|clean and jerk|clean','clean','m'), (r'snatch','arranco','m'), (r'jerk','arremesso','m'),
    (r'thruster','thruster','m'), (r'swing','swing','m'), (r'carry','carregamento','m'),
    (r'adduction','adução','f'), (r'abduction','abdução','f'), (r'rotation','rotação','f'),
    (r'face pull','face pull','m'), (r'pallof press','pallof press','m'), (r'landmine press','landmine press','m'),
    (r'presses|press','press','m'), (r'pull','puxada','f'), (r'jumps?','salto','m'), (r'walk','caminhada','f'),
    (r'windmill','moinho','m'), (r'planche','planche','f'), (r'handstand','parada de mão','f'), (r'hang','suspensão','f'),
]
# modificadores: (padrão EN, (masculino, feminino))
MODS = [
    (r'close-grip|close grip|narrow grip|narrow-grip',('pegada fechada',)*2), (r'wide-grip|wide grip',('pegada aberta',)*2),
    (r'reverse-grip|reverse grip|underhand grip|underhand|supinated grip|palms? up',('pegada supinada',)*2),
    (r'neutral grip|palms? in|palm-in',('pegada neutra',)*2), (r'pronated grip|overhand grip|palms? down',('pegada pronada',)*2),
    (r'two arms?|two-arm|both arms?',('com os dois braços',)*2), (r'over ?head',('acima da cabeça',)*2), (r'off (the )?ground',('fora do chão',)*2),
    (r'one arm|one-arm|single arm|single-arm',('unilateral',)*2), (r'one leg|one-leg|single leg|single-leg',('unilateral',)*2),
    (r'behind (the )?head',('atrás da cabeça',)*2), (r'behind (the )?neck',('atrás da nuca',)*2),
    (r'bent[- ]over|bent',('curvado','curvada')), (r'seated|sitted|sitting',('sentado','sentada')), (r'standing',('em pé',)*2),
    (r'incline',('inclinado','inclinada')), (r'decline',('declinado','declinada')), (r'lying',('deitado','deitada')),
    (r'prone',('de bruços',)*2), (r'supine',('de costas',)*2), (r'kneeling',('ajoelhado','ajoelhada')),
    (r'alternate|alternating',('alternado','alternada')), (r'reverse|revers|inverse|inverted',('invertido','invertida')),
    (r'overhead',('acima da cabeça',)*2), (r'lateral|side',('lateral',)*2), (r'front',('frontal',)*2), (r'rear',('posterior',)*2),
    (r'neutral',('neutro','neutra')), (r'concentration',('concentrado','concentrada')), (r'dynamic',('dinâmico','dinâmica')),
    (r'wide',('aberto','aberta')), (r'narrow|close',('fechado','fechada')), (r'hammer',('martelo',)*2),
    (r'high',('alto','alta')), (r'low',('baixo','baixa')), (r'full',('completo','completa')), (r'half',('meio',)*2),
    (r'isometric',('isométrico','isométrica')), (r'hanging',('suspenso','suspensa')), (r'twisting|twisted',('com rotação',)*2),
    (r'weighted',('com peso',)*2), (r'assisted',('assistido','assistida')), (r'jump',('com salto',)*2), (r'sumo',('sumô',)*2),
    (r'parallel',('paralelo','paralela')), (r'straight',('reto','reta')), (r'vertical',('vertical',)*2), (r'horizontal',('horizontal',)*2),
    (r'double',('duplo','dupla')), (r'deep',('profundo','profunda')), (r'explosive|plyo',('explosivo','explosiva')),
    (r'static',('estático','estática')), (r'elevated',('elevado','elevada')), (r'suspended',('suspenso','suspensa')),
]
WORDS = {  # palavras soltas
    'on':'no','with':'com','to':'até','and':'e','of':'de','in':'em','from':'de','between':'entre','against':'contra','across':'cruzado',
    'the':'','a':'','up':'','down':'','over':'','under':'sob','through':'por baixo','around':'em volta',
    'bench':'no banco','floor':'no chão','wall':'na parede','wheel':'','crawl':'rastejando','finger':'dedos','fingers':'dedos','round':'circular','groin':'virilha','chair':'cadeira','box':'caixa','towel':'toalha','ball':'bola','bar':'barra','bars':'barras',
    'rope':'corda','v-bar':'barra V','attachment':'','machine':'máquina','step':'step','stool':'banquinho','platform':'plataforma',
    'arm':'braço','arms':'braços','leg':'perna','legs':'pernas','hip':'quadril','hips':'quadril','knee':'joelho','knees':'joelhos',
    'hand':'mão','hands':'mãos','toe':'ponta do pé','toes':'pontas dos pés','heel':'calcanhar','elbow':'cotovelo','head':'cabeça','neck':'pescoço',
    'chest':'peito','back':'costas','shoulder':'ombro','shoulders':'ombros','wrist':'punho','wrists':'punhos','calf':'panturrilha','calves':'panturrilhas',
    'triceps':'tríceps','tricep':'tríceps','biceps':'bíceps','bicep':'bíceps','glute':'glúteo','glutes':'glúteos','hamstring':'posterior','hamstrings':'posteriores',
    'quads':'quadríceps','abs':'abdômen','oblique':'oblíquo','obliques':'oblíquos','core':'core','lats':'dorsais','lat':'dorsal','delt':'deltoide','delts':'deltoides',
    'grip':'pegada','palm':'palma','palms':'palmas','body':'corpo','muscle':'muscle','exercise':'','pov':'vista','male':'masculino','female':'feminino',
    'variation':'variação','position':'posição','hold':'isometria','touch':'toque','tap':'toque','circles':'círculos','circle':'círculo',
    'two':'dois','three':'três','one':'um','single':'único','both':'ambos','inner':'interno','outer':'externo','internal':'interna','external':'externa',
    'upper':'superior','lower':'inferior','middle':'médio','forward':'à frente','backward':'para trás','side-to-side':'lado a lado',
    'motion':'movimento','range':'amplitude','pose':'pose','support':'apoio','tilt':'inclinação','pelvic':'pélvica','frog':'sapo','spider':'aranha',
    'mountain':'mountain','climber':'climber','clap':'com palmas','diamond':'diamante','archer':'arqueiro','pike':'pike','tuck':'grupado',
    'kick':'chute','kicks':'chutes','march':'marcha','reach':'alcance','drop':'drop','power':'power','speed':'velocidade','self':'auto',
}

def tx_paren(s):
    s = s.strip()
    for a, b in [('on stability ball','na bola suíça'),('on exercise ball','na bola suíça'),('stability ball','bola suíça'),('back pov','vista de trás'),('side pov','vista lateral'),('front pov','vista frontal')]: s = s.replace(a, b)
    out = []
    for w in re.findall(r"[\w\-/']+", s):
        out.append({'male':'masculino','female':'feminino','pov':'vista','back':'de trás','side':'lateral','front':'frontal'}.get(w, WORDS.get(w, w)))
    return '(' + ' '.join(x for x in out if x) + ')' if out else ''

def to_pt(name, equip, target):
    s = name.lower().strip()
    s = s.replace('в°', '°').replace(' degrees', '°').replace('one leg press', 'single-leg leg press')
    s = re.sub(r'\bv\.? ?(\d)\b', r'v\1', s).replace('figure 8', 'em oito')
    parens = re.findall(r'\(([^)]*)\)', s); s = re.sub(r'\([^)]*\)', ' ', s)
    s = re.sub(r'\b(on|with|using|over)\s+(an?\s+)?(stability|exercise|swiss|bosu)\s+ball\b', ' ', s)
    for w in EQUIP_WORDS: s = re.sub(r'(?<![\w-])' + re.escape(w) + r'(?![\w-])', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    head = None; gender = 'm'
    for pat, pt, g in HEAD:
        m = re.search(r'(?<![\w-])(' + pat + r')(?![\w-])', s)
        if m:
            head, gender = pt, g
            if pt == 'press':   # press genérico: decide pelo músculo alvo
                head, gender = {'delts':('desenvolvimento','m'),'pectorals':('supino','m'),'triceps':('tríceps','m')}.get(target, ('press','m'))
            s = (s[:m.start()] + ' ' + s[m.end():]).strip(); break
    mods = []
    def take(pat, rep):
        nonlocal s
        m = re.search(r'(?<![\w-])(' + pat + r')(?![\w-])', s)
        if m:
            mods.append((m.start(), rep)); s = s[:m.start()] + ' ' * (m.end()-m.start()) + s[m.end():]
            return True
        return False
    for pat, (mm, ff) in MODS:
        while take(pat, mm if gender == 'm' else ff): pass
    rest = []
    for m in re.finditer(r"[a-z0-9\-/']+", s):
        w = m.group(0); tr = WORDS.get(w, w)
        if tr: rest.append((m.start(), tr))
    tail = [w for _, w in sorted(mods + rest)]
    # limpa preposições soltas no fim
    while tail and tail[-1] in ('no','com','até','e','de','em'): tail.pop()
    while tail and tail[0] in ('e','de'): tail.pop(0)
    parts = ([head] if head else []) + tail
    suf = EQUIP.get(equip, [None, None, ''])[2]
    if suf and not any(suf.split(' ',1)[-1] in p for p in parts): parts.append(suf)
    out = ' '.join(parts + [tx_paren(p) for p in parens if tx_paren(p)])
    out = re.sub(r'\s+', ' ', out).strip()
    out = re.sub(r'\bno (banco|chão)\b', lambda m: 'no ' + m.group(1), out)
    for a, b in [('no parede','na parede'),('no cadeira','na cadeira'),('no caixa','na caixa'),('no barra','na barra'),('no bola','na bola'),
                 ('no máquina','na máquina'),('no no ','no '),('na na ','na '),('no na ','na '),('(no joelhos)','(nos joelhos)'),('no joelhos','nos joelhos'),('no mãos','nas mãos'),('no quadril','no quadril'),('no toalha','na toalha'),('no ponta','na ponta'),('no corda','na corda'),('com com','com')]:
        out = re.sub(r'(?<![\w(])' + re.escape(a), b, out) if not a.startswith('(') else out.replace(a, b)
    out = re.sub(r'\b(no|na) (no|na) ', r'\2 ', out)
    if not out: out = name
    return out[0].upper() + out[1:]

def en_title(n):
    n = n.strip().replace('в°', '°'); return n[0].upper() + n[1:]

data = json.load(open(SRC, encoding='utf-8'))
out = []
for x in data:
    if x['category'] in ('cardio', 'neck'): continue      # cardio vira registro próprio; pescoço não tem região
    prim = TARGET.get(x['target'])
    if not prim: continue
    sec = []
    for m in (x.get('secondary_muscles') or []) + [x.get('muscle_group') or '']:
        r = SECOND.get(m.strip().lower())
        if r and r != prim and r not in sec: sec.append(r)
    out.append({'id':'db_' + x['id'], 'n':[en_title(x['name']), to_pt(x['name'], x['equipment'], x['target'])],
                'p':[prim], 's':sec, 'q':x['equipment']})
payload = {
    'source':'hasaneyldrm/exercises-dataset (data only, MIT License, © 2026 Hasan Emir Yıldırım). Portuguese names machine-translated by rules. Media not included.',
    'equipment':{k:v[:2] for k,v in EQUIP.items()},
    'exercises':out,
}
json.dump(payload, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',',':'))
print(len(out), 'exercises →', OUT)
