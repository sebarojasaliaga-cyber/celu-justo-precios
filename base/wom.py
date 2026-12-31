"""Prueba: lector de WOM completo. No guarda ni publica nada."""
import os, sys, json
os.environ['VER'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
print('robots inicio')
r, f = L.wom()
print('RES', len(r), dict(f))
a = json.load(open(os.path.join(L.D, 'prices.json')))['phones']
for i, o in r.items():
    k = [(x['store'], x['price']) for x in a.get(i, {}).get('offers', [])]
    print('R', i, o['price'], o.get('gb'), o['url'][28:], '| otras', k, 'GANA' if not k or o['price'] < k[0][1] else '', '' if k else 'NUEVO')
