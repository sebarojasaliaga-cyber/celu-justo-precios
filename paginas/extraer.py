"""Saca de index.html los datos fijos de cada celular (notas, ficha, lo bueno y lo malo) y los deja en paginas/fichas.json.
Se corre a mano en cada versión nueva de la app: python3 paginas/extraer.py  (necesita playwright)
Los precios NO van aquí: los pone generar.py desde prices.json."""
import base64, json, os, re
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = r"""(()=>{
 const pre={Motorola:'motorola',Oppo:'oppo',Vivo:'vivo',Google:'google',Honor:'honor',Huawei:'huawei',ZTE:'zte'};
 const slug=p=>{let t=normTxt(nomVS(p)).replace(/\+/g,' plus ').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');const m=pre[marca(p.name)];return m&&!t.startsWith(m)&&!t.startsWith('nubia')&&!t.startsWith('red-magic')?m+'-'+t:t};
 const GR=[['Pantalla y diseño',['Pantalla','Peso','Grosor']],['Rendimiento',['Procesador','Memoria']],['Cámara',['Cámaras traseras','Cámara frontal']],['Batería',['Batería','Carga rápida']],['Software y resistencia',['Sistema','Actualizaciones','Resistencia']]];
 const D={bat:'bat',rend:'rend',cam:'cam',pan:'pan',res:'res',act:'act'};
 return PHONES.map(p=>{const s=scores(p,{}),f=FICHAS[p.id]||{},sm=specMap(p),n=p.notes||{};
  const fu=(p.src||[]).concat(f.fuentes||[]).concat(GSM[p.id]?[{n:GSM[p.id].n||'GSMArena',u:GSM[p.id].u}]:[]).filter((x,i,a)=>a.findIndex(y=>y.u===x.u)===i);
  return {id:p.id,slug:slug(p),nombre:p.name,corto:nomVS(p),marca:marca(p.name),anio:p.year,imp:!!p.imp,est:!!p.est,nogms:!!p.nogms,s4g:es4G(p),c5g:con5G(p),prev:PREVENTA[p.id]||null,estTxt:estTxt(p),estChip:estChip(p).replace(/<[^>]+>/g,''),ref:p.price,
   nota:+notaGen(p).toFixed(1),notas:CATS.map(c=>({k:c.k,n:CN[c.k],v:+(+s[c.k]).toFixed(1),t:n[c.k]||(c.k==='rend'?n.rendt:'')||''})),
   mas:(f.mas||[]).slice(0,4),menos:malos(f.menos||[]).slice(0,4),
   specs:GR.map(([g,ks])=>[g,ks.filter(k=>sm[k]&&!/^\s*sin dato/i.test(sm[k])).map(k=>[k,String(sm[k])])]).filter(x=>x[1].length),fuentes:fu}})})()"""
# Comparaciones con página propia: elegidas a mano, las que la gente busca. Las dos tienen que existir en la app.
PAREJAS = """i17-i16 i17-i17e i17-i17p i17-iair i17p-i17pm i18p-i17p i18pm-i17pm i18p-i18pm i16-i15 i16-i16e i17e-i16e i17e-i16
i17-s26 i17pm-s26u i18pm-s26u i17p-s26p i16-s25 i16e-s25fe
s26-s25 s26u-s25u s26-s26p s26p-s26u s26fe-s25fe s26-s26fe a57-a55 a57-a37 a37-a36 a27-a26 a27-a17 a17-a16 s25fe-a57
s26u-x17u s26-x17 s25fe-x15t a37-rn17p a57-rn17p a27-rn15p
x17-x15 x17tp-x17t x17t-x15t x17u-x15u x18pm-x17u h90pm-h90p h90pm-hpu80 h90pm-x17u rn17pm-rn17p rn17p-rn15p rn15p-rn14p pf9p-pf8p
e70-ef70 ef70-ef60 e70-a57 ms27-s26u msig-s26 g86p-g86 h600-h400 h600p-h600 np3ap-np3a
a17l-r17 a08-r17c a17-r17 a17-a17l r17-r17c r17-r17l g37-r17 g17-r17c g37-a17 g17-g37 a17-rn17
a27-rn17 a27-a37 rn17-rn17p gmax-rn17 gmax-a27 hx7e-r17 h600s-rn17 ef70-a27 ef70-rn17 g86p-ef60
ef70-a37 ef70-rn17p np3ap-ef70 h600e-a57 h600e-rn17p h600el-h600e h600s-h600el tc50u-a37 tc50u-rn17p""".split()
JS2 = """l=>l.map(x=>{const [a,b]=x.split('-').map(i=>PHONES.find(p=>p.id===i));if(!a||!b)throw 'no existe '+x;const R=p=>({p,s:scores(p,{}),pct:0});
 const f=(u,v)=>ventajas(R(u),[R(v)]).filter(z=>!/más barato/.test(z[0]));const d=document.createElement('div');d.innerHTML=sxHtml([a,b],'');let n=0,i=0;
 d.querySelectorAll('.sxr').forEach(z=>{const c=z.querySelector('.sxv').children;n++;if(c[0].textContent===c[1].textContent){z.classList.add('ig');i++}});
 d.querySelectorAll('.sxsec').forEach(z=>{if(!z.querySelector('.sxr:not(.ig)'))z.classList.add('ig')});
 return {a:a.id,b:b.id,va:f(a,b),vb:f(b,a),datos:n,dif:n-i,ficha:d.innerHTML}})"""
# Lo que la ficha de la app muestra de cada celular y no depende del precio
JS4 = """()=>Object.fromEntries(PHONES.map(p=>{S.det=p.id;const d=document.createElement('div');d.innerHTML=detail();const h=s=>{const x=d.querySelector(s);return x?x.outerHTML:''};
 return [p.id,{datos:h('.kl'),pc:h('.pc'),cortos:Object.fromEntries(CATS.map(c=>[c.k,text(c.k,p,ansV())+(c.k==='cam'&&fvTxt(p)?'. '+fvTxt(p):'')])),fv:fotoVideo(p),ficha:sxHtml([p])}]}))"""
JS5 = """l=>Object.fromEntries(l.map(c=>[c,[colorES(c),colHex(c)]]))"""
# Íconos y logos de tiendas de la app, para que las páginas se vean igual
JS3 = """l=>({aco:ACOL,ic:Object.fromEntries(['price','cam','bat','rend','pan','act','res','peso'].map(k=>[k,icn(k)])),mk:[mk(0),mk(1)],
 tiendas:Object.fromEntries(l.map(s=>[s,tiendaBadge(s).replace('logoMal(this)',"this.parentNode.classList.remove('tlg');this.remove()")]))})"""


def main():
    with sync_playwright() as p:
        g = p.chromium.launch().new_page()
        g.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'data:')) else r.abort())
        g.goto('file://' + R + '/index.html'); g.wait_for_timeout(1200)
        d = g.evaluate(JS)
        c = g.evaluate(JS2, PAREJAS)
        ti = {o['store'] for x in json.load(open(R + '/prices.json'))['phones'].values() for o in x.get('offers', [])} | {'Falabella', 'Paris', 'Ripley', 'Lider', 'Mercado Libre', 'MacOnline', 'Samsung', 'Apple', 'Motorola', 'Xiaomi'}
        ico = g.evaluate(JS3, sorted(ti))
        ico['colores'] = g.evaluate(JS5, sorted({c for x in json.load(open(R + '/prices.json'))['phones'].values() for c in x.get('colores') or []}))
        vis = g.evaluate(JS4)
    s = [x['slug'] for x in d]; assert len(set(s)) == len(s), 'nombres repetidos'
    json.dump(d, open(R + '/paginas/fichas.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(c, open(R + '/paginas/parejas.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(vis, open(R + '/paginas/vistas.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(ico, open(R + '/paginas/iconos.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    t = open(R + '/index.html', encoding='utf-8').read()
    m = re.search(r"@font-face\{font-family:'Inter'.*?url\(data:font/woff2;base64,([^)]+)\)", t)
    open(R + '/paginas/inter.woff2', 'wb').write(base64.b64decode(m.group(1)))
    print(len(d), 'celulares y', len(c), 'comparaciones')
if __name__ == '__main__': main()
