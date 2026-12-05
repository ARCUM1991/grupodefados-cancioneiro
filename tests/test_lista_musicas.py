from biblioteca import lista_musicas as lm

E = lm.Entrada
MS = [
    E("sonho", "Sonho", [], "arranjo", tom="Em", palco=31, ultima=2024, guias=7, cifra=True, capa="/c/e.webp", url="/m/sonho/"),
    E("boemia", "Boémia", [], "original", tom="D", palco=35, ultima=2023, cifra=True, url="/m/boemia/"),
    E("beijinho", "Beijinho", [], "", tom="D", cifra=True, url="/m/beijinho/"),
    E("canon-d", "Canon D", [], "versao", url="/m/canon-d/"),
    E("surdato", "'O surdato 'nnammurato", ["O' Surdato Innamurato"], "versao", url=""),
]

def test_procura_sem_acentos_e_com_outros_nomes():
    assert lm.procura(MS[1]) == "boemia"
    assert lm.procura(MS[4]) == "o surdato nnammurato o surdato innamurato"
    # um outro nome que só muda no acento não se repete
    assert lm.procura(E("x", "Nem às paredes confesso", ["Nem as paredes confesso"], "")) == "nem as paredes confesso"

def test_meta():
    assert lm.meta(MS[0]) == "31× em palco · 2024"
    assert lm.meta(MS[2]) == "cifra"
    assert lm.meta(E("x", "X", [], "", guias=1)) == "1 guia"
    assert lm.meta(E("x", "X", [], "", cifra=True, guias=4)) == "cifra · 4 guias"
    assert lm.meta(MS[3]) == "por preparar"

def test_seccoes_mais_tocadas():
    s = lm.seccoes(MS, "palco")
    assert [t for t, _ in s] == ["Já foram a palco", "Ainda não foram a palco"]
    assert [e.slug for e in s[0][1]] == ["boemia", "sonho"]
    assert [e.slug for e in s[1][1]] == ["beijinho", "canon-d", "surdato"]   # A–Z sem acentos nem pontuação

def test_seccoes_por_tom():
    s = lm.seccoes(MS, "tom")
    assert [t for t, _ in s] == ["Em D", "Em Em", "Sem tom nem cifra"]       # mais músicas primeiro; sem tom no fim
    assert [e.slug for e in s[0][1]] == ["beijinho", "boemia"]

def test_seccoes_az_e_numeros():
    # A–Z: uma secção por letra (sem acentos nem pontuação: «'O surdato» fica no O)
    assert [(t, [e.slug for e in es]) for t, es in lm.seccoes(MS, "az")] == [
        ("B", ["beijinho", "boemia"]), ("C", ["canon-d"]), ("O", ["surdato"]), ("S", ["sonho"])]
    assert lm.numeros(MS) == (5, 2, 3)

def test_pagina():
    html = lm.pagina(MS, ["/c/k.webp", "/c/t.webp", "/c/e.webp"])
    assert html.count('class="lista-musicas__vista"') == 3
    assert '<div class="lista-musicas__vista" data-ordem="palco">' in html
    assert html.count('data-procura="boemia"') == 3                         # um quadrado por ordem
    assert ('<a class="lista-musicas__quadrado" data-tipo="original" data-procura="boemia" href="/m/boemia/">') in html
    assert '<div class="lista-musicas__quadrado" data-tipo="versao" data-procura="o surdato' in html   # sem página: não é ligação
    assert '<span class="lista-musicas__tom" aria-hidden="true">D</span>' in html
    assert '<img class="lista-musicas__capa sem-lightbox" src="/c/e.webp" alt="" width="28" height="28" loading="lazy">' in html
    assert html.count('class="lista-musicas__leque') == 1 and html.count("<img") == 3 * 1 + 3   # leque + capa do Sonho em cada ordem
    assert "<dt>No manual</dt><dd>5</dd>" in html and "<dt>Em palco</dt><dd>2</dd>" in html and "<dt>Com cifra</dt><dd>3</dd>" in html
    assert 'aria-hidden="true">5</span>' in html                           # o número gigante de contorno
    assert html.count('type="search"') == 2                                 # faixa (computador) e barra (telemóvel)
    for k in ("palco", "tom", "az"):
        assert f'data-ordem="{k}" aria-pressed=' in html
    assert 'data-tipo="" aria-pressed="true">Todas' in html
    assert 'data-tipo="sem" ' in html and 'data-descricao="Música e letra da Tuna."' in html
    assert 'class="lista-musicas" data-search-exclude' in html
    assert "<h2>Já foram a palco <small>2 músicas</small></h2>" in html


def test_texto_do_catalogo_e_escapado():
    html = lm.pagina([E("fim", "<Fim>", ['"a"'], "", url='/m/fim/?a="b"')], [])
    assert "&lt;Fim&gt;" in html and "<Fim>" not in html and 'href="/m/fim/?a=&quot;b&quot;"' in html


def test_capas_do_leque_nao_se_ampliam():
    html = lm.pagina(MS, ["/c/k.webp"])
    assert '<img class="sem-lightbox" src="/c/k.webp" alt="">' in html


def test_titulo_dentro_da_faixa():
    # o título da página vem da navegação (mkdocs.yml); o h1 fica dentro da faixa, por cima das capas
    html = lm.pagina(MS, [])
    assert html.index('<div class="lista-musicas__faixa">') < html.index(
        '<p class="lista-musicas__sobre">Repertório da Tuna</p><h1 class="lista-musicas__titulo">Músicas</h1>')
    assert html.count("<h1") == 1


def test_tipos_fora_da_barra_presa():
    # a barra presa ao topo só leva a procura e a ordenação (no telemóvel ficaria alta demais)
    html = lm.pagina(MS, [])
    barra = html.split('<div class="lista-musicas__barra">')[1].split('<div class="lista-musicas__tipos"')[0]
    assert 'aria-label="Ordenar"' in barra and 'type="search"' in barra and "data-tipo" not in barra
    # a barra já fechou quando os tipos começam (os tipos não estão lá dentro)
    assert barra.count("<div") + 1 == barra.count("</div>")
    assert html.index('<div class="lista-musicas__tipos" role="group" aria-label="Tipo">') < html.index('class="lista-musicas__vista"')

def test_leque_fica_com_as_tres_capas_mais_recentes():
    # o CSS só dispõe três capas em leque: um quarto álbum não pode cair num canto
    html = lm.pagina(MS, ["/a.webp", "/b.webp", "/c.webp", "/d.webp"])
    leque = html.split('lista-musicas__leque')[1].split("</div>")[0]
    assert leque.count("<img") == 3 and "/a.webp" not in leque and "/d.webp" in leque

def test_nomes_dos_tipos_sao_os_do_resto_do_site():
    # os mesmos nomes da etiqueta e da página inicial (render.py); só «Sem tipo» é desta lista
    from biblioteca.render import CLASSIFICACAO_NOME, CLASSIFICACAO_PLURAL
    t = E("x", "X", [], "terceira-parte", url="/m/x/")
    html = lm.pagina([*MS, t], [])
    assert f'{CLASSIFICACAO_PLURAL["terceira-parte"]}<small>1</small>' in html
    assert f'<span class="lista-musicas__tipo">{CLASSIFICACAO_NOME["terceira-parte"].upper()}</span>' in html
    assert f'<span class="lista-musicas__tipo">{CLASSIFICACAO_NOME["versao"].upper()}</span>' in html
    assert "Sem tipo<small>1</small>" in html and '<span class="lista-musicas__tipo">SEM TIPO</span>' in html
    assert "3.ª parte<" not in html

def test_capas_pequenas_carregam_so_quando_se_veem():
    html = lm.pagina(MS, [])
    assert 'class="lista-musicas__capa sem-lightbox" src="/c/e.webp" alt="" width="28" height="28" loading="lazy"' in html

def test_descricao_e_estado_para_leitores_de_ecra():
    html = lm.pagina(MS, [])
    # a descrição fica sempre na página (vazia), para o leitor de ecrã anunciar o texto quando muda
    assert '<p class="lista-musicas__descricao" aria-live="polite"></p>' in html
    # e quantas músicas ficaram depois de procurar, só para leitores de ecrã
    assert '<p class="lista-musicas__resultado md-visually-hidden" role="status"></p>' in html


def test_az_por_letra_com_navegador():
    ms = [*MS, E("n1", "1 de Dezembro", [], "", url="/m/1/"), E("ep", "És Tu", [], "", url="/m/es-tu/")]
    assert [t for t, _ in lm.seccoes(ms, "az")] == ["B", "C", "E", "O", "S", "#"]      # números no fim
    html = lm.pagina(ms, [])
    az = html.split('<div class="lista-musicas__vista" data-ordem="az">')[1]
    assert '<section class="lista-musicas__seccao" id="letra-b"><h2>B <small>2 músicas</small></h2>' in az
    assert '<section class="lista-musicas__seccao" id="letra-num"><h2># <small>1 música</small></h2>' in az
    assert ('<nav class="lista-musicas__letras" aria-label="Ir para a letra">'
            '<a href="#letra-b">B</a><a href="#letra-c">C</a><a href="#letra-e">E</a>'
            '<a href="#letra-o">O</a><a href="#letra-s">S</a><a href="#letra-num">#</a></nav>') in az
    # só a ordem A–Z tem navegador e secções com âncora
    assert html.count('class="lista-musicas__letras"') == 1 and html.count('id="letra-') == 6
