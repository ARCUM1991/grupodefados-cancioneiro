/* Leitores da Drive carregados apenas a pedido. */
(function () {
  function iniciar() {
    document.querySelectorAll('.ficheiro--drive').forEach(function (details) {
      if (details.dataset.pronto) return;
      details.dataset.pronto = 'true';
      details.addEventListener('toggle', function () {
        var iframe = details.querySelector('iframe[data-drive-src]');
        if (details.open && iframe) { iframe.src = iframe.dataset.driveSrc; iframe.removeAttribute('data-drive-src'); }
      });
    });

  }
  if (typeof document$ !== 'undefined') document$.subscribe(iniciar);
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();
})();
