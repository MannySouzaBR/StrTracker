"""Caminhos e navegador compartilhados pelos testes (rodar de qualquer pasta)."""
import os, shutil
TESTS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS)                       # raiz do app (index.html)
OUT = os.path.join(TESTS, 'out'); os.makedirs(OUT, exist_ok=True)
os.chdir(OUT)                                        # screenshots caem em tests/out (ignorado pelo git)
_chrome = os.environ.get('CHROME', '/usr/bin/google-chrome')
CHROME = {'executable_path': _chrome} if os.path.exists(_chrome) else {}   # senão usa o Chromium do Playwright
def site(name):
    """Cópia do app para servir com http.server (sem tests/tools/.git)."""
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns('.git', 'tests', 'tools', 'node_modules', '*.md'))
    return d
