/* Lo poco que se mueve en las páginas sueltas: modo oscuro, copiar el link y ver solo las diferencias */
(function (d) {
  var h = d.documentElement, K = 'celujusto.tema', mq = matchMedia('(prefers-color-scheme: dark)');
  var sis = function () { return mq.matches ? 'dark' : 'light' };
  var b = d.querySelector('.tem');
  if (b) b.onclick = function () {
    var t = h.dataset.theme === 'dark' ? 'light' : 'dark';
    h.dataset.theme = t;
    try { localStorage.setItem(K, t === sis() ? 'auto' : t) } catch (e) {}
  };
  mq.addEventListener('change', function () {
    var t; try { t = localStorage.getItem(K) } catch (e) {}
    if (t !== 'light' && t !== 'dark') h.dataset.theme = sis();
  });
  var c = d.querySelector('[data-copiar]');
  if (c) c.onclick = function () {
    var s = c.querySelector('span');
    navigator.clipboard.writeText(c.dataset.copiar).then(function () {
      s.textContent = 'Copiado'; setTimeout(function () { s.textContent = 'Copiar link' }, 1800);
    }, function () { prompt('Copia este link:', c.dataset.copiar) });
  };
  var x = d.querySelector('.sxbar');
  if (x) {
    x.hidden = false;
    var bs = x.querySelectorAll('button');
    bs.forEach(function (y, i) {
      y.onclick = function () {
        x.parentNode.classList.toggle('sdif', i === 1);
        bs.forEach(function (z, j) { z.classList.toggle('on', i === j); z.setAttribute('aria-pressed', i === j) });
      };
    });
  }
  /* Letreros del gráfico: si se montan, se esconde "Mínimo" o "Baja" (igual que histLimpia en la app) */
  var g = d.querySelector('.phc');
  if (g) {
    var q = function (k) { return g.querySelector(k + ' em') }, mn = q('.phdot.mn'), ba = q('.phba'), tj = q('.phdot.tj'), hoy = q('.phdot.hoy:not(.tj)');
    var ch = function (a, b) {
      if (!a || !b || b.style.visibility === 'hidden') return false;
      var m = a.getBoundingClientRect(), n = b.getBoundingClientRect();
      return m.left < n.right + 2 && n.left < m.right + 2 && m.top < n.bottom && n.top < m.bottom;
    };
    var li = function () {
      if (mn) mn.style.visibility = ''; if (ba) ba.style.visibility = '';
      if (ch(ba, tj)) ba.style.visibility = 'hidden';
      if (ch(mn, ba) || ch(mn, tj) || ch(mn, hoy)) mn.style.visibility = 'hidden';
    };
    li(); addEventListener('resize', li); if (d.fonts && d.fonts.ready) d.fonts.ready.then(li);
  }
})(document);
