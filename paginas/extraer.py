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
  return {id:p.id,slug:slug(p),nombre:p.name,corto:nomVS(p),marca:marca(p.name),anio:p.year,imp:!!p.imp,est:!!p.est,ref:p.price,
   nota:+notaGen(p).toFixed(1),notas:CATS.map(c=>({k:c.k,n:CN[c.k],v:+(+s[c.k]).toFixed(1),t:n[c.k]||(c.k==='rend'?n.rendt:'')||''})),
   mas:(f.mas||[]).slice(0,4),menos:malos(f.menos||[]).slice(0,4),
   specs:GR.map(([g,ks])=>[g,ks.filter(k=>sm[k]&&!/^\s*sin dato/i.test(sm[k])).map(k=>[k,String(sm[k])])]).filter(x=>x[1].length),fuentes:fu}})})()"""
def main():
    with sync_playwright() as p:
        g = p.chromium.launch().new_page()
        g.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'data:')) else r.abort())
        g.goto('file://' + R + '/index.html'); g.wait_for_timeout(1200)
        d = g.evaluate(JS)
    s = [x['slug'] for x in d]; assert len(set(s)) == len(s), 'nombres repetidos'
    json.dump(d, open(R + '/paginas/fichas.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    t = open(R + '/index.html', encoding='utf-8').read()
    m = re.search(r"@font-face\{font-family:'Inter'.*?url\(data:font/woff2;base64,([^)]+)\)", t)
    open(R + '/paginas/inter.woff2', 'wb').write(base64.b64decode(m.group(1)))
    print(len(d), 'celulares')
if __name__ == '__main__': main()
