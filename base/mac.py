"""Prueba: versiones, precio y stock de los iPhone de MacOnline. No guarda ni publica nada."""
import os, re, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
V = re.compile(r'"sku":"([^"]+)","in_stock":(true|false),"name":"([^"]+)","raw_price":([\d.]+|null).{0,120}?"back_to_school_santander_price":("[^"]*"|null),"bts_santander":(true|false),"reference_price":"([^"]*)"')
for m in 'iphone-18-pro-max iphone-18-pro iphone-duo iphone-17-pro-max iphone-17-pro iphone-air iphone-17 iphone-17e iphone-16 iphone-16e iphone-15'.split():
    try: s, h = L.pedir(f'https://www.maconline.com/products/{m}')
    except L.Bloqueo as e: print('BLOQUEO', e); break
    ex = {x[0]: x for x in V.findall(h)}
    print('==', m, s, 'versiones', len(ex), 'in_stock en total', len(re.findall(r'"in_stock":', h)))
    for x in ex.values(): print('  ', ' | '.join(x))
    if m == 'iphone-17':
        t = L.texto(html.unescape(h))
        for k in ('999.990', 'ránsito', 'Santander'):
            for q in list(re.finditer(re.escape(k), t))[:4]: print('  TXT', k, '>>', t[max(0,q.start()-150):q.start()+220])
