/*
 * Leitor de PDF embutido, sobre o PDF.js (em _assets/vendor/pdfjs/).
 *
 * As páginas geram <div class="leitor-pdf" data-src="…" data-titulo="…">
 * dentro de um <details>. O PDF só é pedido quando o <details> abre (ou, se
 * já vem aberto, quando aparece no ecrã), e o
 * PDF.js só é carregado quando o primeiro leitor abre.
 */
(() => {
  // Endereço deste ficheiro, para encontrar o PDF.js ao lado, qualquer que
  // seja o sub-caminho em que o site está publicado.
  if (!window.__leitorBase && document.currentScript) {
    window.__leitorBase = new URL("../vendor/pdfjs/", document.currentScript.src).href;
  }
  if (window.__leitorIniciado) return;
  window.__leitorIniciado = true;

  const MAX_PIXEIS = 16000000;
  const abertos = []; // {el, doc} de cada PDF aberto, para libertar ao sair da página
  let pdfjs = null;
  const carregarPdfjs = () => {
    if (!pdfjs) {
      pdfjs = import(window.__leitorBase + "pdf.min.mjs").then((lib) => {
        lib.GlobalWorkerOptions.workerSrc = window.__leitorBase + "pdf.worker.min.mjs";
        return lib;
      });
    }
    return pdfjs;
  };

  const botao = (texto, titulo) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "leitor-pdf__botao";
    b.textContent = texto;
    b.title = titulo;
    b.setAttribute("aria-label", titulo);
    return b;
  };

  const erro = (el, src) => {
    el.innerHTML = "";
    const p = document.createElement("p");
    p.className = "leitor-pdf__erro";
    p.textContent = "Não foi possível abrir o ficheiro. ";
    const a = document.createElement("a");
    a.href = src;
    a.textContent = "Descarregar";
    a.setAttribute("download", "");
    p.appendChild(a);
    el.appendChild(p);
  };

  // Corre fn quando el aparece no ecrã (um painel escondido não aparece).
  const quandoSeVe = (el, fn) => {
    if (!("IntersectionObserver" in window)) return fn();
    const obs = new IntersectionObserver((entradas) => {
      // o WebKit dá como visível o que está num painel escondido: exigir que esteja desenhado
        if (entradas.some((e) => e.isIntersecting && e.target.getClientRects().length)) {
        obs.disconnect();
        fn();
      }
    }, { rootMargin: "200px 0px" });
    obs.observe(el);
  };

  async function iniciar(el) {
    if (el.dataset.estado) return;
    el.dataset.estado = "a-carregar";
    const src = el.dataset.src;
    el.innerHTML = '<p class="leitor-pdf__aviso">A abrir…</p>';

    let doc;
    try {
      const lib = await carregarPdfjs();
      doc = await lib.getDocument({ url: src }).promise;
    } catch (e) {
      console.error("leitor-pdf:", e);
      el.dataset.estado = "erro";
      erro(el, src);
      return;
    }

    abertos.push({ el, doc });
    const estado = { pagina: 1, zoom: 1, ocupado: false, pendente: false };
    const barra = document.createElement("div");
    barra.className = "leitor-pdf__barra";
    const anterior = botao("‹", "Página anterior");
    const seguinte = botao("›", "Página seguinte");
    const contador = document.createElement("span");
    contador.className = "leitor-pdf__contador";
    const menos = botao("−", "Diminuir");
    const mais = botao("+", "Aumentar");
    const expandir = botao("⛶", "Ecrã inteiro");
    const espaco = document.createElement("span");
    espaco.className = "leitor-pdf__espaco";
    barra.append(anterior, contador, seguinte, espaco, menos, mais, expandir);

    const area = document.createElement("div");
    area.className = "leitor-pdf__area";
    area.tabIndex = 0;
    area.setAttribute("role", "img");
    area.setAttribute("aria-label", el.dataset.titulo || "Documento PDF");
    const tela = document.createElement("canvas");
    area.appendChild(tela);

    el.innerHTML = "";
    el.append(barra, area);
    el.dataset.estado = "pronto";

    async function desenhar() {
      // Uma renderização de cada vez; se pedirem outra a meio, repete no fim.
      if (estado.ocupado) {
        estado.pendente = true;
        return;
      }
      const largura = area.clientWidth;
      if (!largura) return; // escondido (details fechado)
      estado.ocupado = true; // antes do primeiro await, para não haver duas a meio
      try {
        const pagina = await doc.getPage(estado.pagina);
        const base = pagina.getViewport({ scale: 1 });
        const escala = (largura / base.width) * estado.zoom;
        let dpr = Math.min(window.devicePixelRatio || 1, 3);
        // O iOS recusa telas com mais de ~16,7 milhões de píxeis (fica em branco).
        const area_px = base.width * base.height * escala * escala * dpr * dpr;
        if (area_px > MAX_PIXEIS) dpr *= Math.sqrt(MAX_PIXEIS / area_px);
        const vista = pagina.getViewport({ scale: escala * dpr });
        tela.width = Math.floor(vista.width);
        tela.height = Math.floor(vista.height);
        tela.style.width = Math.floor(vista.width / dpr) + "px";
        tela.style.height = Math.floor(vista.height / dpr) + "px";
        await pagina.render({ canvasContext: tela.getContext("2d"), viewport: vista }).promise;
      } catch (e) {
        if (e && e.name !== "RenderingCancelledException") console.error("leitor-pdf:", e);
      } finally {
        estado.ocupado = false;
      }
      contador.textContent = `${estado.pagina} / ${doc.numPages}`;
      anterior.disabled = estado.pagina <= 1;
      seguinte.disabled = estado.pagina >= doc.numPages;
      menos.disabled = estado.zoom <= 0.5;
      mais.disabled = estado.zoom >= 4;
      if (estado.pendente) {
        estado.pendente = false;
        desenhar();
      }
    }

    const ir = (n) => {
      const destino = Math.min(Math.max(n, 1), doc.numPages);
      if (destino !== estado.pagina) {
        estado.pagina = destino;
        area.scrollTop = 0;
        desenhar();
      }
    };
    const zoom = (z) => {
      estado.zoom = Math.min(Math.max(Math.round(z * 100) / 100, 0.5), 4);
      desenhar();
    };
    const alternarExpandido = (ligar) => {
      const ligado = el.classList.toggle("leitor-pdf--expandido", ligar);
      document.documentElement.classList.toggle("leitor-pdf-aberto", ligado);
      expandir.textContent = ligado ? "✕" : "⛶";
      expandir.title = ligado ? "Fechar ecrã inteiro" : "Ecrã inteiro";
      expandir.setAttribute("aria-label", expandir.title);
      desenhar();
      if (ligado) area.focus();
    };

    anterior.addEventListener("click", () => ir(estado.pagina - 1));
    seguinte.addEventListener("click", () => ir(estado.pagina + 1));
    menos.addEventListener("click", () => zoom(estado.zoom - 0.25));
    mais.addEventListener("click", () => zoom(estado.zoom + 0.25));
    expandir.addEventListener("click", () => alternarExpandido());
    el.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowLeft" || ev.key === "PageUp") ir(estado.pagina - 1);
      else if (ev.key === "ArrowRight" || ev.key === "PageDown") ir(estado.pagina + 1);
      else if (ev.key === "Escape" && el.classList.contains("leitor-pdf--expandido"))
        alternarExpandido(false);
      else return;
      ev.preventDefault();
    });

    if ("ResizeObserver" in window) {
      let ultima = 0;
      new ResizeObserver(() => {
        if (area.clientWidth && area.clientWidth !== ultima) {
          ultima = area.clientWidth;
          desenhar();
        }
      }).observe(area);
    }
    desenhar();
  }

  function preparar() {
    document.documentElement.classList.remove("leitor-pdf-aberto");
    // Com navegação instantânea a página muda sem recarregar: libertar os
    // documentos (e a memória) dos leitores que já não estão no ecrã.
    for (let i = abertos.length - 1; i >= 0; i--) {
      if (!abertos[i].el.isConnected) {
        abertos[i].doc.destroy();
        abertos.splice(i, 1);
      }
    }
    document.querySelectorAll(".leitor-pdf:not([data-ligado])").forEach((el) => {
      el.dataset.ligado = "1";
      const detalhes = el.closest("details");
      if (detalhes && !detalhes.open) {
        detalhes.addEventListener("toggle", () => detalhes.open && iniciar(el));
      } else {
        // Já aberto (nos painéis de cada instrumento): só quando se vê, para
        // os painéis escondidos não descarregarem PDFs que ninguém pediu.
        quandoSeVe(el, () => iniciar(el));
      }
    });
  }

  if (typeof document$ !== "undefined") document$.subscribe(preparar);
  else document.addEventListener("DOMContentLoaded", preparar);
})();
