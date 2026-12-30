"""PRUEBA, no publica nada. Paso 1: ver si cada tienda responde a un programa que se identifica con su nombre,
respetando su robots.txt y con una pausa entre consultas. Si una tienda bloquea, no se insiste."""
import gzip, json, re, time, urllib.request, urllib.error
UA = 'CeluJustoBot/0.1 (+https://celujusto.cl)'
TIENDAS = {'Paris': 'https://www.paris.cl', 'Ripley': 'https://simple.ripley.cl', 'Hites': 'https://www.hites.com', 'ABC': 'https://www.abc.cl'}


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


for t, base in TIENDAS.items():
    s, rob = pedir(base + '/robots.txt')
    print(f'\n== {t}: robots {s}')
    if s != 200:
        continue
    regs = reglas(rob)
    for m in re.findall(r'(?im)^sitemap:\s*(\S+)', rob)[:2]:
        s, x = pedir(m)
        locs = re.findall(r'<loc>\s*(?:<!\[CDATA\[)?([^<\]]+)', x)
        print(' sitemap', s, len(x), len(locs), locs[:12])
        prod = [u for u in locs if re.search(r'prod', u, re.I)] or locs
        if prod and prod[0].split('?')[0].endswith(('.xml', '.gz')) and permitido(prod[0], regs):
            s, x = pedir(prod[0])
            l2 = re.findall(r'<loc>\s*(?:<!\[CDATA\[)?([^<\]]+)', x)
            cel = [u for u in l2 if re.search(r'(celular|smartphone|iphone|galaxy-|moto-g|redmi)', u, re.I)]
            print('  dentro', s, len(l2), 'parecen celulares', len(cel), cel[:3])
            if cel and permitido(cel[0], regs):
                s, h = pedir(cel[0])
                ld = re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', h, re.S)
                print('   ficha', s, len(h), 'datos', [d[:500] for d in ld if 'offer' in d.lower()][:1])
