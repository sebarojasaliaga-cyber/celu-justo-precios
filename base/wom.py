"""Prueba: precio sin contrato y stock de cada equipo de WOM, con una sola consulta. No guarda ni publica nada."""
import json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
print('robots inicio')
s, t = L.pedir('https://store.wom.cl/page-data/equipos/prepago/page-data.json'); print(s, len(t))
N = json.loads(t)['result']['data']['allContentfulPhone']['nodes']
def g(v):
    c = json.loads(v['context']['context']) if v.get('context') and v['context'].get('context') else {}
    return c, (json.loads(c['graphql_data']) if c.get('graphql_data') else {})
n0 = next(n for n in N if n['name'].startswith('Apple iPhone 17 5G 256'))
def pr(x): return {q['priceType']: q['price']['value'] for q in (x or {}).get('relatedPrice') or [] if q.get('price')}
def esc(d):
    o = d.get('productOfferingPrice') or {}
    return {x.get('salesScenario'): x for x in o} if isinstance(o, list) else o
E1 = Counter()
for n in N:
    vs = [g(v) for v in n['productVariations'] or []]
    for c, d in vs: E1[(type(d.get('productOfferingPrice')).__name__, str(sorted(map(str, esc(d)))))] += 1
    m = L.modelos_de(n['name'].lower().replace(' ', '-'))
    if m: print('P', m[0], '|', n['name'], '|', n['referenceId'], '|', [(pr(esc(d).get('standard')).get('price'), d.get('lastUpdate', '')[:10]) for c, d in vs][:5])
    else: print('NO', n['name'])
print('ESCENARIOS', E1.most_common(8))
s, h = L.pedir('https://store.wom.cl/equipos/XT2621-1/Motorola-Moto-G67-5G-256GB')
js = [u for u in re.findall(r'<script[^>]+src="([^"]+)"', h) if u.startswith('/')]
print('JS', js)
for u in [x for x in js if re.search('app-|commons|smartphones|template', x)][:4]:
    s, t = L.pedir('https://store.wom.cl' + u); print('--', u[:80], s, len(t))
    print('  HOSTS', sorted(set(re.findall(r'https://[a-z0-9.-]+wom\.cl[a-zA-Z0-9/_-]*', t)))[:40])
    last = -9999; k = 0
    for m in re.finditer(r'(?i)stock', t):
        if m.start() - last < 600: continue
        last = m.start(); k += 1; print('  ST', t[max(0, last - 180):last + 220].replace('\n', ' '))
        if k == 14: break
