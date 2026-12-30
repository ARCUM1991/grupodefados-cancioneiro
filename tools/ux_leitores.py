"""Verificações dos leitores no navegador. Chamadas por validar_ux.py."""
from pathlib import Path


def _barra_visivel(page):
    assert page.evaluate("""() => {
        const botoes = [...document.querySelectorAll('.cifra-barra :is(button,input)')];
        return document.documentElement.scrollWidth <= innerWidth && botoes.length > 0 &&
          botoes.every(botao => {
            const r = botao.getBoundingClientRect();
            const centro = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2);
            return r.width >= 24 && r.height >= 24 && r.left >= 0 && r.right <= innerWidth &&
                r.top >= 0 && r.bottom <= innerHeight && botao.contains(centro);
          });
    }"""), f"Comandos fora do ecrã em {page.url}, {page.viewport_size}"


def _largura_cifra(page):
    assert page.evaluate("""() => {
        const c = document.querySelector('.chords.cifra-pronta');
        const rect = c.getBoundingClientRect();
        return c.scrollWidth <= c.clientWidth && [...c.querySelectorAll('.chord .inner')].every(e => {
            const r = e.getBoundingClientRect();
            return r.width > 0 && r.left >= rect.left - 1 && r.right <= rect.right + 1;
        });
    }"""), f"Símbolo fora da cifra em {page.url}, {page.viewport_size}"


def verificar_palco_concerto(page, base_url):
    """Verificar a área de leitura entre as barras e a passagem da preferência de letra."""
    viewport = page.viewport_size
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "actuacoes/2027/2027-01-08-reitoria-da-universidade-do-minho/")
    page.locator("article ol li a").nth(1).click()
    palco = page.locator(".cifra-barra__palco")

    def tamanho():
        return page.locator(".chords").evaluate("c => getComputedStyle(c).fontSize")

    palco.wait_for()
    normal = tamanho()
    palco.click()
    for _ in range(2):
        page.locator(".cifra-barra__a-maior").click()
    ampliado = tamanho()
    assert ampliado != normal
    topo = page.locator(".palco-nav")
    percurso = (2, 3, 2, 3, 4, 5, 6, 7)
    for i, posicao in enumerate(percurso):
        topo.locator("b").filter(has_text=f"{posicao} de 7").wait_for()
        assert tamanho() == ampliado
        if i == 1:
            page.reload()
            topo.wait_for()
            assert tamanho() == ampliado
        tom = page.locator(".cifra-barra__tom")
        estimado = posicao in (3, 7)
        assert tom.locator(".cifra-barra__estimado").is_visible() == estimado
        assert ("Tom estimado" in tom.get_attribute("aria-label")) == estimado
        page.set_viewport_size({"width": 568, "height": 320})
        page.evaluate("document.fonts.ready")
        page.evaluate("window.scrollTo({top: document.documentElement.scrollHeight, behavior:'instant'})")
        _barra_visivel(page)
        _largura_cifra(page)
        assert page.evaluate("""() => {
            const topo = document.querySelector('.palco-nav').getBoundingClientRect().bottom;
            const fundo = document.querySelector('.cifra-barra').getBoundingClientRect().top;
            const c = document.querySelector('.chords');
            const r = new Range();
            const texto = document.createTreeWalker(c, NodeFilter.SHOW_TEXT);
            let ultima;
            while (texto.nextNode()) {
                if (!texto.currentNode.textContent.trim()) continue;
                r.selectNodeContents(texto.currentNode);
                for (const rect of r.getClientRects()) {
                    if (!ultima || rect.bottom > ultima.bottom) ultima = rect;
                }
            }
            return ultima && ultima.top >= topo && ultima.bottom <= fundo;
        }"""), f"Fim da cifra fora da área de leitura na posição {posicao}"
        page.set_viewport_size({"width": 390, "height": 844})
        if posicao < 7:
            sentido = "prev" if percurso[i + 1] < posicao else "next"
            topo.locator(f'[rel="{sentido}"]').click()
    page.keyboard.press("Escape")
    assert tamanho() == normal
    page.set_viewport_size(viewport)
    print("Palco · última linha nas seis cifras, tons estimados e tamanho ao mudar, voltar e recarregar")


def verificar(page, base_url):
    """Exercitar cada cifra e os estados de falha sem tocar áudio ou usar serviços externos."""
    viewport = page.viewport_size
    page.set_viewport_size({"width": 375, "height": 720})
    musicas = Path(__file__).resolve().parents[1] / "docs" / "musicas"
    cifras = sorted(musicas.glob("*/cifra.md"))
    assert cifras, "Nenhuma cifra para testar"
    palco = page.locator(".cifra-barra__palco")
    for cifra in cifras:
        page.goto(f"{base_url}musicas/{cifra.parent.name}/")
        palco.click()
        _barra_visivel(page)
        page.evaluate("document.fonts.ready")
        for ampliar in (False, True):
            if ampliar:
                page.evaluate("""() => {
                    const maior = document.querySelector('.cifra-barra__a-maior');
                    maior.click();
                    maior.click();
                }""")
            for largura, altura in [(320, 568), (390, 844)]:
                page.set_viewport_size({"width": largura, "height": altura})
                _largura_cifra(page)
        page.set_viewport_size({"width": 375, "height": 720})
        page.keyboard.press("Escape")
        assert palco.get_attribute("aria-pressed") == "false"
    page.set_viewport_size(viewport)
    verificar_palco_concerto(page, base_url)

    url = base_url + "musicas/a-meia-noite-ao-luar/"
    page.goto(url, wait_until="domcontentloaded")
    # Simular uma recusa mesmo que o navegador suporte Wake Lock.
    page.evaluate("""() => {
        Object.defineProperty(navigator, 'wakeLock', {
            configurable: true, value: { request: () => Promise.reject(new Error('recusado')) }
        });
    }""")
    palco.click()
    assert "pode apagar-se" in page.locator(".cifra-barra__ecra").inner_text()
    page.locator(".cifra-barra__a-maior").click()
    tom = page.locator(".cifra-barra__tom")
    for tecla in ("Enter", "Space"):
        page.get_by_role("button", name="Descer meio tom", exact=True).click()
        assert "tom--mudado" in tom.get_attribute("class")
        tom.press(tecla)
        assert "tom--mudado" not in tom.get_attribute("class")
    for largura, altura in [(320, 568), (390, 844), (430, 844), (480, 844), (481, 844), (568, 320)]:
        page.set_viewport_size({"width": largura, "height": altura})
        page.evaluate("window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'instant'})")
        _barra_visivel(page)
        assert page.evaluate("""() => document.querySelector('.chords').getBoundingClientRect().bottom
            <= document.querySelector('.cifra-barra').getBoundingClientRect().top""")
    page.locator(".cifra-barra__auto input").press("Escape")
    assert palco.get_attribute("aria-pressed") == "false"
    page.set_viewport_size(viewport)

    # O sistema também pode revogar uma permissão já concedida.
    page.evaluate("""() => {
        const pedido = new EventTarget();
        pedido.release = async () => pedido.dispatchEvent(new Event('release'));
        navigator.wakeLock.request = async () => pedido;
    }""")
    palco.click()
    assert "mantido ligado" in page.locator(".cifra-barra__ecra").inner_text()
    page.evaluate("async () => (await navigator.wakeLock.request()).release()")
    assert "pode apagar-se" in page.locator(".cifra-barra__ecra").inner_text()
    palco.press("Escape")

    pdf = page.locator("details.ficheiro--pdf").first
    if not pdf.evaluate("el => el.open"):
        pdf.locator("summary").click()
    abrir = pdf.locator('button[aria-label="Ecrã inteiro"]')
    abrir.click()
    dialogo = pdf.locator("dialog[open]")
    dialogo.wait_for()
    for tecla in ["Tab"] * 9 + ["Shift+Tab"] * 9:
        page.keyboard.press(tecla)
        assert dialogo.evaluate("el => el.contains(document.activeElement)")
    dialogo.get_by_role("link", name="Descarregar PDF").press("Escape")
    dialogo.wait_for(state="hidden")
    assert abrir.evaluate("el => el === document.activeElement")

    def bloquear(route):
        route.abort()

    padrao = "**/*markdown-it*"
    page.route(padrao, bloquear)
    try:
        page.goto(url, wait_until="domcontentloaded")
        page.locator(".cifra-simples").wait_for()
        assert page.locator(".cifra-aviso a[download]").is_visible()
    finally:
        page.unroute(padrao, bloquear)
    page.locator(".cifra-aviso button").click()
    palco.wait_for()
    assert palco.count() == 1
    print(f"Leitores: {len(cifras)} cifras, palco, teclado, recusa de bloqueio, PDF e recuperação.")
