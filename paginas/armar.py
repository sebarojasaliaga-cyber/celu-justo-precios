"""Arma el sitio completo de celujusto.cl en la carpeta dist/: la app web, los precios, las fotos y una página por celular.
No cambia nada del repositorio. Uso: python3 paginas/armar.py"""
import glob, os, re, shutil, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D, BASE = R + '/dist', 'https://celujusto.cl'
VIEJA = 'https://sebarojasaliaga-cyber.github.io/celu-justo-precios/'
shutil.rmtree(D, ignore_errors=True)
os.makedirs(D)
subprocess.run([sys.executable, R + '/paginas/generar.py', D, '--base', BASE], check=True)
for f in glob.glob(D + '/*.html'):  # direcciones cortas: celujusto.cl/galaxy-s25
    t = open(f, encoding='utf-8').read()
    t = re.sub(r'href="([a-z0-9-]+)\.html(#[^"]*)?"', r'href="\1\2"', t)
    open(f, 'w', encoding='utf-8').write(t)
for f in ('index.html', 'privacidad.html'):
    t = open(f'{R}/{f}', encoding='utf-8').read().replace(VIEJA, BASE + '/')
    if f == 'index.html':
        t, n = re.subn(r'<script>/\*MUDANZA.*?FIN MUDANZA\*/</script>', '', t, flags=re.S)  # solo sirve en la página antigua
        assert n == 1
        a = '<button data-act="catalog">Todos los celulares</button></nav>'
        assert t.count(a) == 1 and 'github.io' not in t
        t = t.replace(a, a.replace('</nav>', '<a href="/celulares">Precios por modelo</a></nav>'))
    open(f'{D}/{f}', 'w', encoding='utf-8').write(t)
for f in ('prices.json', 'historial.json', 'historial_tiendas.json', 'og.jpg'):
    shutil.copy(f'{R}/{f}', D)
shutil.copytree(R + '/img', D + '/img')
open(D + '/_headers', 'w').write('/*.json\n  Access-Control-Allow-Origin: *\n  Cache-Control: no-cache\n/img/*\n  Access-Control-Allow-Origin: *\n  Cache-Control: public, max-age=86400\n/paginas/inter.woff2\n  Cache-Control: public, max-age=2592000\n')
n = sum(len(x) for _, _, x in os.walk(D))
assert os.path.getsize(D + '/index.html') > 500000 and n > 400, n
print(n, 'archivos en dist')
