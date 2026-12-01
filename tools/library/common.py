import json, re, os, unicodedata
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=os.path.join(HERE,'sources')          # ./fetch_sources.sh clona as fontes aqui
cur=json.load(open(os.path.join(HERE,'base_exercises_v30.json')))
fe=json.load(open(f'{SRC}/fedb/dist/exercises.json'))
pt={x['id']:x for x in json.load(open(f'{SRC}/ptbr/exercises/exercises-ptbr-full-translation.json'))}
MUS={'quadriceps':'quads','shoulders':'shoulders','abdominals':'abs','chest':'chest','hamstrings':'hamstrings','triceps':'triceps','biceps':'biceps',
 'lats':'back','middle back':'back','calves':'calves','lower back':'lower_back','forearms':'forearms','glutes':'glutes','traps':'traps','adductors':'adductors','abductors':'glutes'}
def feq(x):
    n=x['name'].lower(); e=x['equipment']
    if 'smith' in n: return 'smith machine'
    if 'sled' in n or 'prowler' in n: return 'sled machine'
    if 'trap bar' in n: return 'trap bar'
    if 'band' in n and e in (None,'other','bands'): return 'band'
    return {'barbell':'barbell','dumbbell':'dumbbell','body only':'body weight','cable':'cable','machine':'leverage machine','kettlebells':'kettlebell',
      'bands':'band','medicine ball':'medicine ball','exercise ball':'stability ball','foam roll':'roller','e-z curl bar':'ez barbell'}.get(e, 'other' if e=='other' else 'body weight')
def strip_acc(s): return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')
SYN=[(r'dumbbells?|db','dumbbell'),(r'barbells?|bb','barbell'),(r'curls','curl'),(r'raises','raise'),(r'rows','row'),(r'presses','press'),(r'squats','squat'),
 (r'lunges','lunge'),(r'flyes|flys|flye','fly'),(r'pull ups?|pullups?','pull-up'),(r'chin ups?|chinups?','chin-up'),(r'push ups?|pushups?','push-up'),
 (r'sit ups?|situps?','sit-up'),(r'tricep','triceps'),(r'bicep','biceps'),(r'lever|machine|leverage','machine'),(r'ez[- ]?bar|e-z curl bar|ez barbell|ez curl bar','ezbar'),
 (r'kettlebells','kettlebell'),(r'dips','dip'),(r'shrugs','shrug'),(r'extensions','extension'),(r'crunches','crunch'),(r'deadlifts','deadlift'),(r'one|single','one'),(r'arms','arm'),(r'legs','leg')]
STOP={'the','a','with','on','to','and','of','in','for'}
def norm(s):
    s=strip_acc(s.lower()); s=re.sub(r'[()\[\],./°]',' ',s); s=s.replace('–','-')
    for a,b in SYN: s=re.sub(r'\b(?:'+a+r')\b',b,s)
    s=s.replace('-',' ')
    return [w for w in s.split() if w not in STOP]
EQW={'dumbbell','barbell','cable','machine','smith','ezbar','kettlebell','band','bands','sled','attachment','with','using','body','weight','bodyweight','only','male','female','leverage'}
DROP={'standing','stance','version','exercise','position','flat','variation'}
def key(name):
    for a_,z_ in [(r'thigh abductor','lever hip abduction'),(r'thigh adductor','lever hip adduction'),(r'hyperextensions? \(back extensions?\)','hyperextension'),
                  (r'exercise ball crunch','crunch on stability ball'),(r'weighted crunches','weighted crunch'),(r'one-arm dumbbell row','dumbbell one arm bent over row')]:
        name=re.sub(a_,z_,name,flags=re.I)
    name=re.sub(r'\s*-?\s*medium grip','',name,flags=re.I); name=re.sub(r'\balternating\b','alternate',name,flags=re.I)
    t=[w for w in norm(name) if w not in EQW]
    if 'lateral' in t and 'side' in t: t.remove('side')
    return ' '.join(sorted(set(w for w in t if w not in DROP)))
def eqfam(q): return {'other':'*','olympic barbell':'barbell','resistance band':'band','sled machine':'leverage machine','weighted':'body weight','assisted':'body weight'}.get(q,q)
