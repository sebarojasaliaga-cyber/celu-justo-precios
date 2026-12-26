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
})(document);
