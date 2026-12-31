"""Prueba: dónde están precio, capacidad y stock en una página de iPhone de MacOnline. No guarda ni publica nada."""
import os, re, sys, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
s, h = L.pedir('https://www.maconline.com/products/iphone-17')
t = html.unescape(h)
print('LARGO', s, len(t))
for k in (r'999[.]?990', r'in_stock|inStock|InStock|OutOfStock|purchasable|can_supply|total_on_hand|backorder|availability', r'variant', r'"price"|data-price|display_price', r'256 ?GB', r'ld\+json'):
    ms = list(re.finditer(k, t)); print('\nCLAVE', k, len(ms))
    last = -9999; n = 0
    for m in ms:
        if m.start() - last < 900: continue
        last = m.start(); n += 1
        print('  >>', re.sub(r'\s+', ' ', t[max(0, last-250):last+450]))
        if n == 5: break
