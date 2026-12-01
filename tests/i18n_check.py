import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from _env import *
import re,json,subprocess
s=open(os.path.join(ROOT,'index.html')).read()
block=s[s.index('const STR = {'):s.index('const LANGS')]
keys=re.findall(r"^\s+(\w+):\s*\[",block,re.M)
rows=re.findall(r"^\s+(\w+):\s*\[(.*)\],\s*$",block,re.M)
bad=[k for k,v in rows if len(re.findall(r"'((?:[^'\\]|\\.)*)'",v))!=2]
used=set(re.findall(r"\bt\('(\w+)'",s))|set(re.findall(r'data-i18n(?:-title)?="(\w+)"',s))
print('keys',len(keys),'rows',len(rows),'bad rows',bad)
print('missing keys', sorted(used-set(keys)))
print('unused keys', sorted(set(keys)-used))
