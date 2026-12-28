/* Celu Justo: revisión de precios en segundo plano (Background Runner).
   Corre cada ~3 horas aunque la app esté cerrada. Compara el precio de hoy de los celulares que marcaste con
   "Avísame si baja" y, si alguno bajó, manda una notificación. Si encendiste "Avisos de ofertas", manda además uno al día como máximo. No guarda nada fuera del teléfono. */
const PRICES_URL = 'https://sebarojasaliaga-cyber.github.io/celu-justo-precios/prices.json';

function leer(clave) {
  try {
    const r = CapacitorKV.get(clave);
    return JSON.parse((typeof r === 'string' ? r : r && r.value) || '{}') || {};
  } catch (e) {
    return {};
  }
}
const pesos = (n) => '$' + Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.');

/* La app manda aquí la lista de guardados cada vez que cambia: { id: { price, name } } */
addEventListener('guardar', (resolve, reject, args) => {
  try {
    const g = (args && args.guardados) || {};
    CapacitorKV.set('guardados', JSON.stringify(g));
    CapacitorKV.set('ofertas', JSON.stringify({ on: !!(args && args.ofertas), nombres: (args && args.nombres) || {} }));
    const av = leer('avisados');
    Object.keys(av).forEach((id) => { if (!g[id]) delete av[id]; });
    CapacitorKV.set('avisados', JSON.stringify(av));
    resolve();
  } catch (e) {
    reject(e);
  }
});

/* La mejor oferta del día con la misma cuenta que la pantalla Ofertas: precio de hoy contra la mediana de hasta 30 días.
   Solo bajas de 10% o más, entre las 9 y las 21 h, una vez al día y sin repetir la misma oferta. */
async function avisoOferta(data, nombres, seguidos) {
  const ahora = new Date();
  const hora = ahora.getHours();
  if (hora < 9 || hora >= 21) return null;
  const dia = ahora.getFullYear() + '-' + (ahora.getMonth() + 1) + '-' + ahora.getDate();
  const hecho = leer('ofertaAvisada'); // { dia, vistas: { id: precio } }
  if (hecho.dia === dia) return null;
  const hist = await (await fetch(PRICES_URL.replace('prices.json', 'historial.json') + '?t=' + Date.now())).json();
  const ref = data.actualizado;
  const dias = (f) => Math.round((Date.parse(ref + 'T12:00:00Z') - Date.parse(f + 'T12:00:00Z')) / 864e5);
  const vistas = hecho.vistas || {};
  const l = [];
  Object.keys(nombres).forEach((id) => {
    const d = data.phones[id];
    if (!d || d.stock === false || !hist[id] || !Array.isArray(d.offers) || (d.revisado && dias(d.revisado) > 2)) return;
    const of = d.offers.filter((x) => x && x.price > 0 && !/MSF/.test(x.store));
    if (!of.length) return;
    const mejor = of.reduce((a, b) => (b.price < a.price ? b : a));
    const v = Object.keys(hist[id]).filter((f) => f < ref && dias(f) <= 30 && hist[id][f] > 0).map((f) => hist[id][f]).sort((a, b) => a - b);
    if (v.length < 2) return;
    const med = v[Math.floor((v.length - 1) / 2)];
    const pct = (med - mejor.price) / med;
    if (pct < 0.0995) { delete vistas[id]; return; }
    l.push({ id, pct, med, mejor, nueva: !(vistas[id] <= mejor.price) && !seguidos[id] });
  });
  l.sort((a, b) => b.pct - a.pct);
  const x = l.filter((o) => o.nueva)[0];
  if (!x) return null;
  l.forEach((o) => { vistas[o.id] = o.mejor.price; });
  CapacitorKV.set('ofertaAvisada', JSON.stringify({ dia, vistas }));
  const otras = l.length - 1;
  return {
    id: 6998,
    title: nombres[x.id] + ' a ' + pesos(x.mejor.price),
    body: 'Bajó ' + Math.round(x.pct * 100) + '% en ' + String(x.mejor.store).replace('MercadoLibre', 'Mercado Libre') + ' (antes ' + pesos(x.med) + ').' + (otras ? ' Hay ' + otras + (otras > 1 ? ' ofertas más.' : ' oferta más.') : ''),
    autoCancel: true,
    actionTypeId: 'ofertas',
  };
}

addEventListener('revisarPrecios', async (resolve, reject, args) => {
  try {
    const g = leer('guardados');
    const ids = Object.keys(g);
    const of = leer('ofertas');
    if (!ids.length && !of.on) return resolve();
    const res = await fetch(PRICES_URL + '?t=' + Date.now());
    const data = await res.json();
    const av = leer('avisados'); // último precio por el que ya avisamos, para no repetir el aviso
    const avisos = [];
    ids.forEach((id, i) => {
      const d = data.phones && data.phones[id];
      if (!d || d.stock === false || !Array.isArray(d.offers) || !d.offers.length) return;
      const mejor = d.offers.reduce((a, b) => (b.price < a.price ? b : a));
      const base = g[id].price;
      if (mejor.price >= base) delete av[id]; // volvió a subir: si baja otra vez, se avisa de nuevo
      const ultimo = av[id] || base;
      if (mejor.price < base && mejor.price < ultimo) {
        avisos.push({
          id: 7000 + i,
          title: 'Bajó el ' + (g[id].name || 'celular que sigues'),
          body: 'Ahora ' + pesos(mejor.price) + ' en ' + String(mejor.store).replace('MercadoLibre', 'Mercado Libre') + ' (' + pesos(base - mejor.price) + ' menos que cuando lo guardaste).',
          autoCancel: true,
          actionTypeId: 'cel:' + id,
        });
        av[id] = mejor.price;
      }
    });
    if (of.on) {
      try {
        const o = await avisoOferta(data, of.nombres || {}, g);
        if (o) avisos.push(o);
      } catch (e) {}
    }
    // Sin fecha: sale al momento. Con scheduleAt, Android lee la hora UTC como hora local y en Chile el aviso se atrasa 3 o 4 horas.
    if (avisos.length) CapacitorNotifications.schedule(avisos);
    CapacitorKV.set('avisados', JSON.stringify(av));
    resolve();
  } catch (e) {
    resolve(); // sin internet u otro error: se intenta en la próxima pasada
  }
});

/* Aviso de prueba que pide la app (solo el administrador) */
addEventListener('probar', (resolve, reject, args) => {
  try {
    CapacitorNotifications.schedule([{ id: 6999, title: 'Celu Justo', body: 'Los avisos funcionan. Te avisaremos cuando baje un celular que sigues.', autoCancel: true }]);
    resolve();
  } catch (e) {
    reject(e);
  }
});
