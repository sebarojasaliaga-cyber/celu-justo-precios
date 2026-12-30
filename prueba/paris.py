import sys; sys.argv=['x']
src = open('prueba/tiendas.py').read().split('\nimport sys\n')[0]
exec(src)
s, x = pedir('https://www.paris.cl/robots.txt'); print('ROBOTS', s, len(x), repr(x[:300]))
if s == 200:
    s, x = pedir('https://www.paris.cl/sitemap_index.xml'); print('MAPA', s, len(x))
