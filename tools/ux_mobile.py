"""Interacções da pesquisa e do catálogo em ecrãs estreitos."""
from playwright.sync_api import expect


def verificar(p, base):
    p.set_viewport_size({"width": 320, "height": 568})
    p.goto(base)
    p.evaluate("document.fonts.ready")
    assert p.locator(".inicio__linha > span").first.evaluate("""el => {
        const texto = document.createRange();
        texto.selectNodeContents(el);
        return texto.getClientRects().length === 1 && el.scrollWidth <= el.clientWidth;
    }"""), "Título da capa cortado ou partido"
    lupa = p.locator(".cabecalho-pesquisa")
    lupa.click()
    p.locator(".md-search__input").fill("Concerto de 35 anos da ARCUM")
    for largura in (320, 390, 430, 568):
        p.set_viewport_size({"width": largura, "height": 568})
        expect(p.locator(".paletas")).to_be_hidden()
        expect(p.locator(".configuracoes")).to_be_hidden()
        p.wait_for_function("""() => document.elementFromPoint(innerWidth - 120, 24)
            === document.querySelector('.md-search__input')""")
    p.keyboard.press("Escape")
    expect(lupa).to_be_focused()
    expect(p.locator(".paletas")).to_be_visible()
    expect(p.locator(".configuracoes")).to_be_visible()

    p.set_viewport_size({"width": 320, "height": 568})
    p.locator(".localizador__texto").fill("fa")
    segunda = p.locator(".localizador__resultados [role=option]").nth(1)
    expect(segunda).to_be_in_viewport(ratio=1)
    # Simular o espaço restante ao abrir o teclado virtual.
    p.set_viewport_size({"width": 320, "height": 265})
    expect(segunda).to_be_in_viewport(ratio=1)

    p.set_viewport_size({"width": 320, "height": 568})
    p.goto(base + "musicas/")
    tipos = p.locator(".lista-musicas__tipos button")
    expect(tipos).to_have_count(4)
    for largura in (320, 390):
        p.set_viewport_size({"width": largura, "height": 844})
        assert tipos.evaluate_all("""bs => bs.every(b => {
            const r = b.getBoundingClientRect();
            return r.left >= 0 && r.right <= innerWidth && r.height >= 44 && b.scrollWidth <= b.clientWidth;
        })"""), largura

    caixa = p.locator(".lista-musicas__procura:visible input")
    cartoes = p.locator(".lista-musicas__quadrado:visible")
    painel = p.locator(".lista-musicas__material summary")
    painel.click()
    p.locator(".lista-musicas__formato").select_option("cd")
    p.locator(".lista-musicas__instrumento").select_option("guitarras")
    painel.click()
    caixa.fill("fa")
    expect(cartoes).to_have_count(0)
    p.get_by_role("button", name="Remover filtros").click()
    expect(caixa).to_be_focused()
    expect(caixa).to_have_value("fa")
    expect(cartoes).to_have_count(9)
    painel.click()
    p.get_by_role("button", name="Limpar tudo").click()
    expect(caixa).to_have_value("")
    expect(cartoes).to_have_count(54)
    painel.click()

    p.evaluate("window.scrollTo({top: 2500, behavior:'instant'})")
    p.locator(".lista-musicas__barra--presa").wait_for()
    p.evaluate("window.scrollTo({top: 2000, behavior:'instant'})")
    expect(p.locator(".md-top")).to_be_hidden()
    r = caixa.bounding_box()
    p.mouse.click(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
    expect(caixa).to_be_focused()
    assert p.evaluate("window.scrollY") == 2000

    p.set_viewport_size({"width": 568, "height": 320})
    p.locator('.lista-musicas__letras a[href$="#letra-f"]').click()
    p.wait_for_function("""() => {
        const rect = s => document.querySelector(s).getBoundingClientRect();
        const nome = rect('#letra-f .lista-musicas__nome');
        return nome.top >= rect('.lista-musicas__barra').bottom &&
               nome.bottom <= rect('.lista-musicas__letras').top;
    }""")
    print("Telemóvel · pesquisa global, sugestões, filtros, pesquisa fixa e títulos em paisagem")
