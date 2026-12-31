"""Arma el sitio completo de celujusto.cl en la carpeta dist/: la app web, los precios, las fotos y una página por celular.
No cambia nada del repositorio. Uso: python3 paginas/armar.py"""
import glob, os, re, shutil, subprocess, sys
import propios
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D, BASE = R + '/dist', 'https://celujusto.cl'
VIEJA = 'https://sebarojasaliaga-cyber.github.io/celu-justo-precios/'
CEL = 'iphone-17 iphone-17-pro-max iphone-16 galaxy-s26-ultra galaxy-s26 galaxy-s25-fe-5g galaxy-a57-5g xiaomi-17 redmi-note-17-pro-5g motorola-edge-70 honor-600'.split()
COM = 'iphone-17-vs-iphone-16 iphone-17-vs-galaxy-s26 iphone-17-pro-max-vs-galaxy-s26-ultra galaxy-s26-vs-galaxy-s25 galaxy-a57-5g-vs-redmi-note-17-pro-5g galaxy-s26-ultra-vs-xiaomi-17-ultra'.split()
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
        t = propios.web(t)
        t, n = re.subn(r'<script>/\*MUDANZA.*?FIN MUDANZA\*/</script>', '', t, flags=re.S)  # solo sirve en la página antigua
        assert n == 1
        t, n = re.subn(r'/\*L1\*/.*?/\*L1\*/', lambda m: open(D + '/listas.json').read(), t)  # fotos de "Los mejores celulares"
        assert n == 1
        a = '<button data-act="catalog">Todos los celulares</button></nav>'
        assert t.count(a) == 1 and 'github.io' not in t
        t = t.replace(a, a.replace('</nav>', '<a href="/mejores-celulares">Mejores por precio</a><a href="/celulares">Precios por modelo</a><a href="/comparaciones">Comparaciones listas</a></nav>'))
        # texto de la portada para quien llega antes de que cargue el programa (y para los buscadores); la app lo reemplaza
        nom = lambda f: re.sub(r' \| Celu Justo.*|: (precio|cuál).*', '', re.search('<title>(.*?)</title>', open(f, encoding='utf-8').read())[1])
        lis = lambda l: ''.join(f'<li><a href="/{x}">{nom(f"{D}/{x}.html")}</a></li>' for x in l if os.path.exists(f'{D}/{x}.html'))
        ini = ('<main style="max-width:680px;margin:0 auto;padding:48px 20px;line-height:1.6"><h1>El celular justo para ti</h1>'
               '<p>Responde 6 preguntas y te decimos qué celular comprar, con notas de reseñas reales y los precios de hoy en tiendas chilenas. También puedes comparar dos o tres y ver las ofertas del día.</p>'
               f'<h2 style="margin-top:28px">Celulares destacados</h2><ul>{lis(CEL)}</ul><p><a href="/celulares">Todos los celulares</a></p><p><a href="/mejores-celulares">Mejores celulares por precio</a></p><h2 style="margin-top:28px">Comparaciones</h2><ul>{lis(COM)}</ul><p><a href="/comparaciones">Todas las comparaciones</a></p></main>')
        assert t.count('<div class="wrap" id="app"></div>') == 1
        t = t.replace('<div class="wrap" id="app"></div>', f'<div class="wrap" id="app">{ini}</div>')
        # los botones de las otras páginas abren directo esa parte de la app
        ir = "<script>(function(){var a={'#preguntas':'start','#ofertas':'ofertas','#comparar':'vsnew','#nueva':'vsnew','#buscar':'srch'}[location.hash],m=/^#(ficha|avisar|error|agregar)\\/([a-z0-9]+)$/.exec(location.hash);if(m&&PHONES.some(function(p){return p.id===m[2]})){history.replaceState(null,'','/');S.from='catalog';S.det=m[2];S.view='detail';render();scrollTo(0,0);var q={avisar:'.dxact .wbtn[aria-pressed=false]',error:'.rpb',agregar:S.picks.indexOf(m[2])<0&&'.dock [data-act=detpick]'}[m[1]],x=q&&document.querySelector(q);if(x)x.click();return}if(!a)return;if(location.hash==='#nueva'){S.picks=[]}history.replaceState(null,'','/');var b=document.querySelector('#app [data-act='+a+']');if(b)b.click()})()</script>"
        assert t.count('</body>') == 1
        t = t.replace('</body>', ir + '</body>')
    # ícono como archivo aparte (Google no lee el que va dentro del código) y nombre del sitio para el buscador
    ico = '<link rel="icon" type="image/png" sizes="192x192" href="/icono.png">'
    if f == 'index.html':
        t, n = re.subn(r'<link rel="icon"[^>]*href="data:[^"]*"[^>]*>', lambda m: ico, t)
        assert n == 1
        ico = '<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"Celu Justo","alternateName":["CeluJusto","celujusto.cl"],"url":"' + BASE + '/"}</script>'
    assert t.count('</head>') == 1
    t = t.replace('</head>', ico + '</head>')
    open(f'{D}/{f}', 'w', encoding='utf-8').write(t)
for f in ('icono.png', 'favicon.ico'):
    shutil.copy(f'{R}/paginas/{f}', D)
for f in ('prices.json', 'historial.json', 'historial_tiendas.json', 'historial_tarjeta.json'):
    shutil.copy(f'{propios.DATOS}/{f}', D)
shutil.copy(R + '/og.jpg', D)
shutil.copytree(R + '/img', D + '/img')
open(D + '/_headers', 'w').write('/*\n  Strict-Transport-Security: max-age=31536000\n  X-Content-Type-Options: nosniff\n  X-Frame-Options: DENY\n  Referrer-Policy: strict-origin-when-cross-origin\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n  Content-Security-Policy: frame-ancestors \'none\'; object-src \'none\'; base-uri \'self\'\n/*.json\n  Access-Control-Allow-Origin: *\n  Cache-Control: no-cache\n/img/*\n  Access-Control-Allow-Origin: *\n  Cache-Control: public, max-age=86400\n/paginas/inter.woff2\n  Cache-Control: public, max-age=2592000\n')
n = sum(len(x) for _, _, x in os.walk(D))
assert os.path.getsize(D + '/index.html') > 500000 and n > 400, n
print(n, 'archivos en dist')
