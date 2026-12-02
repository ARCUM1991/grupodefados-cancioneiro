from biblioteca import capa_musica as c


def test_legivel():
    assert c.legivel("Bbm") == "B♭m"
    assert c.legivel("F#m") == "F♯m"
    assert c.legivel("B") == "B"


def test_tom_da_cifra_e_a_fundamental_com_menor():
    assert c.tom_da_cifra("SOLISTA\n\n[E]Linha [A]outra\n") == "E"
    assert c.tom_da_cifra("[Am7/G|x02010]Linha\n") == "Am"
    assert c.tom_da_cifra("[Cmaj7]Linha\n") == "C"
    assert c.tom_da_cifra("[F#m]Linha\n") == "F#m"
    assert c.tom_da_cifra("Sem acordes\n") == ""


def test_tom_do_catalogo_ganha_a_cifra():
    assert c.tom({"tonalidade": "Bbm"}, "[E]x") == ("B♭m", "Tom")
    assert c.tom({}, "[E]x") == ("E", "Cifra em")
    assert c.tom({}, None) == ("", "")


def test_titulo_curto():
    assert c.titulo_curto("Alborada Minhota")           # 16 caracteres, palavras até 9
    assert c.titulo_curto("Ai Coração")
    assert not c.titulo_curto("Adeus é Sempre Adeus")   # 20 caracteres
    assert not c.titulo_curto("Hermanamiento")          # palavra de 13 letras


def test_sobrescrito():
    assert c.sobrescrito("original") == "Original da Tuna"
    assert c.sobrescrito("versao") == "Versão"
    assert c.sobrescrito("terceira-parte") == "Terceira parte"
    assert c.sobrescrito("") == ""                       # «Por classificar» não aparece


def test_creditos_juntam_rotulos_com_o_mesmo_valor():
    assert c.creditos({"musica": "Gago", "letra": "Gago", "arranjo": "Gago"}) == (
        '<p class="musica-capa__creditos">Música, letra e arranjo: Gago</p>')
    assert c.creditos({"musica": "Tradicional", "letra": "Pélvis (estrofes) / Kaga nisso (refrão)"}) == (
        '<p class="musica-capa__creditos">Música: Tradicional · Letra: Pélvis (estrofes) / Kaga nisso (refrão)</p>')
    assert c.creditos({}) == ""


def test_creditos_mantem_ligacoes():
    out = c.creditos({"musica": "[O Meu Amor Mariñeiro, de Fuxan os Ventos](https://exemplo.pt/x)"})
    assert '<a href="https://exemplo.pt/x">O Meu Amor Mariñeiro, de Fuxan os Ventos</a>' in out


def test_factos_ate_tres_pela_ordem():
    d = c.DadosCapa(ficha={"estreia": "2012 — I Noites de Ronda"},
                    tom="B♭m", rotulo_tom="Tom", anos_em_palco=[2012, 2013, 2024])
    assert c.factos(d) == [("Tom", "B♭m"), ("Estreia", "2012"), ("Em palco", "3 vezes")]
    d = c.DadosCapa(tom="E", rotulo_tom="Cifra em", anos_em_palco=[2003] + [2010] * 32 + [2024])
    assert c.factos(d) == [("Cifra em", "E"), ("Em palco", "34 vezes"), ("Desde", "2003")]
    d = c.DadosCapa(anos_em_palco=[2023, 2024, 2024])
    assert c.factos(d) == [("Em palco", "3 vezes"), ("Desde", "2023"), ("Última vez", "2024")]


def test_factos_casos_pobres():
    assert c.factos(c.DadosCapa()) == []
    assert c.factos(c.DadosCapa(anos_em_palco=[2024])) == [("Em palco", "1 vez"), ("Última vez", "2024")]
    assert c.factos(c.DadosCapa(ficha={"estreia": "numa noite de ronda"})) == []


def test_capa_completa():
    d = c.DadosCapa(classificacao="original", ficha={"musica": "Gago"}, tom="B♭m", rotulo_tom="Tom",
                    gravacao=c.Gravacao("Essência", 2014, 1, "2ZIJDjiJ5BRdV6BF3WfNur"), anos_em_palco=[2012])
    out = c.capa("# Alborada Minhota\n\n## Cifra\n", d)
    linhas = out.split("\n")
    assert linhas[0] == ('# Alborada Minhota { .musica-capa__titulo .musica-capa__titulo--curto '
                         'data-sobre="Original da Tuna" data-tom="B♭m" }')
    assert linhas[2].startswith('<div class="musica-capa__resto">') and linhas[2].endswith("</div>")
    assert '<p class="musica-capa__creditos">Música: Gago</p>' in linhas[2]
    assert ('<div class="musica-capa__disco" data-search-exclude data-id="2ZIJDjiJ5BRdV6BF3WfNur" data-album="Essência" data-ano="2014">'
            '<a href="https://open.spotify.com/track/2ZIJDjiJ5BRdV6BF3WfNur">Ouvir no Spotify</a>'
            '<span>Faixa 1 de Essência (2014)</span></div>') in linhas[2]
    assert ('<dl class="musica-capa__factos" data-search-exclude><div><dt>Tom</dt><dd>B♭m</dd></div>'
            '<div><dt>Em palco</dt><dd>1 vez</dd></div><div><dt>Última vez</dt><dd>2012</dd></div></dl>') in linhas[2]
    assert linhas[3] == '<div class="musica-capa__fim"></div>'
    assert out.endswith("\n## Cifra\n")


def test_capa_so_com_titulo():
    out = c.capa("# Hermanamiento {#x}\n\ntexto\n", c.DadosCapa())
    assert out.startswith("# Hermanamiento { .musica-capa__titulo }\n\n<div class=\"musica-capa__fim\"></div>\n")
    assert "musica-capa__resto" not in out
    assert c.capa("Sem título\n", c.DadosCapa(tom="E", rotulo_tom="Cifra em")) == "Sem título\n"


def test_capa_do_disco_sem_nome_quando_nao_cabe():
    # o nome do álbum só vai na capa desenhada (64 px) se nenhuma palavra passar das 9 letras
    g = c.Gravacao("Tuna Universitária do Minho", 2000, 3, "76qRWYAe6nreW0S7UVJ9A9")
    out = c.capa("# Capas Negras\n", c.DadosCapa(gravacao=g))
    assert 'data-album="" data-ano="2000"' in out
    assert "<span>Faixa 3 de Tuna Universitária do Minho (2000)</span>" in out


def test_factos_os_bpm_tem_zona_propria():
    # os BPM não tiram o lugar a nenhum dos outros três: entram a seguir ao tom
    d = c.DadosCapa(ficha={"tempo": "160bpm", "estreia": "2012 — I Noites de Ronda"},
                    tom="B♭m", rotulo_tom="Tom", anos_em_palco=[2012, 2013, 2024])
    assert c.factos(d) == [("Tom", "B♭m"), ("BPM", "160"), ("Estreia", "2012"), ("Em palco", "3 vezes")]
    assert c.factos(c.DadosCapa(ficha={"tempo": "120 BPM"})) == [("BPM", "120")]
    assert c.factos(c.DadosCapa(ficha={"tempo": 92})) == [("BPM", "92")]
    # um andamento por palavras fica como está
    assert c.factos(c.DadosCapa(ficha={"tempo": "Allegro"})) == [("Tempo", "Allegro")]


def test_disco_e_factos_fora_do_resumo_da_pesquisa():
    # o resumo que a pesquisa mostra de cada música não pode ser «Ouvir no SpotifyFaixa 4…TomEm…»
    d = c.DadosCapa(ficha={"musica": "Gago"}, tom="Em", rotulo_tom="Tom",
                    gravacao=c.Gravacao("Essência", 2014, 4, "4bzPvkliZotdRX8Du8H7kb"), anos_em_palco=[2013])
    out = c.capa("# Sonho\n", d)
    assert '<div class="musica-capa__disco" data-search-exclude ' in out
    assert '<dl class="musica-capa__factos" data-search-exclude>' in out
    assert '<p class="musica-capa__creditos">' in out  # os créditos continuam a ser procurados


def test_capa_passa_pelo_markdown_do_site():
    # o contrato de que o CSS, o JavaScript e o título da página dependem
    import markdown

    d = c.DadosCapa(classificacao="versao", tom="F♯m", rotulo_tom="Cifra em")
    html = markdown.markdown(c.capa("# Ai Coração\n\n## Cifra\n", d), extensions=["attr_list", "md_in_html"])
    assert html.startswith('<h1 class="musica-capa__titulo musica-capa__titulo--curto" data-sobre="Versão" data-tom="F♯m">Ai Coração</h1>')


def test_disco_com_a_capa_verdadeira():
    # com a capa do álbum no site, o disco mostra-a em vez da capa desenhada (sem o nome e o ano por cima)
    g = c.Gravacao("Tuna Universitária do Minho", 2000, 3, "76qRWYAe6nreW0S7UVJ9A9",
                   capa="/r/_assets/images/discografia/tum-2000.webp")
    out = c.capa("# Capas Negras\n", c.DadosCapa(gravacao=g))
    assert ('<div class="musica-capa__disco musica-capa__disco--com-capa" data-search-exclude data-id="76qRWYAe6nreW0S7UVJ9A9">'
            '<img class="musica-capa__disco-capa sem-lightbox" src="/r/_assets/images/discografia/tum-2000.webp" alt="" width="64" height="64">') in out
    assert "data-album" not in out and "data-ano" not in out
    assert "<span>Faixa 3 de Tuna Universitária do Minho (2000)</span>" in out
