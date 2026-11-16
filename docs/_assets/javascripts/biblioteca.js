/*
 * Interacções da biblioteca de material:
 *  - escolha de instrumento na página de uma música (fica guardada);
 *  - filtro do índice de músicas, enquanto se escreve.
 */
(() => {
  if (window.__bibliotecaIniciada) return;
  window.__bibliotecaIniciada = true;

  const CHAVE = "tum-instrumento";
  const ler = () => {
    try {
      return localStorage.getItem(CHAVE) || "";
    } catch (e) {
      return "";
    }
  };
  const guardar = (valor) => {
    try {
      if (valor) localStorage.setItem(CHAVE, valor);
      else localStorage.removeItem(CHAVE);
    } catch (e) {
      /* sem armazenamento (modo privado): a escolha vale só nesta página */
    }
  };
  const semAcentos = (texto) =>
    texto
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .toLowerCase()
      .trim();

  function escolhaDeInstrumento(grupo) {
    const botoes = [...grupo.querySelectorAll("button")];
    const seccoes = [...grupo.parentElement.querySelectorAll(".guias-instrumento")];
    const disponiveis = new Set(botoes.map((b) => b.dataset.instrumento));

    const aplicar = (instrumento) => {
      // Um instrumento guardado que esta música não tem: mostra-se tudo.
      const activo = disponiveis.has(instrumento) ? instrumento : "";
      botoes.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.instrumento === activo)));
      seccoes.forEach((s) => {
        s.hidden = Boolean(activo) && s.dataset.instrumento !== activo;
      });
    };

    botoes.forEach((b) =>
      b.addEventListener("click", () => {
        guardar(b.dataset.instrumento);
        aplicar(b.dataset.instrumento);
      })
    );
    aplicar(ler());
  }

  function filtroDeMusicas(filtro) {
    const campo = filtro.querySelector(".filtro-musicas__texto");
    const vazio = filtro.querySelector(".filtro-musicas__vazio");
    const botoes = [...filtro.querySelectorAll(".filtro-musicas__estados button")];
    const tabela = filtro.parentElement.querySelector("table.indice-musicas");
    if (!campo || !tabela) return;
    const linhas = [...tabela.querySelectorAll("tbody tr")];
    let estado = "";

    const aplicar = () => {
      const termos = semAcentos(campo.value).split(/\s+/).filter(Boolean);
      let visiveis = 0;
      linhas.forEach((linha) => {
        const texto = linha.dataset.procura || "";
        const mostra =
          termos.every((t) => texto.includes(t)) && (!estado || linha.dataset.estado === estado);
        linha.hidden = !mostra;
        if (mostra) visiveis++;
      });
      vazio.hidden = visiveis > 0;
      tabela.hidden = visiveis === 0;
    };

    campo.addEventListener("input", aplicar);
    botoes.forEach((b) =>
      b.addEventListener("click", () => {
        estado = b.dataset.estado;
        botoes.forEach((o) => o.setAttribute("aria-pressed", String(o === b)));
        aplicar();
      })
    );
    aplicar();
  }

  // Nomes acessíveis em elementos do tema que vêm sem eles.
  function nomesAcessiveis() {
    const pesquisa = document.querySelector('.md-search[role="dialog"]');
    if (pesquisa && !pesquisa.hasAttribute("aria-label")) pesquisa.setAttribute("aria-label", "Pesquisa");
    const progresso = document.querySelector('.md-progress[role="progressbar"]');
    if (progresso && !progresso.hasAttribute("aria-label")) {
      progresso.setAttribute("aria-label", "A carregar a página");
    }
  }

  // O botão "Procurar no manual" da página inicial abre a pesquisa do tema.
  function botaoDePesquisa(botao) {
    botao.addEventListener("click", () => {
      const interruptor = document.querySelector('[data-md-toggle="search"]');
      if (!interruptor) return;
      interruptor.checked = true;
      interruptor.dispatchEvent(new Event("change", { bubbles: true }));
      const campo = document.querySelector(".md-search__input");
      if (campo) campo.focus();
    });
  }

  function preparar() {
    nomesAcessiveis();
    document.querySelectorAll(".inicio__pesquisa:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      botaoDePesquisa(el);
    });
    document.querySelectorAll(".escolha-instrumento:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      escolhaDeInstrumento(el);
    });
    document.querySelectorAll(".filtro-musicas:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      filtroDeMusicas(el);
    });
  }

  if (typeof document$ !== "undefined") document$.subscribe(preparar);
  else document.addEventListener("DOMContentLoaded", preparar);
})();
