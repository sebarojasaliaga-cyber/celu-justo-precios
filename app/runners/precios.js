/* Celu Justo: revisión de precios en segundo plano (Background Runner).
   Corre cada ~3 horas aunque la app esté cerrada. Compara el precio de hoy de los celulares que marcaste con
   "Avísame si baja" y, si alguno bajó, manda una notificación. No guarda nada fuera del teléfono. */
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
    const av = leer('avisados');
    Object.keys(av).forEach((id) => { if (!g[id]) delete av[id]; });
    CapacitorKV.set('avisados', JSON.stringify(av));
    resolve();
  } catch (e) {
    reject(e);
  }
});

addEventListener('revisarPrecios', async (resolve, reject, args) => {
  try {
    const g = leer('guardados');
    const ids = Object.keys(g);
    if (!ids.length) return resolve();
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
        });
        av[id] = mejor.price;
      }
    });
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
