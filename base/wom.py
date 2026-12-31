"""Prueba: datos que carga la página de WOM (página de prepago y dos fichas). No guarda ni publica nada."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
B = 'https://store.wom.cl'
print('robots inicio')
def forma(x, p='', n=0, out=None):
    out = {} if out is None else out
    if isinstance(x, dict):
        for k, v in x.items(): forma(v, p + '.' + k, n + 1, out)
    elif isinstance(x, list):
        out[p + '[]'] = max(out.get(p + '[]', 0), len(x)) if isinstance(out.get(p + '[]', 0), int) else len(x)
        for v in x[:400]: forma(v, p + '[]', n + 1, out)
    else:
        out.setdefault(p, str(x)[:70])
    return out
for r in ('/equipos/prepago', '/equipos/A3520/Apple-iPhone-17-5G-256GB', '/equipos/XT2621-1/Motorola-Moto-G67-5G-256GB'):
    s, t = L.pedir(f'{B}/page-data{r}/page-data.json'); print('==', r, s, len(t))
    if s != 200: continue
    f = forma(json.loads(t))
    for k, v in f.items():
        if re.search(r'(?i)pric|stock|avail|modal|prepa|offer|sku|discount|name$|\[\]$|visible|status|slug|url|amount', k): print('  ', k, '=', v)
    if 'A3520' in r:
        for m in list(re.finditer(r'(?i)price', t))[:40:4]: print('   >>', t[max(0, m.start()-250):m.start()+250])
