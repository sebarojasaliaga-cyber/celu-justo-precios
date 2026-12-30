"""PRUEBA, no publica nada. Paso 1: ver si cada tienda responde a un programa que se identifica con su nombre,
respetando su robots.txt y con una pausa entre consultas. Si una tienda bloquea, no se insiste."""
import gzip, json, re, time, urllib.request, urllib.error
UA = 'CeluJustoBot/0.1 (+https://celujusto.cl)'
TIENDAS = {'Hites': 'https://www.hites.com', 'ABC': 'https://www.abc.cl'}


def pedir(url):
    time.sleep(3)
    r = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'es-CL'})
    try:
        with urllib.request.urlopen(r, timeout=40) as x:
            b = x.read()
            return x.status, (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, ''
    except Exception as e:
        return type(e).__name__, ''


def reglas(txt):
    """Prohibiciones del grupo '*' (y de nuestro nombre, si lo hubiera)."""
    out, act, prev = [], False, False
    for l in txt.splitlines():
        l = l.split('#')[0].strip()
        if ':' not in l:
            continue
        k, v = (x.strip() for x in l.split(':', 1)); k = k.lower()
        if k == 'user-agent':
            hit = v == '*' or 'celujusto' in v.lower()
            act = (act or hit) if prev else hit
            prev = True
        else:
            prev = False
            if k == 'disallow' and act and v:
                out.append(v)
    return out


def permitido(url, regs):
    p = re.sub(r'^https?://[^/]+', '', url) or '/'
    return not any(re.match(re.escape(r).replace(r'\*', '.*').replace(r'\$', '$'), p) for r in regs)


SITIOS = {'Entel': ['https://www.entel.cl', 'https://miportal.entel.cl'], 'Movistar': ['https://www.movistar.cl', 'https://ww2.movistar.cl', 'https://catalogo.movistar.cl'],
 'Claro': ['https://www.clarochile.cl', 'https://tienda.clarochile.cl'], 'WOM': ['https://www.wom.cl', 'https://store.wom.cl'], 'Motorola': ['https://www.motorola.cl'],
 'Huawei': ['https://consumer.huawei.com'], 'Apple': ['https://www.apple.com']}
for t, bs in SITIOS.items():
    for b in bs:
        s, x = pedir(b + '/robots.txt')
        print('\nPUERTA', t, b, s, len(x))
        if s == 200 and 'user-agent' in x.lower():
            print('  NO:', [r for r in reglas(x)][:45])
            print('  MAPAS:', re.findall(r'(?im)^sitemap:\s*(\S+)', x)[:8])
