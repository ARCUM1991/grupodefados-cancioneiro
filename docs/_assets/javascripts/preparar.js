// Cada ZIP tem uma ligação normal. Com JavaScript, verificar o ficheiro antes
// de o entregar ao navegador, sem guardar documentos na cache da aplicação.
(() => {
  let pedido = null;
  document$.subscribe(() => {
    const painel = document.querySelector("details.preparar");
    if (painel?.dataset.ligado) return;
    pedido?.abort();
    if (!painel) return;
    painel.dataset.ligado = "true";

    const opcoes = painel.querySelectorAll("a[download]");
    const estado = painel.querySelector("[role=status]");
    const cancelar = painel.querySelector(".preparar__cancelar");
    const limpar = painel.querySelector(".preparar__limpar");
    const chave = (a) => "gf-pedido:" + new URL(a.href).pathname;

    // O navegador não comunica se o utilizador guardou ou apagou a cópia.
    function actualizarHistorico() {
      limpar.hidden = true;
      for (const a of opcoes) {
        a.querySelector(".preparar__pedido")?.remove();
        let anterior;
        try { anterior = localStorage.getItem(chave(a)); } catch { continue; }
        if (!anterior) continue;
        limpar.hidden = false;
        const nota = document.createElement("span");
        nota.className = "preparar__pedido";
        nota.textContent = anterior === a.dataset.sha256
          ? "Já pediste esta versão"
          : "Versão nova desde o último pedido";
        a.append(nota);
      }
    }

    limpar.addEventListener("click", () => {
      try {
        for (const a of opcoes) localStorage.removeItem(chave(a));
        actualizarHistorico();
        estado.textContent = "Histórico limpo. Para remover os ficheiros, apaga a pasta e o ZIP no dispositivo.";
        opcoes[0].focus();
      } catch {
        estado.textContent = "O navegador não permitiu limpar o histórico.";
      }
    });
    cancelar.addEventListener("click", () => pedido?.abort());

    for (const a of opcoes) a.addEventListener("click", async (e) => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || !window.crypto?.subtle) return;
      e.preventDefault();
      if (pedido) return;
      const actual = pedido = new AbortController();
      estado.textContent = "A descarregar e verificar o ZIP…";
      cancelar.hidden = false;
      for (const opcao of opcoes) opcao.setAttribute("aria-disabled", "true");
      try {
        const resposta = await fetch(a.href, {
          signal: actual.signal, mode: "same-origin", redirect: "error", cache: "no-store"
        });
        if (!resposta.ok) throw new Error();
        const bytes = await resposta.arrayBuffer();
        if (bytes.byteLength !== Number(a.dataset.bytes)) throw new Error();
        const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
        const versao = Array.from(hash, (n) => n.toString(16).padStart(2, "0")).join("");
        if (versao !== a.dataset.sha256) throw new Error();
        if (actual.signal.aborted || !painel.isConnected) throw new Error();
        const guardar = document.createElement("a");
        guardar.href = URL.createObjectURL(new Blob([bytes], {type: "application/zip"}));
        guardar.download = a.download;
        guardar.click();
        setTimeout(() => URL.revokeObjectURL(guardar.href), 60000);
        estado.textContent = "ZIP verificado. Confirma que ficou guardado nas descargas do dispositivo.";
        try { localStorage.setItem(chave(a), versao); } catch { /* armazenamento opcional */ }
        actualizarHistorico();
      } catch {
        estado.textContent = actual.signal.aborted
          ? "Pedido cancelado."
          : "Não foi possível obter o ZIP completo. Confirma a ligação e volta a seleccionar o ficheiro.";
      } finally {
        if (pedido === actual) pedido = null;
        for (const opcao of opcoes) opcao.removeAttribute("aria-disabled");
        if (document.activeElement === cancelar) a.focus();
        cancelar.hidden = true;
      }
    });
    actualizarHistorico();
  });
})();
