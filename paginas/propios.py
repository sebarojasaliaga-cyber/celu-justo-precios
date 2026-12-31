"""De dónde salen los precios de celujusto.cl. Se cambia en FUENTE:
- 'solotodo': precios de SoloTodo (los mismos de la app). Lo permiten si la página no aparece en Google, otros buscadores ni IA:
  por eso robots.txt lleva el texto exacto que pidieron el 31 dic 2026. No cambiarlo mientras se usen sus datos. Sin anuncios ni comisiones.
- 'propios': Hites, ABC, Entel y MacOnline, leídos por nosotros (rama base-propia). La página puede aparecer en Google.
La app de Android usa index.html tal cual; estos cambios se hacen solo al armar la web (armar.py)."""
import json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE = 'solotodo'
PROPIOS = FUENTE == 'propios'
DATOS = R + '/web-datos' if PROPIOS else R
T = 'Hites, ABC, Entel y MacOnline'
# textos de las páginas por celular
TX = {'pie': f'Precios de {T}.', 'sin': 'Sin precio por ahora', 'no': 'en Hites, ABC, Entel ni MacOnline', 'cada': 'una vez al día', 'en': f'en {T}, y',
      'des': 'Hoy sin precio en las tiendas que revisamos.'} if PROPIOS else {
      'pie': 'Precios de tiendas chilenas vía SoloTodo.', 'sin': 'Sin stock hoy',
      'no': 'en las tiendas chilenas que revisamos', 'cada': 'cada hora', 'en': 'en tiendas chilenas y', 'des': 'Hoy sin stock en las tiendas chilenas que revisamos.'}
ROBOTS = """# Ask all compliant crawlers to stay out of the entire site.
User-agent: *
Disallow: /

# Explicit AI search, training, and content-use opt-outs.
User-agent: GPTBot
User-agent: OAI-SearchBot
User-agent: Google-Extended
Disallow: /
"""


def cargar(n):
    return json.load(open(f'{DATOS}/{n}', encoding='utf-8'))


def precios_dentro(t, ph):
    """Cambia los precios escritos en PHONES por los propios; sin precio propio queda «Sin precio»."""
    i = t.index('const PHONES=')
    j = t.index('\n];', i)
    vistos = []

    def fila(m):
        o = (ph.get(m[2], {}).get('offers') or [None])[0]
        vistos.append(m[2])
        p, s, u, d = (o['price'], o['store'], o['url'], o['date']) if o else (90000000, 'Sin precio', '', '2026-12-31')
        return f"{m[1]}price:{p},store:{json.dumps(s)},url:{json.dumps(u)},date:'{d}'"
    b = re.sub(r"(?m)^(\s*\{id:'(\w+)',[^\n]*?)price:\s*\d+,\s*store:'[^']*',\s*url:(?:'[^']*'|\w+),\s*date:'[^']*'", fila, t[i:j])
    assert len(vistos) == len(re.findall(r"(?m)^\s*\{id:'", b)) > 150, len(vistos)
    return t[:i] + b + t[j:]


def comun(t):
    """Cambios de la web con cualquier fuente."""
    def r(a, b, n=1):
        nonlocal t
        assert t.count(a) == n, (t.count(a), a)
        t = t.replace(a, b)
    # link directo a WOM (sin precio: no deja leer si hay stock); direcciones de paginas/wom.json
    r("  return l.filter(([t])=>!ya.some(y=>y.includes(normTxt(t))));", "  if(WOM_L[p.id])l.push(['WOM',WOM_L[p.id]]);\n  return l.filter(([t])=>!ya.some(y=>y.includes(normTxt(t))));")
    r("function buscaEn(p,todas){", "const WOM_L=" + json.dumps(json.load(open(R + '/paginas/wom.json')), separators=(',', ':')) + ";\nfunction buscaEn(p,todas){")
    t = t.replace('.bug.n5 a:nth-child(n+4)', '.bug.n5 a:nth-child(n+4),.bug.n7 a:nth-child(n+4)')
    return t


def web(t):
    t = comun(t)
    if not PROPIOS:
        return t
    ph = cargar('prices.json')['phones']
    assert sum(bool(p['offers']) for p in ph.values()) >= 40, 'muy pocos precios propios'
    t = precios_dentro(t, ph)

    def r(a, b, n=1):
        nonlocal t
        assert t.count(a) == n, (t.count(a), a)
        t = t.replace(a, b)
    # sin consultas a SoloTodo
    i, j = t.index('/* Precio en vivo: al abrir la ficha'), t.index('const hoyLocal=')
    t = t[:i] + t[j:]
    i = t.index('function livePrice(p){')
    j = t.index('\n}', i) + 2
    t = t[:i] + 'function livePrice(){}' + t[j:]
    # claves nuevas: el navegador de quien ya entró no muestra precios antiguos guardados
    for k in ("'celujusto.prices.v1'", "'celujusto.hist.v1'", "'celujusto.histt.v1'", "'celujusto.histc.v1'"):
        r(k, k.replace(".v1'", ".p1'"))
    # textos
    r('Precios y stock · SoloTodo', 'Precios de ' + T)
    r("${enl('https://www.solotodo.cl',I.tag,'Precios de SoloTodo.cl')}", '')
    t = re.sub(r'<a class="ddi" href="https://www\.solotodo\.cl"[^\n]*?</a>', '', t)
    r('<a href="https://www.solotodo.cl" target="_blank" rel="noopener">SoloTodo.cl</a>', T)
    r('Precios de tiendas chilenas vía SoloTodo', 'Precios de ' + T)
    r('Se revisan varias veces al día en tiendas chilenas (vía SoloTodo)', 'Se revisan una vez al día en ' + T)
    r('y el mejor precio de Chile.</p>', f'y los precios de {T}.</p>')
    r('<i></i>Precios de hoy en tiendas chilenas</span>', f'<i></i>Precios de {T}</span>')
    t = t.replace('● Precio en vivo de SoloTodo', '● Precio en vivo').replace("solotodo:['#0D47A1','ST'],", '').replace(",solotodo:'solotodo.cl'", '')
    # celulares sin precio propio
    r('const sinStock=()=>', 'const sinPr=p=>!disponible(p);\nconst sinStock=()=>')
    r('function disponible(p){', 'function disponible(p){\n  if(p.price>5e7)return false;')
    r("const fmt=n=>'$'+", "const fmt=n=>n>5e7?'Sin precio':'$'+")
    r("p.url=o.url||p.url;p.date=o.date||p.date;\n  });\n}", "p.url=o.url||p.url;p.date=o.date||p.date;\n  });\n  if(S.pricesDate)PHONES.forEach(p=>{if(sinPr(p)){p.offers=[{store:'Sin precio',price:9e7,url:'',date:S.pricesDate}];p.price=9e7;p.store='Sin precio';p.desde=false}});\n}")
    r('const lps=PHONES.map(p=>Math.log(p.price))', 'const lps=PHONES.filter(p=>p.price<5e7).map(p=>Math.log(p.price))')
    r('if(!w)return null;const d=p.price-w.price;', 'if(!w||p.price>5e7||w.price>5e7)return null;const d=p.price-w.price;')
    r("const wBtn=p=>{const on=!!getW()[p.id];return ", "const wBtn=p=>{const on=!!getW()[p.id];if(!on&&p.price>5e7)return '';return ")
    r("const nuevo=!o[id];", "const nuevo=!o[id];if(nuevo&&p.price>5e7)return;")
    i0 = t.index('function dxPrecio(p){')
    k = t.index('<b>Sin stock hoy</b>El último precio', i0)
    k2 = t.index('</p></div>`;', k)
    t = t[:k] + '<b>Sin precio por ahora</b>No lo encontramos en Hites, ABC, Entel ni MacOnline. La ficha y las notas siguen aquí.' + t[k2:]
    r("!ok?'Sin stock hoy'", "!ok?'Sin precio por ahora'")
    r("&&disponible(p)&&pasaFiltro(p));\n  if(q)l=", "&&pasaFiltro(p));\n  if(q)l=")
    r("a.name.localeCompare(b.name));\n  return l;", "a.name.localeCompare(b.name));\n  l.sort((a,b)=>sinPr(a)-sinPr(b));\n  return l;")
    r("""<span class="cprice">${p.desde?'<small class="dsd">desde</small>':''}${fmt(p.price)}</span>${chipConf(p)}""", """<span class="cprice${sinPr(p)?' sinp':''}">${sinPr(p)?'Sin precio por ahora':(p.desde?'<small class="dsd">desde</small>':'')+fmt(p.price)}</span>${sinPr(p)?'':chipConf(p)}""")
    r("    let l=PHONES.filter(p=>disponible(p)&&(S.imp||!p.imp));\n    if(!w.length)", "    let l=PHONES.filter(p=>(w.length||disponible(p))&&(S.imp||!p.imp));\n    if(!w.length)")
    r("return l.sort((a,b)=>(nrm(shortName(b.name))", "return l.sort((a,b)=>sinPr(a)-sinPr(b)||(nrm(shortName(b.name))")
    r("<b>${p.desde?'<small>desde </small>':''}${fmt(p.price)}</b><em style=", "<b${sinPr(p)?' class=\"sinp\"':''}>${sinPr(p)?'Sin precio':(p.desde?'<small>desde </small>':'')+fmt(p.price)}</b><em style=")
    r("new Set(PHONES.flatMap(p=>(p.offers||[]).map(", "new Set(PHONES.filter(disponible).flatMap(p=>(p.offers||[]).map(")
    r("return {g,t:n===2?`${fmt(mx-mn)} de diferencia`", "return mx>5e7?{g:[],t:'Falta un precio'}:{g,t:n===2?`${fmt(mx-mn)} de diferencia`")
    r("diff=r.p.price-best.p.price;", "diff=sinPr(r.p)||sinPr(best.p)?0:r.p.price-best.p.price;")
    r("barBlock('Precio (menos es mejor)',picks.map(r=>r.p.price),fmt,'min'),", "picks.some(r=>sinPr(r.p))?'':barBlock('Precio (menos es mejor)',picks.map(r=>r.p.price),fmt,'min'),")
    r("let b=top('price','min');if(b!=null&&", "let b=top('price','min');if(b!=null&&b<5e7&&a.price<5e7&&")
    r("function staleChip(p){if(p.imp)return '';", "function staleChip(p){if(p.imp||sinPr(p))return '';")
    r("<p>Mejor precio en ${nosrc(ss(p.store))}${p.imp?'':` (${dm(p.date)})`}${n>1?", "<p>${p.price>5e7?'Sin precio por ahora en las tiendas que revisamos':`Mejor precio en ${nosrc(ss(p.store))} (${dm(p.date)})`}${n>1?")
    r("const note=mn===mxp?", "const note=mxp>5e7?'Falta el precio de alguno.':mn===mxp?")
    r("const of=(r.p.offers||[]).slice(0,4);return `<div class=\"vspc\"><h4>${mk(i)}<span>${sn(r)}</span></h4>${", "const of=sinPr(r.p)?[]:(r.p.offers||[]).slice(0,4);return `<div class=\"vspc\"><h4>${mk(i)}<span>${sn(r)}</span></h4>${")
    r('${L3CHK}Todo el retail', '${L3CHK}Precios al día')
    k = t.index('</style>')
    t = t[:k] + 'html body .sinp{color:var(--muted)!important;font-size:13px!important;font-weight:500!important}' + t[k:]
    t = re.sub(r'/\*(?:(?!\*/).)*SoloTodo.*?\*/', '', t, flags=re.S)
    assert not re.search('solotodo', t, re.I), re.findall('(?i).{60}solotodo.{60}', t)[:5]
    return t
