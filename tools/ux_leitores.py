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


def verificar(page, base_url):
    """Exercitar cada cifra e os estados de falha sem tocar áudio ou usar serviços externos."""
    viewport = page.viewport_size
    page.set_viewport_size({"width": 375, "height": 720})
    musicas = Path(__file__).resolve().parents[1] / "docs" / "musicas"
    cifras = sorted(musicas.glob("*/cifra.md"))
    assert cifras, "Nenhuma cifra para testar"
    palco = page.locator(".cifra-barra__palco")
    for cifra in cifras:
        page.goto(f"{base_url}musicas/{cifra.parent.name}/", wait_until="domcontentloaded")
        palco.click()
        _barra_visivel(page)
        page.keyboard.press("Escape")
        assert palco.get_attribute("aria-pressed") == "false"

    # Os símbolos no fim da linha devem caber ou permitir deslocação por teclado.
    page.set_viewport_size({"width": 320, "height": 640})
    page.goto(base_url + "musicas/samaritana/")
    for em_palco in (False, True):
        if em_palco:
            palco.click()
        page.evaluate("() => document.fonts.ready")
        page.wait_for_function("""() => {
            const cifra = document.querySelector('.chords.cifra-pronta');
            return cifra && (cifra.scrollWidth <= cifra.clientWidth ||
                (cifra.tabIndex === 0 && cifra.getAttribute('aria-label')));
        }""")
    page.keyboard.press("Escape")
    page.set_viewport_size(viewport)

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
