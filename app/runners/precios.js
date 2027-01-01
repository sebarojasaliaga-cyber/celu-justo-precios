/* Celu Justo: revisión de precios en segundo plano (Background Runner).
   Corre cada ~1 hora (13.82; antes cada 3) aunque la app esté cerrada. Compara el precio de hoy de los celulares que marcaste con
   "Avísame si baja" y, si alguno bajó, manda una notificación. También cuenta el precio con tarjeta.
   Si encendiste "Avisos de ofertas", manda además uno por cada oferta nueva, con o sin tarjeta (13.77). No guarda nada fuera del teléfono. */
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
    Object.keys(av).forEach((id) => { if (!g[id.replace(/^[bc]:/, '')]) delete av[id]; });
    if (!(args && args.ofertas)) CapacitorKV.set('ofertasVistas', '{}'); // apagados: al encender de nuevo parte con el resumen
    CapacitorKV.set('avisados', JSON.stringify(av));
    resolve();
  } catch (e) {
    reject(e);
  }
});

const tienda = (t) => String(t).replace('MercadoLibre', 'Mercado Libre');
const conTarjeta = (n) => (n === 'transferencia' ? 'con transferencia' : 'con ' + n);
/* El precio con tarjeta más bajo, si es menor que el precio normal más barato. Igual que mejorTarjeta() en la app. */
const SIN_TARJETA = ['Entel', 'Movistar', 'Claro', 'WOM'];
function mejorTarjeta(ofertas, normal) {
  return ofertas.filter((o) => o.card > 0 && o.card < normal && o.card >= o.price * 0.5 && SIN_TARJETA.indexOf(o.store) < 0)
    .reduce((a, b) => (!a || b.card < a.card ? b : a), null);
}
/* Número fijo para cada celular: un aviso nuevo del mismo celular reemplaza al anterior */
const numero = (id) => { let n = 0; for (let i = 0; i < id.length; i++) n = (n * 31 + id.charCodeAt(i)) % 900; return 8000 + n; };

/* Cada oferta nueva, con o sin tarjeta, con la misma cuenta que la pantalla Ofertas:
   - baja de precio: hoy contra la mediana de hasta 30 días, 4% o más;
   - solo con tarjeta: 5% o más bajo el precio normal más barato de hoy, y $5.000 o más bajo el precio habitual.
   Entre las 9 y las 21 h. La primera vez va un solo resumen; después, un aviso por oferta nueva (más de 3 juntas: las 3 mejores y un resumen).
   Una oferta ya avisada se repite solo si baja otro 2% o si vuelve después de 5 días. */
/* Desde qué día está la oferta a ese precio o menos. Igual que ofDesde() en la app. Devuelve '' si ya estaba así el primer día revisado. */
function desde(h, precio, ref, t, ini) {
  const val = t ? (d) => (t[d] || [])[1] : (d) => h[d];
  const D = Object.keys(h || {}).filter((d) => d <= ref && d >= (ini || '')).sort().reverse();
  let d0 = ref, u = -1;
  for (let i = 0; i < D.length; i++) {
    const v = +val(D[i]);
    if (v > 0) { if (v > precio * 1.01) break; d0 = D[i]; u = i; } else if (!t || (Date.parse(d0) - Date.parse(D[i])) / 864e5 > 5) break;
  }
  return u === D.length - 1 && u > 0 ? '' : d0;
}
async function avisosOfertas(data, nombres, guardados, avisados) {
  const ahora = new Date();
  const hora = ahora.getHours();
  if (hora < 9 || hora >= 21) return [];
  const hist = await (await fetch(PRICES_URL.replace('prices.json', 'historial.json') + '?t=' + Date.now())).json();
  const ref = data.actualizado;
  const dias = (f) => Math.round((Date.parse(ref + 'T12:00:00Z') - Date.parse(f + 'T12:00:00Z')) / 864e5);
  const mem = leer('ofertasVistas'); // { ini, v: { 'n:id' o 't:id': { p: precio, d: último día vista } } }
  const v = mem.v || {};
  const l = [];
  const mira = (clave, precio) => {
    const a = v[clave];
    const nueva = !a || precio < a.p * 0.98;
    v[clave] = { p: nueva ? precio : a.p, d: ref }; // p: el último precio avisado, para que sumen las bajas de a poco (13.79)
    return nueva;
  };
  Object.keys(nombres).forEach((id) => {
    const d = data.phones[id];
    if (!d || d.stock === false || !Array.isArray(d.offers) || (d.revisado && dias(d.revisado) > 2)) return;
    if (d.offers.some((x) => x && /MSF/.test(x.store))) return;
    const of = d.offers.filter((x) => x && x.price > 0);
    if (!of.length) return;
    const mejor = of.reduce((a, b) => (b.price < a.price ? b : a));
    const h = hist[id] || {};
    // "Stock por confirmar" (porConfirmar() en la app): una sola tienda y una semana sin mover el precio
    if (of.every((x) => x.store === of[0].store) && !/^(Xiaomi|Huawei|Samsung|Motorola|Honor|Apple|Oppo|Vivo)\b/i.test(of[0].store)) {
      const u = Object.keys(h).sort().slice(-7).map((k) => +h[k]);
      if (u.length === 7 && u.every((x) => x > 0 && x === u[0])) return;
    }
    const ant = Object.keys(h).filter((f) => f < ref && dias(f) <= 30 && h[f] > 0).map((f) => h[f]).sort((a, b) => a - b);
    const med = ant.length < 2 ? 0 : ant[Math.floor((ant.length - 1) / 2)];
    const baja = med - mejor.price;
    const t = mejorTarjeta(of, mejor.price);
    const bajaT = t ? mejor.price - t.card : 0;
    const hayN = med > 0 && baja >= 5000 && baja / med >= 0.04;
    const hayT = bajaT >= 5000 && bajaT / mejor.price >= 0.05 && (!med || med - t.card >= 5000); // 13.82: también bajo el precio habitual
    const nN = hayN && mira('n:' + id, mejor.price);
    const nT = hayT && mira('t:' + id, t.card);
    if (!hayN && !hayT) return;
    // Si ya lo sigues y partiste de ese precio (o ya te avisamos de él), no se repite
    const g = guardados[id];
    const sabe = (precio) => !!g && (g.price <= precio || (avisados[id] > 0 && avisados[id] <= precio) || (avisados['c:' + id] > 0 && avisados['c:' + id] <= precio));
    const esN = hayN && (nN || !nT);
    const pct = esN ? baja / med : bajaT / mejor.price;
    const precio = esN ? mejor.price : t.card;
    l.push({
      id, pct, precio, tarjeta: esN ? '' : t.cardName, nueva: (nN && !sabe(mejor.price)) || (nT && !sabe(t.card)),
      body: esN
        ? 'Bajó ' + Math.round(pct * 100) + '% en ' + tienda(mejor.store) + ' (antes ' + pesos(med) + ').' + (t ? ' ' + pesos(t.card) + ' ' + conTarjeta(t.cardName) + (t.store === mejor.store ? '' : ' en ' + tienda(t.store)) + '.' : '')
        : Math.round(pct * 100) + '% menos ' + conTarjeta(t.cardName) + ' en ' + tienda(t.store) + '. Sin la tarjeta: ' + pesos(mejor.price) + '.',
    });
  });
  Object.keys(v).forEach((k) => { if (dias(v[k].d) > 5) delete v[k]; });
  CapacitorKV.set('ofertasVistas', JSON.stringify({ ini: true, v }));
  l.sort((a, b) => b.pct - a.pct);
  const nom = (x) => nombres[x.id] + ' a ' + pesos(x.precio) + (x.tarjeta ? (x.tarjeta === 'transferencia' ? ' con transferencia' : ' con tarjeta') : '');
  const resumen = (title, body) => ({ id: 6998, title, body, autoCancel: true, actionTypeId: 'ofertas' });
  if (!mem.ini) {
    // Primera vez: un solo resumen de las que ya hay, nombrando primero las que empezaron hoy (13.82)
    if (!l.length) return [];
    let hc = {};
    try { hc = await (await fetch(PRICES_URL.replace('prices.json', 'historial_tarjeta.json') + '?t=' + Date.now())).json(); } catch (e) {}
    let ini = '9';
    Object.keys(hc).forEach((k) => Object.keys(hc[k]).forEach((d) => { if (d < ini) ini = d; }));
    const local = ahora.getFullYear() + '-' + String(ahora.getMonth() + 1).padStart(2, '0') + '-' + String(ahora.getDate()).padStart(2, '0');
    const nh = l.filter((x) => desde(hist[x.id], x.precio, ref, x.tarjeta ? hc[x.id] || {} : null, x.tarjeta ? ini : '') === local);
    const hay = l.length > 1 ? 'Hay ' + l.length + ' ofertas' : 'Hay una oferta';
    return [nh.length
      ? resumen(l.length > 1 ? hay + (nh.length > 1 ? ', ' + nh.length + ' empezaron hoy' : ', una empezó hoy') : 'Hay una oferta nueva hoy', nh.slice(0, 3).map(nom).join(', ') + (nh.length > 3 ? ' y más' : '') + (l.length > 1 ? '. Toca para ver todas.' : '.'))
      : resumen(hay, 'La mejor: ' + nom(l[0]) + '. Toca para verlas. Te avisaremos de cada oferta nueva.')];
  }
  const n = l.filter((x) => x.nueva);
  const otras = n.slice(3);
  const av = n.slice(0, 3).map((x) => ({ id: numero(x.id), title: nom(x), body: x.body, autoCancel: true, actionTypeId: 'cel:' + x.id }));
  if (otras.length) av.push(resumen(otras.length > 1 ? otras.length + ' ofertas nuevas más' : 'Otra oferta nueva', otras.slice(0, 3).map(nom).join(', ') + (otras.length > 3 ? ' y más' : '') + '.'));
  return av;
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
      const bajo = mejor.price < base && mejor.price < ultimo;
      // Con tarjeta: contra el precio con tarjeta que tenía cuando lo guardaste (o el normal, si no tenía).
      // Los guardados antes de la 13.77 no traen ese dato: la primera pasada solo lo anota.
      const t = mejorTarjeta(d.offers, mejor.price);
      let baseT = g[id].card === undefined ? av['b:' + id] : Math.min(g[id].card || base, base);
      if (baseT === undefined) { baseT = t ? Math.min(t.card, base) : base; av['b:' + id] = baseT; }
      if (!t || t.card >= baseT) delete av['c:' + id];
      const bajoT = !!t && t.card < baseT && t.card < (av['c:' + id] || baseT);
      if (bajoT) av['c:' + id] = t.card;
      if (bajo) av[id] = mejor.price;
      if (bajo || bajoT) {
        avisos.push({
          id: 7000 + i,
          title: 'Bajó el ' + (g[id].name || 'celular que sigues'),
          body: bajo
            ? 'Ahora ' + pesos(mejor.price) + ' en ' + tienda(mejor.store) + ' (' + pesos(base - mejor.price) + ' menos que cuando lo guardaste).' + (t ? ' ' + pesos(t.card) + ' ' + conTarjeta(t.cardName) + '.' : '')
            : 'Ahora ' + pesos(t.card) + ' ' + conTarjeta(t.cardName) + ' en ' + tienda(t.store) + '. Sin la tarjeta: ' + pesos(mejor.price) + '.',
          autoCancel: true,
          actionTypeId: 'cel:' + id,
        });
      }
    });
    if (of.on) {
      try {
        (await avisosOfertas(data, of.nombres || {}, g, av)).forEach((o) => avisos.push(o));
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
