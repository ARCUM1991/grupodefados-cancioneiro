"""Verificações de interface sobre o site compilado. Não contacta serviços externos."""
import argparse
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlparse
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

from servir_site import Handler
from ux_leitores import verificar as verificar_leitores


@contextmanager
def servir(site_url):
    prefixo = urlparse(site_url).path.rstrip("/")

    class Local(Handler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if not self.path.startswith(prefixo + "/"):
                self.send_error(404)
                return
            self.path = self.path[len(prefixo):]
            super().do_GET()

    with ThreadingHTTPServer(("127.0.0.1", 0), Local) as servidor:
        thread = Thread(target=servidor.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{servidor.server_port}{prefixo}/"
        finally:
            servidor.shutdown()
            thread.join()


CONCERTO = "actuacoes/2027/2027-01-08-reitoria-da-universidade-do-minho/"


def concerto(p, base):
    # A capa só destaca o próximo concerto enquanto a data não tiver passado.
    p.goto(base)
    bilhete = p.locator(".proxima")
    if bilhete.count() and bilhete.get_attribute("href").endswith(CONCERTO + "#repertorio"):
        bilhete.click()
    else:
        p.goto(base + CONCERTO)
    lista = p.locator("article ol li a")
    expect(lista).to_have_count(7)
    urls = lista.evaluate_all("as => as.map(a => a.href)")
    lista.first.click()
    for i, url in enumerate(urls, 1):
        expect(p).to_have_url(url)
        if i == 3:
            p.wait_for_load_state("load")
            p.reload()
        nav = p.get_by_role("navigation", name="Repertório antes da música")
        expect(p.get_by_role("navigation", name="Repertório depois da música")).to_be_visible()
        expect(nav.locator("b")).to_have_text(f"{i} de 7" + (" (opcional)" if i == 6 else ""))
        if i == 2:
            p.locator(".cifra-barra__palco").click()
            expect(nav).to_be_hidden()
            p.keyboard.press("Escape")
            expect(nav).to_be_visible()
        if i < 7:
            nav.locator('[rel="next"]').click()
        else:
            expect(nav.locator('[rel="next"]')).to_have_count(0)
            nav.locator(".ordem-actuacao__lista").click()
    expect(p).to_have_url(base + CONCERTO + "#repertorio")
    p.locator("details.preparar summary").click()
    opcoes = p.locator(".preparar__opcoes a[download]")
    expect(opcoes).to_have_count(2)
    for opcao in opcoes.all():
        with p.expect_download() as pedido:
            opcao.click()
        with ZipFile(pedido.value.path()) as pacote:
            assert pacote.testzip() is None
            assert "index.html" in pacote.namelist()
    # Repetir em palco, incluindo a peça instrumental e uma recarga a meio.
    lista.first.click()
    p.locator(".cifra-barra__palco").click()
    topo = p.locator(".palco-nav")
    for i, url in enumerate(urls, 1):
        expect(p).to_have_url(url + "&palco=1")
        if i == 3:
            p.wait_for_load_state("load")
            p.reload()
        expect(topo.locator("b")).to_have_text(f"{i} de 7" + (" (opcional)" if i == 6 else ""))
        expect(p.get_by_role("heading", level=1)).to_have_count(1)
        expect(p.locator(".cifra-barra__palco")).to_have_attribute("aria-pressed", "true")
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if i < 7:
            topo.locator('[rel="next"]').click()
    topo.locator(".ordem-actuacao__lista").click()
    expect(p).to_have_url(base + CONCERTO + "#repertorio")
    expect(p.locator("body.palco")).to_have_count(0)
    print("Concerto · sete entradas em ambos os modos, regresso e duas descargas verificadas")


def teclado(p, base):
    p.goto(base)
    p.keyboard.press("Tab")
    salto = p.get_by_role("link", name="Ir para o conteúdo")
    expect(salto).to_be_focused()
    salto.press("Enter")
    expect(p.locator("article.md-content__inner")).to_be_focused()
    expect(p).to_have_url(base)
    expect(p.get_by_role("banner").get_by_role("progressbar")).to_have_count(1)

    abrir = p.get_by_role("button", name="Abrir menu")
    for tecla in ("Enter", "Space"):
        abrir.press(tecla)
        menu = p.get_by_role("dialog", name="Menu principal")
        fechar = menu.get_by_role("button", name="Fechar menu")
        expect(fechar).to_be_focused()
        p.keyboard.press("Shift+Tab")
        expect(menu.get_by_role("link").last).to_be_focused()
        p.keyboard.press("Tab")
        expect(fechar).to_be_focused()
        p.keyboard.press("Escape" if tecla == "Enter" else "Enter")
        expect(abrir).to_be_focused()
        expect(abrir).to_have_attribute("aria-expanded", "false")

    procurar = p.get_by_role("button", name="Procurar no cancioneiro")
    procurar.press("Enter")
    campo = p.locator(".md-search__input")
    expect(campo).to_be_focused()
    expect(p.locator(".md-search-result__meta")).to_have_text("Escreve para procurar", timeout=15000)
    campo.fill("fado")
    resultado = p.locator(".md-search-result__link").first
    expect(resultado).to_be_visible()
    campo.press("Tab")
    expect(resultado).to_be_focused()
    p.keyboard.press("Shift+Tab")
    expect(campo).to_be_focused()
    p.keyboard.press("Escape")
    expect(procurar).to_be_focused()

    p.goto(base + "musicas/minho-encantador/partitura/")
    expect(p.locator(".pi__tocar")).to_be_enabled(timeout=15000)
    for parte in ("pistas", "estudar", "vista"):
        botao = p.locator(".pi__abrir-" + parte)
        botao.press("Enter")
        expect(p.locator(".pi__fechar")).to_be_focused()
        expect(p.locator(".pi__painel")).to_have_accessible_name(parte.capitalize())
        p.keyboard.press("Shift+Tab")
        assert p.locator(".pi__painel").evaluate("el => el.contains(document.activeElement)")
        p.keyboard.press("Escape")
        expect(botao).to_be_focused()
        expect(botao).to_have_attribute("aria-expanded", "false")
    print("Teclado · salto, menu, pesquisa e painéis da partitura")


def pesquisa(p, base):
    p.goto(base)
    fotos = p.locator(".inicio__parede img")
    assert fotos.count() and fotos.evaluate_all("""imgs => imgs.every(i =>
      i.loading === 'lazy' && i.fetchPriority === 'low' && i.src.includes('/_assets/images/capa/'))""")
    campo = p.locator(".localizador__texto")
    campo.fill("fa")
    opcoes = p.locator(".localizador__resultados [role=option]")
    expect(opcoes).to_have_count(9)
    campo.press("ArrowUp")
    expect(opcoes.last).to_have_attribute("aria-selected", "true")
    expect(campo).to_have_attribute("aria-activedescendant", opcoes.last.get_attribute("id"))
    campo.press("Tab")
    expect(p.locator(".localizador__resultados")).to_be_hidden()
    campo.fill("fado")
    campo.press("ArrowDown")
    expect(opcoes.first).to_have_attribute("aria-selected", "true")
    campo.press("Escape")
    expect(p.locator(".localizador__resultados")).to_be_hidden()
    falhas = p.evaluate("""() => {
      const campo = document.querySelector('.localizador__texto');
      const entradas = JSON.parse(document.querySelector('.localizador__dados').textContent);
      return entradas.filter(d => {
        campo.value = d.t;
        campo.dispatchEvent(new Event('input', {bubbles:true}));
        return !Array.from(document.querySelectorAll('.localizador__resultados a'))
          .some(a => a.href === new URL(d.u, location.href).href);
      }).map(d => d.u);
    }""")
    assert not falhas, falhas
    p.goto(base + "actuacoes/")
    datas = p.evaluate(r"""() => {
      const campo = document.querySelector('.actuacoes input');
      const itens = [...document.querySelectorAll('.actuacoes li[data-data]')].filter(e => e.dataset.data);
      for (const item of itens) {
        const [ano,mes,dia] = item.dataset.data.split('-');
        for (const data of [item.dataset.data, dia+'/'+mes+'/'+ano, (+dia)+'/'+(+mes)+'/'+ano]) {
          campo.value = data;
          campo.dispatchEvent(new Event('input', {bubbles:true}));
          if (item.hidden || itens.some(e => !e.hidden && e.dataset.data !== item.dataset.data))
            throw new Error(data);
        }
      }
      return itens.length;
    }""")
    assert datas >= 33
    print(f"Pesquisa · títulos, teclado e {datas} datas em três formatos")


def catalogo(p, base):
    p.goto(base + "musicas/")
    caixa = p.locator(".lista-musicas__procura:visible input")
    cartoes = p.locator(".lista-musicas__quadrado:visible")
    caixa.fill("fa")
    expect(cartoes).to_have_count(9)
    cartoes.first.click()
    expect(p.locator(".correccao")).to_have_count(1)
    expect(p.locator("nav.vizinhas")).to_be_visible()
    expect(p.locator("nav.ordem-actuacao")).to_have_count(0)
    p.go_back()
    expect(caixa).to_have_value("fa")
    expect(cartoes).to_have_count(9)
    expect(cartoes.first).to_be_focused()
    caixa.fill("")
    p.locator(".lista-musicas__material summary").click()
    for valor, total in [("cifra", 34), ("pdf", 36), ("partitura", 18), ("cd", 12)]:
        p.locator(".lista-musicas__formato").select_option(valor)
        expect(cartoes).to_have_count(total)
    p.locator(".lista-musicas__limpar").click()
    expect(cartoes).to_have_count(54)
    for valor, total in [("guitarra-portuguesa", 17), ("guitarras", 11)]:
        p.locator(".lista-musicas__instrumento").select_option(valor)
        expect(cartoes).to_have_count(total)
    p.goto(base)
    p.locator('.montra a[href$="#partituras"]').click()
    expect(p.locator(".indice-partituras a")).to_have_count(18)
    expect(p.locator('.instrumento a[href*="#guias-"]')).to_have_count(28)
    print("Catálogo · regresso, filtros, 18 partituras e 28 painéis")


def correccao(p, base):
    url = base + "musicas/asas-brancas/"
    p.goto(url + "?origem=teste")
    painel = p.locator(".correccao")
    painel.locator("summary").click()
    expect(painel.locator("button")).to_be_disabled()
    painel.locator("select").select_option(label="Título ou créditos")
    painel.locator("textarea").first.fill("Teste de revisão")
    # Simular a cópia e a recusa sem modificar a área de transferência do computador.
    p.evaluate("() => { navigator.clipboard.writeText = async s => window.copia = s }")
    painel.locator("button").click()
    assert p.evaluate("window.copia") == f"Asas Brancas · Título ou créditos\n{url}\nTeste de revisão"
    p.evaluate("() => { navigator.clipboard.writeText = async () => { throw Error() } }")
    painel.locator("button").click()
    expect(painel.locator("[readonly]")).to_have_value(p.evaluate("window.copia"))
    expect(painel.locator("[readonly]")).to_be_focused()
    print("Revisão editorial · rascunho local e cópia manual")


def indices(p, base):
    for w, h in [(320, 568), (390, 844), (568, 320)]:
        p.set_viewport_size({"width": w, "height": h})
        for caminho, selector in [("actuacoes/", ".festivais-anos__nav"), ("musicas/", ".lista-musicas__letras")]:
            p.goto(base + caminho)
            p.evaluate("window.scrollTo({top: 900, behavior:'instant'})")
            alvos = p.locator(selector + " a:visible")
            expect(alvos.first).to_be_visible()
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert alvos.evaluate_all("""as => as.every(a => {
                const r=a.getBoundingClientRect();
                return r.width>=24 && r.height>=24 && a.contains(document.elementFromPoint(
                  r.x+r.width/2, r.y+r.height/2));
            })"""), (caminho, w)
    p.set_viewport_size({"width": 390, "height": 844})
    print("Índices · área e acesso por toque em retrato e paisagem")


def contraste(p, base):
    minimos = {}
    # O canvas também converte color-mix() para sRGB. Aqui todos os fundos
    # escolhidos são opacos. O axe e a inspeção visual complementam esta amostra.
    def medir(texto, fundo, pseudo=None, propriedade="color"):
        resultados = p.evaluate("""([texto, fundo, pseudo, propriedade]) => {
          const el = document.querySelector(texto);
          const bg = document.querySelector(fundo);
          const ctx = document.createElement('canvas').getContext('2d');
          const lum = cor => {
            ctx.clearRect(0,0,1,1);
            ctx.fillStyle = cor;
            ctx.fillRect(0,0,1,1);
            const [r,g,b,a] = ctx.getImageData(0,0,1,1).data;
            if (a !== 255) throw Error('Cor não opaca: '+cor);
            const linear = n => n/255 <= .04045 ? n/3294.6 : ((n/255+.055)/1.055)**2.4;
            return .2126*linear(r)+.7152*linear(g)+.0722*linear(b);
          };
          return [...document.querySelectorAll('input[name="gf-paleta"]')].map(radio => {
            document.documentElement.dataset.paleta=radio.value;
            const estilo = getComputedStyle(el,pseudo);
            if (+estilo.opacity !== 1 || (propriedade === 'outlineColor' && estilo.outlineStyle === 'none')) throw Error(texto);
            const t=lum(estilo[propriedade]), f=lum(getComputedStyle(bg).backgroundColor);
            return (Math.max(t,f)+.05)/(Math.min(t,f)+.05);
          });
        }""", [texto, fundo, pseudo, propriedade])
        limite = 3 if propriedade in ("outlineColor", "borderTopColor", "stroke") else 4.5
        assert len(resultados) == 5 and min(resultados) >= limite, (texto, resultados)
        chave = f"{texto}{pseudo or ''} ({propriedade})"
        minimos[chave] = min(minimos.get(chave, 21), *resultados)

    for modo in ("dark", "light"):
        p.goto(base + CONCERTO)
        if modo == "light":
            p.locator('label[title="Mudar para modo claro"]').click()
        expect(p.locator("body")).to_have_attribute("data-md-color-scheme", "slate" if modo == "dark" else "default")
        medir(".actuacao__data", "body")
        p.goto(base + "actuacoes/")
        medir(".actuacoes input", ".actuacoes input", "::placeholder")
        medir(".actuacoes input", "body", propriedade="borderTopColor")
        medir(".festivais-anos__seccao h2 small", "body")
        p.goto(base + "musicas/")
        barra = ".lista-musicas__procura--barra"
        p.locator(barra + " input").focus()
        medir(barra + " input", barra, "::placeholder")
        medir(barra, "body", propriedade="outlineColor")
        medir(barra, barra, propriedade="borderTopColor")
        p.goto(base)
        p.locator(".localizador__texto").fill("fa")
        medir(".localizador__tudo button", ".localizador__resultados")
        medir(".localizador__resultados small", ".localizador__resultados")
        p.goto(base + "404.html")
        p.add_style_tag(content="* {transition: none !important}")
        medir(".md-button--primary", ".md-button--primary")
        p.locator(".md-button--primary").focus()
        medir(".md-button--primary", ".md-button--primary")
        p.locator(".md-button--primary").hover()
        medir(".md-button--primary", ".md-button--primary")
        p.set_viewport_size({"width": 1366, "height": 900})
        p.goto(base + "musicas/")
        p.add_style_tag(content="* {transition: none !important}")
        cartao = ".lista-musicas__vista[data-ordem='az'] .lista-musicas__quadrado[data-tipo='cd']"
        p.locator(cartao).first.focus()
        expect(p.locator(cartao).first).to_be_focused()
        medir(cartao + " .lista-musicas__nome", cartao)
        faixa = ".lista-musicas__procura--faixa"
        medir(faixa + " kbd", faixa)
        p.goto(base)
        p.locator(".md-search__input").click()
        p.locator(".md-search__input").fill("fado")
        expect(p.locator(".md-search__suggest")).to_have_css("opacity", "1")
        medir(".md-search__suggest", ".md-search__form")
        p.goto(base + "musicas/a-porta-do-minho/")
        p.add_style_tag(content="* {transition: none !important}")
        medir(".pp__cartao-titulo", ".pp__cartao")
        medir(".pp__cartao-texto", ".pp__cartao")
        p.locator(".pp__cartao").hover()
        medir(".pp__cartao-texto", ".pp__cartao")
        p.goto(base + "musicas/rapsodia-minhota/")
        p.locator(".audio-cd svg text").first.wait_for(state="attached")
        medir(".audio-cd svg text", ".audio-cd", propriedade="fill")
        for modelo in ("periodicidade", "batidas", "plp"):
            medir(f'[data-modelo="{modelo}"] .audio-cd__curva--estimada', ".audio-cd", propriedade="stroke")
        p.goto(base + "musicas/minho-encantador/partitura/")
        botao = p.locator(".pb--forte")
        expect(botao).to_be_enabled(timeout=15000)
        p.add_style_tag(content="* {transition: none !important}")
        medir(".pb--forte .pb__texto", ".pb--forte")
        botao.focus()
        medir(".pb--forte .pb__texto", ".pb--forte")
        botao.hover()
        medir(".pb--forte .pb__texto", ".pb--forte")
        p.set_viewport_size({"width": 390, "height": 844})
    print("Contraste · mínimos em cinco paletas e dois temas",
          {k: round(v, 2) for k, v in minimos.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-url", default="/", help="Mesmo endereço utilizado na compilação")
    parser.add_argument("--canal", help="Por exemplo, chrome para usar o navegador instalado")
    args = parser.parse_args()
    with servir(args.site_url) as base, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.canal)
        try:
            for teste in [concerto, teclado, pesquisa, catalogo, correccao, indices, contraste, verificar_leitores]:
                p = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark",
                                     locale="pt-PT", reduced_motion="reduce")
                p.set_default_timeout(10000)
                p.set_default_navigation_timeout(30000)
                p.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
                erros = []
                p.on("pageerror", lambda e: erros.append(str(e)))
                teste(p, base)
                assert not erros, (teste.__name__, erros)
                p.close()
        finally:
            browser.close()


if __name__ == "__main__":
    main()
