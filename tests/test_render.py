from biblioteca import render
from biblioteca.catalogo import Catalogo, Colecao, Ficheiro, Musica
from biblioteca.render import Contexto
from biblioteca.urls import url_ficheiro, url_pagina

CFG = {"base_url": "https://exemplo.test/material/"}


def _cat() -> Catalogo:
    cat = Catalogo(
        config=dict(CFG),
        instrumentos={"vozes": "Vozes", "bandolim": "Bandolim", "trompete": "Trompete"},
    )
    cat.musicas["essencia"] = Musica(
        slug="essencia",
        titulo="Essência",
        estado="repertorio",
        ficha={"tonalidade": "Am", "letra": "Pélvis"},
        ficheiros=[
            Ficheiro("guia", "Trompete 1", "musicas/essencia/guias/trompete/t1.pdf", "trompete"),
            Ficheiro("guia", "Bandolim", "musicas/essencia/guias/bandolim/b.pdf", "bandolim"),
            Ficheiro("guia", "Baixo", "musicas/essencia/guias/vozes/baixo.mp3", "vozes", "baixo"),
            Ficheiro("partitura", "Geral", "musicas/essencia/partitura/geral.pdf"),
            Ficheiro("audio", "Referência", "musicas/essencia/audio/ref.mp3"),
            Ficheiro("outro", "MuseScore", "musicas/essencia/partitura/geral.mscz"),
        ],
        drive=["GUIAS/Braguesa/Essência"],
    )
    cat.musicas["sonho"] = Musica(slug="sonho", titulo="Sonho", drive=["GUIAS/Bandolim/Sonho"])
    cat.musicas["fim"] = Musica(slug="fim", titulo="<Fim>")
    return cat


def test_url_ficheiro_e_variavel_de_ambiente(monkeypatch):
    assert url_ficheiro(CFG, "musicas/a/b c.pdf") == "https://exemplo.test/material/musicas/a/b%20c.pdf"
    monkeypatch.setenv("BIBLIOTECA_BASE_URL", "http://localhost:9000")
    assert url_ficheiro(CFG, "x/y.pdf") == "http://localhost:9000/x/y.pdf"


def test_url_pagina():
    assert url_pagina("", "musicas/essencia/index.md") == "/musicas/essencia/"
    assert url_pagina("/sub", "musicas/sonho/cifra.md") == "/sub/musicas/sonho/cifra/"


def test_material_leitores_por_extensao():
    html = render.material(_cat(), "essencia")
    assert 'class="leitor-pdf" data-src="https://exemplo.test/material/musicas/essencia/partitura/geral.pdf"' in html
    assert '<audio controls preload="none"' in html and "audio/ref.mp3" in html
    # extensão desconhecida: só descarregar, sem leitor
    linha = next(l for l in html.splitlines() if "geral.mscz" in l)
    assert "leitor-pdf" not in linha and "<audio" not in linha and "download" in linha
    assert "Descarregar MSCZ" in linha


def test_material_agrupa_guias_pela_ordem_do_vocabulario():
    cat = _cat()
    geral = render.material(cat, "essencia")
    # o material geral fica em "Material"; as guias vão para "Por instrumento"
    assert geral.index("### Partitura") < geral.index("### Áudio")
    assert "### Guias" not in geral and "GUIAS/Braguesa/Essência" in geral
    html = render.material_por_instrumento(cat, "essencia")
    assert html.startswith("## Por instrumento {#por-instrumento}")
    # as vozes num só painel (aqui só há baixos), antes dos outros instrumentos
    assert html.index('id="guias-vozes"') < html.index('id="guias-bandolim"') < html.index('id="guias-trompete"')
    assert "### Baixos {#guias-vozes-baixo .naipe" in html
    # escolha: um botão por instrumento (as vozes num só), sem "Todos"; o primeiro vem escolhido
    escolha = html[html.index('class="escolha-instrumento"'):html.index("</div>", html.index('class="escolha-instrumento"'))]
    assert ">Todos<" not in escolha and ">Baixos<" not in escolha
    assert escolha.index(">Vozes<") < escolha.index(">Bandolim<") < escolha.index(">Trompete<")
    assert 'data-instrumento="vozes" aria-pressed="true">Vozes<' in escolha
    assert 'data-instrumento="bandolim" aria-pressed="false">Bandolim<' in escolha
    assert '<div class="por-instrumento" id="guias-bandolim" data-instrumento="bandolim" data-nome="Bandolim" markdown>' in html


def test_por_instrumento_com_tablatura_e_percussao():
    cat = _cat()
    cat.instrumentos["percussao"] = "Percussão"
    extras = {
        "bandolim": [("Tablatura {#tablatura}", "TAB")],
        "percussao": [("Percussão {#percussao}", "TABELA")],
    }
    html = render.material_por_instrumento(cat, "essencia", extras)
    bandolim = html[html.index('id="guias-bandolim"'):html.index("</div>", html.index('id="guias-bandolim"'))]
    # a tablatura vem antes das guias, no painel do bandolim
    assert bandolim.index("### Tablatura {#tablatura}") < bandolim.index("### Guias")
    # a percussão tem painel (e botão) mesmo sem guias de percussão
    assert 'data-instrumento="percussao" aria-pressed="false">Percussão<' in html
    assert '<div class="por-instrumento" id="guias-percussao"' in html and "TABELA" in html
    # só material de instrumentos: não há secção "Material"
    cat.musicas["fim"] = Musica(slug="fim", titulo="Fim", ficheiros=[Ficheiro("guia", "B", "musicas/fim/b.mp3", "bandolim")])
    assert render.material(cat, "fim") == ""
    # um só instrumento: sem botões
    so_um = render.material_por_instrumento(cat, "fim")
    assert "escolha-instrumento" not in so_um and 'id="guias-bandolim"' in so_um
    assert render.material_por_instrumento(cat, "sonho") == ""  # sem nada de instrumentos


def test_escolha_do_meu_instrumento():
    html = render.escolha_do_meu_instrumento(_cat())
    assert 'id="o-meu-instrumento"' in html and '<option value="">Ainda não escolhi</option>' in html
    assert '<option value="vozes-medio-baixo">Médios baixos</option>' in html
    assert '<option value="bandolim">Bandolim</option>' in html
    assert 'value="vozes"' not in html  # "Outras vozes" não é um naipe que se escolha


def test_vozes_separadas_por_naipe():
    cat = _cat()
    fs = cat.musicas["essencia"].ficheiros
    fs.append(Ficheiro("guia", "Médios altos", "musicas/essencia/guias/vozes/ma.mp3", "vozes", "medio-alto"))
    fs.append(Ficheiro("guia", "Solista", "musicas/essencia/guias/vozes/solo.mp3", "vozes"))
    html = render.material_por_instrumento(cat, "essencia")
    # todos os naipes no mesmo painel, do mais agudo ao mais grave, para se
    # ouvirem sem trocar de botão; as guias sem naipe ficam em "Outras vozes"
    vozes = html[html.index('id="guias-vozes"'):html.index("</div>", html.index('id="guias-vozes"'))]
    assert vozes.index("{#guias-vozes-medio-alto") < vozes.index("{#guias-vozes-baixo") < vozes.index("{#guias-vozes-outras")
    assert "### Outras vozes" in vozes and "ma.mp3" in vozes and "solo.mp3" in vozes
    assert html.count('class="por-instrumento"') == 3  # vozes, bandolim, trompete
    # o naipe e a música já estão escritos por cima: saem do título de cada guia
    fs.append(Ficheiro("guia", "[MÉDIOS ALTOS] Essência", "musicas/essencia/guias/vozes/ma2.mp3", "vozes", "medio-alto"))
    html = render.material_por_instrumento(cat, "essencia")
    assert "<figcaption>Guia</figcaption>" in html and "Médios altos · Essência" not in html
    # também com os acentos decompostos (nomes de ficheiro do macOS)
    fs.append(Ficheiro("guia", "[Me\u0301dios Altos] Fim", "musicas/essencia/guias/vozes/ma3.mp3", "vozes", "medio-alto"))
    assert "<figcaption>Fim</figcaption>" in render.material_por_instrumento(cat, "essencia")
    ctx = Contexto(raiz_site="/sub", paginas={"musicas/essencia/index.md"})
    inst = render.por_instrumento(cat, ctx)
    vozes = inst[inst.index("<summary>Vozes"):inst.index("</details>", inst.index("<summary>Vozes"))]
    assert '<strong>Médios altos:</strong> <a href="/sub/musicas/essencia/#guias-vozes-medio-alto">' in vozes
    assert '<strong>Baixos:</strong> <a href="/sub/musicas/essencia/#guias-vozes-baixo">' in vozes
    assert '<strong>Outras vozes:</strong> <a href="/sub/musicas/essencia/#guias-vozes">' in vozes
    banda = inst[inst.index("<summary>Bandolim"):]
    assert '#guias-bandolim">' in banda


def test_material_sem_ficheiros_e_slug_inexistente():
    html = render.material(_cat(), "sonho")
    assert "Ainda sem material no manual" in html and "GUIAS/Bandolim/Sonho" in html
    assert "Música em falta no catálogo" in render.material(_cat(), "nao-existe")
    assert "Página sem música associada" in render.material(_cat(), None)
    assert "Música em falta no catálogo" in render.ficha(_cat(), "nao-existe")


def test_texto_do_catalogo_e_escapado():
    cat = _cat()
    cat.musicas["fim"].ficheiros.append(
        Ficheiro("partitura", '<script>x</script> "a"', "musicas/fim/partitura/p.pdf")
    )
    html = render.material(cat, "fim")
    assert "<script>" not in html and "&lt;script&gt;" in html
    ctx = Contexto(raiz_site="", paginas={"musicas/fim/index.md"})
    assert "&lt;Fim&gt;" in render.indice_musicas(cat, ctx)


def test_ficha():
    cat = _cat()
    html = render.ficha(cat, "essencia")
    # o tom, o tempo, a música, a letra e o arranjo estão na capa; a ficha fica com o resto
    assert "Em repertório" in html and "Tonalidade" not in html and "Letra" not in html
    cat.musicas["essencia"].ficha.update(musica="Alguém", arranjo="Outro", estreia="[2012](https://exemplo.test/x), numa ronda")
    html = render.ficha(cat, "essencia")
    assert '<tr><th>Estreia</th><td><a href="https://exemplo.test/x">2012</a>, numa ronda</td></tr>' in html
    assert "Música" not in html and "Arranjo" not in html
    # sem nada para mostrar, não há tabela: só a marca do sítio
    assert render.ficha(cat, "sonho").strip() == "<!--ficha-->"


def test_indice_e_uma_lista_alfabetica_filtrada_por_tipo():
    ctx = Contexto(raiz_site="/sub", paginas={"musicas/essencia/index.md", "musicas/essencia/cifra.md"})
    cat = _cat()
    cat.musicas["essencia"].classificacao = "original"
    html = render.indice_musicas(cat, ctx, gravadas={"essencia"})
    # só as músicas com página são ligações
    assert '<a class="estante__cartao" data-procura="essencia" data-estado="original" href="/sub/musicas/essencia/">' in html
    assert '<div class="estante__cartao" data-procura="sonho" data-estado="por-classificar">' in html
    # uma só lista, por ordem alfabética, sem a escolha "por tipo" / "A–Z"
    assert html.count('class="estante__grupo"') == 1 and "data-vista" not in html
    assert html.index('data-procura="essencia"') < html.index('data-procura="sonho"')
    # botões: todas, e um por tipo (originais primeiro, por classificar no fim), com a contagem
    assert 'data-estado="" aria-pressed="true">Todas<small>3</small></button>' in html
    assert html.index(">Originais<small>1</small>") < html.index(">Por classificar<small>2</small>")
    # o que quer dizer cada tipo, escrito por baixo dos botões (no telemóvel
    # não há "title" à vista); também para as que estão por classificar
    assert 'data-descricao="Música e letra da Tuna."' in html and 'title="' not in html
    assert 'data-estado="por-classificar" aria-pressed="false" data-descricao="Ainda sem tipo' in html
    assert '<p class="filtro-musicas__descricao" aria-live="polite" hidden></p>' in html
    # o tipo aparece no cartão
    assert '<span class="estante__tipo">Original</span><span class="estante__titulo">' in html
    assert 'class="filtro-musicas__texto"' in html
    # o que cada música tem
    essencia = html[html.index('data-procura="essencia"'):html.index("</a>", html.index('data-procura="essencia"'))]
    assert "Cifra" in essencia and "Ouvir" in essencia
    assert "Ainda sem material" in html[html.index('data-procura="sonho"'):]
    assert "&lt;Fim&gt;" in html  # o título é escapado


def test_por_instrumento():
    html = render.por_instrumento(_cat(), Contexto())
    bandolim = next(l for l in html.splitlines() if "Bandolim" in l and "<summary>" in l)
    assert "1 no manual, 1 só na Drive" in bandolim
    assert "Com guia no manual:</strong> Essência" in bandolim
    assert "Com guia só na Drive:</strong> Sonho" in bandolim


def test_estado_biblioteca():
    html = render.estado_biblioteca(_cat(), Contexto())
    assert "**3** músicas" in html and "**1** com material" in html and "**2** com pastas" in html
    assert "<code>GUIAS/Bandolim/Sonho</code>" in html


def test_estado_lista_as_letras_em_falta():
    from biblioteca.render import Contexto

    cat = _cat()
    html = render.estado_biblioteca(cat, Contexto(), sem_letra=["sonho"])
    assert "## Letras em falta" in html and "Sonho" in html
    assert "instrumental: true" in html  # explica como se marca uma instrumental
    assert "## Letras em falta" not in render.estado_biblioteca(cat, Contexto(), sem_letra=[])


def test_colecao():
    cat = _cat()
    assert "Colecção em falta" in render.colecao(cat, "x")
    cat.colecoes["cancioneiros"] = Colecao("cancioneiros", "Cancioneiros")
    assert "Ainda sem material" in render.colecao(cat, "cancioneiros")
    cat.colecoes["cancioneiros"].ficheiros.append(
        Ficheiro("outro", "Cancioneiro", "cancioneiros/actual.pdf")
    )
    assert "leitor-pdf" in render.colecao(cat, "cancioneiros")
    cat.colecoes["teoria"] = Colecao(
        "teoria", "Teoria", ficheiros=[Ficheiro("outro", "Escalas", "teoria/bandolim/escalas.pdf", "bandolim")]
    )
    assert "### Bandolim" in render.colecao(cat, "teoria")


def test_video_tocavel_e_nao_tocavel():
    cat = _cat()
    cat.musicas["fim"].ficheiros += [
        Ficheiro("guia", "Guia", "musicas/fim/guias/bandolim/guia.mp4", "bandolim"),
        Ficheiro("guia", "Antigo", "musicas/fim/guias/bandolim/antigo.avi", "bandolim"),
    ]
    html = render.material_por_instrumento(cat, "fim")
    assert '<video controls preload="none" playsinline src="https://exemplo.test/material/musicas/fim/guias/bandolim/guia.mp4"' in html
    linha = next(l for l in html.splitlines() if "antigo.avi" in l)
    assert "<video" not in linha and "Descarregar AVI" in linha


def test_classificacao_validada():
    from biblioteca import catalogo

    cat = _cat()
    cat.musicas["essencia"].classificacao = "cover"
    assert any("classificação 'cover' inválida" in e for e in catalogo.validar(cat))
    assert catalogo.musica_para_dict(cat.musicas["sonho"]).get("classificacao") is None


def test_titulos_das_guias_legiveis():
    t = render.titulo_legivel
    assert t("nem-as-paredes-confesso-3") == "Nem as paredes confesso 3"
    assert t("[BAIXOS] Flor e o Espinho") == "Baixos · Flor e o Espinho"
    assert t("DESEJO Viola 1, Viola 2") == "Desejo Viola 1, Viola 2"
    assert t("Una-Furtiva-Lagrima-bandolim-1-part.") == "Una Furtiva Lagrima bandolim 1 part"
    assert t("1ª Parte") == "1ª Parte" and t("Médios altos") == "Médios altos"


def test_onde_corrigir():
    from biblioteca import navegacao

    assert navegacao.onde_corrigir([], "/c/") == ""
    html = navegacao.onde_corrigir(
        [
            ("Ficha", "catalogo/musicas/sonho.yaml", "https://github.com/x/edit/main/catalogo/musicas/sonho.yaml"),
            ("Cifra", "no Cancioneiro da Tuna", None),
        ],
        "/raiz/como-contribuir/#encontrei-um-erro",
    )
    assert '<a href="https://github.com/x/edit/main/catalogo/musicas/sonho.yaml">Ficha</a>' in html
    assert "<code>catalogo/musicas/sonho.yaml</code>" in html
    assert "<li>Cifra: no Cancioneiro da Tuna</li>" in html  # sem ligação
    assert 'href="/raiz/como-contribuir/#encontrei-um-erro"' in html


def test_indice_de_pesquisa_sem_acentos():
    from biblioteca import navegacao

    indice = {
        "docs": [
            {"location": "musicas/ai-coracao/", "title": "Ai Coração", "text": "<p>Médios baixos e acordeão, 1ª voz</p>"},
            {"location": "x/", "title": "Sonho", "text": "<p>sem acentos aqui</p>"},
        ]
    }
    assert navegacao.indice_sem_acentos(indice) == 1
    texto = indice["docs"][0]["text"]
    assert texto.startswith("<p>Médios baixos e acordeão, 1ª voz</p>")  # o original fica igual
    assert texto.endswith('<p class="pesquisa-sem-acentos">coracao medios acordeao</p>')
    assert indice["docs"][1]["text"] == "<p>sem acentos aqui</p>"  # nada a acrescentar
    # os nomes de cada página (ex.: nomes alternativos) entram na entrada da página
    outro = {"docs": [{"location": "musicas/sonho/", "title": "Sonho", "text": "<p>x</p>"}]}
    assert navegacao.indice_sem_acentos(outro, {"musicas/sonho/": ["o sonho"]}) == 1
    assert outro["docs"][0]["text"].endswith('<p class="pesquisa-sem-acentos">o sonho</p>')


def test_caixas_fora_do_indice_de_pesquisa():
    from biblioteca import navegacao

    assert "data-search-exclude" in navegacao.vizinhas(("A", "/a/"), None)
    assert "data-search-exclude" in navegacao.onde_corrigir([("Ficha", "f.yaml", "https://x")], "/c/")


def test_titulos_sem_repetir_a_musica_nem_o_instrumento():
    curto = render.titulo_curto
    flor = ["A Flor e o Espinho"]
    assert curto("Flor e o Espinho - Bandolim", [*flor, "Bandolim"], "Guia") == "Guia"
    assert curto("Amor a Portugal bandolim 2", ["Amor a Portugal", "Bandolim"], "Guia") == "Guia 2"
    assert curto("Amor a Portugal Bandolim 1 part", ["Amor a Portugal", "Bandolim"], "Guia") == "Guia 1"
    assert curto("Contrabaixo", ["Amor a Portugal", "Contra-baixo"], "Guia") == "Guia"
    assert curto("Boémia Altos", ["Boémia", "Altos"], "Guia") == "Guia"
    # o que diz alguma coisa fica
    assert curto("1ª Parte", ["Sonho", "Pandeiretas"], "Guia") == "1ª Parte"
    assert curto("Acordeao com cifras", ["Amor a Portugal", "Acordeão"], "Guia") == "Com cifras"
    assert curto("Diz me se és meu - MB", ["Ai Coração", "Médios baixos"], "Guia") == "Diz me se és meu - MB"


def test_material_com_um_so_tipo_tem_um_so_titulo():
    cat = _cat()
    cat.musicas["fim"] = Musica(
        slug="fim", titulo="Fim", ficheiros=[Ficheiro("partitura", "Fim", "musicas/fim/fim.pdf")]
    )
    html = render.material(cat, "fim")
    assert html.startswith("\n## Partitura {#partitura}") and "## Material" not in html
    assert "<summary>Partitura completa" in html  # o título era o nome da música
    # dois tipos: "Material" com subtítulos
    assert "\n## Material\n" in render.material(cat, "essencia")
    # sem ficheiros: o aviso continua debaixo de "Material"
    assert render.material(cat, "sonho").startswith("\n## Material\n")


def test_painel_com_um_so_tipo_sem_titulo_repetido():
    cat = _cat()
    cat.instrumentos["percussao"] = "Percussão"
    html = render.material_por_instrumento(cat, "essencia", {"percussao": [("Percussão {#percussao}", "TABELA")]})
    trompete = html[html.index('id="guias-trompete"'):html.index("</div>", html.index('id="guias-trompete"'))]
    assert "### Guias" not in trompete  # o botão já diz Trompete
    assert "<summary>Partitura 1" in trompete  # "Trompete 1" em PDF: é uma pauta
    percussao = html[html.index('id="guias-percussao"'):html.index("</div>", html.index('id="guias-percussao"'))]
    assert '<span id="percussao"></span>' in percussao and "### Percussão" not in percussao
    # com dois tipos (tablatura + guias) ficam os subtítulos
    html = render.material_por_instrumento(cat, "essencia", {"bandolim": [("Tablatura {#tablatura}", "TAB")]})
    bandolim = html[html.index('id="guias-bandolim"'):html.index("</div>", html.index('id="guias-bandolim"'))]
    assert "### Tablatura {#tablatura}" in bandolim and "### Guias" in bandolim


def test_versao_nos_enderecos_dos_scripts(tmp_path):
    from biblioteca.urls import versionar_recursos

    (tmp_path / "_assets/javascripts").mkdir(parents=True)
    (tmp_path / "_assets/javascripts/biblioteca.js").write_text("um", encoding="utf-8")
    (tmp_path / "musicas/sonho").mkdir(parents=True)
    pagina = tmp_path / "musicas/sonho/index.html"
    pagina.write_text('<script src="../../_assets/javascripts/biblioteca.js"></script><a href="x.css">', encoding="utf-8")
    assert versionar_recursos(tmp_path) == 1
    html = pagina.read_text(encoding="utf-8")
    assert 'src="../../_assets/javascripts/biblioteca.js?v=' in html and 'href="x.css"' in html
    # outro conteúdo, outra versão
    v1 = html.split("?v=")[1][:10]
    (tmp_path / "_assets/javascripts/biblioteca.js").write_text("dois", encoding="utf-8")
    pagina.write_text('<script src="../../_assets/javascripts/biblioteca.js"></script>', encoding="utf-8")
    versionar_recursos(tmp_path)
    assert pagina.read_text(encoding="utf-8").split("?v=")[1][:10] != v1
