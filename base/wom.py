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
print('NODO', {k: (v if not isinstance(v, (list, dict)) else type(v).__name__) for k, v in n0.items()})
v0 = n0['productVariations'][0]; print('VAR', {k: (v if not isinstance(v, (list, dict)) else type(v).__name__) for k, v in v0.items()})
c, d = g(v0); print('CTX', {k: v for k, v in c.items() if k != 'graphql_data'}); print('GQL', {k: v for k, v in d.items() if k != 'productOfferingPrice'})
print('PRECIOS', json.dumps(d.get('productOfferingPrice'))[:6000])
E1, K = Counter(), Counter()
for n in N:
    for v in n['productVariations'] or []:
        c, d = g(v); E1[str(sorted((d.get('productOfferingPrice') or {}).keys()))] += 1
        for k in d: K[k] += 1
print('ESCENARIOS', E1); print('CAMPOS', K)
def pr(x): return {q['priceType']: q['price']['value'] for q in (x or {}).get('relatedPrice') or [] if q.get('price')}
for n in N:
    if not L.modelos_de(n['name'].lower().replace(' ', '-')): continue
    for v in (n['productVariations'] or [])[:1]:
        c, d = g(v); o = d.get('productOfferingPrice') or {}
        print('P', n['name'], '|', c.get('price'), '|', {k: pr(x) for k, x in o.items() if k not in ('renew', 'portIn')}, '|', {k: d[k] for k in d if re.search('(?i)stock|avail|status|life|quant', k)})
