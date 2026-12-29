/* Leitores da Drive carregados apenas a pedido. */
(function () {
  function prepararCorreccao(painel) {
    if (painel.dataset.pronto) return;
    painel.dataset.pronto = "true";
    const tipo = painel.querySelector("select");
    const texto = painel.querySelector("textarea");
    const copiar = painel.querySelector("button");
    const estado = painel.querySelector("[role=status]");
    const alternativa = painel.querySelector("textarea[readonly]");
    function actualizar() {
      copiar.disabled = !texto.value.trim();
      alternativa.parentElement.hidden = true;
      estado.textContent = "";
    }
    painel.addEventListener("input", actualizar);
    actualizar();
    copiar.addEventListener("click", async () => {
      // Não incluir pesquisas, parâmetros de estudo nem o alinhamento de origem.
      const url = location.origin + location.pathname;
      const mensagem = [painel.dataset.musica + " · " + tipo.value, url, texto.value.trim()].join("\n");
      try {
        await navigator.clipboard.writeText(mensagem);
        estado.textContent = "Mensagem copiada. Envia-a ao ensaiador para revisão.";
      } catch {
        alternativa.value = mensagem;
        alternativa.parentElement.hidden = false;
        alternativa.focus();
        alternativa.select();
      }
    });
  }

  function navegarRepertorio() {
    const parametros = new URLSearchParams(location.search);
    const modelo = [...document.querySelectorAll('template[data-actuacao]')].find(
      el => el.dataset.actuacao === parametros.get('actuacao') && el.dataset.ordem === parametros.get('ordem')
    );
    if (!modelo) return;
    const artigo = modelo.closest('article');
    const vizinhas = artigo.querySelector('nav.vizinhas');
    if (!vizinhas) return;
    const nav = modelo.content.querySelector('nav');
    const topo = nav.cloneNode(true);
    const fim = nav.cloneNode(true);
    topo.setAttribute('aria-label', 'Repertório antes da música');
    fim.setAttribute('aria-label', 'Repertório depois da música');
    artigo.querySelector('h1').before(topo);
    vizinhas.replaceWith(fim);
  }

  function iniciar() {
    navegarRepertorio();
    document.querySelectorAll(".correccao").forEach(prepararCorreccao);
    // O site é estático e pode não voltar a ser publicado no dia seguinte.
    const data = document.querySelector('.proxima time');
    if (data) {
      const hoje = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Lisbon' }).format(new Date());
      if (hoje > data.dateTime) data.closest('.proxima').remove();
    }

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

// Selecção editorial de cores, separada do modo claro/escuro.
document$.subscribe(() => {
  if (document.querySelector(".paletas")) return;
  const modelo = document.querySelector("#paletas-modelo");
  const cabecalho = document.querySelector(".md-header__inner");
  if (!modelo || !cabecalho) return;
  cabecalho.insertBefore(modelo.content.cloneNode(true), cabecalho.querySelector(".configuracoes, [data-md-component='palette'], .md-search"));
  const painel = cabecalho.querySelector(".paletas");
  const opcoes = [...painel.querySelectorAll('input[name="gf-paleta"]')];
  const actual = document.documentElement.dataset.paleta || "serenata";
  opcoes.forEach((opcao) => {
    opcao.checked = opcao.value === actual;
    opcao.addEventListener("change", () => {
      if (!opcao.checked) return;
      document.documentElement.dataset.paleta = opcao.value;
      try { localStorage.setItem("gf-paleta", opcao.value); } catch (e) { /* modo privado */ }
    });
  });
  document.addEventListener("click", (e) => {
    if (!painel.contains(e.target)) painel.open = false;
  });
  painel.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      painel.open = false;
      painel.querySelector("summary").focus();
    }
  });
  painel.addEventListener("toggle", () => {
    if (painel.open) cabecalho.querySelectorAll(".configuracoes[open]").forEach((p) => p.open = false);
  });
});
