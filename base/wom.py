"""Prueba: ¿la dirección de inventario de store.wom.cl (permitida en robots.txt) dice si hay stock?"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
print('robots inicio')
s, rob = L.pedir('https://store.wom.cl/robots.txt'); regs = L.reglas(rob)
print('permitido /ss/', L.permitido('https://store.wom.cl/ss/001.002.2854', regs))
s, h = L.pedir('https://store.wom.cl/equipos/A3520/Apple-iPhone-17-5G-256GB')
js = [x for x in re.findall(r'<script[^>]+src="([^"]+)"', h) if x.startswith('/')and not x.startswith('//')]
for u in js:
    if re.search('framework|webpack', u): continue
    s, t = L.pedir('https://store.wom.cl' + u)
    for k in (r'\.inventory\b(?!\s*:)', r'store\.wom\.cl/ss', r'isInStock'):
        ms = list(re.finditer(k, t))
        if ms: print('CLAVE', u[:40], k, len(ms))
        last = -9999; n = 0
        for m in ms:
            if m.start() - last < 500: continue
            last = m.start(); n += 1; print('  >>', t[max(0, last - 350):last + 350].replace('\n', ' '))
            if n == 5: break
for u in ('https://store.wom.cl/ss/001.002.2854', 'https://store.wom.cl/ss/A3520'):
    try: s, t = L.pedir(u); print('SS', u, s, len(t), t[:500].replace('\n', ' '))
    except L.Bloqueo as e: print('SS', u, 'BLOQUEO', e); break
