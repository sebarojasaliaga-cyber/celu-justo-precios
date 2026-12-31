"""Prueba: qué responde el archivo de stock. 4 consultas."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leer as L
print('robots inicio')
for k in ('001_002_2854', '001_002_3057', 'A3520', 'XT2621-1'):
    try: s, t = L.pedir(f'https://store.wom.cl/ss/{k}.json'); print('SS', k, s, len(t), t[:300].replace('\n', ' '))
    except L.Bloqueo as e: print('SS', k, 'BLOQUEO', e); break
