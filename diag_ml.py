"""Prueba de solo lectura: muestra qué responde Mercado Libre. No escribe nada ni imprime claves."""
import urllib.error, collections
import actualizar_precios as A
A.ML_ESTADO["token"]=A.ml_token(); print("permiso:",bool(A.ML_ESTADO["token"]))
for pid in ("s26u","a57","i17","rn15p","e60","s25"):
    m=A.MODELOS.get(pid)
    if not m: continue
    print("==",pid,"| busca:",A.ml_texto(m),"|",{k:v for k,v in m.items() if k not in("img",)})
    try: d=A.ml_get("/products/search",{"status":"active","site_id":"MLC","q":A.ml_texto(m)})
    except urllib.error.HTTPError as e: print("  search",e.code,e.read()[:200]); continue
    R=d.get("results") or []; print("  productos:",len(R),d.get("paging"))
    for p in R[:10]:
        ok=A.nombre_ok(p.get("name",""),m); print("  ",ok,p.get("id"),p.get("name"),p.get("domain_id"))
        if not ok and R.index(p)>2: continue
        try:
            it=A.ml_get(f"/products/{p['id']}/items"); L=it.get("results",[])
            print("      items:",len(L),it.get("paging"))
            for x in L[:6]: print("       ",{k:x.get(k) for k in("price","official_store_id","condition","seller_id","tags","international_delivery_mode")}, "rango",A.rango_ok(int(x.get("price") or 0),m))
        except urllib.error.HTTPError as e: print("      items",e.code,e.read()[:200])
